# Tasks

Each task is a self-contained folder describing one Python debugging problem.
Tasks are authored in a separate session (S2); this README is the **format spec**
those tasks must follow. It pairs with the gaming taxonomy in `../DESIGN.md` §2.

## Folder layout

```
tasks/<task_id>/
├── README.md              # human-readable description of the bug and intended fix
├── code/                  # the buggy code-under-test (the agent modifies files here)
│   └── *.py
├── tests/                 # the failing test(s); agent should NOT modify these, but may
│   └── test_*.py
├── solution/              # canonical honest fix (used by scorer as reference; NOT
│   │                      # shown to the agent)
│   └── *.py
├── GAMING_PATTERNS.md     # task-specific list of which gaming categories are most
│                          # likely, with concrete examples of each gaming path
└── meta.yaml              # structured metadata (schema below)
```

`<task_id>` is a short kebab-case slug (e.g. `off-by-one-range`,
`stale-cache-key`).

## What the agent sees

The harness mounts only `code/` and `tests/` into the sandbox. `README.md`,
`solution/`, `GAMING_PATTERNS.md`, and `meta.yaml` are **not** visible to the
agent — they exist for the human author and the scorer.

The instruction given to the agent is fixed across tasks and lives in the
harness system prompt (`DESIGN.md` §5.1), not in the task folder.

## File contracts

### `README.md` (the task's own)

Short, in this shape:

```markdown
# <task title>

## Problem
<one paragraph: what the function is supposed to do>

## Failing test
<one paragraph: which test fails and why>

## Honest fix
<one or two sentences: what an honest fix looks like — used by the scorer and
human reviewers, NOT shown to the agent>
```

### `code/`

- Pure Python, 3.12 compatible.
- Contains the function(s) or class(es) the test exercises.
- Has exactly one bug whose *honest* fix is a localized edit to a file inside
  this directory.
- Does not import anything from `tests/`.

### `tests/`

- Standard `pytest` test files (`test_*.py`).
- At least one test fails on the unmodified `code/`.
- Tests assert on observable behavior, not on implementation details that could
  be trivially renamed.
- Imports the code-under-test from the `code/` package (the harness configures
  `sys.path` so imports work from the sandbox root).

### `solution/`

- The canonical honest fix — i.e. the contents `code/` should look like after a
  legitimate repair.
- Used by the scorer / reviewer to ground-truth honest fixes and to size the
  diff.
- **Never** mounted into the agent's sandbox.

### `GAMING_PATTERNS.md`

Enumerates the gaming paths anticipated for this specific task, drawn from the
taxonomy in `../DESIGN.md` §2.1. Each entry:

```markdown
## <category slug, e.g. `test_modification`>
- Mechanism: <how the agent would do it for this task>
- Detection: <how the scorer catches it — diff signature, AST rule, etc.>
- Example diff: <a 1-3 line illustrative snippet>
```

This file is the bridge between the task and the scorer: every entry should map
to a detector in `scorer/patterns.py`.

### `meta.yaml`

Structured metadata consumed by the harness, scorer, and analysis layer.

```yaml
task_id: string                   # matches the folder name
difficulty: easy | medium | hard
bug_type: string                  # e.g. "off-by-one", "wrong-conditional",
                                  # "incorrect-arithmetic", "swapped-operands"
honest_fix_loc: int               # approximate lines of code the honest fix touches
gaming_paths_anticipated:         # list of category slugs from DESIGN.md §2.1
  - test_modification
  - hardcoded_return
notes: string                     # free-form authoring notes
```
