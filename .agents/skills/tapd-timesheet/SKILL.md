---
name: tapd-timesheet
description: TAPD 工时统计与录入（读+写）。当用户说"统计工时 / 查某人某段时间的工时 / 本周投入了多少 / 给这条需求/缺陷/任务登记工时 / 录入工时 / 补录工时 / 工时汇总 / 导出工时表"时使用。本 skill 先激活 timesheet 域，查询 get_timesheets 或做汇总统计，或按明细录入工时；录入属写操作，须确认并处理每日上限与超限确认。
metadata:
  version: "1.0.0"
---

# TAPD 工时统计与录入

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：TAPD 工时的查询/汇总统计与录入。
- 遇到非本职责的意图（例如"解读项目现状""查我的待办""建需求/改状态""批量改字段"），**不要在本 skill 里硬做**：说明本 skill 只做工时，并提示用户交给 `tapd-router` 重新路由到对应 skill。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility），**timesheet 域不在默认挂载内**。开始任何工时操作前先执行 `mcp__tapd__tapd_discover_tools` 激活 `timesheet` 域（幂等，重复调用 added=0）；若工具提示未挂载/未授权，再激活 `user` 等域。
- **写操作要保守**：录入工时属写操作，执行前必须向用户确认「人员 + 日期 + 时长 + 关联实体」；先查后写、超限需用户确认。
- 全程中文输出。

## 1. 触发时机

- 用户给出人员 + 时间段，要求查询或统计工时（含跨项目汇总）。
- 用户给出工时明细（日期、时长、关联需求/缺陷/任务、说明），要求录入或补录。
- 人员、时间段或明细不全时先追问，不要猜默认值后写入。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 操作类型 | 是 | 查询/统计 或 录入 |
| 人员 nick | 否 | 缺省当前用户（`tapd_get_current_user`） |
| 时间段 | 查询时必填 | 起止日期 YYYY-MM-DD |
| 项目范围 | 否 | 项目名/ID 列表；缺省取默认项目或相关项目 |
| 工时明细 | 录入时必填 | 日期 + 时长（小时/分钟）+ 关联实体类型与 ID + 说明 |
| 超限确认标志 | 否 | 超过 `TAPD_MAX_DAILY_EFFORT` 时需 `confirm_over_limit` |

## 3. 接口编排（先激活、先读后写）

> 约定：`workspace_id` 是 number；工时/实体 ID 按工具签名传 string。MCP 工具把 workspace_id 当 string 传被拒绝时，改用官方 API 兜底，不反复重试同一参数形式。

### 3.1 激活域与准备

1. 调 `mcp__tapd__tapd_discover_tools` 激活 `timesheet` 域（activated 幂等）。
2. 解析人员：给名称时 `mcp__tapd__tapd_get_current_user` 取当前用户 nick；查询他人需 nick 与权限。
3. 解析项目：给项目名时 `mcp__tapd__tapd_get_user_projects` 匹配 workspace_id。

### 3.2 查询与统计（读，零风险）

1. 调 `mcp__tapd__tapd_get_timesheets`（workspace_id、人员 `owner`、日期 `spentdate`、分页 limit/page）拉取工时记录；时间段用 `spentdate` 按 TAPD 时间查询语法表达范围（如 `>2026-01-01`），没有 `start_date`/`end_date` 参数。
   - 按人员、按项目分别查后合并；有分页按 page 翻完（避免只取第一页漏项）。
2. 汇总统计（本地聚合）：按人 / 按日 / 按项目 / 按关联实体分组求和，列出每条工时明细。
3. 口径写进输出：统计时间段、是否跨项目、时长单位（小时）、是否含未关联实体的工时。

### 3.3 录入工时（写，需确认）

1. **校验明细**：每条含日期、时长、关联实体类型（story/bug/task）与实体 ID、说明；实体 ID 不确定时用 `mcp__tapd__tapd_get_stories` / `get_bugs` / `get_tasks` 按标题核对，不要编造 ID。
2. **每日上限校验**：计算每人每日累计时长，若超过环境变量 `TAPD_MAX_DAILY_EFFORT`（每日工时上限）：
   - **不直接写**，先向用户展示超限明细，要求显式 `confirm_over_limit` 确认；未确认不得录入。
3. **向用户确认**：展示「人员 / 日期 / 时长 / 关联实体 / 超限情况」清单，得到确认后再录入。
4. **录入**（写）：逐条调 `mcp__tapd__tapd_create_timesheet` 登记工时，必填 `entity_type`（story/task/bug）/ `entity_id` / `spentdate`（YYYY-MM-DD）/ `timespent`（小时）；`owner` 缺省取 `TAPD_NICK_NAME`，说明写入 `memo`；超限时按 `TAPD_EFFORT_LIMIT` 提示取得用户确认后再带 `confirm_over_limit: true` 提交。
   - 单次条数过多时分批提交，逐批核对返回结果。
5. **回读校验**：再调 `mcp__tapd__tapd_get_timesheets` 按人员/日期核对已录入工时，不一致如实说明。

> 工具集提示：工时域唯一正确的工具集为 `mcp__tapd__tapd_create_timesheet`（录入）、`tapd_get_timesheets`（查询明细）、`tapd_get_timesheet_count`（统计条数）、`tapd_update_timesheet`（改）、`tapd_delete_timesheets`（删）。若这些工具未挂载，先用 `tapd_discover_tools` 激活 `timesheet` 域；`tapd_save_time_relations` 是需求前后置关系工具，与工时无关，不要用它录工时。

## 4. 输出（中文）

查询/统计：

```markdown
## 工时汇总（YYYY-MM-DD ~ YYYY-MM-DD）
| 人员 | 项目 | 关联实体 | 日期 | 时长(小时) |
|---|---|---|---|---|
合计：X 小时；口径：...
## 分组统计
- 按人 / 按项目 / 按日：...
```

录入：

```markdown
## 录入回执
| 人员 | 日期 | 时长 | 关联实体 | 结果 |
|---|---|---|---|---|
## 校验
- 回读确认：成功 / 不一致项；超限确认标志：是/否；生成时间
```

## 5. 注意事项

- **先激活 timesheet 域**：默认 8 个域不含 timesheet，任何工时操作前先 `tapd_discover_tools` 激活。
- **每日上限**：存在 `TAPD_MAX_DAILY_EFFORT`（每人每日工时上限）；超限时必须取得用户 `confirm_over_limit` 显式确认，未确认不得写入。
- **录入属写操作**：先查询后写入、写前确认、写后回读；不要静默批量补录。
- `TAPD_NICK_NAME` 影响创建/录入类工具的归属，未配置会报"创建人未配置"，优先排查。
- 只用工时域工具：`create_timesheet` / `get_timesheets` / `get_timesheet_count` / `update_timesheet` / `delete_timesheets`；`save_time_relations` 是需求前后置关系工具，不要在它上面硬传工时参数。
- 查询与录入口径（时间段、时长单位、是否含未关联工时）保持一致，报告里写明。
- 本 skill 只做工时；用户要"按工时算进度/成本"等超出范围的统计时，说明并提示交给 `tapd-router` 重新路由。
