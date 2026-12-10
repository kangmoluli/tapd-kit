# TAPD Agent Skills
> 🇺🇸 English: [README.en.md](README.en.md)　|　当前语言：简体中文

一套让 AI Agent 直接操作 TAPD 的 Skill 集合：用自然语言完成需求、缺陷、任务、迭代、工时与文档的查询和修改，不用在网页和 Agent 之间来回切换。

## 安装

### 全局安装（推荐）

安装一次，电脑上所有 agent 工具都能用。

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

> `-a '*'` 表示给**所有** agent 装上，适合首次安装。**自动更新时不会用全量**：更新只会写入已逐一核对过的 agent（见 `tapd-update`），未核对上的副本一律不碰，避免覆盖你手工改过的内容。

把 `kangmoluli/tapd-kit` 换成你 fork 后的 `owner/repo` 即可。

### 安装准备

- Node.js **>= 22.20**（安装本套 skill 用的 `skills` CLI 要求）；TAPD MCP server 侧要求 Node.js **>= 20**
- TAPD MCP server（**可选**：没配也没关系，缺失时 agent 会引导你完成安装与配置）
- 访问凭据（**二选一，必需**）：`TAPD_ACCESS_TOKEN`（个人访问令牌，推荐，**写操作必需**），或 `TAPD_API_USER` + `TAPD_API_PASSWORD`（API 账号密码，**仅支持读接口**）
- `TAPD_DEFAULT_WORKSPACE_ID`（默认项目 ID，**可选**）：不设则每次操作需指定项目
- `TAPD_NICK_NAME`（昵称，**可选**）：用作 owner／creator 的默认值，不设时创建类操作可能归属异常或失败
- 令牌只用环境变量，不要写进代码或仓库；配置一次即可被所有 skill 复用。

### 首次使用：让 Agent 自动完成环境准备

**不必手工配置，但有几步需要你亲自做。** 首次使用 TAPD 能力时，skill 会自动检测 TAPD MCP 是否可用；**缺失或未连接时，由 agent 引导你完成安装与配置**。你需要亲自做 2~3 件事：

1. **安装／注册 MCP**：在自己终端跑一次上游向导 `npx @xihe-lab/tapd-mcp-server init`（agent 端无法交互时会明确让你执行），或让 agent 按你所用工具的 MCP 配置格式代写；
2. **创建并写入访问令牌**：TAPD 网页 → 我的设置 → 个人访问令牌 → 创建（令牌只显示一次，当场复制），写入 MCP 配置或系统环境变量。**不要贴进聊天记录或提交进仓库**；
3. **重启／重连你的 agent 客户端**：改完 MCP 配置必须重启才生效，重启后的新会话即可正常使用。

### 版本自更新

**同一会话内首次使用 TAPD skill 时，会自动检查 GitHub 上是否有新版本；有则自动更新、重新加载，当前会话继续使用最新版**（无需重启）。离线、无 `gh` 或请求失败时会**静默跳过检查**，继续用现有版本工作，**不会影响使用**。你也可以随时说"更新一下 skill / 有没有新版"来手动触发。

### 让 Agent 帮你安装

点击右上角复制按钮，把下面的提示词粘贴给任意 Agent，它会自己完成安装。

```text
请帮我安装 TAPD Agent Skills。请严格按以下步骤执行：
1. 从仓库 kangmoluli/tapd-kit 安装全部 skill，运行命令：
   npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
2. 安装完成后运行 npx skills list 验证，并列出已安装的 skill。
3. 若安装或验证失败，请报告失败原因与完整错误输出，不要猜测或跳过步骤。
```

### 其他安装方式（可选）

- 只装单个 skill：`npx skills add kangmoluli/tapd-kit --skill tapd-go -y`
- 只装到当前项目：`npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y`
- 指定某个 Agent：`npx skills add kangmoluli/tapd-kit --skill '*' -a <agent名> -y`
- 查看已安装：`npx skills list`

## 包含哪些 Skill

| 名称 | 一句话职责 |
| --- | --- |
| `tapd-go` | 自动识别意图并转交给合适的 skill，无需手动点名 |
| `tapd-setup` | 检测并准备 TAPD 环境：引导安装 MCP、配置凭据并验证连通 |
| `tapd-update` | 检查并自动安装 GitHub 上的最新 skill 版本，当前会话继续用最新版 |
| `meeting-archive` | 把会议纪要与附件归档到指定项目 |
| `project-brief` | 解读项目现状，输出概览与风险摘要 |
| `my-todo` | 跨项目聚合成员的待办与逾期工作项 |
| `workitem-create` | 标准化创建单条需求、缺陷或任务 |
| `iteration-plan` | 建迭代、批量分配需求、跟踪完成率 |
| `timesheet` | 查询、汇总与录入工时 |
| `cross-search` | 跨需求、缺陷、任务与 Wiki 检索并汇总 |
| `doc-sync` | 本地文件与 TAPD Wiki / 文档双向同步 |
| `batch-update` | 批量变更与数据规整，先预览再确认 |

## 快速上手

装好后直接用自然语言提需求即可，常用入口会自动响应。**首次使用时若本机还没装 TAPD MCP，agent 会先引导你完成环境准备；同一会话内首次调用时还会自动检查 skill 是否有新版本并就地更新，然后进入下面的正题。**

- “帮我把这份会议纪要和附件归档到 XX 项目”
- “我今天有什么待办？”
- “XX 项目现在进展怎么样，有哪些风险？”
- “帮我建一个需求，标题是……”
- “统计一下我本周的工时”
- “全局搜一下包含‘登录超时’的需求和缺陷”

## License

[MIT](./LICENSE) © 2026 Kang
