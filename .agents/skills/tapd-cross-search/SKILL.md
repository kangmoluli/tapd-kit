---
name: tapd-cross-search
description: TAPD 跨模块检索与聚合报表（只读）。当用户说"帮我搜一下 XX 关键词 / 全局搜 / 跨需求缺陷任务 Wiki 找一下 / 把所有提到 XX 的需求缺陷任务列出来 / 汇总成一张表 / 统计一下命中数 / 查全项目里含某词的内容"时使用。本 skill 跨需求/缺陷/任务/Wiki 扇出查询、用 tapd_html_to_md 省 token、去重后输出分类聚合的 Markdown 表格（名称带 TAPD 链接），纯只读零风险。
metadata:
  version: "1.0.0"
---

# TAPD 跨模块检索与聚合报表

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：按关键词/过滤条件跨模块（需求、缺陷、任务、Wiki）检索并聚合成表。
- 遇到非本职责的意图（例如"解读项目现状快照""查我的待办""建/改工作项""同步文档"），**不要在本 skill 里硬做**：说明本 skill 只做只读检索聚合，并提示用户交给 `tapd-router` 重新路由到对应 skill。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility）；`get_stories` / `get_bugs` / `get_tasks` 即在默认域内，**Wiki 检索需 `wiki` 域**。若提示工具未挂载/未授权，先执行 `tapd_discover_tools` 激活 `wiki` 等域再重试（幂等）。
- **只读、零风险**：不新增、修改、删除任何数据；可放心执行。
- **口径必须一致**：涉及"待办/逾期/统计口径"时，严格沿用 `tapd-project-brief` 与 `tapd-my-todo` 的定义（见第 3.4 节），不要另立标准。
- 全程中文输出。

## 1. 触发时机

- 用户给出关键词，要求跨需求/缺陷/任务/Wiki 全局或跨项目搜索。
- 用户给出过滤条件（状态、负责人、时间范围等）+ 检索范围（单项目/全部项目），要求聚合报表、命中统计。
- 关键词或范围不明确时先确认，不要默认全项目就跑大范围扇出（耗时且耗 token）。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 关键词 / 过滤条件 | 是 | 关键词，或状态/负责人/时间等条件组合 |
| 检索范围 | 否 | 单项目（项目名/ID）或全部项目；缺省需确认 |
| 模块 | 否 | 需求/缺陷/任务/Wiki，默认四类全查 |
| 输出形式 | 否 | 分类表 / 汇总统计表，默认分类表 |

## 3. 接口编排（全部读操作）

### 3.1 确定范围

- 单项目：给项目名时调 `mcp__tapd__tapd_get_user_projects`（nick 缺省当前用户，可先 `mcp__tapd__tapd_get_current_user`）匹配 `workspace_id`。
- **跨项目/全项目**：调 `mcp__tapd__tapd_get_user_projects` 列出用户参与项目，**逐个** workspace_id 分别查询（见 3.2），不要只查默认项目就声称"全项目"。某项目查询失败（鉴权/权限）单独列出，不静默丢弃。

### 3.2 跨模块扇出查询（读）

对每个目标 workspace_id，按所选模块分别调用：

| 模块 | 工具 | 关键参数 |
|---|---|---|
| 需求 | `mcp__tapd__tapd_get_stories` | workspace_id、name/description 模糊关键词、status 等 |
| 缺陷 | `mcp__tapd__tapd_get_bugs` | workspace_id、title/description 关键词、severity/status 等 |
| 任务 | `mcp__tapd__tapd_get_tasks` | workspace_id、name/description 关键词、status 等 |
| Wiki | `mcp__tapd__tapd_get_wikis` | workspace_id、name 关键词 |

- 有分页按 page 翻完或提高 limit（≤200），避免只取第一页漏项。
- 过滤条件在各模块间保持一致（如同一状态口径、同一时间范围），否则汇总不可比。

### 3.3 正文转换与去重（省 token）

- 命中条目若含富文本 `description`，**先用 `mcp__tapd__tapd_html_to_md` 转成 Markdown** 再读取/展示，省输入 token；不要把大段 HTML 原文塞进上下文。
- 去重：按「实体类型 + ID」去重（同一需求在多项目/多条件命中只算一次）；跨项目同名条目分别保留并标注项目。
- 按模块分类聚合，每条保留 `workspace_id` 与标题以便生成链接。

### 3.4 口径（沿用既有定义，写进输出）

- **待办** = 沿用 `tapd-my-todo`：`get_todo_*` 返回的未完成工作项（工具已按待办语义过滤，不再自行加 `status`）。
- **逾期** = `due` 早于运行当天（YYYY-MM-DD）且状态非完成/关闭；无 `due` 归入"无截止日"，不计入逾期。
- **统计口径** = 沿用 `tapd-project-brief`：数量统计优先用 `get_story_count` / `get_bug_count` / `get_task_count`，报告写明是否含迭代、是否排除已关闭；列表与统计过滤条件保持一致，避免"统计说 10 条、明细列 3 条"。
- 基准日期以运行当天为准并在输出里注明；用户自定义口径时以用户为准并写明。

## 4. 输出（中文 Markdown 表格）

```markdown
# 跨模块检索结果：关键词「XX」（截至 YYYY-MM-DD，覆盖 N 个项目）

## 需求
| 类型 | 标题(带链接) | 项目 | 状态 | 负责人 | 命中字段 |
|---|---|---|---|---|---|
## 缺陷
（同上表头）
## 任务
（同上表头）
## Wiki
| 标题(带链接) | 项目 | 命中位置 |
|---|---|---|
## 统计
- 命中合计：需求 N / 缺陷 N / 任务 N / Wiki N；其中逾期 N 条
- 口径：...
```

链接：需求 `https://www.tapd.cn/<ws>/prong/stories/view/<id>`、缺陷 `/bugtrace/bugs/view/<id>`、任务 `/prong/tasks/view/<id>`、Wiki `https://www.tapd.cn/<ws>/wikis/show/#/<id>`；返回数据自带 link 字段优先用自带链接。

## 5. 注意事项

- **TAPD Wiki API 不支持全文检索**：`get_wikis` 只能按标题/元数据过滤，正文关键词需在本地用 `tapd_html_to_md` 转换后做文本匹配（本地过滤），不要期望服务端按正文命中。
- **跨项目必须逐个查**：先 `get_user_projects` 拿项目列表，对每个 workspace_id 分别扇出查询再汇总；失败项目单独列出。
- **纯只读零风险**：绝不调用任何 `create_*` / `update_*` / `delete_*` / `upload_*` 工具；用户想"顺手改几条"时说明超出职责，提示交给 `tapd-router` 重新路由。
- 正文一律先 `tapd_html_to_md` 再消费，控制 token；分页翻完保证完整。
- 待办/逾期/统计口径严格沿用 `tapd-project-brief` 与 `tapd-my-todo`，不要在不同分组用不同标准。
- 关键词太宽泛导致命中过多时，先向用户收紧条件（加状态/时间范围）再跑，避免超大报表。
