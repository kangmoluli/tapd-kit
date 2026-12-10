# TAPD Agent Skills
> 🇺🇸 English: [README.en.md](README.en.md)　|　当前语言：简体中文

一套让 AI Agent 直接操作 TAPD 的 Skill 集合。团队无需在网页与 Agent 之间反复切换，用自然语言即可完成需求、缺陷、任务、迭代、工时、文档等日常操作。

这些 skill 遵循 `npx skills` 的标准布局（`.agents/skills/<name>/SKILL.md`），可被 ZCode、Codex、Cursor 等支持该规范的 Agent 直接发现与加载。

## 目录

- [包含哪些 Skill](#包含哪些-skill)
- [安装](#安装)
- [前置依赖](#前置依赖)
- [快速上手](#快速上手)
- [仓库结构](#仓库结构)
- [已知问题与提醒](#已知问题与提醒)
- [安全声明](#安全声明)
- [License](#license)

## 包含哪些 Skill

| 名称 | 职责 | 读写风险 |
| --- | --- | --- |
| `tapd-router` | 路由层，识别意图并转交具体 skill；模型自动触发，自身不调用工具 | 无（编排层，不读写数据） |
| `tapd-meeting-archive` | 会议纪要与附件归档到指定项目（建 Wiki + 上传文档） | 写，执行前确认 |
| `tapd-project-brief` | 只读解读项目现状，输出概览与风险摘要 | 只读，零风险 |
| `tapd-my-todo` | 跨项目聚合成员的待办/逾期工作项 | 只读，零风险 |
| `tapd-workitem-create` | 标准化创建单条需求 / 缺陷 / 任务（查重、确认、回读） | 写，确认后创建 |
| `tapd-iteration-plan` | 建迭代、批量分配需求、跟踪完成率、可选锁定 | 写 |
| `tapd-timesheet` | 工时查询/汇总与录入（含每日上限与超限确认） | 读 + 写 |
| `tapd-cross-search` | 跨需求/缺陷/任务/Wiki 关键词检索并聚合报表 | 只读，零风险 |
| `tapd-doc-sync` | 本地文件与 TAPD Wiki / 文档菜单双向同步（比对 diff 后写） | 读 + 写，确认后更新 |
| `tapd-batch-update` | 批量变更与数据规整，强制 dry-run 预览 + 人工确认 | 高风险写，强制确认 |

> `tapd-router` 是唯一不需要显式点名的入口：只要问题涉及实际查询或修改 TAPD 数据，模型会自动触发它并路由到上表中的具体 skill。

## 安装

本项目通过 [`npx skills`](https://github.com/vercel-labs/skills)（Vercel Labs 开源 CLI，MIT）从 GitHub / GitLab 仓库安装。注意：skill 内容来自 Git 仓库，**不是**从 npm 包安装。

### 推荐：全局安装（默认）

全局安装到用户级目录，是默认且最推荐的方式。开发者电脑上所有支持 `npx skills` 的 Agent 工具都能使用这套 skill：`-g` 表示全局安装，`-a '*'` 表示安装到所有检测到的 agent。安装一次、全局共享，各项目与各 Agent 直接继承，无需在每个项目重复安装。

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

关于配置的准确说明：全局安装的是 **skill 本身**，安装后所有 Agent 共用同一份 skill；TAPD 的 MCP server 与凭证 / 环境变量仍按各 Agent 的运行环境读取，并非 skill 自带配置。凭证 / 环境变量配置一次即可被所有 skill 复用，skill 不会复制或存储凭证。

把 `kangmoluli/tapd-kit` 换成你 fork 后的 `owner/repo` 即可。

### 其他安装方式（可选）

仅安装单个 skill（把 `tapd-router` 换成目标 skill 名）：

```bash
npx skills add kangmoluli/tapd-kit --skill tapd-router -y
```

仅项目级安装（去掉 `-g`，只作用于当前项目）：

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y
```

指定单个 Agent（`-a` 可按需指定，例如 `zcode`）：

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a zcode -y
```

安装后查看已安装的 skill：

```bash
npx skills list
```

### 让 Agent 帮你安装

把下面的提示词粘贴给任意 Agent（Claude Code / Cursor / ZCode / Codex 等），它会自己执行安装。提示词已自包含：目标仓库、完整命令、安装后验证与失败处理都在其中。

点击下方代码块右上角的复制按钮，复制后直接粘贴给 Agent。

中文提示词：

```text
请帮我安装 TAPD Agent Skills。请严格按以下步骤执行：
1. 从仓库 kangmoluli/tapd-kit 安装全部 skill，运行命令：
   npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
2. 安装完成后运行 npx skills list 验证，并列出已安装的 skill。
3. 若安装或验证失败，请报告失败原因与完整错误输出，不要猜测或跳过步骤。
```

## 前置依赖

1. **Node.js 22.20+**：`npx skills` 的运行环境。
2. **TAPD MCP server**：skill 本身只描述流程，实际数据读写依赖已配置的 TAPD MCP server（例如某个 TAPD MCP server 包）。请确保它已在你的 Agent 中注册并可连接。
3. **环境变量**：

   | 变量 | 说明 | 必填 |
   | --- | --- | --- |
   | `TAPD_ACCESS_TOKEN` | 访问令牌，skill 中仅以 `${TAPD_ACCESS_TOKEN}` 引用 | 必填 |
   | `TAPD_NICK_NAME` | 当前用户昵称，用于待办/工时等按人查询的默认口径 | 必填 |
   | `TAPD_MAX_DAILY_EFFORT` | 每日工时上限，用于录入超限校验 | 可选 |

   > 令牌只在环境变量中配置，**严禁写进仓库或提交**。本仓库所有 skill 均不包含明文令牌。

## 快速上手

安装并配置好后，直接用自然语言提需求即可，`tapd-router` 会自动路由。

- “帮我把这份会议纪要和附件归档到 XX 项目” → 路由到 `tapd-meeting-archive`
- “我今天有什么待办” → 路由到 `tapd-my-todo`
- “XX 项目现在进展怎么样，有哪些风险” → 路由到 `tapd-project-brief`
- “帮我建一个需求，标题是……” → 路由到 `tapd-workitem-create`
- “统计一下我本周的工时” → 路由到 `tapd-timesheet`
- “全局搜一下包含‘登录超时’的需求和缺陷” → 路由到 `tapd-cross-search`
- “把这些需求的负责人统一改成某人” → 路由到 `tapd-batch-update`（会先预览再确认）

## 仓库结构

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
        └── ...（其余 skill，结构相同）
```

`.agents/skills/<name>/SKILL.md` 是 `npx skills` 的标准发现布局，安装后 ZCode / Codex / Cursor 等 Agent 可直接识别使用。

## 已知问题与提醒

- `workspace_id` 偶尔会发生 number → string 的类型漂移，遇到类型不符时请用官方 API 做兜底转换。
- 文档上传使用端点 `/documents/upload`。
- Wiki 写入需要 `markdown_description` 与 `description` 双写，否则正文可能不完整。

## 安全声明

- `tapd-batch-update` 属高风险写操作，**强制 dry-run 预览 + 人工确认**，禁止无预览直接写、禁止无人确认自动执行。
- 其他写操作（创建/更新/归档/同步/录入）均会在执行前向用户确认目标与数据，并回读校验。
- 令牌不入库，仅通过环境变量提供；请将 `.env` 加入 `.gitignore`（本仓库已配置）。

## License

[MIT](./LICENSE) © 2026 Kang
