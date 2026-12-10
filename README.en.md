# TAPD Agent Skills
> 🇨🇳 简体中文: [README.md](README.md)　|　Current language: English

A collection of skills that let AI agents operate TAPD directly. Teams can handle everyday work — stories, bugs, tasks, iterations, timesheets and documents — in natural language, without switching back and forth between the web UI and the agent.

These skills follow the standard `npx skills` layout (`.agents/skills/<name>/SKILL.md`) and can be discovered and loaded by any agent that supports the spec, such as ZCode, Codex and Cursor.

## Contents

- [Included Skills](#included-skills)
- [Installation](#installation)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Repository Structure](#repository-structure)
- [Known Issues and Reminders](#known-issues-and-reminders)
- [Security](#security)
- [License](#license)

## Included Skills

| Name | Purpose | Risk |
| --- | --- | --- |
| `tapd-router` | Routing layer: detects intent and delegates to a specific skill; auto-triggered by the model, calls no tools itself | None (orchestration only, no data access) |
| `tapd-meeting-archive` | Archive meeting minutes and attachments to a given project (create Wiki + upload docs) | Write, confirm before execution |
| `tapd-project-brief` | Read-only project overview with status and risk summary | Read-only, zero risk |
| `tapd-my-todo` | Aggregate a member's to-dos / overdue work items across projects | Read-only, zero risk |
| `tapd-workitem-create` | Standardized creation of a single story / bug / task (dedupe, confirm, read-back) | Write, create after confirmation |
| `tapd-iteration-plan` | Create iterations, bulk-assign stories, track completion rate, optional lock | Write |
| `tapd-timesheet` | Timesheet query / summary and entry (with daily cap and over-limit confirmation) | Read + write |
| `tapd-cross-search` | Keyword search across stories / bugs / tasks / Wiki with aggregated reports | Read-only, zero risk |
| `tapd-doc-sync` | Two-way sync between local files and TAPD Wiki / documents (diff, then write) | Read + write, update after confirmation |
| `tapd-batch-update` | Bulk changes and data cleanup, with mandatory dry-run preview + human confirmation | High-risk write, mandatory confirmation |

> `tapd-router` is the only entry point you never need to name explicitly: whenever a request involves actually querying or changing TAPD data, the model triggers it automatically and routes to the specific skill above.

## Installation

This project is installed from a GitHub / GitLab repository via [`npx skills`](https://github.com/vercel-labs/skills) (an open-source MIT CLI by Vercel Labs). Note: skill content comes from the Git repository, **not** from an npm package.

### Recommended: Global Install (Default)

Global install places the skills in a user-level directory and is the default, recommended approach. Every `npx skills`-compatible agent tool on the developer's machine can use them: `-g` means global, and `-a '*'` means install to all detected agents. Install once, share globally — every project and every agent inherits the skills, with no per-project reinstall.

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

A note on configuration: what is installed globally is the **skills themselves** — after installation all agents share one copy. The TAPD MCP server and credentials / environment variables are still read from each agent's runtime environment; they are not bundled with the skills. Configure the credentials / env vars once and all skills can reuse them; the skills never copy or store credentials.

Replace `kangmoluli/tapd-kit` with your own forked `owner/repo` if needed.

### Other Installation Options (Optional)

Install a single skill (replace `tapd-router` with the target name):

```bash
npx skills add kangmoluli/tapd-kit --skill tapd-router -y
```

Project-level only (omit `-g`, current project only):

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y
```

Target a single agent (`-a` accepts one name, e.g. `zcode`):

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a zcode -y
```

List installed skills after installation:

```bash
npx skills list
```

### Ask Your Agent to Install

Paste the prompt below into any agent (Claude Code / Cursor / ZCode / Codex, etc.) and it will run the installation itself. The prompt is self-contained: the target repository, the full command, post-install verification and failure handling are all included.

Click the copy button at the top-right of the block below, then paste it straight into your agent.

English prompt:

```text
Please install the TAPD Agent Skills for me. Follow these steps exactly:
1. Install all skills from the repository kangmoluli/tapd-kit by running:
   npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
2. After installation, run npx skills list to verify and list the installed skills.
3. If installation or verification fails, report the failure reason and the full error output. Do not guess or skip steps.
```

## Prerequisites

1. **Node.js 22.20+**: the runtime required by `npx skills`.
2. **TAPD MCP server**: skills only describe the workflow; actual data access depends on a configured TAPD MCP server (e.g. a TAPD MCP server package). Make sure it is registered and reachable in your agent.
3. **Environment variables**:

   | Variable | Description | Required |
   | --- | --- | --- |
   | `TAPD_ACCESS_TOKEN` | Access token; referenced in skills only as `${TAPD_ACCESS_TOKEN}` | Yes |
   | `TAPD_NICK_NAME` | Current user's nickname, the default for per-person queries such as to-dos and timesheets | Yes |
   | `TAPD_MAX_DAILY_EFFORT` | Daily effort cap, used to validate over-limit entries | Optional |

   > Tokens are configured only through environment variables and must **never be written into the repository or committed**. No skill in this repo contains a plaintext token.

## Quick Start

Once installed and configured, just make requests in natural language — `tapd-router` routes them automatically.

- "Archive this meeting minutes and attachments to project XX" → `tapd-meeting-archive`
- "What's on my to-do list today?" → `tapd-my-todo`
- "How is project XX doing, and what are the risks?" → `tapd-project-brief`
- "Create a story with the title ..." → `tapd-workitem-create`
- "Summarize my timesheets for this week" → `tapd-timesheet`
- "Search all stories and bugs for 'login timeout'" → `tapd-cross-search`
- "Set the owner of these stories to the same person" → `tapd-batch-update` (preview first, then confirm)

## Repository Structure

```text
.
├── README.md
├── README.en.md
├── LICENSE
├── .gitignore
└── .agents/
    └── skills/
        ├── tapd-router/
        │   └── SKILL.md
        ├── tapd-meeting-archive/
        │   └── SKILL.md
        └── ... (other skills, same layout)
```

`.agents/skills/<name>/SKILL.md` is the standard discovery layout for `npx skills`; once installed, agents such as ZCode / Codex / Cursor recognize and use the skills directly.

## Known Issues and Reminders

- `workspace_id` occasionally drifts from number to string; if the type mismatches, fall back to the official API for conversion.
- Document uploads use the `/documents/upload` endpoint.
- Wiki writes must populate both `markdown_description` and `description`, otherwise the body may be incomplete.

## Security

- `tapd-batch-update` is a high-risk write operation: **mandatory dry-run preview + human confirmation**. Writing without a preview or executing without confirmation is forbidden.
- All other write operations (create / update / archive / sync / entry) confirm the target and data with the user before execution and verify by reading back.
- Tokens are never stored in the repo and are provided only via environment variables; keep `.env` in `.gitignore` (already configured in this repo).

## License

[MIT](./LICENSE) © 2026 Kang
