# polaris-evals

The Polaris evaluation harness. Two scopes:

- **Workflow evals**: per-skill rubrics (faithfulness, claim coverage,
  cross-channel verifier agreement). One golden corpus per skill.
- **Program evals**: cross-skill / multi-paper rubrics (reproducibility,
  citation drift, follow-up-paper hit rate, daemon backlog throughput).

Plus the architectural-invariant tests that pin Polaris's contracts:
cross-model adversarial pair, provenance-required-for-claim, bright-line
gate refusal, mode taxonomy.

## Phase 0 status

Empty package. The first eval (faithfulness rubric for `research-lit`)
ships in Phase 1g.
