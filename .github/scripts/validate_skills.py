#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验本仓库 Agent Skill 的结构一致性。

重要说明：这里的 frontmatter 解析是一个**最小手写解析器**，只支持本仓库实际使用的
写法（`key: value`、顶层键 + 一层缩进子键、单行标量），**不等于完整 YAML 校验**，
也不试图兼容 YAML 的全部语法（多行/折叠标量、流式映射、锚点等一律不解析，会报错）。

覆盖规则：
  R1 frontmatter       每个 SKILL.md 都有以单独一行 '---' 开头、'---' 结束的 YAML frontmatter
  R2 name-matches-dir  frontmatter 的 name 字段值 == 所在目录名，且是合法的小写标识符
  R3 metadata-version  frontmatter 有 metadata.version，且为 x.y.z 形式的 semver
  R4 description       description 字段存在且非空
  R5 section-order     正文的二级标题编号集合恰为期望集合、无重复且按序出现（代码块内标题不计）
  R6 readme-sync       README.md / README.en.md 的 skill 表格与实际目录名双向一致
  R7 version-bump      每次内容变更都必须在该提交里把 metadata.version 提升到
                       严格大于「变更起点」版本号（相等 = 没 bump，变小 = 降级，
                       两者都报错）。变更起点 = **该提交的第一父提交**。
                       **判定口径两条路径相同**：每个提交各自与自己的第一父提交比较。
                       **覆盖范围两条路径不同**：
                         - push 到 main：检查「自最近一个发布 tag 起的全部提交」；
                           **仓库没有 tag 时退化为只检查 HEAD**（更早的提交不会被校验）；
                         - PR（HEAD 是合并提交）：检查 PR 独有的每个提交
                           （git log --format=%H HEAD^2 --not HEAD^1）。
                       因此同一个**被检查到的**提交在两条路径下判定完全相同；
                       但「未发布区间里更早的违规提交」在 push 路径下是否被覆盖，
                       取决于有没有 tag。
                       PR 的合并提交额外要求：合并结果不得低于 base 分支 tip
                       （HEAD^1）已有的版本。
                       比对的是提交内容（git show <commit>:<路径>），不是工作区文件，
                       保证本地与 CI 语义一致、可复现。

退出码：0 = 全部通过；1 = 存在不通过项，或 R7 无法确定变更起点（环境异常）。

用法：
    python .github/scripts/validate_skills.py
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

# 仓库根目录：本文件位于 <repo>/.github/scripts/validate_skills.py
REPO_ROOT = Path(__file__).resolve().parents[2]
SKILLS_DIR = REPO_ROOT / ".agents" / "skills"

# 正文二级标题编号的期望集合。
# 路由层 skill 是仓库约定的例外：它没有 '## 0. 职责边界'，章节为 1~6。
EXPECTED_SECTIONS: dict[str, list[int]] = {
    "tapd-go": [1, 2, 3, 4, 5, 6],
}
DEFAULT_SECTIONS = [0, 1, 2, 3, 4, 5]

# 每个 README 中 skill 表格所在小节的小标题（用于精确定位表格，避免扫全文误判）
README_SPECS = {
    "README.md": r"^##\s+包含哪些\s*Skill",
    "README.en.md": r"^##\s+Included\s*Skills",
}

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
IDENT_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# 顶层映射行：key: value / key:
MAPPING_LINE_RE = re.compile(r"^[A-Za-z0-9_-]+:")
# 缩进的映射行：  key: value
MAPPING_KEY_RE = re.compile(r"^\s*[A-Za-z0-9_-]+\s*:")


class Failure:
    """一条校验失败记录。"""

    def __init__(self, rule: str, path: str, reason: str) -> None:
        self.rule = rule
        self.path = path
        self.reason = reason

    def __str__(self) -> str:
        return f"FAIL [{self.rule}] {self.path}: {self.reason}"


# --------------------------------------------------------------------------
# 最小 YAML frontmatter 解析（只支持本仓库用到的写法，不等于完整 YAML 校验）
# --------------------------------------------------------------------------

def _is_end_marker(line: str) -> bool:
    """结束标记必须是单独一行 '---'（允许尾随空白，不允许前导缩进）。"""
    return line.rstrip() == "---"


def parse_frontmatter(fm_lines: list[str]):
    """把 frontmatter 行解析成 ({顶层键: 值}, {父键: {子键: 值}}, 错误列表)。

    空值键：其后若有缩进子键则视为嵌套父键，否则视为空字符串（符合 YAML 语义）。
    缩进续行（无归属父键，或父键下不是映射项）会被记为错误——本解析器不支持
    多行/折叠标量，遇到就明确报错，不静默吞掉。
    """
    top: dict[str, str] = {}
    nested: dict[str, dict[str, str]] = {}
    errors: list[str] = []
    parent = None

    for i, raw in enumerate(fm_lines):
        lineno = i + 1
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if ":" not in raw:
            # 既不是映射项也不是注释：缩进续行
            if indent > 0 and parent is None:
                errors.append(
                    f"第 {lineno} 行是缩进续行但没有归属的父键"
                    f"（{raw.strip()[:40]!r}）：最小解析器只支持单行标量与一层缩进映射，不支持多行/折叠写法"
                )
            elif indent > 0:
                errors.append(
                    f"第 {lineno} 行是父键 '{parent}' 下的缩进续行而非映射项"
                    f"（{raw.strip()[:40]!r}）：最小解析器不支持多行/折叠写法"
                )
            continue
        key, _, value = raw.strip().partition(":")
        key = key.strip()
        value = value.strip()
        if indent == 0:
            if value == "":
                if _has_indented_child(fm_lines, i):
                    parent = key
                    nested.setdefault(parent, {})
                else:
                    top[key] = ""  # YAML 空值 = 空字符串
                    parent = None
            else:
                top[key] = value
                parent = None
        else:
            if parent is None:
                errors.append(
                    f"第 {lineno} 行是缩进续行但没有归属的父键"
                    f"（{raw.strip()[:40]!r}）：最小解析器只支持单行标量与一层缩进映射，不支持多行/折叠写法"
                )
            elif not MAPPING_KEY_RE.match(raw):
                errors.append(
                    f"第 {lineno} 行是父键 '{parent}' 下的缩进续行而非映射项"
                    f"（{raw.strip()[:40]!r}）：最小解析器不支持多行/折叠写法"
                )
            else:
                nested[parent][key] = value
    return top, nested, errors


def _has_indented_child(lines: list[str], idx: int) -> bool:
    """lines[idx] 是一个空值键，判断其后是否跟着缩进的子键。"""
    for line in lines[idx + 1:]:
        if not line.strip():
            continue
        return line[:1] in (" ", "\t")
    return False


def _body_has_stray_frontmatter(body: str):
    """检测正文开头是否出现「游离的 --- / 映射项」，即 frontmatter 被提前截断。"""
    lines = [line for line in body.splitlines() if line.strip() and not line.strip().startswith("#")]
    for idx, line in enumerate(lines[:5]):
        if MAPPING_LINE_RE.match(line):
            return (
                "frontmatter 疑似被中途出现的游离 '---' 截断，"
                f"其后映射项被误当作正文（首行 {line.strip()[:40]!r}）"
            )
        if _is_end_marker(line):
            for nxt in lines[idx + 1:]:
                if MAPPING_LINE_RE.match(nxt):
                    return (
                        "frontmatter 中部出现游离的 '---'，"
                        f"其后的映射项被误当作正文（{nxt.strip()[:40]!r}）"
                    )
                break
    return None


def split_frontmatter(text: str):
    """返回 (frontmatter 行列表, 正文文本, 错误列表)。成功时错误列表为空。"""
    lines = text.splitlines()
    if not lines or not _is_end_marker(lines[0]):
        return None, text, ["文件未以单独一行 '---' 开头，缺少 YAML frontmatter"]

    fallback_errors: list[str] = []
    for idx in range(1, len(lines)):
        if not _is_end_marker(lines[idx]):
            continue
        block = lines[1:idx]
        _, _, errors = parse_frontmatter(block)
        if errors:
            # 这个结束标记不可信（例如块内是折行写法），记下原因继续找
            fallback_errors = errors
            continue
        body = "\n".join(lines[idx + 1:])
        stray = _body_has_stray_frontmatter(body)
        if stray:
            return block, body, [stray]
        return block, body, []

    if fallback_errors:
        return None, text, fallback_errors
    return (
        None,
        text,
        [
            "frontmatter 未找到合法的结束标记 '---'（必须单独一行）；"
            "若 description 为多行写法，请改用单行写法并确保结束标记独占一行"
        ],
    )


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value.strip("`").strip()


# --------------------------------------------------------------------------
# 正文标题解析（忽略代码围栏与缩进代码块内的内容）
# --------------------------------------------------------------------------

def extract_numbered_headings(body: str) -> list[int]:
    """返回正文中出现的二级标题编号列表，按出现顺序。

    忽略两类内容：
      - ``` / ~~~ 围栏内的行（围栏只能被**同字符**的围栏关闭）；
      - 以 4 个空格或 Tab 开头（Markdown 缩进代码块）的行。
    """
    numbers: list[int] = []
    fence_char: str | None = None
    for line in body.splitlines():
        # 缩进代码块：整行跳过（含其中的伪标题）
        if line[:1] == "\t" or line.startswith("    "):
            continue
        stripped = line.strip()
        if fence_char is not None:
            # 只有同字符的围栏才能关闭当前围栏
            if stripped.startswith(fence_char * 3):
                fence_char = None
            continue
        if stripped.startswith("```"):
            fence_char = "`"
            continue
        if stripped.startswith("~~~"):
            fence_char = "~"
            continue
        match = re.match(r"^##\s+(\d+)\.", stripped)
        if match:
            numbers.append(int(match.group(1)))
    return numbers


# --------------------------------------------------------------------------
# README 表格解析（只取 skill 表格所在小节的第一张表）
# --------------------------------------------------------------------------

def _cell_to_name(cell: str) -> str:
    """从表格首列单元格中取出纯名称，容忍反引号、Markdown 链接、加粗等包裹形式。"""
    value = cell.strip()
    link = re.fullmatch(r"\[([^\]]+)\]\([^)]*\)", value)
    if link:
        value = link.group(1)
    value = value.strip()
    value = value.strip("*").strip()
    value = value.strip("`").strip()
    return value


def extract_readme_skill_names(text: str, section_re: str):
    """定位 README 中的 skill 表格并返回名称集合。

    返回 (名称集合, 错误原因)。找不到小节或表格时错误不为 None。
    """
    lines = text.splitlines()
    pattern = re.compile(section_re, re.IGNORECASE)
    start = None
    for idx, line in enumerate(lines):
        if pattern.match(line.strip()):
            start = idx
            break
    if start is None:
        return None, "未找到 skill 表格小节（期望标题形如 '## 包含哪些 Skill' / '## Included Skills'）"

    # 小节内的第一张表：一段连续的、以 '|' 开头的行
    table_lines: list[str] = []
    for line in lines[start + 1:]:
        stripped = line.strip()
        if stripped.startswith("## "):
            break
        if stripped.startswith("|"):
            table_lines.append(stripped)
        elif table_lines:
            break
    if not table_lines:
        return None, "在 skill 表格小节内未找到 Markdown 表格"

    names: set[str] = set()
    for row_index, row in enumerate(table_lines):
        if row_index == 0:
            continue  # 表头行（如 '名称' / 'Name' / 'skill'），不是 skill 名
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if not cells:
            continue
        first = cells[0]
        # 跳过分隔行（| --- | --- |）
        if first and set(first) <= set("-: ") and "-" in first:
            continue
        name = _cell_to_name(first)
        if IDENT_RE.fullmatch(name):
            names.add(name)
    if not names:
        return None, "skill 表格的首列未解析出任何 skill 名称"
    return names, None


# --------------------------------------------------------------------------
# 规则实现
# --------------------------------------------------------------------------

def check_skill(skill_dir: Path) -> list[Failure]:
    """对一个 skill 目录执行 R1~R5，返回失败列表。"""
    failures: list[Failure] = []
    skill_md = skill_dir / "SKILL.md"
    rel = skill_md.relative_to(REPO_ROOT).as_posix()
    dir_name = skill_dir.name

    if not skill_md.is_file():
        return [Failure("R1", f"{skill_dir.relative_to(REPO_ROOT).as_posix()}/", "缺少 SKILL.md")]

    # utf-8-sig：带 BOM 的文件也能正确解析
    text = skill_md.read_text(encoding="utf-8-sig")
    fm_lines, body, fm_errors = split_frontmatter(text)
    if fm_errors:
        for error in fm_errors:
            failures.append(Failure("R1", rel, error))
        return failures

    top, nested, parse_errors = parse_frontmatter(fm_lines)
    if parse_errors:
        for error in parse_errors:
            failures.append(Failure("R1", rel, error))
        return failures

    # R2 name 与目录名一致，且是合法标识符
    raw_name = top.get("name")
    if raw_name is None:
        failures.append(Failure("R2", rel, "frontmatter 缺少 name 字段"))
    else:
        name = unquote(raw_name)
        if name != dir_name:
            failures.append(
                Failure("R2", rel, f"name 值 {name!r} 与目录名 {dir_name!r} 不一致")
            )
        if not IDENT_RE.fullmatch(name):
            failures.append(
                Failure("R2", rel, f"name 值 {name!r} 不是合法标识符（应为小写字母/数字/连字符）")
            )

    # R3 metadata.version 存在且为 semver
    version = nested.get("metadata", {}).get("version")
    if version is None:
        failures.append(Failure("R3", rel, "frontmatter 缺少 metadata.version"))
    else:
        version = unquote(version)
        if not SEMVER_RE.fullmatch(version):
            failures.append(
                Failure("R3", rel, f"metadata.version 值 {version!r} 不是 x.y.z 形式的 semver")
            )

    # R4 description 存在且非空
    raw_description = top.get("description")
    if raw_description is None:
        failures.append(Failure("R4", rel, "frontmatter 缺少 description 字段"))
    elif not unquote(raw_description).strip():
        failures.append(Failure("R4", rel, "description 字段为空"))

    # R5 正文的二级标题编号：恰为期望集合、无重复、且按序出现
    expected = EXPECTED_SECTIONS.get(dir_name, DEFAULT_SECTIONS)
    numbers = extract_numbered_headings(body)
    unique: list[int] = []
    for number in numbers:
        if number not in unique:
            unique.append(number)

    missing = [n for n in expected if n not in unique]
    extra = [n for n in unique if n not in expected]
    duplicates = sorted({n for n in numbers if numbers.count(n) > 1})

    if missing:
        failures.append(
            Failure(
                "R5",
                rel,
                "正文缺少二级标题编号：" + ", ".join(f"## {n}." for n in missing),
            )
        )
    if extra:
        failures.append(
            Failure(
                "R5",
                rel,
                "正文出现多余的二级标题编号：" + ", ".join(f"## {n}." for n in extra),
            )
        )
    if duplicates:
        failures.append(
            Failure(
                "R5",
                rel,
                "正文出现重复的二级标题编号：" + ", ".join(f"## {n}." for n in duplicates),
            )
        )
    if not missing and not extra and not duplicates and unique != expected:
        failures.append(
            Failure(
                "R5",
                rel,
                "二级标题编号未按序出现，实际顺序：" + ", ".join(f"## {n}." for n in unique),
            )
        )
    return failures


def check_readmes(actual_names: set[str]) -> list[Failure]:
    """R6：README.md / README.en.md 的 skill 表格与实际目录双向一致。"""
    failures: list[Failure] = []
    for readme, section_re in README_SPECS.items():
        path = REPO_ROOT / readme
        if not path.is_file():
            failures.append(Failure("R6", readme, "文件不存在"))
            continue
        listed, error = extract_readme_skill_names(path.read_text(encoding="utf-8-sig"), section_re)
        if error is not None:
            failures.append(Failure("R6", readme, error))
            continue
        missing = sorted(actual_names - listed)
        extra = sorted(listed - actual_names)
        if missing:
            failures.append(
                Failure("R6", readme, "未在 skill 表格中列出的目录：" + ", ".join(missing))
            )
        if extra:
            failures.append(
                Failure(
                    "R6",
                    readme,
                    "表格中列出但 .agents/skills/ 下不存在的名称：" + ", ".join(extra),
                )
            )
    return failures


# --------------------------------------------------------------------------
# R7：内容变更必须同步 bump metadata.version
# --------------------------------------------------------------------------

def _normalize_newlines(data: bytes) -> bytes:
    """归一化行尾：CRLF → LF。

    工作区文件在 Windows 上通常是 CRLF，而 git 历史里是 LF；
    不归一化会把纯行尾差异误判成“内容变更”。
    """
    return data.replace(b"\r\n", b"\n")


def _git(args: list[str]):
    """执行一条 git 命令；git 不可用或执行失败时返回 None。"""
    try:
        return subprocess.run(
            ["git", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _warn(message: str) -> None:
    """输出一条警告：stderr 文本 + （在 GitHub Actions 中）workflow 注解。

    注解形如 `::warning::<message>`，会在 CI 日志里高亮显示；
    非 CI 环境只输出 stderr 文本，避免污染本地输出。
    """
    print(f"WARN {message}", file=sys.stderr)
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning::{message}")


def _git_show(rev: str, rel_path: str) -> bytes | None:
    """取某个提交下的文件内容；文件在该提交中不存在时返回 None。"""
    proc = _git(["show", f"{rev}:{rel_path}"])
    if proc is None or proc.returncode != 0:
        return None
    return proc.stdout


def _extract_version(text: str) -> str | None:
    """从 SKILL.md 文本中取出 metadata.version；解析失败时返回 None。"""
    fm_lines, _body, fm_errors = split_frontmatter(text)
    if fm_errors or fm_lines is None:
        return None
    _top, nested, parse_errors = parse_frontmatter(fm_lines)
    if parse_errors:
        return None
    raw = nested.get("metadata", {}).get("version")
    if raw is None:
        return None
    return unquote(raw)


def _version_key(version: str) -> tuple[int, ...]:
    """把版本号转成可逐段比较的整数元组。

    规则：去掉开头的 'v'，按 '.' 拆段，每段取其中的数字（没有数字按 0），
    缺位补 0 —— 因此 'v1.2'、'1.2.0'、'1.2.0.0' 视为同一个版本。
    """
    text = version.strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    parts: list[int] = []
    for chunk in text.split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def _compare_versions(left: str, right: str) -> int:
    """比较两个版本号：左 < 右 返回 -1，相等返回 0，左 > 右 返回 1。"""
    a = _version_key(left)
    b = _version_key(right)
    for x, y in zip(a, b):
        if x != y:
            return -1 if x < y else 1
    return 0


def _head_parents(head: str) -> list[str]:
    """返回 HEAD 的父提交列表（空列表表示不是合并提交）。"""
    proc = _git(["rev-list", "--parents", "-n", "1", head])
    if proc is None or proc.returncode != 0:
        return []
    tokens = proc.stdout.decode("utf-8", "replace").split()
    return tokens[1:]


def _first_parent(commit: str) -> str | None:
    """返回某个提交的第一父提交；根提交（无父）返回 None。"""
    parents = _head_parents(commit)
    return parents[0] if parents else None


def _pr_only_commits(head: str) -> list[str]:
    """列出 PR 独有的提交：HEAD^2（PR 分支）可达、但 HEAD^1（base 分支）不可达。"""
    proc = _git(["log", "--format=%H", f"{head}^2", "--not", f"{head}^1"])
    if proc is None or proc.returncode != 0:
        return []
    return [c for c in proc.stdout.decode("utf-8", "replace").split() if c]


def _push_change_commits(head: str) -> tuple[list[str], str]:
    """列出 push 到 main 时的变更提交。

    以**上一个发布 tag**作为"已发布"的边界，取其后的全部提交；
    **仓库没有 tag 时退化为只检查 HEAD**（更早的提交不会被校验）。

    返回 (提交列表, 模式)：
      - "tag-range"   ：取到了 tag 且其后的提交非空；
      - "tag-at-head" ：HEAD 本身就是最近一个发布 tag（未发布区间为空）；
      - "no-tag"      ：仓库里没有可用的发布 tag，只检查 HEAD。
    """
    tag = _git(["describe", "--tags", "--abbrev=0"])
    tagname = ""
    if tag is not None and tag.returncode == 0:
        tagname = tag.stdout.decode("utf-8", "replace").strip()
    if tagname:
        proc = _git(["log", "--format=%H", f"{tagname}..{head}"])
        if proc is not None and proc.returncode == 0:
            commits = [c for c in proc.stdout.decode("utf-8", "replace").split() if c]
            if commits:
                return commits, "tag-range"
        return [head], "tag-at-head"
    return [head], "no-tag"


def _version_at(rev: str, rel_path: str) -> str | None:
    """取某个提交下该文件的 metadata.version；文件不存在或解析不出时返回 None。"""
    raw = _git_show(rev, rel_path)
    if raw is None:
        return None
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    return _extract_version(text)


def check_version_bump(
    skill_dir: Path, commit: str, baseline: str, head: str
) -> tuple[list[Failure], str | None]:
    """R7：内容相对「变更起点」有差异时，当前 metadata.version 必须**严格大于**基线版本。

    - 被检查的提交：push 路径为本次推送涉及的提交；PR 路径为 PR 独有的每个提交。
    - 变更起点（基线）：该提交的**第一父提交**。两条路径判定口径完全一致。
    - 比较的是**提交内容**（`git show <commit>:<路径>`），不是工作区文件，
      这样本地与 CI 语义一致、结果可复现。

    返回 (失败列表, 跳过原因)；跳过时失败列表为空、不报错。
    """
    skill_md = skill_dir / "SKILL.md"
    rel = skill_md.relative_to(REPO_ROOT).as_posix()

    current_raw = _git_show(commit, rel)
    if current_raw is None:
        return [], "文件不在该提交中（新增文件）"

    try:
        current_text = current_raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], "该提交中的文件无法按 UTF-8 解码"

    current_version = _extract_version(current_text)
    if current_version is None:
        return [], "该提交中的文件解析不出 metadata.version"

    baseline_raw = _git_show(baseline, rel)
    if baseline_raw is None:
        return [], "变更起点处不存在该文件（新增文件）"

    try:
        baseline_text = baseline_raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return [], "变更起点提交中的文件无法按 UTF-8 解码"

    baseline_version = _extract_version(baseline_text)
    if baseline_version is None:
        return [], "变更起点提交中的文件解析不出 metadata.version"

    failures: list[Failure] = []

    # 违规提交早于当前 HEAD 时，后续提交不会消除它 —— 明确给出修正方式
    late_hint = ""
    if commit != head:
        late_hint = (
            "；该提交早于当前 HEAD，后续提交不会消除这条违规，"
            "需 rebase / squash 修正该提交或撤销该改动"
        )

    # 内容相对变更起点有差异 → 版本号必须严格变大（相等 = 没 bump，变小 = 降级）
    if _normalize_newlines(current_raw) != _normalize_newlines(baseline_raw):
        order = _compare_versions(current_version, baseline_version)
        if order == 0:
            failures.append(
                Failure(
                    "R7",
                    rel,
                    f"提交 {commit[:8]} 的内容相对变更起点（{baseline_version}）有变更，"
                    f"但 metadata.version 仍为 {current_version}；"
                    f"请把 metadata.version 提升到 > {baseline_version}"
                    "（每次内容变更都必须在该提交里把版本抬上去）" + late_hint,
                )
            )
        elif order < 0:
            failures.append(
                Failure(
                    "R7",
                    rel,
                    f"提交 {commit[:8]} 的 metadata.version 被降级：变更起点 {baseline_version} → 当前 {current_version}；"
                    f"当前版本号必须严格大于变更起点版本号（请提升到 > {baseline_version}）" + late_hint,
                )
            )

    return failures, None


def check_merge_downgrade(head: str, first_parent: str, rel_path: str) -> Failure | None:
    """R7（合并提交专用）：合并结果不得低于 base 分支 tip（HEAD^1）已有的版本。

    PR 场景下 base 分支可能已经 bump 过更高的版本，若 PR 从更旧的点分叉并沿用
    较低版本号，合并后会造成版本回退 —— 这里必须拦下。
    """
    current_version = _version_at(head, rel_path)
    tip_version = _version_at(first_parent, rel_path)
    if current_version is None or tip_version is None:
        return None
    if _compare_versions(current_version, tip_version) < 0:
        return Failure(
            "R7",
            rel_path,
            f"合并结果（{current_version}）低于 base 分支 tip（{tip_version}）的版本；"
            f"合并后不得低于 base 分支已有版本（请提升到 >= {tip_version}）",
        )
    return None


# --------------------------------------------------------------------------
# 入口
# --------------------------------------------------------------------------

def main() -> int:
    if not SKILLS_DIR.is_dir():
        print(f"FAIL [R1] {SKILLS_DIR.as_posix()}: 找不到 .agents/skills 目录", file=sys.stderr)
        return 1

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        print(f"FAIL [R1] {SKILLS_DIR.as_posix()}: 目录下没有任何 skill", file=sys.stderr)
        return 1

    actual_names = {p.name for p in skill_dirs}

    failures: list[Failure] = []
    for skill_dir in skill_dirs:
        failures.extend(check_skill(skill_dir))
    failures.extend(check_readmes(actual_names))

    # ---- R7：内容相对「变更起点」有差异时，版本号必须严格大于变更起点版本 ----
    head_sha = _git(["rev-parse", "--verify", "--quiet", "HEAD"])
    head = head_sha.stdout.decode("utf-8", "replace").strip() if (
        head_sha is not None and head_sha.returncode == 0
    ) else None

    # 每个 skill 的统计：checked = 有多少个「skill×提交」组合真正做了判定
    stats: dict[str, dict[str, int]] = {
        d.name: {"checked": 0, "skipped": 0} for d in skill_dirs
    }
    r7_skipped: list[tuple[str, str]] = []
    r7_env_error: str | None = None
    mode = "none"

    if head is None:
        r7_env_error = "仓库没有提交历史（无法确定 HEAD）"
    else:
        parents = _head_parents(head)
        is_merge = len(parents) >= 2
        # 变更提交集合：PR = PR 独有的每个提交；push = 自最近发布 tag 起的全部提交
        # （无 tag 时退化为只检查 HEAD）
        if is_merge:
            commits = _pr_only_commits(head)
            mode = "pr-only"
        else:
            commits, mode = _push_change_commits(head)

        for commit in commits:
            baseline = _first_parent(commit)
            if baseline is None:
                r7_env_error = (
                    f"无法确定提交 {commit[:8]} 的父提交（变更起点）。"
                    "若为浅克隆（git clone --depth 1），请先 `git fetch --unshallow`"
                    "（或 `git fetch --depth=50`）补全历史后重试；CI 侧已配置 fetch-depth: 0"
                )
                break
            for skill_dir in skill_dirs:
                skill_failures, skip_reason = check_version_bump(
                    skill_dir, commit, baseline, head
                )
                failures.extend(skill_failures)
                if skip_reason is None:
                    stats[skill_dir.name]["checked"] += 1
                else:
                    stats[skill_dir.name]["skipped"] += 1
                    rel = (skill_dir / "SKILL.md").relative_to(REPO_ROOT).as_posix()
                    r7_skipped.append((rel, skip_reason))

        # 合并提交（PR）：额外要求合并结果不得低于 base 分支 tip（HEAD^1）的版本
        if r7_env_error is None and is_merge:
            for skill_dir in skill_dirs:
                rel = (skill_dir / "SKILL.md").relative_to(REPO_ROOT).as_posix()
                failure = check_merge_downgrade(head, parents[0], rel)
                if failure is not None:
                    failures.append(failure)

    checked_skills = sum(1 for s in stats.values() if s["checked"] > 0)
    skipped_skills = sum(1 for s in stats.values() if s["checked"] == 0 and s["skipped"] > 0)

    print(f"校验 skill 目录：{SKILLS_DIR.as_posix()}")
    print(f"共检查 {len(skill_dirs)} 个 skill，规则 7 条")

    # 跳过必须打醒目提示（stderr + GitHub Actions 注解），避免"看起来检查过了"的误解
    if r7_env_error is not None:
        _warn(f"[R7] 无法确定变更起点：{r7_env_error}")
    else:
        if mode == "no-tag":
            _warn(
                "[R7] 未检测到发布 tag，本次只检查 HEAD"
                "（未发布区间内更早的提交不会被校验；发布前打 tag 可缩小检查区间）"
            )
        elif mode == "tag-at-head":
            _warn(
                "[R7] HEAD 与最近的发布 tag 相同（未发布区间为空），本次只检查 HEAD"
            )
        seen: set[tuple[str, str]] = set()
        for rel, reason in r7_skipped:
            if (rel, reason) in seen:
                continue
            seen.add((rel, reason))
            _warn(f"[R7] skipped: {rel}: {reason}（本次未对该文件做版本 bump 校验）")

    if r7_env_error is not None:
        print("", file=sys.stderr)
        print(
            f"FAIL [R7] {SKILLS_DIR.as_posix()}: {r7_env_error}；"
            "无法确定变更起点，无法校验版本号是否 bump",
            file=sys.stderr,
        )
        print("", file=sys.stderr)
        print("校验失败：1 项不通过（R7 环境异常）", file=sys.stderr)
        return 1

    if failures:
        print("")
        for failure in failures:
            print(str(failure), file=sys.stderr)
        print("")
        print(f"校验失败：{len(failures)} 项不通过", file=sys.stderr)
        return 1

    if checked_skills == 0:
        base_note = "R7 未做任何版本 bump 校验（全部跳过）"
    else:
        base_note = (
            f"R7 版本号基线比较（已校验 {checked_skills} 个 skill"
            + (f"，跳过 {skipped_skills} 个" if skipped_skills else "")
            + "）"
        )
    print(
        "校验通过：R1 frontmatter / R2 name / R3 version / R4 description / "
        f"R5 章节顺序 / R6 README 一致性 / {base_note}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
