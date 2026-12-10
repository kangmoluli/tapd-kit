# TAPD Agent Skills
> 🇨🇳 简体中文: [README.md](README.md)　|　Current language: English

A collection of skills that let AI agents operate TAPD directly. Handle everyday work — stories, bugs, tasks, iterations, timesheets and documents — in natural language, without switching between the web UI and your agent.

## Installation

### Global Install (Recommended)

Install once, and every agent tool on your computer can use them.

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

Replace `kangmoluli/tapd-kit` with your own forked `owner/repo` if needed.

### Before You Start

- Node.js 22.20+
- A configured TAPD MCP server
- Environment variables `TAPD_ACCESS_TOKEN` and `TAPD_NICK_NAME`
- Tokens belong only in environment variables — never in code or in the repository. Configure once and all skills reuse them.

### Ask Your Agent to Install

Click the copy button at the top-right of the block below, then paste the prompt into any agent to let it do the installation for you.

```text
Please install the TAPD Agent Skills for me. Follow these steps exactly:
1. Install all skills from the repository kangmoluli/tapd-kit by running:
   npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
2. After installation, run npx skills list to verify and list the installed skills.
3. If installation or verification fails, report the failure reason and the full error output. Do not guess or skip steps.
```

### Other Options (Optional)

- Single skill only: `npx skills add kangmoluli/tapd-kit --skill tapd-router -y`
- Current project only: `npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y`
- A specific agent: `npx skills add kangmoluli/tapd-kit --skill '*' -a zcode -y`
- List installed skills: `npx skills list`

## Included Skills

| Name | What it does |
| --- | --- |
| `tapd-router` | Detects your intent and delegates to the right skill — no need to name it |
| `tapd-meeting-archive` | Archives meeting minutes and attachments to a project |
| `tapd-project-brief` | Summarizes a project's status and risks |
| `tapd-my-todo` | Aggregates your to-dos and overdue items across projects |
| `tapd-workitem-create` | Creates a story, bug or task in a standard way |
| `tapd-iteration-plan` | Creates iterations, assigns stories and tracks progress |
| `tapd-timesheet` | Queries, summarizes and enters timesheets |
| `tapd-cross-search` | Searches across stories, bugs, tasks and Wiki |
| `tapd-doc-sync` | Syncs local files with TAPD Wiki / documents |
| `tapd-batch-update` | Bulk updates and cleanup, with a preview before writing |

## Quick Start

Once installed, just make requests in natural language.

- "Archive this meeting minutes and attachments to project XX"
- "What's on my to-do list today?"
- "How is project XX doing, and what are the risks?"
- "Create a story with the title ..."
- "Summarize my timesheets for this week"
- "Search all stories and bugs for 'login timeout'"

## License

[MIT](./LICENSE) © 2026 Kang
