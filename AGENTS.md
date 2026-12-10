# AGENTS.md — TAPD Agent Skills（tapd-kit）

## 1. 仓库性质

- 这是一个**纯 Markdown 的 Agent Skill 集合**，不是应用代码仓库：没有 `package.json`、没有构建脚本、没有测试框架、没有依赖。
- 唯一的内容主体在 `.agents/skills/<skill-name>/SKILL.md`，每个子目录一个 skill，共 12 个：
  `tapd-go`（编排/路由层）、`tapd-setup`（环境准备/自检）、`tapd-update`（版本自更新）、`meeting-archive`、`project-brief`、`my-todo`、`workitem-create`、`iteration-plan`、`timesheet`、`cross-search`、`doc-sync`、`batch-update`。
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
5. **每个 SKILL.md 必须保持 agent 通用**：不得把某个特定 agent 工具的路径、配置键名、专有命令写成**唯一方案**，也不得提供让用户直接照抄的某个 agent 专属配置模板。涉及运行环境差异时，一律用「**能力探测 + 通用描述 + 不确定就问用户**」的方式处理：先读用户实际在用的既有配置／用通用发现手段探测，再照着同样的形状写。
6. **改内容必须 bump 版本**：修改任一 SKILL.md 的内容（正文或 frontmatter 的语义）时，**每次内容变更都必须在该提交里把该 skill 的 `metadata.version` 提升到严格大于「变更起点」版本号**——既不能只改内容不改版本，**也不能把版本号改小**（降级同样违规）。
   - **变更起点 = 该提交的第一父提交**。判定口径两条路径相同：**每个提交各自与自己的第一父提交比较**——内容变了，就必须在**那个提交里**把版本抬上去。
   - **覆盖范围两条路径不同**：
     - **push 路径**：检查「**自最近一个发布 tag 起的全部提交**」；**仓库没有 tag 时只检查 HEAD**（未发布区间里更早的提交不会被校验，validator 会就此打印提示）；
     - **PR 路径**：检查 **PR 独有的每个提交**（`git log --format=%H HEAD^2 --not HEAD^1`）。
   - 因此：**同一个「被检查到的」提交，在两条路径下的判定完全相同**；但「未发布区间里更早的违规提交」在 push 路径下是否被覆盖，取决于有没有 tag（无 tag 时可能漏检）。
   - PR 的**合并提交**额外要求：合并结果不得低于 base 分支 tip（`HEAD^1`）已有的版本。
   - 版本比较按分段整数进行（去 `v`/`V` 前缀、按 `.` 拆整数段、缺位补 0、逐段比较）。
   - 这是 `tapd-update` 自更新机制生效的前提——版本号没有变大时，使用者端永远落在「内容有差异但版本号未变」，更新不会生效、且每次会话都会提示差异。
   - **操作指引**：
     - **一次改动请把内容与 bump 放在同一提交**（推荐 squash 合并），避免出现"这个提交改了内容却没抬版本"而被 CI 拦下；
     - 「先提交 bump、再提交内容」会被拦 —— 内容变了就要**在那个提交里**把版本抬上去；
     - base 已经发过 1.1.0、PR 也沿用 1.1.0 时，合并结果会被拦（不得低于 base 分支已有版本）；
     - `git revert` 一个含 bump 的提交会因为版本回退被判「降级」——确需回退时**显式提升版本号**，不要用 revert 把版本号改回去；
     - **一旦某个提交被判违规，后续提交不会消除它**（每个提交各自与父提交比较）——必须 rebase / squash 修正该提交或撤销该改动；否则未发布区间内每次 push 都会持续报同一条。
   - **发布前请打 tag**（本仓库 Releases 只有 tag 与 notes）：tag 既是发布标记，**也是 push 路径的检查边界**；漏打或误删 tag 会让检查范围突变（无 tag 时退化为只检查 HEAD）。
   - 性能提示：R7 按「提交 × skill」逐对比较，未发布区间越大、比对次数越多；**发布前打 tag 可显著缩小检查区间**（当前规模无碍）。
   - 只改 `README.md` / `README.en.md` / `AGENTS.md` / `CHANGELOG.md` 等**非 skill 文件**不需要 bump。

**章节编号的两处例外（CI 已按例外放行，勿误判为违规）**：
- `tapd-go` 的正文是 `## 1.`~`## 6.`（没有 `## 0.`），因为它是路由层而非执行层。校验脚本对它从 `## 1.` 起查。
- 其余 11 个 skill 一律严格 `## 0.`~`## 5.`，多一节少一节都会被 CI 打回。

**CI 校验的 7 条规则**（`.github/scripts/validate_skills.py`）：frontmatter 合法 / `name` 与目录名一致 / `metadata.version` 为 semver / `description` 非空 / 章节编号按序 / README.md 与 README.en.md 的 skill 表格与实际目录**双向**一致 / **R7：内容相对「变更起点」有差异时，`metadata.version` 必须严格大于变更起点版本号**。新增或改名 skill 后，README 两语言表格和 `tapd-go` 路由表必须同步，否则 CI 会红。

> R7 比对的是**提交内容**（`git show <commit>:<路径>`，不是工作区文件），因此本地与 CI 语义一致、可复现；需要完整 git 历史，故 CI 的 checkout 必须使用 `fetch-depth: 0`。**判定口径两条路径相同**（每个提交 vs 自己的第一父提交）；**覆盖范围不同**：push 路径检查「自最近一个发布 tag 起的全部提交」（**无 tag 时只检查 HEAD**，并会打印提示），PR 路径检查 PR 独有的每个提交。PR 的合并提交另外要求不得低于 base 分支 tip（`HEAD^1`）的版本。**每次内容变更都要 bump**——不允许「bump 一次后再改内容却不 bump」。R7 在以下情况**跳过并打印 WARN**（不报错）：该文件在变更起点处不存在（新增文件）、基线或当前内容解析不出版本号。**无法确定变更起点（无历史 / 浅克隆 / 求不出父提交）属于环境异常，直接判定失败（exit=1）**，并提示 `git fetch --unshallow` 补全历史，不会静默通过。
>
> 注意：**历史违规无法用后续提交消除**——每个提交各自与父提交比较，违规提交一旦存在，未发布区间内每次 push 都会重复报它；必须 rebase / squash 修正该提交或撤销该改动。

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

### 版本自更新

`tapd-update` skill 会在**同一会话内首次**使用 TAPD skill 前比对 GitHub 上 `kangmoluli/tapd-kit` 的最新 `SKILL.md` 指纹与本地已安装版本，有更新则自动安装并重新加载，使当前会话继续使用最新版。检查失败（离线、无 `gh`、请求异常）时**静默跳过**，不阻塞用户的 TAPD 任务。相关机制见 `.agents/skills/tapd-update/SKILL.md`。

## 6. 改动工作流

- 改一个 skill → 至少同步检查：README / README.en.md 的 skill 表格、`tapd-go` 的路由描述（新增 skill 必须登记进路由层）。
- 新增 skill → 目录放 `.agents/skills/<name>/SKILL.md`，frontmatter `name` 与目录同名，并在 README 两语言表格 + `tapd-go` 路由表补条目。
- 提交前按全局约定派 `code-reviewer` 子智能体做独立审查，**不要**把审查清单整段贴给用户。
- 本地分支 `main` 跟踪 `origin/main`（`origin` = `https://github.com/kangmoluli/tapd-kit.git`）；提交前确认没有多余改动，`out/`、`.v2c/` 等本地产物不提交。
