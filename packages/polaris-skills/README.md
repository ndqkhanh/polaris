# polaris-skills

The built-in Polaris skill library. Each skill has two faces:

1. A `SKILL.md` file under `projects/polaris/skills/<skill-id>/` — the human-
   and LLM-readable spec, ARIS-style.
2. An optional Python module under `polaris_skills.<skill_id>` — the typed
   tool implementation that the Skill Engine binds to.

## Phase 0 status

Empty package. The first real skill (`research-lit`) lands in Phase 1f,
followed by `program-init`. ARIS-equivalent workflows port over in
Phases 2-3.
