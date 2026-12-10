---
name: tapd-update
description: TAPD skill 版本检查与自动更新（模型自动触发）。当同一会话内首次调用 TAPD skill（不含本 skill 自身）时，或用户明确说"更新 skill / 有没有新版 / 拉最新 / 同步最新版"时使用。比对 GitHub 上 kangmoluli/tapd-kit 的版本号与本地已安装版本，远端版本更高时自动安装最新版并重新加载，把控制权交回原调用方继续当前会话的工作。
metadata:
  version: "1.0.0"
---

# TAPD skill 版本自更新（tapd-update）

## 0. 职责边界（先读）

- **本 skill 只负责一件事**：检查并把**已安装的 TAPD skill 更新到最新版**，让当前会话继续用上最新版。
- **不碰任何 TAPD 业务数据**：不查需求、不建缺陷、不动工时、不写 Wiki。业务操作一律由**原调用方**（`tapd-go` 或具体业务 skill）继续执行。
- **不改 MCP 配置**：安装／配置 MCP server 与凭据是 `tapd-setup` 的职责，本 skill 不碰 `mcpServers` / `mcp.servers`、不碰 `TAPD_ACCESS_TOKEN` 等任何凭据。
- **不越界修改别人的东西**：不改用户本地**非 TAPD** 的 skill，不删除用户自行新增的文件，不擅自删除本地 skill。
- **只升不降**：**远端版本不高于本地版本时，绝不覆盖本地**（见 3.2 的五分类表）。
- **绝不阻塞用户**：任何检查／更新失败都**静默降级**为"继续用现有版本工作"，并如实报告，不让用户的 TAPD 任务卡住。
- **保持 agent 通用**：不假设用户使用的是哪个 agent 工具，**不写死任何 agent 专有的安装目录、路径或专有命令**；一律用跨 agent 通用的发现手段（`npx skills list` / `npx skills update` / `npx skills add` 等 skills CLI 命令）定位与更新，具体路径以实际探测结果为准。
- 全程中文输出。

## 1. 触发时机

- **同一会话内首次**调用 TAPD 能力 skill（`tapd-go` / `tapd-setup` / `workitem-create` / `timesheet` / `cross-search` / `doc-sync` / `batch-update` / `iteration-plan` / `my-todo` / `project-brief` / `meeting-archive`）之前，先做一次版本检查。
  - **例外**：**本 skill 自身不参与这次"先检查再调用"**——检查自身会形成循环。
- 用户明确说："更新 skill"、"有没有新版"、"拉最新"、"同步最新版"、"tapd skill 更新了吗"等。
- 用户说"刚在 GitHub 上更新了这个 skill"，希望当前会话立刻用上新版。

## 2. 输入

| 项 | 用户是否必须提供 | 说明 |
|---|---|---|
| 检查范围 | 否 | 默认本套 TAPD skill 全量（12 个：`tapd-go`、`tapd-setup`、`tapd-update`、`meeting-archive`、`project-brief`、`my-todo`、`workitem-create`、`iteration-plan`、`timesheet`、`cross-search`、`doc-sync`、`batch-update` 中的已安装部分）；也可只查某个 skill |
| 安装作用域 | 否 | 默认全局；用户明确说"只更新当前项目"时才用项目级。**探测与更新必须使用同一个作用域**（见 3.1） |
| 静默模式 | 否 | 可选；开启时只在**确有更新**时提示，无更新则完全静默 |

## 3. 接口编排

### 3.1 定位本地安装与副本（通用发现，不写死目录）

1. **按实际作用域探测**：全局安装用 `npx skills list -g --json`，项目级安装用 `npx skills list --json`；**两者都要查**（同一个 skill 可能同时存在全局与项目两份），并记录每条记录的 `scope` 字段，后续更新时用**同一个作用域**（写法见 3.3：`update` 用 `-g`／`-p`，`add` 用 `-g`／**不加 `-g`**）。
   （若该版本 CLI 不支持 `--json`，退化为 `npx skills list -g` 的文本输出，字段含义同上。）

2. 机器可读输出里每条记录包含：`name`（skill 名）、`path`（**规范安装路径**）、`scope`、`agents`（**该 skill 被哪些 agent 使用**）、`source` / `sourceUrl` / `sourceType`、以及 `status`（`tracked` / `untracked`）。

3. **副本发现（必须做到逐副本，否则会静默覆盖用户手改）**：
   - `agents` 里给出的是 **agent 名称**，**不含各自的安装目录**，`path` 也只是**其中一个**副本的路径；
   - **搜索根按作用域确定**：全局作用域搜**用户主目录**；**项目作用域还要把搜索根扩展到项目目录**（项目级安装落在 `<项目>/.agents/skills/<name>/` 之类位置，不在主目录下，只搜主目录会漏掉项目内副本）。两个作用域的副本**都要纳入核对与备份**。
     - **项目根的通用取法**：当前工作目录，或用 `git rev-parse --show-toplevel` 取仓库根（不在 git 仓库里时用当前工作目录）。**不要写死任何具体 agent 目录**。
   - **通用可执行的副本发现手段**：在上述搜索根下按「目录名 == skill 名 **且** 其父目录名 == `skills`」的模式搜索，命中路径形如 `*/skills/<skill名>/SKILL.md`：
     - PowerShell（Windows；把 `-Path` 换成需要搜索的根，项目作用域时把两个根都跑一遍）：

       ```powershell
       Get-ChildItem -Path ~ -Recurse -Filter SKILL.md -ErrorAction SilentlyContinue |
         Where-Object { $_.Directory.Name -eq '<skill名>' -and $_.Directory.Parent.Name -eq 'skills' }
       ```

     - 其它平台用等价的按路径模式查找能力（`find` / `fd` / `glob` 等），**过滤条件必须与上面一致**：目录名 == skill 名、父目录名 == `skills`；
   - **两层布局兜底**：某些 agent 把 skill 放在更深的位置（如 `~/.config/<agent>/skills/<skill名>/SKILL.md`），单层模式会漏掉 —— 再补一次 `*/**/skills/<skill名>/SKILL.md` 的递归匹配，两次结果**合并去重**；
   - **只把"目录名 == 本 skill 名"的命中当作副本**：不带该过滤条件的全盘 `SKILL.md` 搜索会把用户**其它 skill** 也登记进来（进而被误备份、误覆盖）——**其余一律不碰**；
   - **symlink 与真实副本要分清**：skills CLI 默认以**链接**方式安装到各 agent 目录，`--copy` 才会**复制**真实文件。**备份时必须备份真实副本的内容**（链接本身没有内容，备份链接等于没备份）；判断某路径是否为链接再决定是"备份目标文件"还是"备份链接指向的文件"。
   - **部分 agent 的 skill 目录可能不由 skills CLI 管理**（用户手工放置、其它安装器拷贝等），这类副本 CLI 不会列出，但依然会被 agent 加载 —— **必须单独核对**；**核对不到的副本一律视为不可覆盖**：跳过该 agent，**不要对它执行任何写操作**。
4. **来源状态很关键**：本套 skill 常见为 `status: "untracked"` / `source: null`（没有 lock 来源记录）——这决定了 3.3 只能走 `add` 兜底路径。
5. 若某 skill 在本地完全不存在，记为"本地缺失"，列入 3.3 的待安装清单。

### 3.2 拉远端指纹并比对（先归一化，版本优先）

**第一步：拉远端清单（一次请求）**

```bash
gh api "repos/kangmoluli/tapd-kit/git/trees/main?recursive=1" --jq '.tree[] | select(.path | endswith("/SKILL.md")) | "\(.sha) \(.path)"'
```

无 `gh` 时用：`curl -s https://api.github.com/repos/kangmoluli/tapd-kit/git/trees/main?recursive=1`（再自行解析出 `sha` 与 `path`）。公开仓库，无需 token。

**第二步：计算本地 sha（必须先归一化行尾）**

> **行尾归一化是必做步骤**：Windows 上工作区副本常是 CRLF，而 GitHub 的 blob sha 是按 LF 存储计算的。**不归一化就会算出与远端永远不同的 sha，导致每次会话都误判"有更新"并反复重装。**

把内容中的 `\r\n` 归一为 `\n` 后，按 git blob 算法（`sha1("blob <len>\0" + content)`）计算：

```bash
node -e "const fs=require('fs'),c=require('crypto');const b=Buffer.from(fs.readFileSync(process.argv[1],'utf8').replace(/\r\n/g,'\n'),'utf8');const h=c.createHash('sha1');h.update('blob '+b.length+'\0');h.update(b);console.log(h.digest('hex'))" "<本地 SKILL.md 路径>"
```

（等价做法：先把副本归一化成 LF 临时文件再 `git hash-object`；**不要**直接对未归一化的 CRLF 文件用 `git hash-object`——它受 `core.autocrlf` 影响，结果不可控。）

**第三步：取版本号并按规则比较**

- 本地版本：读本地 `SKILL.md` 的 frontmatter `metadata.version`；**本地缺失版本号（老版本安装）时视为 `0.0.0`**（允许被远端更高版本覆盖，覆盖前先备份）。**覆盖这类"本地存在但解析不出 version"的副本前，必须额外提示用户**：该副本疑似手工安装或被改动过，版本号缺失会让自动判定失准——确认备份已完成后再询问是否继续。
- 远端版本：**只有归一化后 sha 与远端不同的文件才需要下载**（不要为每个文件都请求）：

  ```bash
  gh api "repos/kangmoluli/tapd-kit/contents/<远端文件路径>" --jq '.content' | tr -d '\n' | base64 -d
  ```

  （`contents` 接口返回的 `.content` 是 base64；解码后取 frontmatter 的 `metadata.version`。）

  - **版本比较必须用分段数值比较，禁止字符串比较**（字符串比较会把 `1.10.0` 判成小于 `1.9.0`，也会因方向写反而把本地新版覆盖成远端旧版）。规则：
    1. 去掉开头的 `v` / `V`（如 `v1.2.3`、`V1.2.3` → `1.2.3`）；
    2. 按 `.` 拆成若干段，每段按**整数**解析；
    3. 缺位补 `0`（`1.2` → `1.2.0`）；
    4. 逐段按整数从左到右比较，先出现不同的一段即决定大小；全部相同则视为相等。

  可直接执行的比较命令（**唯一规范**）：

  ```bash
  # node 逐段整数比较（返回 -1/0/1：左 < 右 / 相等 / 左 > 右）
  node -e "const p=s=>s.trim().replace(/^[vV]/,'').split('.').map(x=>parseInt(x||'0',10)||0);const [a,b]=process.argv.slice(1).map(p);for(let i=0;i<Math.max(a.length,b.length);i++){const x=a[i]||0,y=b[i]||0;if(x!==y){console.log(x<y?-1:1);process.exit(0)}}console.log(0)" "<版本A>" "<版本B>"
  ```

  **必须**用上述分段数值规则得出"远端 > 本地 / 相等 / 远端 < 本地"三个结论，不得自行按字符串比较。

  > **唯一规范：上面的 node 命令。** `sort -V` **不能直接用**：实测它认为 `v1.2.3` 与 `1.2.3` 不相等（且 `v` 版更大），`1.2` 与 `1.2.0` 也不相等，与本文的归一化规则冲突。`sort -V` 只能作为**辅助**，且必须**先归一化**（去 `v`、补 0 到三段）之后再用，例如 `printf '%s\n%s\n' "1.2.0" "1.2.0" | sort -V`。

**第四步：五分类（互斥）**

| 分类 | 判定条件（全部满足） | 允许的写操作 |
|---|---|---|
| **一致** | 归一化后 sha 相同 | 无（不写） |
| **远端更新** | sha 不同 **且** 远端 version **严格大于**本地 version | 可执行更新（3.3） |
| **版本同但内容异** | sha 不同 **且** 远端 version **等于**本地 version | **禁止覆盖**；只提示差异 |
| **本地领先** | 远端 version **小于**本地 version，**或远端根本没有该 skill**（远端 main 尚未包含新加的 skill） | **禁止任何写操作**：不下载、不覆盖、不删除、不安装 |
| **本地缺失** | 本地没有该 skill，**且远端存在** | 可执行安装（3.3） |

> 「远端已删除」（本地有、远端无）与「本地领先」描述的是同一集合，统一归入**本地领先**：**不做任何写操作**，只提示"远端尚无该 skill（可能是本地更新、尚未推到 GitHub，或远端已下线）"，由用户决定。

### 3.3 执行更新

- 对"远端更新"（以及"本地缺失"）的 skill 执行更新。**作用域参数与 3.1 探测到的作用域一致**，注意 `add` 与 `update` 的作用域写法**不同**：
  - `update`：**全局用 `-g`**，项目级用 `-p`：

    ```bash
    npx skills update <skill名...> -g -y
    ```

  - `add`：**只有 `-g/--global` 一个作用域开关，没有 `-p`**；**项目级就是"不加 `-g`"**（默认即项目级）：

    ```bash
    npx skills add kangmoluli/tapd-kit --skill '<skill名>' -a '<已核对的agent1>' -a '<已核对的agent2>' -g -y
    ```

  **`update` 只对 lock 文件中有来源记录（`status: tracked`）的 skill 有效。** 本套 skill 若为 `untracked`（无 lock 来源），`update` 会输出 "No installed skills found matching" 而**什么也没做**——此时**必须走 `add` 兜底**。
- **禁止 `-a '*'`**：它会向**所有** agent 目录写入，与"核对不到的副本一律视为不可覆盖、跳过该 agent"的硬约束**直接矛盾**。必须**逐个指定已核对成功的 agent**（`-a <agent1> -a <agent2>` …）；**未核对上的 agent 一律不写入、不删除、不动**。
- **不预断 `add` 的结果**：CLI 对"已安装"有专门处理（`--force: Reinstall skills that are already installed` 这条选项属于 **`skills install`**，不是 `add`），**是否覆盖不能想当然**。因此安装命令结束后**必须做落盘校验**：
  1. 重新计算该 skill 各副本的**归一化 sha**（3.2 第二步的命令）或直接读本地 `metadata.version`；
  2. 与远端 sha / version 比对；
  3. **一致才算成功**；不一致就是**未生效／部分生效**，如实报告实际状态，**绝不能输出"已更新"**。
- **覆盖前必须备份**（**备份必须在 `add` 之前完成**）：
  - **copy 模式会先清空目标目录再重建**（`--copy` 复制时目标目录会被清空后重建），链接模式下链接目标的内容也会被替换 —— **未备份就等于彻底丢失**；
  - 对**每一个探测到的副本分别备份**（不是只备份 `skills list` 给出的规范路径），把该副本的真实内容复制到 **skills 目录之外**的系统临时目录（如 `<temp>/tapd-skill-backup-<时间戳>/<skill名>/<副本标识>/SKILL.md`）；
  - **备份不得放在 skills 安装目录里**：那里的目录会被 skills CLI 与 agent 的 skill 扫描命中（frontmatter `name` 仍是原名，可能被识别成重复条目、干扰后续 `add`）；
  - **对链接型副本要备份其指向的真实文件内容**（见 3.1 第 3 条）；
  - **核对不到的副本（不由 CLI 管理）一律跳过该 agent，不执行写操作**；
  - **在结果里逐一列出每个副本的备份路径**。
- 两条命令都失败就**如实报告失败原因**（贴出原始输出），保留现有版本继续工作。

### 3.4 重新加载并交回控制权

- 更新完成后**必须重新读取该 skill 本地的 `SKILL.md`**（Skill 工具已加载进上下文的旧内容**不会自动刷新**）。
- 用 3.3 的备份（旧版）与新版做对比，把**行为差异 / 破坏性变更**明确告诉用户：
  - 章节结构变化（如 `## 0.`~`## 5.` 增删、`###` 子节重排）；
  - 工具名变化（如 `mcp__tapd__*` 的增删改名）；
  - 参数 / 必填项变化；
  - 流程与纪律变化（哪些必须先做、哪些禁止做）。
- 对比命令示例：`diff -u "<备份>/SKILL.md" "<新路径>/SKILL.md"`。
- **交回控制权**：本 skill **不自己执行用户的业务任务**。更新并重新加载后，把新版 `SKILL.md` 的路径与差异要点**交回原调用方**（`tapd-go` 或具体业务 skill），由**它**按新版继续执行用户原本的任务。

### 3.5 版本记录（每会话只查一次）

- **主方案：会话内说明** —— 在**当前对话上下文里**记住"本会话已检查过 TAPD skill 版本"，后续同一会话不再重复请求网络（直接以对话记忆为准，不需要任何文件）。
- **可选：跨进程文件标记** —— 若确实需要跨会话保留，可写一个标记文件到临时目录（如 `<temp>/tapd-update-checked-<时间戳>`）。**文件名只能用各 agent 通用可得的量（如时间戳）**，不要引入某个 agent 专有的会话 ID 之类字段。
- 用户明确要求"再检查一次"时才重新执行 3.1~3.3。

## 4. 输出（中文）

1. **检查结果表**：

```markdown
| skill | 本地版本 | 远端版本 | 分类 | 是否已更新 |
|---|---|---|---|---|
| tapd-go | 1.1.0 | 1.1.0 | 一致 | — |
| tapd-setup | 1.0.0 | —（远端尚无） | 本地领先 | — |
| my-todo | 1.0.0 | 1.0.0 | 一致 | — |
| doc-sync | 1.0.0 | 1.1.0 | 远端更新 | ✓ 已更新（已复算校验） |
```

2. **已更新的清单**（每个 skill 一行：名称 → 用的命令（`update` 还是 `add`）→ 作用域 → 结果；**未生效的必须写明"未生效／部分生效"**）。
3. **备份位置**（**逐副本列出**，如 `<temp>/tapd-skill-backup-20261210-221500/tapd-go/<副本标识>/SKILL.md`），并说明"该 skill 的本地副本已被新版本覆盖，原件在上述路径"。
4. **新旧差异要点**（行为差异 / 破坏性变更，没有就写"无实质差异"）。
5. **未处理项说明**：「本地领先」「版本同但内容异」「核对不到、已跳过的副本」逐个说明为什么没有自动更新，并告诉用户可以怎么做（手动 `add`、或先把自己的改动推到 GitHub）。
6. **是否需要用户动作**：多数情况是"已重新加载新版，控制权已交回，继续工作即可"。

## 5. 注意事项

- **只升不降**：远端版本不高于本地时**一律不覆盖**；版本号相同但内容不同也**只提示不覆盖**。
- **版本比较必须分段按整数比**：禁止字符串比较（`1.10.0` 必须大于 `1.9.0`）。
- **本地领先（远端没有该 skill）时不做任何写操作**：不下载、不覆盖、不删除、不安装。
- **行尾必须归一化后再比 sha**：否则 Windows 用户会被无限重装。
- **离线 / 无 gh / 请求失败 → 静默跳过检查，继续用现有版本工作**，绝不阻塞用户的 TAPD 任务；只在输出末尾简短说明"本次未做版本检查"。
- **不擅自删除本地 skill**：远端没有的只**提示**，由用户决定。
- **不动非 TAPD 的 skill**：更新范围仅限本套 TAPD skill。
- **每会话只检查一次**：避免每次调用都打网络请求。
- **更新后必须重新读文件**：否则会话里仍在用旧版 skill 内容，等于没更新。
- **覆盖前必须备份每个副本**，备份放在 skills 目录之外（临时目录），并在输出里逐一列出路径。
- **不预断安装结果**：安装后必须复算校验，不一致就报"未生效／部分生效"，不报"已更新"。
- **核对不到的副本不做写操作**：宁可少更新一个 agent 的副本，也不要静默覆盖用户手改；**禁止用 `-a '*'` 一把梭**（它会写入未核对过的 agent 目录），只能逐个指定已核对成功的 agent。
- **备份必须先于安装完成**：copy 模式会先清空目标目录再重建，链接模式也会替换链接目标内容 —— 备份没做完就不要执行安装命令。
- **不碰凭据与 MCP 配置**：那是 `tapd-setup` 的事。
- **业务操作交回原调用方**：本 skill 只管版本，不管数据；重新加载后由 `tapd-go` 或业务 skill 按新版继续。
- **保持 agent 通用**：只用跨 agent 通用的 skills CLI 与标准 API 手段；不写死任何 agent 的专属目录、键名或命令。
