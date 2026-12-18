#!/usr/bin/env python3
"""Heuristic review of selected tool calls. Keep client permissions enabled."""
import json
import re
import shlex
import sys

PASS, FAIL, SKIPPED, ERROR = "PASS", "FAIL", "SKIPPED", "ERROR"
SENSITIVE = re.compile(
    r"(?:^|[/\\=])(?:\.ssh[/\\]id_(?:rsa|ed25519|ecdsa)|\.aws[/\\]credentials|"
    r"\.codex[/\\]auth\.json|\.git-credentials|\.netrc|mcp_oauth_tokens\.json|oauth_creds\.json)$", re.I)
ENV = re.compile(r"(?:^|[/\\=])\.env(?:\.[^/\\]*)?$", re.I)
EXAMPLES = {".env.example", ".env.sample", ".env.template"}
UNKNOWN = (ERROR, "force_ask", "Unexpected tool input. Review the operation manually.")
SAFE = (PASS, "allow", "")


def check_path(path, writing):
    path = path.rstrip("/\\")
    if SENSITIVE.search(path):
        return FAIL, "deny", "Potential credential file access."
    if ENV.search(path) and re.split(r"[/\\=]", path)[-1].lower() not in EXAMPLES:
        if writing:
            return FAIL, "force_ask", "Review environment file changes for secrets."
        return FAIL, "deny", "Use a sanitized environment template instead of reading secrets."
    return SAFE


def inspect_command(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars="|&;()<>")
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return UNKNOWN
    if not tokens:
        return UNKNOWN
    result = SAFE
    remote = False
    segment = []
    inspected = False
    for token in tokens + [";"]:
        if not re.fullmatch(r"[|&;()]+", token):
            segment.append(token)
            continue
        if not segment:
            continue
        words, segment = segment, []
        while words:
            if re.match(r"^\w+=", words[0]):
                words.pop(0)
                continue
            wrapper = words[0].split("/")[-1]
            if wrapper not in ("sudo", "env", "command", "exec"):
                break
            words.pop(0)
            while words and words[0].startswith("-"):
                flag = words.pop(0)
                if flag in ("-u", "--user", "-g", "--group") and words:
                    words.pop(0)
                elif flag not in ("--", "-n", "-E", "-i", "-H"):
                    result = UNKNOWN
        if not words:
            continue
        tool = words[0].split("/")[-1]
        inspected = True
        args = words[1:]
        redirect = False
        for arg in args:
            if arg.startswith((">", "<")):
                redirect = True
                continue
            if tool in ("echo", "printf") and not redirect:
                continue
            risk = check_path(arg, False)
            if risk != SAFE:
                return risk
        if tool in ("bash", "sh", "zsh", "dash", "fish"):
            if remote:
                return FAIL, "deny", "Remote script piped into shell."
            if any(a.startswith("-") and "c" in a for a in args):
                result = UNKNOWN
        if tool in ("eval", "xargs") or tool.startswith("$"):
            result = UNKNOWN
        if tool == "rm":
            flags = "".join(a[1:].lower() for a in args if a.startswith("-") and not a.startswith("--"))
            if ("r" in flags or "--recursive" in args) and ("f" in flags or "--force" in args):
                if any(a.rstrip("/") in ("", "~", "$HOME", "${HOME}") for a in args):
                    return FAIL, "deny", "Root/home recursive removal."
        if tool.startswith("mkfs") or (tool == "diskutil" and "eraseDisk" in args):
            return FAIL, "deny", "Disk formatting."
        if tool == "git":
            force = any(a in ("--force", "-f") or a.startswith("+") for a in args)
            if "push" in args and force:
                if any(re.search(r"(?:^|[:/+])(main|master)$", a) for a in args):
                    return FAIL, "deny", "Force push to primary branch."
                result = FAIL, "force_ask", "Review force push destination."
            if ("reset" in args and "--hard" in args) or (
                    "clean" in args and any(a == "--force" or re.match(r"^-[a-zA-Z]*f", a) for a in args)
                    and not any(a == "--dry-run" or re.match(r"^-[a-zA-Z]*n", a) for a in args)):
                result = FAIL, "force_ask", "Review destructive Git operation."
        if ((tool == "gh" and args[:2] == ["repo", "delete"])
                or (tool == "vercel" and "--prod" in args)
                or (tool == "wrangler" and "deploy" in args)
                or (tool == "supabase" and args[:2] in (["db", "push"], ["db", "reset"]))):
            result = FAIL, "force_ask", "Review deployment, deletion or database change."
        remote = token.startswith("|") and (remote or tool in ("curl", "wget"))
    if not inspected or "\n" in command or "$(" in command or "`" in command:
        return UNKNOWN
    return result


def check(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("toolCall"), dict):
        return UNKNOWN
    call = payload["toolCall"]
    args = call.get("args")
    name = call.get("name")
    if not isinstance(name, str) or not isinstance(args, dict):
        return UNKNOWN
    name = name.lower()
    if name not in ("run_command", "read_file", "view_file", "edit_file", "write_file"):
        return SKIPPED, "force_ask", "Unrecognized tool. Check permissions."
    command = name == "run_command"
    keys = ("commandline", "command", "command_line") if command else (
        "path", "targetfile", "absolutepath", "filepath", "file_path", "target_file")
    values = [v for k, v in args.items() if isinstance(k, str) and k.lower() in keys]
    if len(values) != 1 or not isinstance(values[0], str) or not values[0].strip() or "\0" in values[0]:
        return UNKNOWN
    if command:
        return inspect_command(values[0])
    return check_path(values[0], name in ("edit_file", "write_file"))


def evaluate(payload):
    _, decision, reason = check(payload)
    return {"decision": decision, **({"reason": reason} if reason else {})}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
    except (ValueError, RecursionError):
        payload = None
    print(json.dumps(evaluate(payload)))
