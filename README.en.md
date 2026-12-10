# TAPD Agent Skills
> 🇨🇳 简体中文: [README.md](README.md)　|　Current language: English

A collection of skills that let AI agents operate TAPD directly. Handle everyday work — stories, bugs, tasks, iterations, timesheets and documents — in natural language, without switching between the web UI and your agent.

## Installation

### Global Install (Recommended)

Install once, and every agent tool on your computer can use them.

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

> `-a '*'` installs to **all** agents and is the right choice for a first-time install. **Automatic updates do not use the wildcard**: an update only writes to the agents it has verified one by one (see `tapd-update`) and never touches unverified copies, so hand-edited content is not overwritten.

Replace `kangmoluli/tapd-kit` with your own forked `owner/repo` if needed.

### Before You Start

- Node.js **>= 22.20** (required by the `skills` CLI that installs this kit); the TAPD MCP server side requires Node.js **>= 20**
- A TAPD MCP server (**optional**: if it is missing, the agent will guide you through installing and configuring it)
- Access credentials (**one of the two is required**): `TAPD_ACCESS_TOKEN` (personal access token, recommended, **required for write operations**), or `TAPD_API_USER` + `TAPD_API_PASSWORD` (API account, **read-only interfaces only**)
- `TAPD_DEFAULT_WORKSPACE_ID` (default workspace ID, **optional**): without it you have to specify the project on every call
- `TAPD_NICK_NAME` (nickname, **optional**): used as the default owner/creator; without it create operations may fail or be attributed incorrectly
- Tokens belong only in environment variables — never in code or in the repository. Configure once and all skills reuse them.

### First Run: Let the Agent Prepare the Environment

**No hand-written setup needed, but a few steps are yours to do.** On first use, the skills detect whether the TAPD MCP is available; **when it is missing or disconnected, the agent walks you through installing and configuring it**. You need to do 2–3 things yourself:

1. **Install / register the MCP**: run the upstream wizard `npx @xihe-lab/tapd-mcp-server init` in your own terminal (the agent says so explicitly when it cannot run interactively), or let the agent write the config in the format your tool already uses;
2. **Create and store an access token**: in the TAPD web UI go to My Settings → Personal Access Token → Create (the token is shown only once — copy it right away), then write it into your MCP config or system environment variables. **Never paste it into chat or commit it**;
3. **Restart / reconnect your agent client**: MCP config changes only take effect after a restart; the new session then works normally.

### Automatic Skill Updates

**The first time you use a TAPD skill in a session, it checks GitHub for a newer version; if there is one it updates, reloads it, and the current session keeps working with the latest version** (no restart needed). Offline, without `gh`, or on a failed request the check is **silently skipped** and the current version keeps being used — **it never blocks you**. You can also say "update the skills / is there a newer version" at any time to trigger it manually.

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

- Single skill only: `npx skills add kangmoluli/tapd-kit --skill tapd-go -y`
- Current project only: `npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y`
- A specific agent: `npx skills add kangmoluli/tapd-kit --skill '*' -a <agent-name> -y`
- List installed skills: `npx skills list`

## Included Skills

| Name | What it does |
| --- | --- |
| `tapd-go` | Detects your intent and delegates to the right skill — no need to name it |
| `tapd-setup` | Detects and prepares the TAPD environment: guides MCP install, credentials and connectivity checks |
| `tapd-update` | Checks and installs the latest skill version from GitHub; the current session keeps using the latest |
| `meeting-archive` | Archives meeting minutes and attachments to a project |
| `project-brief` | Summarizes a project's status and risks |
| `my-todo` | Aggregates your to-dos and overdue items across projects |
| `workitem-create` | Creates a story, bug or task in a standard way |
| `iteration-plan` | Creates iterations, assigns stories and tracks progress |
| `timesheet` | Queries, summarizes and enters timesheets |
| `cross-search` | Searches across stories, bugs, tasks and Wiki |
| `doc-sync` | Syncs local files with TAPD Wiki / documents |
| `batch-update` | Bulk updates and cleanup, with a preview before writing |

## Quick Start

Once installed, just make requests in natural language. **On your first run, if the TAPD MCP is not installed yet, the agent will guide you through the environment setup; the first TAPD skill call in a session also checks for a newer skill version, updates in place, and then gets to work.**

- "Archive this meeting minutes and attachments to project XX"
- "What's on my to-do list today?"
- "How is project XX doing, and what are the risks?"
- "Create a story with the title ..."
- "Summarize my timesheets for this week"
- "Search all stories and bugs for 'login timeout'"

## License

[MIT](./LICENSE) © 2026 Kang
