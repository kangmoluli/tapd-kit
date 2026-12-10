---
name: tapd-workitem-create
description: 在 TAPD 标准化创建工作项（需求 story / 缺陷 bug / 任务 task）。当用户说"帮我建个需求 / 提个 bug / 新建任务 / 在 XX 项目创建一条缺陷并指派给某人 / 按这个模板创建迭代内的任务"时使用。本 skill 先校验必填与负责人、按标题查重、必要时转 HTML、向用户确认后创建，并回读确认，输出 ID、链接与字段回执。
metadata:
  version: "1.0.0"
---

# TAPD 工作项标准化创建

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：创建**单条**需求 / 缺陷 / 任务（story / bug / task）。批量导入、更新已有项、归档纪要、查待办等不在此职责内。
- 遇到非本职责的意图（例如"把这次会议归档""列出我的待办""项目现在什么情况"），说明并提示用户交给 `tapd-router` 重新路由到对应 skill。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility）；创建类工具即在默认域内。若提示未挂载/未授权，先执行 `tapd_discover_tools` 激活 `story` / `bug` / `task` / `user` 域再重试。
- **写操作要保守**：遵守「先读后写 + 关键写操作向用户确认」——必填校验、查重、负责人校验、用户确认、创建、回读，一步不省。
- 全程中文输出。

## 1. 触发时机

- 用户给出类型 + 标题，要求创建工作项；并通常附带描述、优先级/严重度、负责人、项目、迭代。
- 信息不全时先追问必填项（类型、标题、项目），不要用默认值偷偷补齐后创建。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 类型 | 是 | story / bug / task |
| 标题 | 是 | 需求/任务用 `name`，缺陷用 `title` |
| 描述 | 否 | Markdown 文本，含背景/复现步骤/验收标准等 |
| 优先级 / 严重度 | 否 | 用 `priority_label`；缺陷另可传 `severity` |
| 负责人 | 否 | 需求 `owner`、缺陷 `current_owner`、任务 `owner`；缺省当前用户 |
| 项目 | 是 | 项目名或 workspace_id |
| 迭代 | 否 | 迭代名或 ID；给名称时先查 ID |

## 3. 接口编排（先读后写）

1. **解析项目**：给名称时调 `mcp__tapd__tapd_get_user_projects`（nick 缺省当前用户，可先 `mcp__tapd__tapd_get_current_user`）匹配 `workspace_id`；匹配不到向用户确认。
2. **校验必填**：类型合法、标题非空、项目确定。缺任一项 → 停止并追问，不进入写流程。
3. **解析迭代**（若给迭代名）：`mcp__tapd__tapd_get_iterations`（workspace_id、name 模糊匹配）取 `id`，字符串传递。
4. **校验负责人**：`mcp__tapd__tapd_get_workspace_users`（workspace_id，`fields:"user"`，需要 `users::_get` 权限）。nick 不在成员列表 → 向用户确认；403 无权限时说明并让用户自行确认 nick 正确。
5. **写前查重**：按标题模糊搜——
   - story：`mcp__tapd__tapd_get_stories`（workspace_id, name=标题）
   - bug：`mcp__tapd__tapd_get_bugs`（workspace_id, title=标题）
   - task：`mcp__tapd__tapd_get_tasks`（workspace_id, name=标题）
   - 命中高度相似项 → 列出候选并询问用户是"仍要新建"还是交给 `tapd-router` 走更新流程；未命中再继续。
6. **描述转 HTML**（按需）：描述含 Markdown 结构时调 `mcp__tapd__tapd_md_to_html` 得 `html`，创建时传 `description=html` 且 `raw_html: true`；否则直接传 Markdown，由创建工具自动转换。`workspace_id` 传入以校验 `@昵称`（未命中降级进 warnings，不阻断）。
7. **向用户确认**：展示「类型 / 标题 / 项目 / 迭代 / 负责人 / 优先级或严重度 / 查重结果」，得到确认后再创建。**TAPD_NICK_NAME 未配置时创建会报"创建人未配置"**：此时提示用户配置环境变量或显式指定 `creator`，不要反复重试。
8. **创建**（写操作）：
   - story → `mcp__tapd__tapd_create_story`：`name`、`description`、`priority_label`、`owner`、`iteration_id`、`workspace_id` 等。
   - bug → `mcp__tapd__tapd_create_bug`：`title`、`description`、`priority_label`、`severity`、`current_owner`、`iteration_id`、`workspace_id` 等。
   - task → `mcp__tapd__tapd_create_task`：`name`、`description`、`priority_label`、`owner`、`iteration_id`、`workspace_id`、`story_id`（可挂到需求下）等。
   - `workspace_id` 是 number；迭代/分类等 ID 参数是 string，不要传成 number。
   - 可选枚举值不确定时先查 `mcp__tapd__tapd_get_story_fields_info` / `mcp__tapd__tapd_get_bug_fields_info`，不要硬猜。
9. **回读确认**：按返回的 ID 调对应的 `mcp__tapd__tapd_get_stories` / `mcp__tapd__tapd_get_bugs` / `mcp__tapd__tapd_get_tasks`（`id` 字符串），核对标题、负责人、迭代、优先级/严重度是否落地；不一致要如实说明，不可只凭"创建接口返回成功"就宣称完成。

## 4. 输出（中文）

```markdown
## 创建结果
- 类型 / ID / 链接 / 项目 / 迭代 / 标题
## 字段回执
| 字段 | 值 |
|---|---|
| 标题 | ... |
| 负责人 | ... |
| 优先级 / 严重度 | ... |
| 迭代 | ... |
## 校验
- 回读确认：成功 / 不一致项说明
- 查重结论：无重复 / 存在相似项（列链接）
```

链接：需求 `https://www.tapd.cn/<ws>/prong/stories/view/<id>`、缺陷 `/bugtrace/bugs/view/<id>`、任务 `/prong/tasks/view/<id>`。

## 5. 注意事项

- **先读后写 + 关键写操作确认**：第 3 步的查重、负责人校验、用户确认不可跳过；创建后必须回读。
- 工具的默认负责人/创建人取自 `TAPD_NICK_NAME`，未配置会直接报错——这是最常见的失败原因，优先排查它。
- 一条工作项一次创建调用；批量创建不在本 skill 范围，提示交给 `tapd-router` 重新路由。
- 标题相似但内容不同时不要自动去重，交给用户判断。
- 只读SKILL（如 project-brief / my-todo）与此写操作 skill 的职责不可混用；用户要"先看看现状再决定建什么"时，应提示分两次路由。
