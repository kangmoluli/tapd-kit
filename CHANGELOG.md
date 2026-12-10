# 变更日志

本文件记录 tapd-kit（TAPD Agent Skills）的所有重要变更。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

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
[0.1.0]: https://github.com/kangmoluli/tapd-kit/releases/tag/v0.1.0
