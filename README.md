# TAPD Agent Skills
> 🇺🇸 English: [README.en.md](README.en.md)　|　当前语言：简体中文

一套让 AI Agent 直接操作 TAPD 的 Skill 集合：用自然语言完成需求、缺陷、任务、迭代、工时与文档的查询和修改，不用在网页和 Agent 之间来回切换。

## 安装

### 全局安装（推荐）

安装一次，电脑上所有 agent 工具都能用。

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y
```

把 `kangmoluli/tapd-kit` 换成你 fork 后的 `owner/repo` 即可。

### 安装准备

- Node.js 22.20+
- 已配置 TAPD MCP server
- 环境变量 `TAPD_ACCESS_TOKEN`、`TAPD_NICK_NAME`
- 令牌只用环境变量，不要写进代码或仓库；配置一次即可被所有 skill 复用。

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

- 只装单个 skill：`npx skills add kangmoluli/tapd-kit --skill tapd-router -y`
- 只装到当前项目：`npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -y`
- 指定某个 Agent：`npx skills add kangmoluli/tapd-kit --skill '*' -a zcode -y`
- 查看已安装：`npx skills list`

## 包含哪些 Skill

| 名称 | 一句话职责 |
| --- | --- |
| `tapd-router` | 自动识别意图并转交给合适的 skill，无需手动点名 |
| `tapd-meeting-archive` | 把会议纪要与附件归档到指定项目 |
| `tapd-project-brief` | 解读项目现状，输出概览与风险摘要 |
| `tapd-my-todo` | 跨项目聚合成员的待办与逾期工作项 |
| `tapd-workitem-create` | 标准化创建单条需求、缺陷或任务 |
| `tapd-iteration-plan` | 建迭代、批量分配需求、跟踪完成率 |
| `tapd-timesheet` | 查询、汇总与录入工时 |
| `tapd-cross-search` | 跨需求、缺陷、任务与 Wiki 检索并汇总 |
| `tapd-doc-sync` | 本地文件与 TAPD Wiki / 文档双向同步 |
| `tapd-batch-update` | 批量变更与数据规整，先预览再确认 |

## 快速上手

装好后直接用自然语言提需求即可，常用入口会自动响应。

- “帮我把这份会议纪要和附件归档到 XX 项目”
- “我今天有什么待办？”
- “XX 项目现在进展怎么样，有哪些风险？”
- “帮我建一个需求，标题是……”
- “统计一下我本周的工时”
- “全局搜一下包含‘登录超时’的需求和缺陷”

## License

[MIT](./LICENSE) © 2026 Kang
