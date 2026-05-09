---
name: submission-engine
description: Submit research to a target venue with format-specific adapters.
---
# Submission Engine

Per-venue adapters convert the canonical research artifact into
target format:

- **arXiv** — LaTeX with the appropriate macro package.
- **OpenReview** — JSON metadata + PDF attachment.
- **NeurIPS / ICLR / ICML** — full-paper template + supplementary.
- **Internal blog** — Markdown with venue-specific frontmatter.
- **Internal report** — confluence / notion-flavoured Markdown.

The engine emits a signed *submission attestation* per submission,
tying the artifact hash to the target URL.
