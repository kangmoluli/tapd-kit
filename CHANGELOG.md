# 变更日志

本文件记录 tapd-kit（TAPD Agent Skills）的所有重要变更。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [0.2.0] - 2026-12-11

### 新增

- 新增 `tapd-setup` skill：TAPD 环境准备与自检。检测会话中是否已有可用的 `mcp__tapd__*` 工具，缺失时引导安装／注册 TAPD MCP（优先上游一键向导 `npx @xihe-lab/tapd-mcp-server init`，非交互环境回退到手写 MCP 配置并强制先备份配置文件、写回后 JSON 校验、失败即回滚）、引导用户自行创建访问令牌、最后用 `tapd_get_current_user` / `tapd_get_user_projects` 验证连通并回填昵称与默认项目。
- 新增 `tapd-update` skill：TAPD skill 版本检查与自动更新。同一会话内首次调用 TAPD skill 前，用 GitHub tree API 一次拉取远端 `SKILL.md` blob sha，与本地**归一化行尾后**计算的 blob sha（`sha1("blob <len>\0" + content)`，CRLF 先归一为 LF，避免 Windows 上每次都误判"有更新"）逐个比对；**只有 sha 不同的少数文件才下载远端内容**取 `metadata.version`，并按**分段整数**规则比较版本（去 `v` 前缀、按 `.` 拆整数段、缺位补 0、逐段比较，禁止字符串比较；`sort -V` 与该规则冲突，只能在归一化后作辅助）。结果归入**五类**：一致 / 远端更新 / 版本同但内容异（只提示不覆盖）/ 本地领先（含远端尚无该 skill，**不做任何写操作**）/ 本地缺失。远端版本更高时才更新：`npx skills update <names> -g -y`（项目级用 `-p`）仅对 lock 中有来源记录（`tracked`）的 skill 有效，本套 skill 为 `untracked` 时**必须走** `npx skills add kangmoluli/tapd-kit --skill '<name>' -a '<已核对的agent>' -g -y` 兜底（`add` **没有 `-p`**，项目级即不加 `-g`；**禁止 `-a '*'`**，只对已核对成功的 agent 写入）。覆盖前把**每个副本**分别备份到 **skills 目录之外**的系统临时目录（备份落在 skills 目录内会被 skill 扫描命中、干扰后续安装；copy 模式会先清空目标目录再重建，故备份必须先于安装完成），安装后**复算本地 sha 校验**，不一致即报"未生效／部分生效"而不报"已更新"。最后**重新读取本地 `SKILL.md`** 并把控制权交回原调用方，由其按新版继续执行。离线或检查失败时静默跳过，不阻塞用户任务。
- `tapd-go` 增加环境就绪前置转交：会话中不存在任何可用的 `mcp__tapd__*` 工具时，先转交 `tapd-setup` 完成环境准备，准备完成后再转交具体能力 skill。
- `tapd-go` 增加版本就绪前置转交：同一会话内首次转交任何 TAPD 能力 skill 前，先转交 `tapd-update` 完成版本检查（检查失败直接继续，不阻塞）。
- `tapd-go` 的目标能力清单与路由决策表新增 `tapd-setup`、`tapd-update` 条目。
- `AGENTS.md` 新增「版本自更新」小节，说明 `tapd-update` 的检查与静默降级机制。
- CI 结构校验新增 R7 规则：**每次内容变更都必须在该提交里把 `metadata.version` 提升到严格大于「变更起点」版本号**（分段整数比较，变更起点 = 该提交的第一父提交）。**判定口径两条路径相同**（每个提交各自与自己的父提交比较）；**覆盖范围不同**：**push 路径**检查「自最近一个发布 tag 起的全部提交」，**仓库无 tag 时只检查 HEAD**（并在输出里就此打印提示，更早的提交不会被校验）；**PR 路径**检查 PR 独有的每个提交（`git log --format=%H HEAD^2 --not HEAD^1`）。因此同一个「被检查到的」提交在两条路径下判定完全相同，但未发布区间里更早的违规提交在 push 路径下是否被覆盖取决于有没有 tag。PR 的合并提交另外要求**不得低于 base 分支 tip（`HEAD^1`）**的版本。比较的是提交内容而非工作区文件，保证本地与 CI 语义一致。基线处文件不存在（新增文件）、内容解析不出版本号等情形**跳过并打印 WARN**（stderr + CI 注解），不报错；**无法确定变更起点（无历史 / 浅克隆等）属于环境异常，直接判定失败（exit=1）**，并提示 `git fetch --unshallow` 补全历史，不会静默通过。配套改动：`.github/workflows/ci.yml` 的 checkout 改为 `fetch-depth: 0` 以取得完整 git 历史；`AGENTS.md` 写入该约定与配套操作指引（一次改动请把内容与 bump 放在同一提交；`git revert` 含 bump 的提交会因版本回退被判降级，确需回退请显式提升版本号；**历史违规无法用后续提交消除**，需 rebase / squash 修正；**发布前请打 tag**，tag 既是发布标记也是 push 路径的检查边界）。

### 变更

- `tapd-go` 的 `metadata.version` 由 `1.0.0` 提升到 `1.1.0`（本轮新增 `tapd-setup` / `tapd-update` 路由登记与两条前置转交纪律，版本自更新机制以版本号为准，故同步 bump）。
- `tapd-go` 的「版本就绪前置」补充例外：目标本身就是 `tapd-update` 时不适用，避免二次调用自身。

- README.md / README.en.md 更正凭据必需性：`TAPD_ACCESS_TOKEN`（或 `TAPD_API_USER` + `TAPD_API_PASSWORD`）才是必需项，`TAPD_DEFAULT_WORKSPACE_ID` 与 `TAPD_NICK_NAME` 实为**可选**（前者是默认项目 ID，后者是 owner/creator 默认昵称）。
- README.md / README.en.md 更正用户实际操作预期：首次使用需要用户亲自做 2~3 件事（执行上游向导或让 agent 代写配置、创建并写入令牌、重启／重连客户端），不再是「只有创建令牌一步」。
- README.md / README.en.md 的 Node.js 要求按两侧区分并更正：`skills` CLI（安装本套 skill 用）要求 **Node.js >= 22.20**，TAPD MCP server 侧要求 **>= 20**。
- README.md / README.en.md 新增「版本自更新 / Automatic Skill Updates」说明：同一会话内首次使用会自动检查 GitHub 上是否有新版本，有则自动更新并重新加载，当前会话继续使用最新版；离线时静默跳过、不影响使用。
- 本轮新增的 skill（`tapd-setup`、`tapd-update`）均**保持 agent 通用**，不绑定特定 agent 工具：涉及 agent 差异处一律采用「能力探测 + 通用描述 + 不确定就问用户」，不把某个 agent 的专属路径、配置键名或专有命令写成唯一方案，也不提供让用户照抄的专属配置模板。

## [0.1.0] - 2026-12-10

首个发布版本。

### 新增

- 收录 10 个 Agent Skill（目录位于 `.agents/skills/<skill-name>/SKILL.md`）：
  - `tapd-go` —— 能力路由层，识别意图并转交给目标 skill，不直接调用任何 TAPD 工具
  - `meeting-archive` —— 会议纪要与附件归档到指定项目
  - `project-brief` —— 解读项目现状，输出概览与风险摘要
  - `my-todo` —— 跨项目聚合成员的待办与逾期工作项
  - `workitem-create` —— 标准化创建单条需求、缺陷或任务
  - `iteration-plan` —— 建迭代、批量分配需求、跟踪完成率
  - `timesheet` —— 查询、汇总与录入工时
  - `cross-search` —— 跨需求、缺陷、任务与 Wiki 检索并汇总
  - `doc-sync` —— 本地文件与 TAPD Wiki / 文档双向同步
  - `batch-update` —— 批量变更与数据规整，先预览再确认
- 新增 CI 结构校验：`.github/workflows/ci.yml` + `.github/scripts/validate_skills.py`。
  在 `push` 到 `main` 与所有 `pull_request` 时运行，自动校验
  ① frontmatter 完整、② `name` 与目录名一致、③ `metadata.version` 为 semver、
  ④ `description` 非空、⑤ 二级标题编号集合与顺序（普通 skill 须恰为 `## 0.` ~ `## 5.`；
  路由层 skill `tapd-go` 按仓库约定为例外，须恰为 `## 1.` ~ `## 6.`）、⑥ README 两个语言版本的 skill 表格与实际目录双向一致。
  校验不通过即判定 CI 失败，并在日志中打印不通过的规则、文件与原因。
- 新增本变更日志 `CHANGELOG.md`。

### 变更（破坏性）

统一去掉 skill 目录名的 `tapd-` 前缀，并对路由层 skill 重新命名。历史名称与新名称对照如下：

| 旧名称 | 新名称 |
| --- | --- |
| `tapd-router` | `tapd-go` |
| `tapd-batch-update` | `batch-update` |
| `tapd-doc-sync` | `doc-sync` |
| `tapd-cross-search` | `cross-search` |
| `tapd-timesheet` | `timesheet` |
| `tapd-iteration-plan` | `iteration-plan` |
| `tapd-workitem-create` | `workitem-create` |
| `tapd-my-todo` | `my-todo` |
| `tapd-project-brief` | `project-brief` |
| `tapd-meeting-archive` | `meeting-archive` |

同时，为路由层 skill `tapd-go` 补齐 `metadata.version: "1.0.0"`，与其余 9 个 skill 对齐
（其余 9 个 skill 自各自的首个提交起就已带 `metadata.version: "1.0.0"`）。

### 升级提示

**破坏性变更**：skill 的目录名已经改变，老用户重新安装前请先删除本地残留的旧 `tapd-*` 目录，
否则会与新目录并存，导致路由层或调用时命中旧版本。

推荐做法：

1. 删除旧的 `tapd-*` skill 目录（含 `tapd-router`）。
2. 重新安装：`npx skills add kangmoluli/tapd-kit --skill '*' -a '*' -g -y`
3. 用 `npx skills list` 确认列出的名称已全部为新名称（不含 `tapd-` 前缀，除 `tapd-go` 本身外）。

<!-- 链接引用段 -->
[0.2.0]: https://github.com/kangmoluli/tapd-kit/releases/tag/v0.2.0
[0.1.0]: https://github.com/kangmoluli/tapd-kit/releases/tag/v0.1.0
