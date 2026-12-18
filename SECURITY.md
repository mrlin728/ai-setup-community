# Security

The CLI runs locally with the Python standard library. Keep credentials, personal paths, client records, login state and private content out of briefs, skills, reports and public issues. Use synthetic fixtures. Review staged changes and licenses manually even after `python3 ai_setup.py public-check` succeeds. Pattern scanning cannot establish provenance or detect every secret.

Skill copying accepts Markdown, plain text, YAML and JSON. It skips hidden files, backups, credential files and other extensions. Linked roots, linked ancestors and nested links are refused. Only install from reviewed sources into trusted directories. Avoid concurrent writes or changing directory links during an installation.

Project, skill and hook installs refuse conflicting batches. Rules sync can replace previously installed, unmodified files. Protect the local state file and review the preview, especially when `CODEX_HOME` points outside a test home. Writes stage on the destination filesystem and use hard links and atomic replacement with reverse rollback on exceptions. Keep backups. Power loss, process termination, filesystem failures and hostile concurrent writers can defeat rollback.

Keep client permission controls enabled. PreToolUse asks on malformed events, denies recognized credential and environment file reads and requests review for environment edits. Exact `.env.example`, `.env.sample` and `.env.template` names are treated as public placeholders. Recognized shell access to private environment files is denied, including redirection. Shell parsing is heuristic and cannot reliably handle arbitrary code, aliases or indirection.

Stop checks working-tree copies of changed Python and JSON files, including staged and untracked paths. It never executes project code. Only syntax failures request continuation. Skips and infrastructure errors go to stderr. Limits are 30 files, 512 KiB each and a shared five-second budget. Run the full project tests separately.

Report vulnerabilities through private GitHub security reporting where available or another private maintainer channel. Include the affected version and a minimal synthetic reproduction. Revoke exposed credentials promptly.
