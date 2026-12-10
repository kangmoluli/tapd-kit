# AGENTS.md — TAPD Agent Skills（tapd-kit）

## 1. 仓库性质

- 这是一个**纯 Markdown 的 Agent Skill 集合**，不是应用代码仓库：没有 `package.json`、没有构建脚本、没有测试框架、没有依赖。
- 唯一的内容主体在 `.agents/skills/<skill-name>/SKILL.md`，每个子目录一个 skill，共 10 个：
  `tapd-go`（编排/路由层）、`meeting-archive`、`project-brief`、`my-todo`、`workitem-create`、`iteration-plan`、`timesheet`、`cross-search`、`doc-sync`、`batch-update`。
- `README.md`（简体中文）与 `README.en.md`（英文）是同一份说明的两种语言，改动 skill 时两者需同步（安装命令、skill 表格、快速上手示例）。
- `out/`、`.v2c/` 是运行时/工具产物目录，**不要写入、不要提交**。
- `.gitignore` 中有一条必须保留：**不要忽略 `.agents/skills/`**，那是仓库核心内容。
- 其余支撑文件：`.github/workflows/ci.yml`（结构校验 CI）、`.github/scripts/validate_skills.py`（校验器本体）、`CHANGELOG.md`（版本与改名记录）、`docs/agents/`（issue tracker / triage 标签 / 领域文档约定）。

## 2. 常用命令

无构建、无产物打包（Releases 只有 tag 与 notes，不挂附件）。可用命令：

```bash
npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y   # 全局安装
npx skills list                                            # 验证安装
python .github/scripts/validate_skills.py                   # 结构自检（CI 同款）
git status && git diff                                    # 改动自查
```

改动 SKILL.md 后运行 `python .github/scripts/validate_skills.py` 本地自检（CI 里跑同一条），不必全靠人工核对。

## 3. SKILL.md 的硬性结构约定

每个 SKILL.md 必须遵循同一骨架，后续新增 skill 照抄：

1. **YAML frontmatter**：`name`（与目录名一致）、`description`（一行、说清"何时触发"，是模型自动路由的唯一依据，禁止含糊）、`metadata.version`（形如 `x.y.z`，必填）。
2. **固定章节顺序**：`## 0. 职责边界` → `## 1. 触发时机` → `## 2. 输入` → `## 3. 接口编排` → `## 4. 输出` → `## 5. 注意事项`。
3. `## 0` 必须写明"本 skill 只负责一件事"及边界；`tapd-go` 是例外——它只做意图路由，**不直接调用任何 `mcp__tapd__*` 工具**，而是转交具体 skill。
4. 全文用**简体中文**；命令、参数、工具名保持原样。

**章节编号的两处例外（CI 已按例外放行，勿误判为违规）**：
- `tapd-go` 的正文是 `## 1.`~`## 6.`（没有 `## 0.`），因为它是路由层而非执行层。校验脚本对它从 `## 1.` 起查。
- 其余 9 个 skill 一律严格 `## 0.`~`## 5.`，多一节少一节都会被 CI 打回。

**CI 校验的 6 条规则**（`.github/scripts/validate_skills.py`）：frontmatter 合法 / `name` 与目录名一致 / `metadata.version` 为 semver / `description` 非空 / 章节编号按序 / README.md 与 README.en.md 的 skill 表格与实际目录**双向**一致。新增或改名 skill 后，README 两语言表格和 `tapd-go` 路由表必须同步，否则 CI 会红。

## 4. TAPD 相关的固定纪律

- **工具命名**：一律写全 `mcp__tapd__tapd_<动词>_<对象>`（如 `mcp__tapd__tapd_get_stories`），不要简写。
- **`workspace_id` 是 number 类型**。若某工具按 string 拒绝，改用官方 REST API 兜底（`curl` + `Bearer` token），而非强行改 MCP 工具。
- **解析项目**：给项目名时用 `mcp__tapd__tapd_get_user_projects`（nick 用 `mcp__tapd__tapd_get_current_user` 取）匹配出 `workspace_id`。
- **跨项目必须逐个 workspace_id 分别扇出查询**，不能只查默认项目就宣称"全项目"；某个项目失败要单独列出，不能静默丢弃。
- **写操作高风险**：批量/破坏性变更（`batch-update`）必须先 dry-run 预览清单与影响面 → 用户逐项或整体确认 → 才调用写工具 → 回读校验并给出回滚说明。禁止无预览直接写、禁止无人确认自动执行。
- **Wiki / 文档链接**格式：`https://www.tapd.cn/<workspace_id>/wikis/show/#/<id>`；文档链接用 `mcp__tapd__tapd_get_workspace_documents` 回读核对（文件名 + size）。
- **令牌与昵称只走环境变量** `TAPD_ACCESS_TOKEN`、`TAPD_NICK_NAME`，严禁写入代码、SKILL.md 或提交进仓库。

## 5. Agent skills

### Issue tracker

GitHub Issues on `kangmoluli/tapd-kit`（远端名 `origin`，用 `gh` CLI 操作）。见 `docs/agents/issue-tracker.md`。

### Triage labels

沿用默认五类角色标签：`needs-triage`、`needs-info`、`ready-for-agent`、`ready-for-human`、`wontfix`。见 `docs/agents/triage-labels.md`。

### Domain docs

single-context 布局：`GLOSSARY.md` + `docs/adr/` 位于仓库根目录。见 `docs/agents/domain.md`。

## 6. 改动工作流

- 改一个 skill → 至少同步检查：README / README.en.md 的 skill 表格、`tapd-go` 的路由描述（新增 skill 必须登记进路由层）。
- 新增 skill → 目录放 `.agents/skills/<name>/SKILL.md`，frontmatter `name` 与目录同名，并在 README 两语言表格 + `tapd-go` 路由表补条目。
- 提交前按全局约定派 `code-reviewer` 子智能体做独立审查，**不要**把审查清单整段贴给用户。
- 本地分支 `main` 跟踪 `origin/main`（`origin` = `https://github.com/kangmoluli/tapd-kit.git`）；提交前确认没有多余改动，`out/`、`.v2c/` 等本地产物不提交。
