# Polaris seed memory

## Default lifecycle phases

```
design -> discovery -> submission -> rebuttal
                            |
                            +--> revision -> submission (loop)
```

## Default daemon schedule

- Tick: every 15 min (`*/15 * * * *`).
- Budget audit: weekly, Monday 8am UTC.
- Skill-promotion review: weekly, Friday 4pm UTC.

## Default domain shells

- `ml` — empirical ML conventions.
- `biomedical` — ontology + dual-use safety.
- `math` — formal-proof discipline.
- `physics` — units + error propagation.

## Default budget envelope

- Per-domain weekly budget — configurable via
  `~/.polaris/budgets.yaml`.
- Cross-domain experiments charge to both domains.
- Rebuttal time charges to the originating domain.
