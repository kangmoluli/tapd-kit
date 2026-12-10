---
name: tapd-project-brief
description: 只读解读 TAPD 项目现状并输出 Markdown 摘要。当用户问"XX 项目现在怎么样 / 项目进展 / 项目概览 / 当前迭代情况 / 有多少需求缺陷任务 / 有哪些逾期和未关闭的严重 bug / 帮我梳理项目风险"时使用。本 skill 只查询、不写任何数据，输出项目信息、当前迭代、数量统计与高风险项。
metadata:
  version: "1.0.0"
---

# TAPD 项目现状解读

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：只读聚合一个 TAPD 项目的现状，输出 Markdown 摘要。
- 遇到写意图（创建需求/缺陷/任务、改状态、归档纪要）或"查我的待办"，**不要在本 skill 里执行**：说明本 skill 只读，并提示用户交给 `tapd-router` 重新路由。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility）；数量统计等工具即在这些默认域内，但如某工具提示未挂载/未授权，先执行 `tapd_discover_tools` 激活对应域（如 `story`、`bug`、`task`）再重试。
- **只读、零风险**：本 skill 不会新增、修改、删除任何 TAPD 数据；可放心执行。
- 全程中文输出。

## 1. 触发时机

- 用户给出项目名/ID，问项目现状、进展、规模、风险。
- 用户指定关注维度（迭代 / 数量 / 风险 / 成员），只查相应部分。
- 项目不明确时先让用户确认，不要默认取 `TAPD_DEFAULT_WORKSPACE_ID` 却悄悄出报告——若确用默认项目，必须在报告里注明。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 项目名或 workspace_id | 是 | 名称需先解析成 ID |
| 关注维度 | 否 | 默认全部：基本信息 + 当前迭代 + 数量统计 + 高风险项 |

## 3. 接口编排（全部为读操作）

1. **解析项目 ID**：给名称时调 `mcp__tapd__tapd_get_user_projects`（nick 缺省当前用户，可先 `mcp__tapd__tapd_get_current_user`），按项目名匹配 `workspace_id`；匹配不到就停止并让用户确认。
2. **项目基本信息**：`mcp__tapd__tapd_get_workspace_info`（workspace_id）。
3. **当前迭代**：`mcp__tapd__tapd_get_iterations`，用 `status: "open"` 查进行中的迭代，必要时结合 `startdate` / `enddate` 判断"当前"，取名称、目标、起止时间、状态。
4. **数量统计**：分别调 `mcp__tapd__tapd_get_story_count` / `mcp__tapd__tapd_get_bug_count` / `mcp__tapd__tapd_get_task_count`（workspace_id）。
   - 若给出了当前迭代，可加 `iteration_id` 得到"本迭代内"的数量，与全量区分。
   - 高风险细化：`tapd_get_bug_count` 用 `severity` 查严重/致命级别、不加 `status` 或排除已关闭态看未关闭严重 bug；`tapd_get_story_count` / `tapd_get_task_count` 用 `due` 查已过期（due < 今天）的未完项。
5. **高风险项清单**：
   - 逾期：用 `mcp__tapd__tapd_get_stories` / `mcp__tapd__tapd_get_bugs` / `mcp__tapd__tapd_get_tasks` 按 `due` 过滤并核对 `status`（排除已完成/已关闭），列出标题、负责人、截止日。
   - 未关闭严重 bug：`mcp__tapd__tapd_get_bugs` 用 `severity` + 状态过滤（排除 closed），列出标题、严重度、当前处理人。
6. **成员**：`mcp__tapd__tapd_get_workspace_users`（需要 `users::_get` 权限；403 时跳过成员维度并在报告中说明，不影响其他结论）。
7. **待办视角**（可选）：`mcp__tapd__tapd_get_todo_stories` / `mcp__tapd__tapd_get_todo_bugs` / `mcp__tapd__tapd_get_todo_tasks` 可补充项目内待办概览。

> 数量类工具只返回 `{count}`，比拉全量列表省流量；优先用它做统计，只有需要明细时才用列表工具。

## 4. 输出（中文 Markdown 摘要）

结构建议：

```markdown
# <项目名> 现状速览（生成日期 YYYY-MM-DD）
## 项目信息
- 项目名 / ID / 状态 / 负责人 / 简要描述
## 当前迭代
- 迭代名 / 目标 / 起止时间 / 状态；无进行中迭代时明确说明
## 数量统计
| 类型 | 全量 | 当前迭代 |
|---|---|---|
| 需求 | N | N |
| 缺陷 | N | N |
| 任务 | N | N |
## 高风险项
- 逾期未完成：<条目 + 负责人 + 截止日>（无则写"无"）
- 未关闭严重 bug：<条目 + 严重度 + 处理人>（无则写"无"）
## 备注
- 数据口径、无权限维度、生成时间
```

条目尽量带 TAPD 链接（需求 `stories/view`、缺陷 `bugs/view`、任务 `tasks/view`）。

## 5. 注意事项

- 绝不调用任何 `create_*` / `update_*` / `delete_*` / `upload_*` 工具；本 skill 零写入。
- 数量统计与列表的过滤条件保持一致，避免"统计说 10 条、明细列 3 条"的口径矛盾；报告里写明统计口径（是否含迭代、是否排除已关闭）。
- TAPD 字段名因项目自定义可能不同（如优先级用 `priority_label`），遇到枚举值不确定时先取列表样本或字段信息工具确认，不要硬猜。
- 项目名匹配到多个项目时列出候选让用户选，不要擅自合并统计。
