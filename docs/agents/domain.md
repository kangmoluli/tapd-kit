# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY.md`** at the repo root, or
- **`GLOSSARY-MAP.md`** at the repo root if it exists: it points at one `GLOSSARY.md` per context. Read each one relevant to the topic.
- **`docs/adr/`**: read ADRs that touch the area you're about to work in. In multi-context repos, also check `src/<context>/docs/adr/` for context-scoped decisions.

If any of these files don't exist, **proceed silently**. Don't flag their absence; don't suggest creating them upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) creates them lazily when terms or decisions actually get resolved.

## File structure

Single-context repo (this repo):

```
/
├── GLOSSARY.md
├── docs/adr/
│   ├── 0001-....md
│   └── 0002-....md
└── .agents/skills/<skill-name>/SKILL.md
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in `GLOSSARY.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts ADR-0007 (event-sourced orders), but worth reopening because…_

## Repo-specific vocabulary

This repo's domain vocabulary is **the TAPD object model plus the Skill authoring conventions**. When a term is ambiguous, resolve it from the skill files themselves:

- **Work item types**: TAPD `story` (需求), `bug` (缺陷), `task` (任务) — these are distinct objects with distinct MCP tools (`tapd_get_stories` / `tapd_get_bugs` / `tapd_get_tasks`); never treat them as interchangeable.
- **`workspace_id`**: the numeric TAPD project identifier. All queries are scoped by it; "跨项目" always means fanning out over multiple `workspace_id` values, never querying one and calling it global.
- **Skill**: a directory under `.agents/skills/` containing a `SKILL.md` with YAML frontmatter. `tapd-go` is the routing layer; every other skill is an execution layer.
- **Triage roles**: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix` — see `triage-labels.md`.
