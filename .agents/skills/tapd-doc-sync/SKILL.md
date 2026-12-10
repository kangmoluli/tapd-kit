---
name: tapd-doc-sync
description: TAPD 文档/Wiki 双向同步（读+写）。当用户说"把这个 md/docx 同步到 TAPD Wiki / 更新 Wiki 正文 / 用本地文件覆盖 Wiki 页 / 把 Wiki 内容拉下来 / 文档同步 / 对比本地和 Wiki 的差异 / 重新上传文档到项目文档菜单"时使用。本 skill 读取本地文件、取回 Wiki 现有正文、比对差异并展示 diff，用户确认后再更新 Wiki（双写 description）或重新上传到文档菜单，输出差异报告与更新回执。
metadata:
  version: "1.0.0"
---

# TAPD 文档 / Wiki 双向同步

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：本地文件（docx/md）与 TAPD Wiki 页 / 文档菜单之间的双向同步（读回 → 比对 → 确认 → 写入 → 校验）。
- 遇到非本职责的意图（例如"解读项目现状""查我的待办""建需求/改状态""跨模块检索""批量改字段"），**不要在本 skill 里硬做**：说明本 skill 只做文档同步，并提示用户交给 `tapd-router` 重新路由到对应 skill。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility），**Wiki 在 `wiki` 域、文档菜单在 `attachment`/utility 相关工具**。若提示工具未挂载/未授权，先执行 `tapd_discover_tools` 激活 `wiki` / `attachment` 域再重试（幂等）。
- **写操作要保守**：**先读后写、必须用户确认**——不确认不更新、不确认不上传；上传与覆盖都是高风险写。
- 全程中文输出。

## 1. 触发时机

- 用户给出本地文件（docx/md）+ 目标 Wiki 页 ID 或文档菜单项，要求同步/覆盖/更新。
- 用户要求把 Wiki 正文拉回本地、或对比本地与 Wiki 差异。
- 本地文件、目标页/菜单项不明确时先追问，不要猜目标页。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 方向 | 是 | 本地→Wiki、Wiki→本地、双向比对 |
| 本地文件 | 本地→Wiki 时必填 | docx/md/txt 路径；docx 先转 Markdown 文本 |
| 目标 | 是 | Wiki 页 ID 或文档菜单项（名称/ID） |
| 项目 | 是 | 项目名或 workspace_id；给名称时先解析 |
| 历史版本说明 | 否 | 更新时附加的变更说明（note），保留版本可追溯 |

## 3. 接口编排（先读后写）

> 约定：`workspace_id` 是 number；Wiki ID 是 string。MCP 工具把 workspace_id 当 string 传被拒绝时，改用官方 API 兜底，不反复重试同一参数形式。

### 3.1 准备与解析

1. 解析项目：给项目名时 `mcp__tapd__tapd_get_user_projects`（nick 缺省当前用户，可先 `mcp__tapd__tapd_get_current_user`）匹配 workspace_id。
2. 读取本地文件：md/txt 直接读；docx 先转成 Markdown 文本（可用本地解析或文档类工具），不要塞二进制。
3. 定位目标 Wiki 页：`mcp__tapd__tapd_get_wikis`（workspace_id、name/ID）拿到页面 ID 与现有正文；目标为文档菜单项时用 `mcp__tapd__tapd_get_workspace_documents` 定位。

### 3.2 取回现有正文并比对（读）

1. 调 `mcp__tapd__tapd_get_wikis` 取回目标 Wiki 页正文；正文是富文本 HTML 时，**用 `mcp__tapd__tapd_html_to_md` 转成 Markdown** 便于逐行比对（同时省 token）。
2. 将本地 Markdown 与 Wiki 正文 Markdown 做文本 diff，生成差异报告（新增/删除/修改的行与段落）。
3. **展示 diff 给用户**：先只展示差异，不写入；用户可据此决定是否继续、是否调整。

### 3.3 写入（写，必须用户确认）

**分支 A：更新 Wiki 正文**

1. 用户确认 diff 后，若本地是 Markdown，调 `mcp__tapd__tapd_md_to_html` 得到 HTML（content=本地 Markdown；workspace_id 传入以校验 @昵称，未命中进 warnings 不阻断；`upload_images` 默认 false）。
2. 调 `mcp__tapd__tapd_update_wiki`：
   - `id` = 目标 Wiki 页 ID；
   - **`markdown_description` = 本地 Markdown 原文**；
   - **`description` = HTML**；两者**双写**，缺一会导致展示异常；
   - `workspace_id`、`note` = 历史版本说明（保留可追溯的版本说明）。
3. 报"创建人/操作人未配置"时提示配置 `TAPD_NICK_NAME` 或显式指定，不反复重试。

**分支 B：重新上传文档到项目文档菜单**

1. 用户确认后，用官方 REST 端点 **`POST /documents/upload`** 上传文件本体到文档菜单（不是 Wiki 创建接口）。
2. 参数占位示例（token 只从环境变量读，禁止回显）：

```bash
curl -X POST "https://api.tapd.cn/documents/upload" \
  -H "Authorization: Bearer ${TAPD_ACCESS_TOKEN}" \
  -F "workspace_id=${WORKSPACE_ID}" \
  -F "file=@/absolute/path/to/file"
```

3. 若只能用 MCP 附件工具（`mcp__tapd__tapd_upload_attachment`），它要求 `entity_type`/`entity_id` 绑定真实业务实体；无实体可绑时优先走上面的 `/documents/upload` 到文档菜单，不要编造 entity_id。
4. 单文件 >50MB warning、>300MB 拒绝；超限提示压缩或改外链。

### 3.4 回读校验（读）

- 更新 Wiki 后：`mcp__tapd__tapd_get_wikis` 回读页面，用 `tapd_html_to_md` 转回 Markdown，确认 `description` 非空且与本地一致（或差异在可接受范围）。
- 上传文档后：`mcp__tapd__tapd_get_workspace_documents` 按文件名 + size 核对落库。
- 任一校验失败如实说明，不声称"同步成功"。

## 4. 输出（中文）

```markdown
## 差异报告
- 目标：<Wiki 页/文档菜单项 + 链接>
- 新增 N 行 / 删除 N 行 / 修改 N 段
- 关键差异：（逐条列出，或附 diff 摘要）
## 更新回执
| 目标 | 操作 | 结果 | 版本说明(note) |
|---|---|---|---|
## 校验
- 回读确认：一致 / 不一致项；生成时间
```

## 5. 注意事项

- **先读后写、必须用户确认**：未展示 diff、未取得确认，绝不更新 Wiki 或上传文档。
- **Wiki 双写**：更新时 `markdown_description` 与 `description` 同时写，缺一展示异常。
- **上传端点**：文档菜单上传走 `POST /documents/upload`，不是 Wiki 接口；下载链接 `documents/down` 需浏览器登录态，校验改用 `size` 比对。
- **保留历史版本说明**：更新时写 `note`，便于追溯与回滚。
- `TAPD_NICK_NAME` 影响 update/create 类工具归属，未配置优先排查。
- `tapd_html_to_md` 只用于消费正文省 token；回读校验用它转回 Markdown 比对。
- 本 skill 只做文档/Wiki 同步；用户要"归档会议纪要+附件"时提示交给 `tapd-router` 重新路由到归档 skill（新建场景），本 skill 侧重已有目标的同步更新。
