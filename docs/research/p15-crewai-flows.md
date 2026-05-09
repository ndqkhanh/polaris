---
title: "Phase 15 — CrewAI Flows for compliance-heavy workflows"
description: Add deterministic event-driven Flows alongside the existing autonomous Crew-style skills, used for compliance-heavy paths (camera-ready, IRB, BL-DAEMON-START, large runs).
---

# Phase 15 — CrewAI Flows for compliance-heavy workflows

P0–P7 ships Polaris's skill library as autonomous *Crew-style*
collaborations: a Researcher and Reviewer with goals, backstories, and
delegation authority. This works well for open-ended work, but some
skills would benefit from CrewAI-style *Flows*
([164](../../../docs/164-crewai-multi-agent-framework.md)) — deterministic
event-driven workflows with explicit pass/fail branching, central
state management, and per-step audit trails. Camera-ready submission,
IRB workflows, large-run orchestration, and `BL-DAEMON-START` are all
prime candidates: they have known structure, compliance requirements,
and benefit from auditable execution paths over autonomous reasoning.

P15 adds Flow primitives to `polaris_skills` and rewrites the
compliance-heavy skills as Flows. Existing autonomous skills remain
Crew-style; the Lead Agent picks per-task whether the work warrants a
Flow's structure or a Crew's autonomy.

## Scope

- **Flow runtime** (new `polaris_skills.flows.runtime`):
    - Event-driven graph: nodes (steps) and edges (transitions),
      with state passed between nodes.
    - Each step has explicit pass/fail outcomes.
    - Conditional branching for compliance escalation.
    - Reproducible: given the same inputs, the same Flow produces
      the same execution path (subject to LLM non-determinism at
      LLM-callable nodes).
- **Compliance Flows** (rewrite of existing skills):
    - **`camera_ready_flow`** — current `camera-ready` skill rewritten:
        - Step 1: anonymity_review → pass or revise.
        - Step 2: claim_coverage_review → pass or revise.
        - Step 3: cross-family Verifier (P11) → pass or remove.
        - Step 4: `BL-CAMERA-READY-SHIP` gate (HITL).
        - Step 5: submission via shell-specific submit skill.
        - Audit trail: every step's verdict + model family +
          timestamp recorded in the Provenance Ledger.
    - **`irb_workflow_flow`** — IRB submission with explicit branches
      for reviewer comments → revisions → re-submission → approval.
    - **`large_run_flow`** — `BL-LARGE-RUN-START` gated Flow that
      breaks an experiment into pre-approved-budget chunks; each
      chunk has its own budget gate.
    - **`daemon_startup_flow`** — `BL-DAEMON-START` Flow with explicit
      pre-flight checks (reproducibility ledger health, budget cap
      check, bright-line policy posture verification, OAuth health,
      MCP server reachability, Verifier readiness).
- **Crew vs Flow router** (new
  `polaris_core.orchestration.crew_or_flow`):
    - Lead agent decides per-task: open-ended → Crew, structured /
      compliance → Flow.
    - Flows can dispatch to Crews (when a step needs autonomous
      reasoning).
    - Crews **cannot** dispatch to Flows (Flows enforce structural
      gates; Crews must not bypass them).
- **YAML-driven Flow configuration** (new
  `polaris_skills.flows.config`):
    - Flows defined in YAML + Markdown (matching CrewAI's
      `config/agents.yaml` + `config/tasks.yaml` discipline).
    - Steps' role / goal / backstory / tools in YAML; Flow graph
      (steps + transitions) in Python.

## Out of scope

- **Replacing autonomous skills wholesale**. Crews remain the right
  model for open-ended work. P15 only converts skills where
  compliance / determinism beats autonomy.
- **Adopting CrewAI as a dependency**. Polaris implements *patterns
  inspired by* CrewAI (Crews + Flows duality, YAML-config-as-default)
  in its own native code. The implementations differ; the design
  philosophy converges.

## New bright lines

None new — Flows give cleaner integration with existing bright-line
gates rather than adding new ones. The bright-lines triggered inside
each Flow (`BL-CAMERA-READY-SHIP`, `BL-LARGE-RUN-START`,
`BL-DAEMON-START`) are pre-existing and unchanged.

## Acceptance criteria

- **All bright-line-gated skills have Flow implementations**: every
  skill that touches `BL-PUBLISH`, `BL-CAMERA-READY-SHIP`,
  `BL-LARGE-RUN-START`, `BL-DAEMON-START`, `BL-RETRACTION`,
  `BL-DATASET-PII`, `BL-CHECKPOINT-PUBLISH` has been rewritten as a
  Flow with explicit pass/fail branches.
- **Audit trail completeness**: every Flow execution produces a
  per-step audit record with model family + verdict + timestamp +
  duration + cost. Spot-checked on 20 random executions.
- **Determinism**: a Flow re-run with the same inputs and same
  random seed produces an identical execution path. Validated on
  10 randomly-selected Flows.
- **Crew-can't-dispatch-to-Flow check**: programmatic test confirms
  any Crew that attempts to invoke a Flow fails at the orchestration
  boundary.

## Migration from existing P0–P7

Existing skills continue to work as Crews. Each compliance-heavy
skill gains a Flow rewrite alongside its Crew implementation. The
Lead Agent's `crew_or_flow` router determines which to invoke per
task. Programmes can pin a skill to one paradigm explicitly via
`polaris.yaml` (`skill.camera_ready.paradigm: flow`).

The migration is conservative: Crew implementations of compliance
skills are deprecated but remain available behind a feature flag for
a release cycle, in case a Flow rewrite has unexpected behaviour
differences. After one release, Crew implementations of compliance
skills are removed.

## Source artefacts

- [`/docs/164-crewai-multi-agent-framework.md`](../../../docs/164-crewai-multi-agent-framework.md)
- CrewAI docs: https://docs.crewai.com.
- CrewAI Flows reference: https://docs.crewai.com/concepts/flows.
- Adjacent multi-agent coordination chapters:
  [`/docs/02-subagent-delegation.md`](../../../docs/02-subagent-delegation.md),
  [`/docs/20-metagpt-role-based-workflows.md`](../../../docs/20-metagpt-role-based-workflows.md),
  [`/docs/121-multi-agent-coordination-patterns.md`](../../../docs/121-multi-agent-coordination-patterns.md),
  [`/docs/127-loan-processing-multi-agent-case-study.md`](../../../docs/127-loan-processing-multi-agent-case-study.md).

## Estimated effort

~2–3 weeks. The Flow runtime is ~1 week; rewriting the
compliance-heavy skills as Flows is ~1 week (six skills, each ~1
day); Crew vs Flow router and YAML config glue is ~3 days.
