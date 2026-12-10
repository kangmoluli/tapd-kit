---
name: tapd-meeting-archive
description: 会议纪要与材料归档到 TAPD。当用户给出会议纪要（docx/md/纯文本）与附件文件、并要求"归档 / 存到 TAPD / 建 Wiki / 传到项目文档 / 把会议材料和纪要一起整理到某项目"时使用。本 skill 会建一篇结构化 Wiki 页并把原件逐个上传到项目文档菜单，返回 Wiki 链接与文档清单。写操作，执行前须向用户确认目标项目与文件清单。
metadata:
  version: "1.0.0"
---

# TAPD 会议纪要与材料归档

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：把一份会议纪要 + 一组附件，归档到**一个指定的 TAPD 项目**（建 Wiki 页 + 上传原件到文档菜单 + 校验）。
- 遇到不属于本职责的意图（例如"顺便解读项目现状""帮我建几个需求/缺陷""列出我的待办"），**不要在本 skill 里硬做**：说明本 skill 只做归档，并提示用户交给 `tapd-router` 重新路由到对应 skill。
- **本 skill 依赖 `mcp__tapd__*` 工具**。TAPD 域默认只挂载 8 个域（workspace / iteration / user / story / bug / task / comment / utility）；Wiki 与附件虽在当前环境已挂载，但若调用时提示工具不存在/未授权，先执行 `tapd_discover_tools` 激活 `wiki`、`attachment` 域再重试（幂等，可重复调用）。
- **写操作要保守**：建 Wiki、上传文件都会写入 TAPD，执行前必须向用户确认「目标项目」与「待归档文件清单」；上传前先查重，完成后必须回读校验。
- 全程中文输出。

## 1. 触发时机

- 用户给出纪要源文件（`.docx` / `.md` / `.txt` / 直接粘贴的文本）和若干附件路径，要求归档到 TAPD。
- 用户说"把这次会议纪要存到 TAPD 的 XX 项目""把会议材料传到项目文档""建个 Wiki 记录一下并把附件挂上去"。
- 不明确项目、或缺纪要/附件时，先向用户补齐，不要猜。

## 2. 输入

| 项 | 必填 | 说明 |
|---|---|---|
| 纪要源 | 是 | docx/md/纯文本，或可读取的文档路径；docx 需先转成 Markdown 文本 |
| 附件文件列表 | 否 | 本地文件路径数组，逐个上传到项目文档菜单 |
| 目标项目 | 是 | 项目名或 workspace_id；用名称时按第 3 步解析 |
| 页面标题 | 否 | 缺省用「会议纪要 - YYYY-MM-DD」 |

## 3. 接口编排

> 约定：MCP 工具里 `workspace_id` 是 **number**。若某工具/REST 路径把 workspace_id 当 **string** 并被拒绝，改用官方 REST API 兜底（`curl` + Bearer token，见 3.5）。

### 3.1 解析项目 ID

- 只给项目名/昵称时：调 `mcp__tapd__tapd_get_user_projects`（nick 用当前用户，可用 `mcp__tapd__tapd_get_current_user` 取）拿到项目列表，按项目名匹配出 `workspace_id`。
- 匹配不到就向用户确认，不要凭空取默认项目；若确认使用默认项目，以环境变量 `TAPD_DEFAULT_WORKSPACE_ID` 为准并在回执里写明。
- 全程使用同一个 `workspace_id`，避免 Wiki 和文档落在不同项目。

### 3.2 纪要转结构化 Markdown

- docx：先转出文本再整理（可用本地解析或文档类工具），不要直接把二进制塞进 Wiki。
- 整理为结构化 Markdown，建议包含：`## 会议信息`（时间/地点/参会人）、`## 议题与结论`、`## 待办事项`（`- [ ] 负责人 + 截止日`）、`## 附件清单`。
- 调用 `mcp__tapd__tapd_md_to_html` 得到 HTML：
  - `content` = 上面的 Markdown；
  - `workspace_id` 传入以便校验 `@昵称`（未命中会降级跳过，看 `warnings`）；
  - `upload_images` 默认 `false`；只有确需上传本地图片时才开 `true`（有显式副作用）。

### 3.3 建 Wiki 页（正文双写）

- 调 `mcp__tapd__tapd_create_wiki`：
  - `name` = 页面标题；
  - `markdown_description` = 结构化 Markdown（3.2 的原文）；
  - `description` = `tapd_md_to_html` 返回的 `html`；
  - `raw_html: true` —— HTML 通过 raw HTML 直发通道保真透传（服务端双传只保留 HTML，Markdown 作为源文留存）；
  - `workspace_id`、可选 `parent_wiki_id`、`note`。
- 失败处理：若报「创建人未配置」，说明 `TAPD_NICK_NAME` 未设置，提示用户配置后重试（或显式传 `creator`）。
- 记下返回的 Wiki `id` 与链接，按 `https://www.tapd.cn/<workspace_id>/wikis/show/#/<id>` 组装展示给用户。

### 3.4 上传原件到项目文档菜单

- 对每个附件调 `mcp__tapd__tapd_upload_attachment`，`entity_type` / `entity_id` 为必填（工具要求"上传 + 绑定"一次完成），**本场景没有业务实体可绑定**，因此：
  - 优先用官方 REST API `POST /documents/upload` 上传到文档菜单（见 3.5）；
  - 若只能用 MCP 附件工具，必须先向用户确认要绑定到哪个真实需求/缺陷/任务，再用其长 ID 作为 `entity_id`，绝不可编造 ID。
- 单个文件 >50MB 会返回 warning，>300MB 会被拒绝；超限文件提示用户压缩或改用外部链接。
- 保存每个上传返回的 `id`、`size`、文件名，作为校验依据。

### 3.5 下载链接与 REST 兜底

- **正确端点**：列文档 `GET /documents/get_workspace_documents`；上传 `POST /documents/upload`。不要用猜测的 `/documents` 或 `/wiki` 端点。
- 下载链接 `documents/down` 需要浏览器登录态，**不能在无登录态的环境里直接 GET 校验**；校验改用上传返回的 `size` 与文档列表比对。
- MCP 工具参数类型不符（workspace_id number→string 拒绝）时，用官方 REST API 兜底：

```bash
# 上传原件到项目文档菜单（占位符按实际替换）
curl -X POST "https://api.tapd.cn/documents/upload" \
  -H "Authorization: Bearer ${TAPD_ACCESS_TOKEN}" \
  -F "workspace_id=${WORKSPACE_ID}" \
  -F "file=@/absolute/path/to/file"
# 列文档校验
curl -G "https://api.tapd.cn/documents/get_workspace_documents" \
  -H "Authorization: Bearer ${TAPD_ACCESS_TOKEN}" \
  --data-urlencode "workspace_id=${WORKSPACE_ID}"
```

Token 只从环境变量读取，禁止回显到对话/日志。

### 3.6 校验与回读

- 调 `mcp__tapd__tapd_get_workspace_documents`（workspace_id、limit、page）列出文档，按文件名 + `size` 核对每个上传件是否落库。
- 用 `mcp__tapd__tapd_get_wikis`（name 模糊匹配页面标题）回读 Wiki，确认 `description` 非空。
- 任一校验失败：说明哪一步失败并给出重试建议，不要声称"已全部归档成功"。

## 4. 输出（中文）

1. **Wiki 链接**：标题 + 可点击链接。
2. **文档清单**：表格列出「文件名 / 文档 ID / size / 链接（若有）」。
3. **校验结论**：哪些成功、哪些失败及原因。
4. 若有未归档项，明确列出并给出下一步。

## 5. 注意事项

- `tapd_md_to_html` 的 `upload_images=true` 是显式副作用，默认关闭。
- `@昵称` 需在 `workspace_id` 指定时才会被校验；未命中保持字面量并进 `warnings`，不要当成错误。
- 归档属于写操作：**先确认、后写入、再回读**；不要一次批量覆盖已有 Wiki（本 skill 只新建，不更新）。
- 同名 Wiki 已存在时，向用户确认是"再建一页"还是交给 `tapd-router` 走更新流程。
