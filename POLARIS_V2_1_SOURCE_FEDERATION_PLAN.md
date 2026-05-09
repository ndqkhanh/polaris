# POLARIS — v2.1 Source Federation Plan

> **Living-knowledge supplement to `POLARIS_V2_PLAN.md`.** Adds phases
> **P21–P27** covering everything the V2 plan punted on the source side:
> federated retrieval beyond arXiv + GitHub, an open citation-graph
> substrate, continual ingestion, trust tiering, cross-source
> triangulation, domain-aware routing, and author/lab memory.
>
> Read alongside [`POLARIS_V2_PLAN.md`](POLARIS_V2_PLAN.md) (P8–P20) and
> [`SOUL.md`](SOUL.md). Every phase below preserves the v1 discipline
> (cross-model adversarial pair, structural provenance, bright-line gates,
> reproducibility) **verbatim**.

---

## §0 — Why this supplement

The V2 plan is heavy on substrate (memory tiers, RLVR skills, durable
execution) but treats *retrieval* as a solved problem — the existing
`polaris-mcp` adapter (block 17) is described as the integration point
and left at that. In practice, today's `research-lit` skill runs against
an in-memory `LiteratureCorpus` injected at session-start. There is no
live-source coverage at all.

A research harness that cannot reach the literature is a write-only
runtime. The discipline (cross-model review, provenance, bright lines)
is wasted if the executor's evidence base is whatever the user pasted
into the corpus.

This plan fixes that — without disturbing P8–P20.

### Position in the May-2026 landscape

| What others ship | What Polaris v2.1 must match |
|---|---|
| Atlas-Research → arXiv + KB + web via MCP | A *superset* of MCP sources, addressable per-domain |
| Elicit → 200M-paper Semantic Scholar backbone | The same backbone, exposed as a graph not a search box |
| Consensus.app → claim-grounded citations | We have ClaimGate; we need the source graph behind it |
| Galactica / Perplexity → broad web + scholarly mixing | We refuse mixing without trust labels |
| Connected Papers / Research Rabbit → citation graph UX | The citation graph as a first-class memory substrate |
| Retraction Watch → retraction tracking | Same DB, integrated into provenance |
| Paper2Agent (already in P12) → paper-as-MCP | Complementary: P12 turns a *specific* paper into a tool; v2.1 makes the *whole literature* queryable |

### Identity — what does NOT change

The six v2 invariants (`POLARIS_V2_PLAN.md` §1) carry forward unchanged.
v2.1 adds three more, scoped to retrieval:

7. **Every fetched artefact is content-hashed at ingestion** — paper
   bodies, code blobs, dataset rows, web pages. The hash lives on the
   corresponding Program Graph node. Tampered re-fetches are visible.
8. **Source labels travel with evidence** — every Evidence row carries
   `(source_kind, source_id, source_version, retrieved_at,
   trust_tier)`. Claims emitted from `tier-1` evidence and claims
   emitted from `tier-3` evidence are visibly different downstream.
9. **No cross-source mixing without triangulation** — when a claim's
   evidence base spans more than one source kind, the verifier (P11
   extended in P25) must record agreement or disagreement explicitly.
   Silent merging across source kinds is rejected.

---

## §1 — Source taxonomy

The v2.1 source surface, organised by what each kind is *good for*. Tier
labels feed the trust system in P24. Free / API-keyed / paid is informational
— Polaris does not require any single one.

### Tier 1 — primary scholarly graph (must ship in P21)

| Source | What it gives you | Access |
|---|---|---|
| **arXiv** | Preprints across CS / physics / math / q-bio / stat / econ | Free, public API |
| **bioRxiv / medRxiv / chemRxiv / SocArXiv** | Domain preprint servers (esp. bio + medical) | Free, public APIs |
| **OpenAlex** | 250M+ scholarly works with citation graph, open licence (replaces MAG / Google Scholar for graphs) | Free, no key |
| **Semantic Scholar** | 200M+ papers, TLDR summaries, citation counts, "influential citation" flag | Free with key |
| **Crossref** | DOI metadata for 150M+ works, citations, funder data | Free, public API |
| **PubMed / PubMed Central** | Biomed gold standard, full-text where OA | Free, NCBI E-utils |
| **GitHub** | Code, issues, PRs, releases, GitHub Actions runs | Free with token |
| **Hugging Face Hub** | Models, datasets, spaces, paper pages | Free with token |
| **Web fetch** (Tavily / Brave / Exa / SerpAPI) | LLM-friendly general web | Paid, pluggable |

### Tier 2 — domain depth (P22 + P26)

| Source | Domain | Why irreplaceable |
|---|---|---|
| **OpenReview** | ML | Reviewer comments + author responses for ICLR / NeurIPS / TMLR — peer-review evidence without a paywall |
| **Papers With Code** | ML | Authoritative paper → repo + benchmark mapping |
| **DBLP** | CS | Clean venue / author bibliography, deduplicates aggressively |
| **INSPIRE-HEP** | Physics (HEP) | The HEP-community canonical record, with Lattice + ATLAS / CMS data |
| **NASA ADS** | Astro / space science | Citation-rich; bibcode is the de-facto identifier |
| **zbMATH Open** | Mathematics | Reviewed math literature (the open replacement for Mathematical Reviews) |
| **MathSciNet (opt-in, paywall)** | Math | If institution has it, supplements zbMATH |
| **ClinicalTrials.gov** | Medical | Trial registry, status, results, primary outcomes |
| **WHO ICTRP** | Medical (intl) | Cross-registry trial search |
| **NIH RePORTER** | Funding (US biomed) | Grants → publications → outcomes chain |
| **FDA / EMA databases** | Drug / device | Regulatory submissions, adverse events |
| **USPTO + Google Patents + EPO** | Engineering | Patent prior art and engineering claims |
| **IEEE Xplore** | Engineering | Abstract-level free; full text where institution has it |
| **GDELT** | Social / events | Real-time event index for impact tracking (not evidence) |

### Tier 3 — datasets and artefacts (P23)

| Source | What it is |
|---|---|
| **Hugging Face Datasets** | ML-ready datasets with cards |
| **Kaggle Datasets / Competitions** | Tabular + ML datasets |
| **OpenML** | Tabular + benchmark suites |
| **Zenodo / Figshare** | DOI-minted research artefacts (any domain) |
| **DataCite** | The DOI registry for datasets |
| **OSF (Open Science Framework)** | Pre-registrations, materials, data |
| **Materials Project / OQMD** | Computational materials |
| **PubChem / ChEMBL** | Chemistry, drug-like molecules |
| **RCSB PDB / AlphaFold DB** | Protein structures |
| **UniProt / Ensembl / RefSeq / GenBank / SRA / GEO** | Genomics + sequences + omics |
| **ICPSR** | Social-science datasets |
| **World Bank / OECD / IMF / Census** | Public statistics |

### Tier 4 — discussion and freshness signals (P23 + P24)

These are **not** evidence. They are *novelty signals* the daemon
ingests to update the backlog. Provenance for downstream claims must
re-route through Tier 1–3 — discussion sources alone cannot ground a
claim.

| Source | Signal |
|---|---|
| **arXiv-sanity-lite (Karpathy)** | Sorted preprint feeds by topic |
| **Hacker News (Algolia API)** | Eng / research conversations |
| **Reddit (r/MachineLearning, r/labrats, …)** | Community discussion |
| **ORCID activity feeds** | Authors you watch publish something new |
| **GitHub releases / repo watch** | Tracked codebase milestones |
| **RSS / Atom feeds** | Generic, user-supplied |
| **Mastodon / Bluesky lists** | Researcher microblogs (best-effort) |

### Trust / authority overlays (P24)

| Overlay | What it does |
|---|---|
| **Retraction Watch** | Marks DOIs / works as retracted; ClaimGate refuses retracted evidence |
| **DOI / arXiv version status** | "withdrawn" / "v2 supersedes v1" awareness |
| **OpenAlex h-index, i10, citation counts** | Author / venue authority signals (decayed over time) |
| **CORE conference rankings + h5-index** | Venue tier |
| **Replication tracking** (e.g. ReplicationMarkets, ML Reproducibility Challenge) | "this finding has / has-not been replicated" labels |
| **ORCID + ROR** | Author + organisation identity disambiguation |
| **Crossref Funder Registry** | Conflict-of-interest signals where funder data exists |

---

## §2 — Architecture (how this slots in)

v2.1 makes the existing block 17 (`polaris-mcp`) a real federation
layer, adds two new packages, and extends three existing ones. No
v1 / v2 invariant changes.

```mermaid
flowchart TB
    Loop["Agent loop (block 01)"]

    subgraph Federation["Source Federation Layer (P21)"]
        Router["Source router<br/>domain × query × budget → ranked sources"]
        Cache["Hash-addressed cache<br/>~/.polaris/cache/&lt;sha256&gt;"]
        Quotas["Per-source quotas + circuit breakers"]
    end

    subgraph Sources["Source MCP servers (pluggable)"]
        T1A["arXiv · bioRxiv ·<br/>OpenAlex · S2 ·<br/>Crossref · PubMed"]
        T1B["GitHub · HF · web"]
        T2["OpenReview · PWC ·<br/>DBLP · INSPIRE · ADS ·<br/>zbMATH · CT.gov · USPTO"]
        T3["HF Datasets · Kaggle ·<br/>Zenodo · DataCite ·<br/>PubChem · PDB · UniProt"]
        T4["arxiv-sanity · HN ·<br/>Reddit · ORCID feeds ·<br/>RSS / GitHub watch"]
    end

    subgraph Substrate["Citation graph substrate (P22)"]
        CG["polaris-graph<br/>(new package)<br/>OpenAlex + S2 backbone"]
        PG["Program graph (block 03)"]
    end

    subgraph Watch["Continual ingestion (P23)"]
        Watchlist["Watch-list registry"]
        Ingest["Daemon idle policy:<br/>bibliography-watch"]
    end

    subgraph Trust["Trust tiering (P24)"]
        RW["Retraction Watch<br/>retracted-doi index"]
        Authority["Authority signals<br/>(h-index · venue tier)"]
        Repl["Replication tracker"]
    end

    Verifier["Verifier subagent (P11)<br/>+ cross-source triangulation (P25)"]

    Loop --> Router
    Router --> Cache
    Router --> Quotas
    Router --> T1A
    Router --> T1B
    Router --> T2
    Router --> T3
    Router -.signals.-> T4

    T1A --> CG
    T1B --> CG
    T2 --> CG
    CG <--> PG

    T4 --> Watchlist
    Watchlist --> Ingest
    Ingest --> PG

    CG --> Trust
    RW --> Verifier
    Authority --> Verifier
    Repl --> Verifier
    PG --> Verifier
    Verifier --> Loop

    classDef new fill:#ffe0b2,stroke:#e65100,stroke-width:2px
    classDef ext fill:#fff3e0,stroke:#ef6c00
    classDef existing fill:#e8f5e9,stroke:#2e7d32
    class Federation,Substrate,Watch,Trust new
    class T1A,T1B,T2,T3,T4 ext
    class Loop,PG,Verifier existing
```

### Package map (deltas vs v1 / v2)

| Package | Status |
|---|---|
| `polaris-mcp` | **Heavy expansion** in P21 — becomes the federation router with hash-addressed cache and per-source circuit breakers |
| `polaris-graph` | **NEW (P22)** — citation graph substrate over OpenAlex + S2 |
| `polaris-watch` | **NEW (P23)** — watch-list registry + RSS / feed ingestion |
| `polaris-trust` | **NEW (P24)** — retraction / authority / replication overlays |
| `polaris-domains` | Extended (P26) — each shell declares its source priority order |
| `polaris-core` | Extended (P21) — `Evidence` schema gets `source_kind`, `source_id`, `source_version`, `trust_tier`, `content_sha256` |
| `polaris-evals` | Extended (P25) — cross-source triangulation eval harness |
| `polaris-skills` | New skills: `lit-graph-walk`, `replication-check`, `author-fingerprint` |

---

## §3 — Phases P21 through P27

Each phase below follows the V2-plan format: **why now**, **source
artefact** (citation), **concrete deliverables** (file paths + code
shape), **bright-line gates added**, **success criteria**.

### P21 — Source federation backbone

**Why now.** Block 17 has been a stub through Phases 0–7. Without
federation, every later phase (citation graph, continual ingestion,
trust tiering) has no surface to plug into. P21 is the load-bearing
phase; everything after extends it.

**Source artefacts.** [Atlas-Research system-design.md](../atlas-research/docs/system-design.md)
(MCP source surface), [DeerFlow 2.0 patterns][163-deer], OpenAlex /
Semantic Scholar / Crossref API docs.

**Concrete deliverables.**

```text
packages/polaris-mcp/src/polaris_mcp/
  router.py              # SourceRouter: domain × query × budget → ranked sources
  cache.py               # Hash-addressed disk cache; deterministic re-fetch detection
  circuit_breaker.py     # Per-source rate-limit + failure-mode tripping
  registry.py            # Source registry (id, kind, transport, schema)
  servers/
    arxiv.py             # MCP server bindings — arXiv API
    biorxiv.py
    openalex.py          # 250M-work graph; key endpoints: /works, /authors, /institutions
    semantic_scholar.py  # /paper, /paper/{id}/references, /paper/{id}/citations
    crossref.py
    pubmed.py            # NCBI E-utils
    github.py            # repo, issues, PRs, releases, contents
    huggingface.py       # models, datasets, papers
    web_search.py        # pluggable: tavily | brave | exa | serpapi (user picks)
  schema/
    evidence.py          # SOURCE_KIND enum; canonical Evidence schema
    work.py              # Canonical Work record (DOI + arXiv id + S2 paperId + OpenAlex id)

packages/polaris-core/src/polaris_core/memory/
  evidence.py            # Extended Evidence row:
                         #   source_kind, source_id, source_version,
                         #   retrieved_at, content_sha256, trust_tier
                         # Migration: read v1 rows as trust_tier="legacy"

polaris-cli/src/polaris_cli/commands/
  mcp.py                 # `polaris mcp add | remove | list | health | bench`

skills/
  lit-search-multi/      # NEW skill — multi-source search → ranked work list
    SKILL.md
    tools.py
```

**Polaris-specific design choices.**

1. **Canonical `Work` record.** Every paper-shaped result is normalised
   into `Work(canonical_id, doi, arxiv_id, s2_id, openalex_id, …)`. The
   federation layer dedupes across sources by joining on these IDs in
   priority order (DOI > arxiv_id > S2 > OpenAlex).
2. **Hash-addressed cache.** Every fetched body is stored at
   `~/.polaris/cache/sha256/<aa>/<bb>/<full-hash>` with a sidecar
   `.meta.json` containing `(source_kind, source_id, source_version,
   retrieved_at, content_type)`. Deterministic re-fetch returns from
   cache; checksum mismatch surfaces a tamper-evidence event.
3. **Source budget envelopes.** The cost router (block 15) gets a
   per-source budget map. Web-search cost (paid SaaS APIs) is metered
   separately from LLM cost — this is the line item users blow when
   they don't notice.
4. **Backwards compatibility.** `LiteratureCorpus` stays as a valid
   source kind (`source_kind="injected"`); existing tests don't change.

**Bright-line gates added.**

```
BL-WEBFETCH-DOMAIN     Reaching beyond an allowlisted domain set requires
                       per-program HITL. Default allowlist: arxiv.org,
                       *.biorxiv.org, openalex.org, semanticscholar.org,
                       crossref.org, ncbi.nlm.nih.gov, github.com,
                       huggingface.co.
BL-API-KEY-USE         First use of a paid API per program (web search,
                       Crossref Plus, Semantic Scholar API key) prompts.
BL-PII-FETCH           Any source kind that may surface PII (e.g.
                       ClinicalTrials.gov, NIH RePORTER PI names) escalates
                       in non-yolo postures.
```

**Success criteria.**

- 9 Tier-1 source MCP servers shipped, each with a contract test
  hitting the live API and a recorded-fixture replay test for CI.
- `lit-search-multi` skill returns ≥ 80% of the `research-lit`
  in-memory corpus's recall on a held-out 100-question benchmark, but
  against live sources.
- Hash-addressed cache hits ≥ 70% on the second run of an identical
  query within 24h.
- `polaris mcp health` reports per-source latency p50 / p95 + failure
  rate; circuit breaker trips on > 5 consecutive failures.

---

### P22 — Citation graph substrate

**Why now.** Once federation exists, the next 10× capability is
*navigation*. A senior researcher does not search for a paper; they
follow citations forward (impact) and backward (foundations). OpenAlex
and Semantic Scholar both expose the citation graph as an API — but
neither is a memory layer. P22 wraps them as a Polaris-native
substrate that the Program Graph (block 03) cross-references.

**Source artefacts.** OpenAlex Works graph; Semantic Scholar Graph
API; [Connected Papers][cp-paper] / [Research Rabbit][rr-paper] UX
patterns; [P19 KG substrate][p19] (this is the literature-side
counterpart).

**Concrete deliverables.**

```text
NEW PACKAGE: packages/polaris-graph/
  pyproject.toml
  src/polaris_graph/
    __init__.py
    backbone.py            # OpenAlex + S2 unified Work graph
    walk.py                # Forward / backward / breadth / influential walks
    densify.py             # Pull "co-cited with" / "co-cited-by" sets
    fingerprint.py         # Author / lab / venue fingerprints
    sync.py                # Pull updates for tracked Works (idle policy hook)
  tests/
    test_walk_canonical.py # Test against frozen OpenAlex snapshot

packages/polaris-core/src/polaris_core/memory/graph/
  literature.py            # The literature-side of the program graph,
                           # cross-referenced to polaris-graph by canonical_id
                           # Edges: cites, cited_by, co_authors_with,
                           #        same_lab_as, same_venue_as,
                           #        replicated_by, refuted_by, withdrawn

skills/
  lit-graph-walk/          # NEW skill — given a seed paper, walk N hops
                           # forward / backward, return densified subgraph
    SKILL.md
    tools.py
  related-work-builder/    # NEW skill — given a draft section, assemble
                           # a citation-graph-grounded related-work list
    SKILL.md
    tools.py
```

**Polaris-specific design choices.**

1. **Backbone is OpenAlex; S2 is overlay.** OpenAlex has the broadest
   open licence and the cleanest graph schema. S2 adds TLDR summaries
   and "influential citation" flags. Polaris reads OpenAlex as primary
   and joins S2 fields where present.
2. **The graph is read-mostly.** Polaris does not edit the upstream
   citation graph. Everything Polaris adds (program-specific
   annotations, novelty scores, replication labels) lives on the
   Program Graph side, joined to the substrate by canonical_id.
3. **Walks are cost-bounded.** Every walk declares a budget envelope
   in the call (`max_works`, `max_hops`, `max_usd`). Block 15 enforces.
4. **Fingerprints feed novelty.** Author / lab / venue fingerprints
   become a reusable input to the `idea-triage` (P4) novelty score —
   "this idea overlaps with 14 papers from the same lab in the last
   18 months" is a much stronger signal than keyword overlap.

**Bright-line gates added.**

```
BL-GRAPH-WALK-LARGE    Walks where estimated max_works > 5000 require
                       HITL approval (these are slow + costly).
```

**Success criteria.**

- Citation graph walk over a 5-hop neighbourhood of a seed paper
  completes in p95 < 15s with the cache warm, ≤ $0.10 cost.
- `related-work-builder` produces sections with ≥ 90% reviewer-accepted
  citations on a 30-paper held-out benchmark (vs `research-lit`'s
  current ~70%).
- Author fingerprint dedupe reduces double-counted citations by ≥ 95%
  on a held-out test set spanning 50 authors with name collisions.

---

### P23 — Continual ingestion

**Why now.** Polaris's daemon (P7) is meant to run continuously, but
its current idle policies (sleep / housekeeping / self-evolve) don't
include "pull the world's new evidence." P23 turns the daemon into an
active reader — watch-lists feed the program backlog, claims expire
when their evidence lapses.

**Source artefacts.** [Deep Researcher Agent zero-cost monitoring][160]
(this is the cost-bound version), arXiv-sanity-lite, ORCID activity
feeds, RSS / Atom standards.

**Concrete deliverables.**

```text
NEW PACKAGE: packages/polaris-watch/
  pyproject.toml
  src/polaris_watch/
    __init__.py
    registry.py            # Watch-list: per-program list of follow-targets
    targets/
      arxiv_topic.py       # arXiv categories + keyword filters
      arxiv_sanity.py      # arxiv-sanity-lite ranked feed
      author_orcid.py      # Author publication feed via ORCID
      github_repo.py       # Repo releases + watched files
      rss_feed.py
      reddit_subreddit.py
      hn_query.py
    poller.py              # Cost-bounded poll — uses zero_cost_monitor
                           # state-transition pattern from P13
    novelty_scorer.py      # Filter incoming items vs program graph
                           # (already-indexed dedupe + relevance score)
    enqueue.py             # Approved items → backlog as `triage` tasks

polaris-daemon/src/polaris_daemon/
  idle_policies/
    bibliography_watch.py  # New idle policy entry — wraps polaris-watch

polaris-cli/src/polaris_cli/commands/
  watch.py                 # `polaris watch add|remove|list`
```

**Workflow.**

```bash
# User registers a watch-list at program init
polaris watch add --program thesis-2026 \
  arxiv-topic cs.LG --kw "memory tier" "long context"
polaris watch add --program thesis-2026 \
  author-orcid 0000-0001-2345-6789
polaris watch add --program thesis-2026 \
  github-repo huggingface/transformers --release-only

# Daemon idle policy fires on schedule (default 6h)
# → pulls new items from each target
# → novelty_scorer filters: already in graph? off-topic for program?
# → survivors land in backlog as `triage` tasks
# → next active loop iteration runs `idea-triage` on them
```

**Polaris-specific design choices.**

1. **Watch is per-program, not per-user.** A senior researcher running
   three programs gets three independent watch sets — no cross-program
   leakage by default (matches v1 trade-off 6).
2. **Novelty scoring is cheap.** `novelty_scorer` runs the *fast* slot
   only; `idea-triage` (smart-slot, expensive) runs only on survivors.
3. **Decayed evidence detection.** When a watched author *retracts* a
   work, or arXiv supersedes a v1 with a v2, the watcher emits a
   `Provenance.evidence-decayed` HIR event. Claims that depend on the
   decayed evidence are flagged for re-verification.
4. **Constant-size cycle cost.** Following [P13][p13]'s bounded-memory
   pattern, the watch cycle has a fixed cost ceiling per poll — even
   if the watch-list grows, the cost does not.

**Bright-line gates added.**

```
BL-WATCH-AUTO-INGEST   Auto-ingestion of a high-volume target (e.g. an
                       arXiv category producing > N items/day) prompts
                       to confirm the user wants the throughput.
BL-EVIDENCE-DECAYED    Decayed-evidence claims pause the program if not
                       re-verified within a configured grace window.
```

**Success criteria.**

- Watch poll cycle cost ≤ $0.05 per program per day at default cadence.
- ≥ 95% recall on novel arXiv items within 24h for a tracked category.
- Decayed-evidence detection flags a manually retracted DOI within one
  poll cycle.
- Novelty scorer's false-positive rate ≤ 10% on held-out test set.

---

### P24 — Trust tiering and retraction watch

**Why now.** A literature retrieved from federated sources contains
retracted papers, withdrawn preprints, predatory-venue publications,
and findings that have been replicated *or* refuted. Treating all of
those equally is the failure mode that broke Galactica. ClaimGate
(block 08) refuses claims without provenance — it does not yet refuse
claims grounded in *retracted* provenance. P24 fixes that.

**Source artefacts.** Retraction Watch DB (CSV / API), OpenAlex
authority signals, ML Reproducibility Challenge, Replication
Markets, COPE retraction guidelines.

**Concrete deliverables.**

```text
NEW PACKAGE: packages/polaris-trust/
  pyproject.toml
  src/polaris_trust/
    __init__.py
    tiers.py               # TrustTier enum + scoring rules
    retractions.py         # Retraction Watch DB sync + DOI lookup
    authority.py           # OpenAlex h-index + venue tier features
    replication.py         # Replication tracker integration
    claim_label.py         # Apply tier to an Evidence row
  data/
    retraction_watch.jsonl # Snapshot, refreshed on idle policy
    venue_tiers.jsonl      # CORE / h5-index merged

packages/polaris-core/src/polaris_core/memory/
  evidence.py              # trust_tier field already added in P21;
                           # P24 wires the actual computation
  hooks/
    trust_gate.py          # Hook that runs at evidence-attachment time
                           # and labels the row before ClaimGate sees it

polaris-skills/src/polaris_skills/builtin/
  replication-check/       # NEW skill — given a claim, ask: has any
                           # other paper replicated this finding?
                           # Surface forward-citing replication papers.
    SKILL.md
    tools.py
```

**Trust tiers (proposal).**

| Tier | What it is | Examples |
|---|---|---|
| `T1-PEER-REVIEWED` | Published in venue with editorial review, not retracted | NeurIPS / Nature / IEEE Trans. paper |
| `T1-PREPRINT-VERIFIED` | Preprint that has independent verification (replication / cited-as-evidence in Tier-1) | arXiv preprint with 50+ Tier-1 citations |
| `T2-PREPRINT` | Preprint, no independent verification yet | Fresh arXiv |
| `T2-CODE-RELEASE` | Code or model release with documentation, not validated by external use | New HF model card |
| `T3-DISCUSSION` | Hacker News / Reddit / blog / social — novelty signal only | HN comment |
| `T3-CLAIM-WITHOUT-EVIDENCE` | Web fetch with no Tier-1/2 corroboration | Marketing page |
| `RED-RETRACTED` | Retraction Watch hit, or arXiv withdrawn | DOI in Retraction Watch CSV |
| `RED-PREDATORY` | Listed venue / publisher matches predatory-publishing flags | Beall-list-derivative |

**ClaimGate extension (the discipline).**

ClaimGate (block 08) must reject any claim whose *only* evidence is
`RED-*`. Claims grounded in `T3-*` evidence must be marked
`speculative` and surface as such in any artefact. Claims grounded
in `T1-*` evidence ship normally.

**Bright-line gates added.**

```
BL-EVIDENCE-RETRACTED   Any claim attempting to ship with retracted
                        evidence is blocked at ClaimGate. Override
                        requires HITL with explicit acknowledgement.
BL-EVIDENCE-T3-ONLY     Claims grounded only in Tier-3 evidence (no
                        Tier-1 or Tier-2 corroboration) require HITL
                        in non-yolo postures.
```

**Success criteria.**

- 100% catch rate on a held-out test set of 200 retracted DOIs
  (Retraction Watch ground truth).
- Authority labels populated for ≥ 95% of fetched Works within one
  retrieval cycle.
- Replication-check skill surfaces correct replication papers on a
  30-claim benchmark with ≥ 80% recall.
- ClaimGate rejection rate on intentionally seeded retracted-evidence
  claims: 100%.

---

### P25 — Cross-source triangulation verifier

**Why now.** v2 P11 ships a Verifier subagent. v2.1 needs the
verifier to *understand source heterogeneity* — when a claim's
evidence spans a paper, a codebase, and a dataset, agreement across
those is dramatically stronger evidence than three concurring papers
from the same lab. P25 adds source-aware triangulation as a P11
extension.

**Source artefacts.** [P11 Verifier subagent][p11], cross-channel
verification literature (Claw-Eval), faithfulness eval (Atlas-Research
verifier).

**Concrete deliverables.**

```text
packages/polaris-evals/src/polaris_evals/
  triangulation.py         # Cross-source agreement / disagreement scoring
                           # Signature:
                           #   triangulate(claim, evidence_set) -> Verdict
                           # Verdict: agree | disagree | partial | unverifiable
  source_diversity.py      # Source-kind diversity metric
  benchmarks/
    cross_source_v1/       # 200-claim benchmark with mixed-source evidence
      claims.jsonl
      evidence.jsonl
      ground_truth.jsonl

packages/polaris-core/src/polaris_core/verifier/
  subagent.py              # Extends P11 verifier with triangulation step
                           # Triangulation runs *before* the LLM judge —
                           # cheap structural check first.
  rubrics/
    cross_source.md        # Rubric the LLM judge uses
```

**Polaris-specific design choices.**

1. **Triangulation is structural-first.** The cheap pass checks if
   evidence spans multiple `source_kind`s and whether they agree on
   the bare claim's literal facts (numerical thresholds, dataset
   versions, function signatures). Only if structural triangulation
   is ambiguous does the LLM judge run.
2. **Disagreement is recorded, not hidden.** When sources disagree,
   the Provenance Ledger row records the disagreement explicitly
   instead of silently picking one. Downstream artefacts surface the
   conflict.
3. **The verifier is still cross-family.** Triangulation does not
   replace the cross-model adversarial pair; it composes with it.

**Bright-line gates added.**

```
BL-VERIFIER-DISAGREEMENT  Cross-source disagreement that would change
                          the claim's polarity (true ↔ false) escalates
                          to HITL automatically.
```

**Success criteria.**

- Cross-source benchmark: ≥ 90% agreement-detection accuracy.
- False-disagreement rate ≤ 5%.
- Verifier triangulation step runs in p95 < 800ms before LLM judge.

---

### P26 — Domain-aware retrieval routing

**Why now.** P21 makes all sources reachable. P22 makes the citation
graph navigable. But a *physics* program asking "what's the latest
on lattice QCD" should hit INSPIRE-HEP first, not arXiv-broad. A
*medical* program should hit PubMed and ClinicalTrials.gov before
Google Scholar. The domain shells (block 11) already exist as peer
routers — P26 wires them to source priority.

**Source artefacts.** Block 11 domain shells, Atlas-Research source
router pattern, prior P26 (skill auto-creator) is unrelated and
predates this — naming is fine because phases are linear.

**Concrete deliverables.**

```text
packages/polaris-domains/src/polaris_domains/
  ml/shell.py              # Add source_priority list:
                           #   [openreview, papers_with_code, arxiv,
                           #    s2, openalex, github, hf, web]
  biomed/__init__.py       # source_priority = [pubmed, ct_gov,
                           #   biorxiv, medrxiv, who_ictrp, openalex,
                           #   nih_reporter, ...]
  math/__init__.py         # source_priority = [zbmath, arxiv_math,
                           #   openalex, mathscinet?, ...]
  physics/__init__.py      # source_priority = [inspire_hep, ads,
                           #   arxiv_physics, openalex, ...]
  social/__init__.py       # source_priority = [icpsr, ssrn, openalex,
                           #   crossref, world_bank, ...]
  eng/__init__.py          # source_priority = [uspto, google_patents,
                           #   ieee_xplore, openalex, github, ...]
  base.py                  # DomainShell.source_priority typed contract

packages/polaris-mcp/src/polaris_mcp/
  router.py                # Honour `program.domain` in source ranking
```

**Polaris-specific design choices.**

1. **Priority is advisory, not exclusive.** Sources outside the
   priority list are still reachable; they just rank lower.
2. **Cross-domain programs.** A computational-biology program declares
   primary `bio` + secondary `ml`; the router takes the union of
   priority lists in declared order.
3. **User overrides at program scope.** A user can add or demote
   sources for a specific program via `policy.yaml`.

**Bright-line gates added.** None new (existing `BL-WEBFETCH-DOMAIN`
covers domain-allowlist concerns).

**Success criteria.**

- On a 60-question domain-targeted benchmark (10 per shell),
  domain-aware routing reaches ground-truth Tier-1 evidence in fewer
  fetches (p50 ≤ 3 vs ≤ 7 for naive routing).
- Per-domain source coverage report generated by `polaris doctor` on
  install.

---

### P27 — Author and lab memory

**Why now.** Research is done by people in labs. Tracking *who* did
what amplifies every other capability: novelty scoring (overlapping
prior work from the same lab), conflict-of-interest awareness (sponsor
funded this and the next study), reviewer suggestion, collaborator
discovery. P19 (KG substrate) is the cross-program memory; P27 is the
people-and-organisations layer of it.

**Source artefacts.** ORCID author records, ROR organisation registry,
OpenAlex author / institution endpoints, Crossref Funder Registry,
Connected Papers / Research Rabbit author-graph features.

**Concrete deliverables.**

```text
packages/polaris-graph/src/polaris_graph/
  authors/
    orcid_sync.py          # Pull ORCID record (with author consent)
    fingerprint.py         # Disambiguation across name variants
    dedupe.py              # Cross-source author-id reconciliation
  institutions/
    ror_sync.py            # ROR registry sync
    affiliations.py        # Author × time × institution
  funders/
    crossref_funders.py    # Funder Registry sync

packages/polaris-skills/src/polaris_skills/builtin/
  author-fingerprint/      # NEW skill — given an author, produce a
                           # research-portrait (topics, top venues,
                           # collaborators, output volume, recency)
    SKILL.md
    tools.py
  conflict-check/          # NEW skill — given (claim, draft authors),
                           # surface declarable conflicts of interest
                           # via Funder Registry + author affiliation
    SKILL.md
    tools.py
```

**Polaris-specific design choices.**

1. **ORCID requires consent.** Polaris does not pull ORCID data on a
   user's collaborators without a per-author opt-in (handled at watch
   registration time).
2. **Author fingerprints feed `idea-triage`.** The novelty scorer in
   `idea-triage` (existing P4 skill) gains an "overlap with known
   author" feature — a 6× stronger signal than keyword overlap.
3. **Conflict-of-interest is surfaced, not enforced.** The runtime
   does not refuse a draft because of a COI; it surfaces the COI to
   the user at the draft-review step.

**Bright-line gates added.**

```
BL-AUTHOR-PORTRAIT-PUBLISH  Publishing an author portrait or
                            collaborator analysis as a research artefact
                            requires HITL — author-portrait surfaces
                            person-level data and may have ethical
                            implications.
```

**Success criteria.**

- Author dedupe reaches ≥ 98% precision on a 200-author held-out test
  with name collisions.
- `conflict-check` surfaces seeded COIs with ≥ 90% recall.
- ORCID sync respects per-author opt-in 100% of the time (verified by
  a refusal test).

---

## §4 — Cross-cutting invariants

These invariants apply across P21–P27 and lock in the v2.1 source-side
discipline.

1. **Provenance gets richer, not weaker.** Every Evidence row in v2.1
   stores `(source_kind, source_id, source_version, retrieved_at,
   content_sha256, trust_tier)`. Provenance can pinpoint *(DOI,
   page, paragraph)* for papers, *(repo, commit, file:line)* for code,
   *(dataset DOI, version)* for data. ClaimGate refuses anything
   missing these fields.

2. **Hash-addressed cache is canonical.** Every fetched body is stored
   at a content-hash path. Subsequent fetches that produce a different
   hash for the same `(source_kind, source_id, source_version)` emit a
   `Source.tampered` HIR event and pause the program.

3. **Source budgets are first-class.** The cost router (block 15)
   tracks LLM cost *and* per-source API cost separately. `BL-SPEND-OVER`
   covers both. A program can hit its API quota before hitting its
   model quota; both are visible.

4. **Trust labels travel.** Every Evidence row's `trust_tier` is a
   structural field. Artefacts (preprints, blog posts, sponsor
   reports) surface trust tier inline in citations — `[1, T1]` vs
   `[2, T3-discussion]`. Reviewers cannot miss it.

5. **Source disagreement is data, not a bug.** When sources disagree,
   the disagreement is recorded as a `Verifier.cross-source.disagree`
   HIR event with both sources' positions. The verifier never picks
   silently.

6. **Watch-lists are bounded.** Watch poll cost is constant per
   program per day; novelty scoring runs the fast slot only;
   approvals route through the existing 4-mode taxonomy.

---

## §5 — Migration sequencing

Suggested phase order, with prerequisite chain shown explicitly.
Estimates assume one engineer, full-time.

```mermaid
gantt
    title Polaris v2.1 phasing (calendar months)
    dateFormat  YYYY-MM
    section Federation
    P21 Federation backbone           :p21, 2026-06, 2M
    section Substrate
    P22 Citation graph substrate      :p22, after p21, 2M
    P26 Domain-aware routing          :p26, after p22, 1M
    section Continual
    P23 Continual ingestion           :p23, after p21, 1.5M
    section Trust
    P24 Trust tiering + retractions   :p24, after p21, 1.5M
    P25 Cross-source triangulation    :p25, after p22 p24, 1.5M
    section People
    P27 Author + lab memory           :p27, after p22, 2M
```

| Phase | Depends on | Calendar months |
|---|---|---|
| P21 | block 17 stub, P11 verifier (v2) | 2 |
| P22 | P21 | 2 |
| P23 | P21, P13 cost discipline | 1.5 |
| P24 | P21 | 1.5 |
| P25 | P22, P24, P11 | 1.5 |
| P26 | P22, block 11 shells | 1 |
| P27 | P22, P19 KG substrate | 2 |

**Critical path:** P21 → P22 → P25. Everything else is parallelisable
once P21 is stable.

---

## §6 — Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Source API rate-limits + ToS violations | High | Stops federation cold | Per-source circuit breakers (P21); honour `User-Agent` + `Crossref-Plus-API-Token` etc.; cache aggressively |
| OpenAlex / S2 schema drift | Medium | Citation graph unstable | Schema-version-aware `polaris-graph`; contract tests on every update; fallback path that lives only on Crossref |
| Retraction Watch DB lag (retractions before they're indexed) | Medium | Stale "trust" labels | Per-DOI status double-check at claim-emission time, not just at fetch time |
| Web-fetch cost runaway | High | Burns user budget | Source budgets in cost router; `BL-SPEND-OVER` per-source variant |
| Copyright / paywall content | Medium | Legal risk | No full-text fetch from paywalled sources without per-program HITL; default fetch is metadata + abstract only |
| Predatory-publication false positives | Low | Wrongly demoted real research | Two-overlay rule (must hit Beall-list-derivative *and* venue h5 < threshold); HITL override |
| ORCID PII surface | Low | Per-author privacy concerns | Opt-in per author; ORCID sync logs every record fetched in HIR |
| Watch-list drift (the world changes faster than the daemon) | Medium | Missed novelty | Decayed-evidence detection (P23) + a `polaris doctor watch-staleness` check |
| Cross-source triangulation hallucination | Medium | False-confidence in disagreement scoring | Structural triangulation first, LLM judge second; contract tests against the cross-source benchmark |

---

## §7 — Success criteria for v2.1 release

A v2.1 release ships when *all* of the following are true.

### Coverage

- ✅ At least **9 Tier-1 source MCP servers** ship and pass contract tests
- ✅ At least **8 Tier-2 (domain-depth) servers** ship for the 6 domain shells
- ✅ At least **6 Tier-3 (dataset / artefact) servers** ship
- ✅ Citation graph backbone live against OpenAlex + S2

### Discipline

- ✅ ClaimGate refuses 100% of claims grounded only in retracted evidence
  on the held-out benchmark
- ✅ Cross-model adversarial pair invariant unchanged; no v2.1 path
  bypasses the executor ≠ reviewer rule
- ✅ Provenance richness invariant: every Evidence row has the v2.1
  fields; legacy rows are visibly marked `trust_tier=legacy`
- ✅ Hash-addressed cache passes a tamper-evidence test
- ✅ Source budgets enforced separately from LLM budgets in `BL-SPEND-OVER`

### Performance

- ✅ Lit-search-multi end-to-end p95 < 30s with cache cold against
  live sources, p95 < 8s with cache warm
- ✅ Citation graph 5-hop walk p95 < 15s, ≤ $0.10 per walk
- ✅ Watch poll cycle ≤ $0.05 per program per day at default cadence
- ✅ Cross-source triangulation step p95 < 800ms structural pass

### Demonstrations

- ✅ Run a full `research-lit` survey **end-to-end against live sources
  with no in-memory corpus** for at least one program per domain
  shell (6 demos)
- ✅ Author fingerprint dedupe demonstrated on a 200-author benchmark
- ✅ Retraction-evidence rejection demonstrated on a seeded test set
- ✅ Domain-aware routing demonstrated reaching ground-truth Tier-1
  evidence in fewer fetches than naive routing across all 6 shells

### Identity

- ✅ Soul invariants (`SOUL.md`) unchanged
- ✅ The three v2.1 invariants (content-hash, source-label, no-mixing)
  are encoded as type-level requirements, not prompt discipline

---

## §8 — Reading list

Order matters — read top-to-bottom.

1. [`POLARIS_V2_PLAN.md`](POLARIS_V2_PLAN.md) — phases P8 through P20
2. [`SOUL.md`](SOUL.md) — what Polaris is for
3. [`docs/architecture.md`](docs/architecture.md) — the v1 architecture
4. [`docs/architecture-tradeoff.md`](docs/architecture-tradeoff.md) — what
   we chose against
5. [`docs/system-design.md`](docs/system-design.md) — schemas + protocols
6. **OpenAlex documentation** — [docs.openalex.org](https://docs.openalex.org/)
7. **Semantic Scholar Graph API** — [api.semanticscholar.org](https://api.semanticscholar.org/)
8. **Crossref REST API** — [api.crossref.org](https://api.crossref.org/)
9. **Retraction Watch database notes** — `https://retractiondatabase.org/`
10. **MCP specification** — modelcontextprotocol.io
11. [Atlas-Research system-design](../atlas-research/docs/system-design.md) —
    the retrieval-shaped sibling
12. [`docs/research/p7-daemon.md`](docs/research/p7-daemon.md) — daemon
    cost discipline (precondition for P23)

---

## §9 — One-paragraph summary

Polaris v2 (P8–P20) makes the agent smarter; v2.1 (P21–P27) makes the
agent *informed*. P21 turns block 17 from a stub into a real federation
layer with nine Tier-1 sources and a hash-addressed cache. P22 wraps
OpenAlex + Semantic Scholar as a citation-graph substrate the Program
Graph cross-references. P23 turns the daemon into an active reader via
watch-lists. P24 adds retraction-watch + authority + replication
overlays so ClaimGate refuses claims grounded in retracted evidence.
P25 extends the verifier with cross-source triangulation. P26 wires
the domain shells to source priority. P27 adds author + lab + funder
memory. Every phase preserves the cross-model adversarial pair, the
structural provenance rule, the bright-line gate set, and the
reproducibility manifest — those are still what Polaris is.

---

[160]: ../../docs/160-deep-researcher-agent-24x7.md
[163-deer]: ../../docs/163-deer-flow-revisited-may-2026.md
[p11]: POLARIS_V2_PLAN.md#p11--verifier-subagent-feynman-discipline
[p13]: POLARIS_V2_PLAN.md#p13--cost-discipline-zero-cost-monitoring--minimal-toolset-audit
[p19]: POLARIS_V2_PLAN.md#p19--knowledge-graph-substrate-for-cross-program-memory
[cp-paper]: https://www.connectedpapers.com/about
[rr-paper]: https://www.researchrabbit.ai/
