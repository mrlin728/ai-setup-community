# AI Setup Community

**One portable setup for your AI coding agents.** Shared rules, on-demand skills, repeatable project workflows and optional safety hooks.

[中文说明](README.zh-CN.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

> v0.1.0 · Preview release · Python 3.10+ · No paid services or runtime dependencies.

AI Setup Community is a lightweight, standalone edition of the AI Setup approach for Antigravity and Codex. It is built for developers who want consistent, high-quality AI-assisted delivery without loading every available skill into every project.

## Features

| Capability | What it does |
|---|---|
| Shared rules | Compile one common source into optional agent-specific global rules. |
| Skill bundles | Activate only relevant skills per project, using standard SKILL.md files in .agents/skills. |
| Project profiles | Start a business website, AI app, commercial video or business document project with workflows, brief and acceptance checklist. |
| Safety hooks | Optional, experimental Antigravity pre-tool guard and stop-time Python/JSON syntax gate. |
| Doctor | Checks catalog and manifest contracts, references, entrypoints, global drift and installed hooks. |
| Safe defaults | Dry-run, no credential collection, no automatic dependency installs, conflict checks and rollback on write failure. |

## Quick start

Run from the repository root with Python 3.10+ (use `python` on Windows when appropriate). Git is needed for cloning and the optional Stop gate. The CLI requires no account or API keys.

```sh
python3 ai_setup.py project list
python3 ai_setup.py skills list
```

Create or choose an existing project folder. Start with a preview of the files that would be created:

```sh
python3 ai_setup.py project init export-web --project /path/to/project --dry-run
python3 ai_setup.py project init export-web --project /path/to/project
python3 ai_setup.py doctor --project /path/to/project
```

Open that project in Codex or Antigravity. Finish the brief in `.agents/ai-setup/BRIEF.md`, then ask the agent to read the workflow and acceptance checklist. Existing AGENTS.md is preserved; merge the generated `AGENTS-snippet.md` manually if needed.

The installer shares instructions through `AGENTS.md`. A short always-on pointer under `.agents/rules/` avoids repeating the full instructions. Doctor warns about duplicate project rules and Codex overrides. Skills are ordinary local project files; there is no network download in the installer. Client recognition varies by version; verify the rules and skills in your agent UI or ask it to read the files directly.

## Profiles and on-demand skills

| Profile | Default bundles |
|---|---|
| export-web | core, web, security |
| ai-app | core, agent, security |
| commercial-video | core, media |
| business-docs | core, business |

Add optional bundles to a **new** initialization, e.g. for advanced motion or 3D:

```sh
python3 ai_setup.py project init export-web --project /path/to/project --bundle creative-web
python3 ai_setup.py skills install --bundle agent --project /path/to/another-project --dry-run
```

Standalone skill installs are additive and leave the manifest alone. To compare a requested profile or bundle change, repeat `project init` with `--preview-migration` (alias of `--dry-run`). Profile, bundle, manifest or managed file conflicts return nonzero even in preview and block the entire batch. Preserve edited briefs and merge changes manually, or initialize a separate folder for comparison. Existing user-owned `AGENTS.md` is always preserved.

## Optional global setup

Project-scoped setup is recommended. Global changes are opt-in. Preview the plan before applying it.

```sh
python3 ai_setup.py rules check
python3 ai_setup.py rules sync --agent all --dry-run
python3 ai_setup.py rules sync --agent all
```

Targets are `~/.codex/AGENTS.md` and `~/.gemini/config/rules/global-behavior.md`. An absolute `CODEX_HOME` takes precedence for Codex even with `--home`. Unset it or point it inside the sandbox when testing with a temporary home. Review any legacy `ai-setup-community.md` manually to avoid loading both global rules.

`sync_core.py` compares SHA-256 hashes of the last installed version, local file and target. State at `~/.local/state/ai-setup-community/state.json` contains hashed paths and hashes of file contents. Keep this machine-local. A preview never updates it.

| Action | Effect |
|---|---|
| CREATE / UNCHANGED | Create a new file or record an exact match as the baseline. |
| UPGRADE | Update an unmodified installation automatically. |
| KEEP_LOCAL | Preserve a local edit when the source is unchanged. |
| CONFLICT | A differing untracked file or divergent edits block the entire sync with a hash summary. Compare and reconcile manually, then rerun. |
| LOCAL_DELETED | Keep a deletion. Add `--restore-deleted` to restore the current target explicitly. |

Doctor treats absent optional integrations as informational. Missing previously installed rules, drift (including intentional local edits), invalid frontmatter, broken hook installations and missing project files fail validation. Review warnings and confirm discovery in the client.

Experimental native Antigravity hooks (macOS/Linux):

```sh
python3 ai_setup.py hooks install --dry-run
python3 ai_setup.py hooks install
```

An existing hooks.json or modified hook script is never overwritten. The [native hook contract](https://antigravity.google/docs/hooks/) uses a matcher group for PreToolUse and a flat handler array for Stop. Installation renders local command paths. See [rules](https://antigravity.google/docs/rules/) and confirm compatibility with your client. The guard is **heuristic**, not a security boundary, and syntax checks do not replace the project's tests. Disable the hooks in the client if behavior is unexpected.

## Architecture

```
rules/                Shared source and client adapters
catalog.json          Profiles and named bundles
skills/               Original lightweight skill library
workflows/            Workflow, brief, acceptance per project type
hooks/                Optional deterministic hook scripts
ai_setup.py           Dependency-free CLI
sync_core.py          Three-way planning, baseline state and transactional writes
tests/                Isolated tests (temporary home/project)
```

## External skills

Community Edition intentionally does not copy third-party skill repositories, proprietary plugin resources, private machine configurations, account credentials or personal backup history. See [external-skill references](EXTERNAL_SKILLS.md) for optional upstream sources. Review licenses and trust before installing any third-party tool; this project does not install them automatically.

## Verification

```sh
python3 -m unittest discover -s tests -p "test_*.py" -v
python3 ai_setup.py public-check
python3 ai_setup.py rules check
python3 ai_setup.py doctor
```

CI is configured for Linux, macOS and Windows with Python 3.10 and 3.12. Live Antigravity/Codex recognition and native hooks require manual client tests. This preview is not a full replacement for a personal environment backup/restoration system.

## License

MIT for this repository's original implementation and content. Independently installed software and third-party resources retain their own terms.
