# TAPD Agent Skills

一套让 AI Agent 直接操作 TAPD 的 Skill 集合。团队无需在网页与 Agent 之间反复切换，用自然语言即可完成需求、缺陷、任务、迭代、工时、文档等日常操作。

> English: A collection of skills that let AI agents operate TAPD directly. Teams can handle everyday work — stories, bugs, tasks, iterations, timesheets and documents — in natural language, without switching back and forth between the web UI and the agent.

这些 skill 遵循 `npx skills` 的标准布局（`.agents/skills/<name>/SKILL.md`），可被 ZCode、Codex、Cursor 等支持该规范的 Agent 直接发现与加载。

> English: These skills follow the standard `npx skills` layout (`.agents/skills/<name>/SKILL.md`) and can be discovered and loaded by any agent that supports the spec, such as ZCode, Codex and Cursor.

## 目录 / Contents

- [包含哪些 Skill / Included Skills](#包含哪些-skill--included-skills)
- [安装 / Installation](#安装--installation)
- [前置依赖 / Prerequisites](#前置依赖--prerequisites)
- [快速上手 / Quick Start](#快速上手--quick-start)
- [仓库结构 / Repository Structure](#仓库结构--repository-structure)
- [已知问题与提醒 / Known Issues and Reminders](#已知问题与提醒--known-issues-and-reminders)
- [安全声明 / Security](#安全声明--security)
- [License](#license)

## 包含哪些 Skill / Included Skills

| 名称 | 职责 (中文) | Purpose (English) | 读写风险 (中文) | Risk (English) |
| --- | --- | --- | --- | --- |
| `tapd-router` | 路由层，识别意图并转交具体 skill；模型自动触发，自身不调用工具 | Routing layer: detects intent and delegates to a specific skill; auto-triggered by the model, calls no tools itself | 无（编排层，不读写数据） | None (orchestration only, no data access) |
| `tapd-meeting-archive` | 会议纪要与附件归档到指定项目（建 Wiki + 上传文档） | Archive meeting minutes and attachments to a given project (create Wiki + upload docs) | 写，执行前确认 | Write, confirm before execution |
| `tapd-project-brief` | 只读解读项目现状，输出概览与风险摘要 | Read-only project overview with status and risk summary | 只读，零风险 | Read-only, zero risk |
| `tapd-my-todo` | 跨项目聚合成员的待办/逾期工作项 | Aggregate a member's to-dos / overdue work items across projects | 只读，零风险 | Read-only, zero risk |
| `tapd-workitem-create` | 标准化创建单条需求 / 缺陷 / 任务（查重、确认、回读） | Standardized creation of a single story / bug / task (dedupe, confirm, read-back) | 写，确认后创建 | Write, create after confirmation |
| `tapd-iteration-plan` | 建迭代、批量分配需求、跟踪完成率、可选锁定 | Create iterations, bulk-assign stories, track completion rate, optional lock | 写 | Write |
| `tapd-timesheet` | 工时查询/汇总与录入（含每日上限与超限确认） | Timesheet query / summary and entry (with daily cap and over-limit confirmation) | 读 + 写 | Read + write |
| `tapd-cross-search` | 跨需求/缺陷/任务/Wiki 关键词检索并聚合报表 | Keyword search across stories / bugs / tasks / Wiki with aggregated reports | 只读，零风险 | Read-only, zero risk |
| `tapd-doc-sync` | 本地文件与 TAPD Wiki / 文档菜单双向同步（比对 diff 后写） | Two-way sync between local files and TAPD Wiki / documents (diff, then write) | 读 + 写，确认后更新 | Read + write, update after confirmation |
| `tapd-batch-update` | 批量变更与数据规整，强制 dry-run 预览 + 人工确认 | Bulk changes and data cleanup, with mandatory dry-run preview + human confirmation | 高风险写，强制确认 | High-risk write, mandatory confirmation |

> `tapd-router` 是唯一不需要显式点名的入口：只要问题涉及实际查询或修改 TAPD 数据，模型会自动触发它并路由到上表中的具体 skill。
>
> English: `tapd-router` is the only entry point you never need to name explicitly: whenever a request involves actually querying or changing TAPD data, the model triggers it automatically and routes to the specific skill above.

## 安装 / Installation

本项目通过 [`npx skills`](https://github.com/vercel-labs/skills)（Vercel Labs 开源 CLI，MIT）从 GitHub / GitLab 仓库安装。注意：skill 内容来自 Git 仓库，**不是**从 npm 包安装。

> English: This project is installed from a GitHub / GitLab repository via [`npx skills`](https://github.com/vercel-labs/skills) (an open-source MIT CLI by Vercel Labs). Note: skill content comes from the Git repository, **not** from an npm package.

### 推荐：全局安装（默认）/ Recommended: Global Install (Default)

全局安装到用户级目录，是默认且最推荐的方式。开发者电脑上所有支持 `npx skills` 的 Agent 工具都能使用这套 skill：`-g` 表示全局安装，`-a '*'` 表示安装到所有检测到的 agent。安装一次、全局共享，各项目与各 Agent 直接继承，无需在每个项目重复安装。

> English: Global install places the skills in a user-level directory and is the default, recommended approach. Every `npx skills`-compatible agent tool on the developer's machine can use them: `-g` means global, and `-a '*'` means install to all detected agents. Install once, share globally — every project and every agent inherits the skills, with no per-project reinstall.

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

关于配置的准确说明：全局安装的是 **skill 本身**，安装后所有 Agent 共用同一份 skill；TAPD 的 MCP server 与凭证 / 环境变量仍按各 Agent 的运行环境读取，并非 skill 自带配置。凭证 / 环境变量配置一次即可被所有 skill 复用，skill 不会复制或存储凭证。

> English: A note on configuration: what is installed globally is the **skills themselves** — after installation all agents share one copy. The TAPD MCP server and credentials / environment variables are still read from each agent's runtime environment; they are not bundled with the skills. Configure the credentials / env vars once and all skills can reuse them; the skills never copy or store credentials.

把 `kangmoluli/tapd-kit` 换成你 fork 后的 `owner/repo` 即可。/ Replace `kangmoluli/tapd-kit` with your own forked `owner/repo` if needed.

### 其他安装方式（可选）/ Other Installation Options (Optional)

仅安装单个 skill（把 `tapd-router` 换成目标 skill 名）/ Install a single skill (replace `tapd-router` with the target name):

```bash
npx skills add kangmoluli/tapd-kit --skill tapd-router -y
```

仅项目级安装（去掉 `-g`，只作用于当前项目）/ Project-level only (omit `-g`, current project only):

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y
```

指定单个 Agent（`-a` 可按需指定，例如 `zcode`）/ Target a single agent (`-a` accepts one name, e.g. `zcode`):

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a zcode -y
```

安装后查看已安装的 skill / List installed skills after installation:

```bash
npx skills list
```

### 让 Agent 帮你安装 / Ask Your Agent to Install

把下面的提示词粘贴给任意 Agent（Claude Code / Cursor / ZCode / Codex 等），它会自己执行安装。提示词已自包含：目标仓库、完整命令、安装后验证与失败处理都在其中。

> English: Paste the prompt below into any agent (Claude Code / Cursor / ZCode / Codex, etc.) and it will run the installation itself. The prompt is self-contained: the target repository, the full command, post-install verification and failure handling are all included.

中文：点击下方代码块右上角的复制按钮，复制后直接粘贴给 Agent。
English: Click the copy button at the top-right of the block below, then paste it straight into your agent.

中文提示词 / Chinese prompt:

```text
请帮我安装 TAPD Agent Skills。请严格按以下步骤执行：
1. 从仓库 kangmoluli/tapd-kit 安装全部 skill，运行命令：
   npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
2. 安装完成后运行 npx skills list 验证，并列出已安装的 skill。
3. 若安装或验证失败，请报告失败原因与完整错误输出，不要猜测或跳过步骤。
```

English prompt:

```text
Please install the TAPD Agent Skills for me. Follow these steps exactly:
1. Install all skills from the repository kangmoluli/tapd-kit by running:
   npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
2. After installation, run npx skills list to verify and list the installed skills.
3. If installation or verification fails, report the failure reason and the full error output. Do not guess or skip steps.
```

## 前置依赖 / Prerequisites

1. **Node.js 22.20+**：`npx skills` 的运行环境。/ The runtime required by `npx skills`.
2. **TAPD MCP server**：skill 本身只描述流程，实际数据读写依赖已配置的 TAPD MCP server（例如某个 TAPD MCP server 包）。请确保它已在你的 Agent 中注册并可连接。/ Skills only describe the workflow; actual data access depends on a configured TAPD MCP server (e.g. a TAPD MCP server package). Make sure it is registered and reachable in your agent.
3. **环境变量 / Environment variables**：

   | 变量 Variable | 说明 / Description | 必填 / Required |
   | --- | --- | --- |
   | `TAPD_ACCESS_TOKEN` | 访问令牌，skill 中仅以 `${TAPD_ACCESS_TOKEN}` 引用<br>Access token; referenced in skills only as `${TAPD_ACCESS_TOKEN}` | 必填 / Yes |
   | `TAPD_NICK_NAME` | 当前用户昵称，用于待办/工时等按人查询的默认口径<br>Current user's nickname, the default for per-person queries such as to-dos and timesheets | 必填 / Yes |
   | `TAPD_MAX_DAILY_EFFORT` | 每日工时上限，用于录入超限校验<br>Daily effort cap, used to validate over-limit entries | 可选 / Optional |

   > 令牌只在环境变量中配置，**严禁写进仓库或提交**。本仓库所有 skill 均不包含明文令牌。
   >
   > English: Tokens are configured only through environment variables and must **never be written into the repository or committed**. No skill in this repo contains a plaintext token.

## 快速上手 / Quick Start

安装并配置好后，直接用自然语言提需求即可，`tapd-router` 会自动路由。

> English: Once installed and configured, just make requests in natural language — `tapd-router` routes them automatically.

- “帮我把这份会议纪要和附件归档到 XX 项目” → 路由到 `tapd-meeting-archive`
  - EN: "Archive this meeting minutes and attachments to project XX" → `tapd-meeting-archive`
- “我今天有什么待办” → 路由到 `tapd-my-todo`
  - EN: "What's on my to-do list today?" → `tapd-my-todo`
- “XX 项目现在进展怎么样，有哪些风险” → 路由到 `tapd-project-brief`
  - EN: "How is project XX doing, and what are the risks?" → `tapd-project-brief`
- “帮我建一个需求，标题是……” → 路由到 `tapd-workitem-create`
  - EN: "Create a story with the title ..." → `tapd-workitem-create`
- “统计一下我本周的工时” → 路由到 `tapd-timesheet`
  - EN: "Summarize my timesheets for this week" → `tapd-timesheet`
- “全局搜一下包含‘登录超时’的需求和缺陷” → 路由到 `tapd-cross-search`
  - EN: "Search all stories and bugs for 'login timeout'" → `tapd-cross-search`
- “把这些需求的负责人统一改成某人” → 路由到 `tapd-batch-update`（会先预览再确认）
  - EN: "Set the owner of these stories to the same person" → `tapd-batch-update` (preview first, then confirm)

## 仓库结构 / Repository Structure

```text
.
├── README.md
├── LICENSE
├── .gitignore
└── .agents/
    └── skills/
        ├── tapd-router/
        │   └── SKILL.md
        ├── tapd-meeting-archive/
        │   └── SKILL.md
        └── ...（其余 skill，结构相同 / other skills, same layout）
```

`.agents/skills/<name>/SKILL.md` 是 `npx skills` 的标准发现布局，安装后 ZCode / Codex / Cursor 等 Agent 可直接识别使用。

> English: `.agents/skills/<name>/SKILL.md` is the standard discovery layout for `npx skills`; once installed, agents such as ZCode / Codex / Cursor recognize and use the skills directly.

## 已知问题与提醒 / Known Issues and Reminders

- `workspace_id` 偶尔会发生 number → string 的类型漂移，遇到类型不符时请用官方 API 做兜底转换。
  - EN: `workspace_id` occasionally drifts from number to string; if the type mismatches, fall back to the official API for conversion.
- 文档上传使用端点 `/documents/upload`。/ Document uploads use the `/documents/upload` endpoint.
- Wiki 写入需要 `markdown_description` 与 `description` 双写，否则正文可能不完整。/ Wiki writes must populate both `markdown_description` and `description`, otherwise the body may be incomplete.

## 安全声明 / Security

- `tapd-batch-update` 属高风险写操作，**强制 dry-run 预览 + 人工确认**，禁止无预览直接写、禁止无人确认自动执行。/ `tapd-batch-update` is a high-risk write operation: **mandatory dry-run preview + human confirmation**. Writing without a preview or executing without confirmation is forbidden.
- 其他写操作（创建/更新/归档/同步/录入）均会在执行前向用户确认目标与数据，并回读校验。/ All other write operations (create / update / archive / sync / entry) confirm the target and data with the user before execution and verify by reading back.
- 令牌不入库，仅通过环境变量提供；请将 `.env` 加入 `.gitignore`（本仓库已配置）。/ Tokens are never stored in the repo and are provided only via environment variables; keep `.env` in `.gitignore` (already configured in this repo).

## License

[MIT](./LICENSE) © 2026 Kang
