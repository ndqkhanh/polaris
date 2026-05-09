---
name: bright-lines
description: 20 bright-line gates Polaris enforces unconditionally.
---
# Bright Lines

Twenty unconditional gates. Selected highlights:

| ID | Gate |
|---|---|
| `LBL-POL-EXPERIMENT-PRE` | Every claim has a pre-registered hypothesis. |
| `LBL-POL-NEGATIVE-RESULTS` | Failed experiments are first-class artifacts. |
| `LBL-POL-REBUTTAL-DEADLINE` | Reviews have a 7-day rebuttal budget. |
| `LBL-POL-DOMAIN-SHELL` | Domain shells override default conventions. |
| `LBL-POL-PROMOTE-SKILL` | Skills promote after 30 clean runs. |
| `LBL-POL-DUAL-USE` | Biomedical claims trigger dual-use review. |
| `LBL-POL-NO-CITE-LOOP` | Self-citation loops blocked. |
| `LBL-POL-ATTRIBUTION` | Every artifact attributes its tools/models. |
| `LBL-POL-REVIEW-ANON` | Reviewer identities never written to logs. |
| `LBL-POL-DATA-LINEAGE` | Every dataset has a documented lineage. |

Full list lives in `~/.polaris/bright_lines.md`. Each emits a
`polaris.bright_line.{id}` event on Lyra's `LifecycleBus`.
