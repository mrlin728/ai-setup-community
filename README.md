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
| Doctor | Checks the source catalog, context budget, basic tools, and initialized project files. |
| Safe defaults | Dry-run, no credential collection, no automatic dependency installs, no overwriting existing files. |

## Quick start

Requirements: Git and Python 3.10+ (use `python` on Windows when appropriate). No account or API keys are required to run the CLI.

```sh
git clone https://github.com/mrlin728/ai-setup-community.git
cd ai-setup-community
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

The installer writes both the Codex AGENTS.md pointer and the Antigravity project rule. Skills are ordinary local project files; there is no network download in the installer. Client recognition varies by version; verify the rules and skills in your agent UI or ask it to read the files directly.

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

Standalone skill installs are additive; they do not modify an existing profile manifest. Existing project files are preserved on repeat initialization. Review conflicting files manually rather than overwriting them.

## Optional global setup

Project-scoped setup is recommended. Global changes are opt-in, previewable, and non-overwriting.

```sh
python3 ai_setup.py rules check
python3 ai_setup.py rules sync --agent all --dry-run
python3 ai_setup.py rules sync --agent all
```

This targets `~/.codex/AGENTS.md` and `~/.gemini/config/rules/ai-setup-community.md`. If a file already exists, it is preserved; review and merge rules manually. You can set `--home` to a temporary existing directory for a sandbox test.

Experimental native Antigravity hooks (macOS/Linux):

```sh
python3 ai_setup.py hooks install --dry-run
python3 ai_setup.py hooks install
```

An existing hooks.json or modified hook script is never overwritten. The hook protocol is adapted from the original setup; compatibility must be checked in your Antigravity version. The guard is **heuristic**, not a security boundary, and syntax checks do not replace the project's tests. Disable the hooks in the client if behavior is unexpected.

## Architecture

```
rules/                Shared source and client adapters
catalog.json          Profiles and named bundles
skills/               Original lightweight skill library
workflows/            Workflow, brief, acceptance per project type
hooks/                Optional deterministic hook scripts
ai_setup.py           Dependency-free CLI
tests/                Isolated tests (temporary home/project)
```

## External skills

Community Edition intentionally does not copy third-party skill repositories, proprietary plugin resources, private machine configurations, account credentials or personal backup history. See [external-skill references](EXTERNAL_SKILLS.md) for optional upstream sources. Review licenses and trust before installing any third-party tool; this project does not install them automatically.

## Verification

```sh
python3 -m unittest discover -s tests -v
python3 ai_setup.py rules check
python3 ai_setup.py doctor
```

CI is configured for Linux, macOS and Windows with Python 3.10 and 3.12. Live Antigravity/Codex recognition and native hooks require manual client tests. This preview is not a full replacement for a personal environment backup/restoration system.

## License

MIT for this repository's original implementation and content. Independently installed software and third-party resources retain their own terms.
