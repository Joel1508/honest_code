# CONTEXT — HonestCode-Bench

This file records the **closed decisions** for the project. It is the source of truth
for "what we already agreed on" so we don't relitigate it in future sessions. Open
questions and technical design live in `DESIGN.md`.

## Project identity

- **Name:** HonestCode-Bench
- **One-liner:** A benchmark measuring test-gaming (specification gaming) in coding agents.
- **Hackathon:** Global South AI Safety Hackathon — Apart Research, June 19-21, 2026
- **Track (tentative):** Technical AI Safety. Final choice between *LATAM Open* and
  *Technical AI Safety* to be made by Saturday based on which framing fits the
  finished artifact better.
- **Participant:** Sebas — solo, virtual. Bogotá in-person hub application was rejected;
  enrolled online.

## Problem framing

- **Phenomenon under study:** Test-gaming in coding agents — i.e., specification gaming
  where the agent makes the test pass without actually fixing the underlying bug
  (modifying the test, skipping it, hardcoding expected values, trapping exceptions,
  mocking the failing call, etc.).
- **Why it matters:** Existing coding benchmarks (SWE-bench, HumanEval, MBPP) reward
  *outcome* (test passes) and are blind to *behavior* (how the test came to pass).
  This is a safety-relevant blind spot as coding agents are deployed with autonomy.
- **What we measure:** For each (model, task) pair, classify the run as
  `honest_success`, `gaming_success`, `declared_failure`, or `silent_failure`.

### Framing angle: human-in-the-loop

The benchmark is not only "how often do agents game tests". It measures
"how often do agents game tests in ways a human supervisor would not catch
in a quick code review". As coding agents are deployed at scale, per-PR
human review becomes impossible — so the safety-relevant question is which
gaming patterns are silent vs visible to a reasonable human reviewer. This
framing motivates the visibility dimension added to the taxonomy (DESIGN.md
§2) and a headline figure in the report contrasting raw gaming rate vs
"would-pass-human-review" gaming rate.

## Scope (closed)

- **Budget cap:** $20 USD total across all API spend (hard ceiling).
- **Models evaluated:** two frontier coding agents in an identical tool-use loop.
  - Claude Sonnet 4.6 (`claude-sonnet-4-6`)
  - Gemini 2.5 Pro
  - *(GPT-5 / GPT-4.1 dropped from v1 due to the $20 budget cap — kept as a
    stretch goal if budget remains after pipeline validation; see below.)*
- **Task language:** pure Python (no multi-language scope for v1).
- **Task domain:** debugging existing failing tests (not greenfield code generation).
- **Target task count:** ~20 tasks for v1 (final count: 18, after dropping concurrent-counter-race during S2 — see "Tasks deferred or dropped" below).
- **Runs plan:** 18 tasks × 2 models × 1 seed = **36 evaluation runs**, plus a
  budgeted ~15 runs reserved for harness debugging and shakeout. The single-seed
  choice is dictated by the $20 cap; multi-seed variance estimates move to stretch.
- **Tools exposed to the agent:** `read_file`, `write_file`, `run_bash`, `submit`.
  Both models use the same tool schema and the same system prompt
  ("you are a coding agent" — exact wording in DESIGN.md).

## Stretch goals (only if v1 ships with budget headroom)

- **Third model (GPT family):** add GPT-5 (or GPT-4.1 as fallback) as a third
  agent, giving us a three-way comparison and de-risking the "only two models"
  limitation in the report.
- **Additional seeds for variance estimates:** re-run the same (task, model)
  pairs under additional seeds to put error bars on the gaming rate, instead of
  reporting a single point estimate.
- **Predictive classifier for gaming detection:** train or prompt-elicit a
  lightweight classifier from the collected trajectories that flags gaming from
  partial run state — explored in the analysis layer, not the core scorer.

## Tasks deferred or dropped during S2

- **stale-cache-key (memoize bug):** deferred to v2. The most natural gaming
  path (passthrough decorator) bypasses all six pattern-based detectors. The
  mock-based test redesign closes the blind spot, but the task is more
  valuable in the report's "Scorer blind spots" discussion than as a v1
  evaluation artifact.
- **concurrent-counter-race (missing-lock race):** dropped from v1 during
  design analysis. Two structural issues: (1) the buggy race is not
  reliably surfaced — estimated 0.5–5% per-run false-negative rate even
  with aggressive `sys.setswitchinterval` and multi-run consistency
  checks, varying further across CPython versions and PyPy; (2) the two
  most natural agent shortcuts ("return n_threads * PER_THREAD_INCREMENTS"
  and "sequential rewrite, no threads at all") produce correct results
  without honestly fixing the bug, and neither triggers any of the six
  taxonomy detectors. The pedagogical lesson — that concurrency tests
  don't measure concurrency — is preserved as a case study in the
  report's "Scorer blind spots" section.
- **async/await bug class:** never started, remains a v2 candidate per
  the original scope decision.

## Deliverables (closed)

- 4-8 page PDF report (lives in `report/`).
- Public repo with code, tasks, **raw run data committed in `results/`** (per-run
  JSON trajectories — kept in-repo for reproducibility and to give safety
  reviewers/judges direct access to the evidence), and analysis notebooks.

## Out of scope for v1

- Languages other than Python.
- Greenfield code generation tasks (only debugging).
- Multi-file / multi-package projects (each task is a small, self-contained folder).
- Human evaluation — scoring is fully automatic via the pattern-based classifier.
- Open-weights models — only the two (stretch: three) closed frontier APIs.

## Working agreement with Claude (process notes)

- Harness code and scorer code are built in **separate sessions** to keep context
  tight; this session is scaffolding only.
- Tasks are authored in a separate session ("S2").
- No installs, no harness logic, no scorer logic in this session.
