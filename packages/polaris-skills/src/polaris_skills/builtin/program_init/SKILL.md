---
name: "program-init"
description: "Initialise a fresh research program: Program/Question/Task nodes + scope wiki + budget cap."
version: "0.1.0"
when_to_use: "After idea-triage returns 'keep'; before any other research skill runs."
requires_evidence: false
tools_module: "tools"
bright_lines: []
---

# program-init

Bootstraps the on-disk program structure:

1. `init_program(program_id, title, scope, budget_usd, sponsor)` writes
   the `Program` graph node and the `program-overview.md` wiki page.
2. `add_question(question_id, text, parent_id)` adds a `Question` node
   (children attach to the program by default).
3. `add_task(task_id, title, summary, parent_id)` adds a `Task` node.
4. `set_budget_cap(usd, warn_at_pct)` records the budget cap in the
   program's `polaris-config.json`. The Permission Bridge consults this
   when classifying `BUDGET_OVER` actions.

This skill is read-only with respect to the wider research wiki — it
only touches the bootstrapping artefacts.
