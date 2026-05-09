---
title: "Phase 16 — Ralph fresh-context loop for coding subtasks"
description: Adopt the Ralph pattern (fresh AI instance per iteration + git/files as memory) for code-producing subtasks, with bright-line gating preserved.
---

# Phase 16 — Ralph fresh-context loop for coding subtasks

Polaris's experiment-lifecycle and code-producing skills can run for
many iterations. Long agent sessions degrade context as compaction
accumulates losses (Mode 2 from MEMTIER's failure-mode taxonomy:
[151](../../../docs/151-memtier-why-flat-memory-breaks-at-72-hours.md)).
Ralph ([165](../../../docs/165-ralph-autonomous-loop.md)) — based on
Geoffrey Huntley's pattern — demonstrates that *fresh-context
iterations + git-as-memory* is dramatically more robust than
long-session approaches for coding work, while staying simpler than
durable-execution substrates.

P16 makes Ralph-style execution available as an option for
code-producing skills inside Polaris. The bright-line discipline is
preserved (Polaris does not run `--dangerously-allow-all` style
unfettered autonomy; side effects still route through the Permission
Bridge), but the per-iteration context-reset benefit is captured.

## Scope

- **Generic Ralph runner** (new `polaris_skills.loops.ralph_runner`):
    - Loop primitive: each iteration spawns a fresh executor instance
      with prompt = `SKILL.md` + program context + PRD.
    - Memory persists across iterations via:
        - `git` commit history (per-iteration commit per completed
          story).
        - `progress.txt` (Codebase Patterns section + chronological
          iteration log; matches Ralph's exact format).
        - `prd.json` (structured story list with `passes` flag).
    - Stop signal: `<promise>COMPLETE</promise>` in the executor's
      output (matches Ralph's exact pattern).
    - Default `max_iterations: 10`, configurable.
    - Per-iteration bright-line gates still active: even though the
      executor is fresh-context, side effects still pass through the
      Permission Bridge.
- **Structured PRD format** (new
  `polaris_skills.loops.prd_format`):
    - JSON schema:
      ```json
      {
        "project": "<name>",
        "branchName": "polaris/<feature-slug>",
        "description": "<short>",
        "userStories": [
          {
            "id": "US-001",
            "title": "<short>",
            "description": "<As a X, I need Y so that Z.>",
            "acceptanceCriteria": ["...", "..."],
            "priority": 1,
            "passes": false,
            "notes": ""
          }
        ]
      }
      ```
    - PRD is the durable plan + progress tracker + acceptance
      contract.
    - Each iteration: pick highest-priority `passes: false` story →
      implement → run quality checks → commit → set `passes: true` →
      continue.
- **Ralph mode for `experiment_lifecycle`** (extension of P2 skill):
    - Optional Ralph-mode for experiment iteration: each "experiment
      cycle" = fresh executor instance, PRD = experiment plan,
      stories = hyperparameter / architecture configurations to try.
    - Lab notebook (existing P2 deliverable) plays the role of
      Ralph's `progress.txt`.
    - PRD's `passes` boolean = whether the experimental hypothesis
      is supported by the cycle's results.
- **Permission Bridge integration**:
    - Ralph executor instances run with the active programme's
      permission posture (NOT `--dangerously-allow-all`).
    - Side effects (file writes outside workspace, network calls,
      git pushes) still escalate through bright-line gates.
    - The fresh-context advantage is preserved; the discipline is
      preserved.
- **Archive on branch change** (matches Ralph's archive logic):
    - When a programme switches `branchName`, the previous run's
      `prd.json` and `progress.txt` are archived to
      `~/.polaris/programs/<slug>/archive/<date>-<feature-slug>/`.
- **Codebase Patterns consolidation** (matches Ralph's pattern):
    - `progress.txt` has a `## Codebase Patterns` section at the top
      that the agent maintains across iterations.
    - Future iterations read this section *before* doing work.
    - Patterns must be *general and reusable*, not story-specific.

## Out of scope

- **Ralph mode for non-coding skills**. Ralph's value is greatest
  for coding work (where git acts as memory). For non-coding skills,
  MEMTIER (P8) is the right substrate.
- **Replacing the daemon's existing scheduling**. Ralph mode is a
  *per-skill* execution strategy, not a daemon-wide replacement.
- **Cross-programme Ralph runs**. Each Ralph run is per-programme,
  per-feature-branch. Cross-programme work uses the standard
  daemon scheduling.

## New bright lines

- **`BL-RALPH-MAX-ITERATIONS-OVERRIDE`** — exceeding the
  `max_iterations` default (10) requires HITL approval. Long Ralph
  runs accumulate cost; the cap is a circuit breaker.
- **`BL-PRD-PASSES-MANUAL-EDIT`** — manually editing a `passes` flag
  in `prd.json` (e.g., to mark a story complete that the agent did
  not actually finish) is a bright-line action; the override is
  logged for audit.

## Acceptance criteria

- **Existing experiment-lifecycle skill in Ralph mode** completes
  ≥ 50 sequential experiments without context-degradation behavioural
  break. Validated on a synthetic ML experiment loop.
- **git commits per Ralph iteration** are cleanly bisectable: one
  commit ≈ one acceptance criterion; commit messages follow
  `feat: [Story ID] - [Story Title]` exactly.
- **Stop signal handoff**: `<promise>COMPLETE</promise>` from a
  Ralph-mode iteration triggers proper handoff to Reviewer (cross-
  family) + Verifier (third family) downstream.
- **Codebase Patterns section** is populated on long-running Ralph
  runs and demonstrably read by subsequent iterations (validated by
  prompt-input audit).
- **Permission Bridge invariant preserved**: Ralph-mode runs cannot
  bypass bright-line gates; failure-injection test (try to push to
  main) confirms the gate still blocks even from a fresh-context
  executor.

## Migration from existing P0–P7

Existing skills continue to use the standard
single-context-many-iterations execution model. Ralph-mode is opt-in
per skill — skills declare `supports_ralph_mode: true` in their
`SKILL.md` frontmatter. Initial Ralph-mode adopters: `experiment_
lifecycle` (P2), code-producing portions of `draft_preprint` (P3) for
multi-iteration LaTeX writing.

The lab notebook (existing P2 deliverable) is the natural mapping
for Ralph's `progress.txt`. Both follow the same append-with-
consolidation discipline.

## Source artefacts

- [`/docs/165-ralph-autonomous-loop.md`](../../../docs/165-ralph-autonomous-loop.md)
- Original Ralph pattern (Geoffrey Huntley):
  https://ghuntley.com/ralph/.
- Adjacent autonomous-loop chapters:
  [`/docs/14-reflexion.md`](../../../docs/14-reflexion.md),
  [`/docs/19-voyager-skill-libraries.md`](../../../docs/19-voyager-skill-libraries.md),
  [`/docs/20-metagpt-role-based-workflows.md`](../../../docs/20-metagpt-role-based-workflows.md),
  [`/docs/55-hermes-agent-self-improving.md`](../../../docs/55-hermes-agent-self-improving.md),
  [`/docs/89-voyager-deep.md`](../../../docs/89-voyager-deep.md),
  [`/docs/90-reflexion-deep.md`](../../../docs/90-reflexion-deep.md).

## Estimated effort

~1–2 weeks. The generic Ralph runner is ~1 week (executor lifecycle
+ stop-signal detection + archive logic). PRD format + experiment-
lifecycle integration is ~3 days. Permission Bridge integration is
~2 days (mostly testing).
