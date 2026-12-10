---
name: tapd-iteration-plan
description: TAPD 迭代规划与进度跟踪（写操作）。当用户说"新建一个迭代 / 规划迭代 / 排迭代 / 把需求放进迭代 / 把这几条需求纳入 XX 迭代 / 看这个迭代的完成率 / 进度怎么样 / 迭代结束后锁一下 / 锁定迭代"时使用。本 skill 查重后建迭代、按候选需求批量入迭代、按迭代统计需求完成率，可选锁定迭代，输出迭代 ID、分配结果与进度统计。
metadata:
  version: "1.0.0"
---

# TAPD 迭代规划与进度跟踪

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：规划一个迭代（建迭代 + 把候选需求分配进去）并跟踪其进度（完成率统计、可选锁定）。
- 遇到非本职责的意图（例如"解读项目现状""查我的待办""提 bug/建需求""批量改字段"），**不要在本 skill 里硬做**：说明本 skill 只做迭代规划与进度跟踪，并提示用户交给 `tapd-router` 重新路由到对应 skill。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility）；迭代与需求工具即在默认域内。若提示工具未挂载/未授权，先执行 `tapd_discover_tools` 激活 `iteration` / `story` 域再重试（幂等）。
- **写操作要保守**：遵守「先查重、写入前回读、关键写操作向用户确认、写后回读校验」——建迭代查重、需求入迭代前回读、lock/unlock 属敏感操作必须确认。
- 全程中文输出。

## 1. 触发时机

- 用户给出迭代名/周期（起止日期）与一批候选需求，要求建迭代并排期。
- 用户要求把已有需求纳入某迭代、查看某迭代完成率/进度、锁定或解锁迭代。
- 迭代名、周期或候选需求不全时先追问，不要用默认值偷偷补齐后写入。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 项目 | 是 | 项目名或 workspace_id；给名称时先解析 ID |
| 迭代名 / 周期 | 建迭代时必填 | 名称 + `startdate` / `enddate`（YYYY-MM-DD） |
| 候选需求 | 否 | 需求 ID 列表或标题列表；给标题需先查出 ID |
| 操作类型 | 是 | 规划（建 + 分配）/ 仅分配 / 仅统计进度 / 锁定或解锁 |

## 3. 接口编排（先读后写）

> 约定：`workspace_id` 是 number；迭代 ID、需求 ID 是 string。MCP 工具把 workspace_id 当 string 传被拒绝时，改用官方 API 兜底，不要反复重试同一参数形式。

### 3.1 解析项目与迭代查重

1. 给项目名时调 `mcp__tapd__tapd_get_user_projects`（nick 缺省当前用户，可先 `mcp__tapd__tapd_get_current_user`）匹配 `workspace_id`，匹配不到向用户确认。
2. **写前查重**：调 `mcp__tapd__tapd_get_iterations`（workspace_id、name 模糊匹配迭代名）看同名/近似迭代是否已存在。
   - 命中高度相似项 → 列出候选，询问用户是"复用已有迭代"还是"仍新建"；未命中再继续。

### 3.2 建迭代（写）

- 调 `mcp__tapd__tapd_create_iteration`：`name`、`workspace_id`、`startdate`、`enddate`（必填），另有可选 `description`、`status`、`creator`、`workitem_type_id` 等；该工具无 `goal` 字段，迭代目标并入 `description`（可用「## 目标」分段写清）。
- 创建依赖环境变量 `TAPD_NICK_NAME`（创建人定位）；报"创建人未配置"时提示用户配置该变量或显式指定创建人，不要反复重试。
- 记下返回的迭代 `id`，作为后续分配与统计的 `iteration_id`。

### 3.3 候选需求入迭代（写）

1. **解析候选需求**：给标题时调 `mcp__tapd__tapd_get_stories`（workspace_id、name 模糊匹配）取 ID；给 ID 直接用。多个候选可用 `mcp__tapd__tapd_batch_fetch_stories` 一次性回读确认标题。
2. **入迭代前回读**：对每条候选需求调 `mcp__tapd__tapd_get_stories`（id）核对当前 `iteration_id` 与状态——已在目标迭代的跳过，已在其他迭代的列出让用户确认是否迁移（避免误覆盖已有排期）。
3. **向用户确认**：展示「迭代名/周期/ID + 待入迭代需求清单（含当前迭代）」，得到确认后再写。
4. **批量分配**（写）：调 `mcp__tapd__tapd_update_story`，逐条传 `id` 与 `iteration_id`（目标迭代 ID，字符串），workspace_id 传 number。
   - 若工具支持批量，可用 `mcp__tapd__tapd_batch_update_stories`（stories 为 JSON 数组字符串，最多 50 条，每项含 id 与 iteration_id）提高效率；分批注意单次上限。
5. **写后回读校验**：再调 `mcp__tapd__tapd_get_stories` 按 ID 核对 `iteration_id` 已落地，不一致如实说明。

### 3.4 进度统计（读）

1. **总数**：调 `mcp__tapd__tapd_get_story_count`（workspace_id、`iteration_id`=目标迭代）得迭代内需求总数 N。
   - 若需按状态细分，分别用不同 `status` 过滤调 `get_story_count`，得到完成/进行中/未开始数。
2. **完成数**：以完成态（如 `status: "resolved"` / `"closed"`，具体枚举按项目工作流，不确定时先取 `tapd_get_stories` 样本）过滤调 `get_story_count` 得完成数 M。
3. **完成率** = M / N（N=0 时写"迭代内无需求"）。写明统计口径（完成的 status 定义、是否含已关闭）。
4. 可选细化：`mcp__tapd__tapd_get_stories`（workspace_id、iteration_id）拉明细，列出未完成需求与负责人、截止日。

### 3.5 锁定 / 解锁迭代（敏感写，需确认）

- 锁：`mcp__tapd__tapd_lock_iteration`；解锁：`mcp__tapd__tapd_unlock_iteration`（workspace_id + iteration_id）。
- **lock/unlock 属敏感操作**：执行前必须向用户明确确认"锁定后迭代可能不可再编辑/分配"，得到确认才调用；锁定后回读迭代状态确认。
- 工具不存在/未授权时先 `tapd_discover_tools` 激活 `iteration` 域再重试。

## 4. 输出（中文）

```markdown
## 迭代信息
- 迭代名 / ID / 周期 / 状态 / 项目
## 需求分配结果
| 需求标题(带链接) | 原迭代 | 新迭代 | 结果 |
|---|---|---|---|
## 进度统计
- 需求总数：N；完成：M；完成率：M/N（口径：...）
## 锁定状态
- 未锁定 / 已锁定 / 已解锁（含回读确认）
## 校验与备注
- 查重结论、回读不一致项、生成时间
```

链接：需求 `https://www.tapd.cn/<ws>/prong/stories/view/<id>`。

## 5. 注意事项

- **先查重、回读、确认、回读校验**：建迭代查重、需求入迭代前回读、敏感写前确认、写后回读，一步不省。
- `TAPD_NICK_NAME` 未配置是 create/update 类工具最常见的失败原因，优先排查。
- 完成率口径必须用同一套 `status` 枚举，报告里写明定义，避免"统计说 10 条、明细列 3 条"的矛盾。
- 批量分配注意单次上限（批量接口最多 50 条），超限分批并逐批回读。
- 锁定/解锁是不可逆倾向的敏感操作，宁可多确认一次，不要自动执行。
- 本 skill 只做迭代规划与进度跟踪；用户要"改需求字段/批量规整数据"时提示交给 `tapd-router` 重新路由到批量变更 skill。
