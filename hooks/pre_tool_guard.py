#!/usr/bin/env python3
"""Best-effort guard for known high-impact Antigravity tool calls, not a sandbox."""
import json
import re
import sys

DENY = [
    (r"\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+(?:/|~/?|\$HOME/?)(?:\s|$)", "Root/home recursive removal"),
    (r"\b(mkfs(?:\.\w+)?|diskutil\s+eraseDisk)\b", "Disk formatting"),
    (r"\b(?:curl|wget)\b[^|;\n]*\|\s*(?:sudo\s+)?(?:bash|sh|zsh)\b", "Remote script piped into shell"),
    (r"\bgit\s+push\b.*(?:--force(?:\s|$)|\s-f\s).*(?:main|master)\b", "Force push to primary branch")
]
ASK = [
    (r"\bgit\s+reset\s+--hard\b", "Destructive reset"),
    (r"\bgit\s+clean\s+-[a-z]*f", "Destructive clean"),
    (r"\bgh\s+repo\s+delete\b", "Repository deletion"),
    (r"\b(?:vercel\s+(?:deploy\s+)?--prod|wrangler\s+deploy|supabase\s+db\s+(?:push|reset))\b", "Production deployment or database change"),
]
SENSITIVE = re.compile(r"(?:^|[/\\])(?:\.ssh[/\\]id_(?:rsa|ed25519|ecdsa)|\.aws[/\\]credentials|\.codex[/\\]auth\.json|\.git-credentials|\.netrc|mcp_oauth_tokens\.json|oauth_creds\.json)(?:$|\s)", re.I)


def evaluate(payload):
    call = payload.get("toolCall") or {}
    if not isinstance(call, dict):
        return {"decision": "allow"}
    args = call.get("args") or {}
    if not isinstance(args, dict):
        return {"decision": "allow"}
    name = str(call.get("name", "")).lower()
    if name == "run_command":
        command = str(args.get("CommandLine") or args.get("command") or "")
        if SENSITIVE.search(command):
            return {"decision": "deny", "reason": "Potential credential file access; use approved credential manager."}
        for decision, patterns in (("deny", DENY), ("force_ask", ASK)):
            for pattern, reason in patterns:
                if re.search(pattern, command, re.I):
                    return {"decision": decision, "reason": reason}
    elif name in ("read_file", "view_file", "edit_file", "write_file"):
        path = str(args.get("Path") or args.get("path") or args.get("TargetFile") or "")
        if SENSITIVE.search(path):
            return {"decision": "deny", "reason": "Potential credential file access."}
        if name in ("edit_file", "write_file") and re.search(r"(?:^|[/\\])\.env(?:$|\.)", path, re.I) and not path.endswith((".example", ".sample", ".template")):
            return {"decision": "force_ask", "reason": "Review environment configuration changes for secrets."}
    return {"decision": "allow"}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        print(json.dumps(evaluate(payload if isinstance(payload, dict) else {})))
    except (ValueError, TypeError):
        print('{"decision":"allow"}')
