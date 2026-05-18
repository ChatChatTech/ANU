# ANU004 — research-review-skill-factory Research

> **Language:** English · [中文版](ANU004-research-review-skill-factory.zh.md)

> Repository: [inksong/research-review-skill-factory](https://github.com/inksong/research-review-skill-factory) · Cloned to [Refs/research-review-skill-factory/](../Refs/research-review-skill-factory/)
> Package version: 1.1.1 · License: MIT-0
> Research date: 2026-05-10

## 1. Repository Nature and Positioning

`research-review-skill-factory` is a **meta skill**: it does not review papers directly, but **generates a domain-specific "domain review skill" (child skill)** for a research area (domain + problem family + method family); the child skill is what reviews concrete papers.

This is a classic **"skill factory"** pattern—agent describes needs in natural language → automated evidence pipeline runs → outputs a distributable child skill package (e.g. `federated-learning-reviewer-v1.0.1.zip`).

**Runtime environment**: Codex (OpenAI Codex). Upload `research-review-skill-factory-main.zip` to the Codex project materials area, then invoke via natural language instructions.

## 2. Workflow: 5 Layers + 8 Steps

> Elevates domain review capability from "static template" to "auditable evidence pipeline."

**5-layer architecture** (README "Core Design Philosophy"):

```
1. Static domain profile     problem family / method family / theory / baselines / metrics / target venues
                                       ▼
2. Evidence gate             OpenReview-first: ≥20 papers per domain in last 3 years with public review notes
                                       ▼
3. Replaceable sample-contrast module   FALLBACK: high/general sample contrastive review taste modeling (NOT contrastive learning!)
                                       ▼
4. Runtime literature retrieval module  child skill pulls top-venue work dynamically when reviewing target paper
                                       ▼
5. Hard output contract      force separation of evidence types; force standalone subtle logic flaw audit
```

**8-step generation flow**:
1. Generate profile per domain
2. Plan 8–20 OpenReview queries
3. Search with window = runtime current year + previous two years
4. Per-domain 20-paper threshold check separately (**no cross-domain pooling**)
5. Sufficient → generate OpenReview review-response bank
6. Insufficient → select sample-contrast workflow (high-throughput train/validation pair or deep-read matched)
7. Produce anonymized reviewer-taste profile; detailed pair / rationale / validation kept external, not in package
8. Child skill adds runtime literature context module + package audit (no raw evidence/PDF/path/source mapping in package)

## 3. Two Evidence Sources (OpenReview-first, sample-contrast fallback)

### 3.1 OpenReview-first (default)
- Retrieve OpenReview public review notes.
- **Each** research domain independently meets ≥20-paper threshold; insufficient domains use fallback only for that domain; others stay on main path.
- Output: domain review-response bank (reviewer concerns + accepted-paper response patterns).

### 3.2 Sample-Contrast fallback (sparse evidence)
- User provides two folders: `./papers/high_level/` (top-venue samples), `./papers/general_level/` (general-level samples).
- Flow:
  1. Anonymize all samples, build `private_source_map.json` (**stays build-side, not in child skill**).
  2. Select **same-domain** high/general pairs (minimum 20 pairs, 10% held-out validation).
  3. **Blind review each paper first** (high/general labels not used).
  4. **Then pairwise comparison** (labels revealed at this step).
  5. **Then induce reviewer taste** (coverage / stability / validation success triple check).
- Output: `contrastive_taste_profile.md` (abstract taste axes only; no title/author/URL/path/DOI/arXiv ID).

> Key terminology: "contrastive" here means **sample contrast** (comparing samples), not ML contrastive representation learning.

### 3.3 Deep-read matched contrastive module (optional high-quality mode)
For few high-level samples requiring close reading. Six sub-modules: `domain_adapter / deep_reader / subfield_matcher / pair_comparator / taste_synthesizer / privacy_filter`.

## 4. Generated Child Skill Internal Structure

Example: [federated-learning-reviewer-v1.0.1](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/child-skills/federated-learning-reviewer/)

```
child-skills/federated-learning-reviewer/
├── _meta.json              # name, version, license, source_meta_skill, area_name, evidence_mode
├── SKILL.md                # entry + Required Reading Order + Workflow
├── LICENSE.txt             # MIT-0
├── agents/
│   └── openai.yaml         # agent config
└── references/
    ├── research_area_profile.md
    ├── contrastive_taste_profile.md       # or openreview_review_response_bank.md
    ├── paper_review_rubric_for_contrastive.md
    ├── privacy_and_anonymization_rules.md
    ├── runtime_literature_context_module.md  # runtime literature retrieval (domain-neutral)
    ├── review_output_contract.md
    └── subtle_logic_flaws.md
```

`_meta.json` example:
```json
{
  "name": "federated-learning-reviewer",
  "version": "1.0.1",
  "license": "MIT-0",
  "source_meta_skill": "research-review-skill-factory",
  "area_name": "Federated Learning",
  "evidence_mode": "contrastive"
}
```

`SKILL.md` enforces 8-step reading order: area profile → taste profile → rubric → privacy rules → runtime literature module → output contract → subtle logic flaws → then target paper.

## 5. Runtime Literature Context Module (Runtime Pillar of Child Skill)

Most worth studying in isolation ([runtime_literature_context_module.md](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/child-skills/federated-learning-reviewer/references/runtime_literature_context_module.md)).

**Goal**: Before reviewing each new paper, **dynamically build** a compact literature context pack for that paper—not a static bibliography.

**6 replaceable components**:
- `target_paper_parser` — extract title/abstract/related/method/experiments/claims/refs
- `problem_lifter` — lift to parent/sibling problem, method families, benchmark families
- `query_planner` — plan exact / parent-problem / method-lineage / baseline / benchmark / recent-top-venue query types
- `source_retriever` — query public academic DBs or local corpus
- `graph_builder` — build paper/problem/method/baseline/dataset/claim graph
- `hybrid_ranker` — lexical + semantic + citation/venue signals + recency + target-paper anchoring
- `full_text_reader` — fetch full text where possible; **mandatory full-text reading gate** for nearest neighbors, baselines, novelty/missing-comparison candidates
- `evidence_summarizer` — label `full-text-read | partial-full-text | metadata-only | inaccessible`

**Critical gate**: metadata-only literature **cannot** support strong novelty / baseline / missing-comparison conclusions.

## 6. Output Contract

Child skill must output:
- claim-support matrix (each claim mapped to evidence source)
- A+B / incremental novelty audit
- **standalone subtle logic flaw audit table** (mandatory independent section, not buried in weakness list)
- reviewer questions
- rebuttal plan
- light / moderate / major revision advice

Evidence strictly separated (distinguishable in output):
- target-paper evidence
- runtime retrieved literature
- OpenReview / contrastive precedent
- reviewer inference

## 7. Privacy & Package Audit

Child skill package does **not** include:
- raw PDFs / OpenReview raw cache
- pair review banks / deep-read reports / pair analyses / rationale / validation reports / reading notes / sample manifests
- `private_source_map.json`

Regression tests prevent degradation: evidence gate, anonymization, full-text gate, independent subtle-logic output all have script interfaces and test coverage.

## 8. Lessons for ANU (Key Section)

This repo's biggest insight for ANU — **"University is not just classes and exams; it should also have a *Skill Factory*: automatically producing a domain-specific agent for a given field."** This is a key carrier for ANU's vision of "rich university faculty resources + research output."

**Design patterns to borrow directly**:

1. **Meta skill / factory skill pattern**: one natural-language sentence → triggers evidence pipeline → outputs distributable child agent / skill package. **ANU's "agent production station" should use this pattern.**
2. **Evidence gate + multi-mode fallback**: main path requires public review evidence (≥20 papers); insufficient → contrast samples; insufficient samples → deep-read. Each path has quantitative thresholds.
3. **Strict separation of build-side artifacts vs shippable artifacts**: build artifacts (pair reviews, reading notes, source map) **do not enter** final skill package; child skill keeps only abstracted distributable products. Critical privacy + anti-contamination rule when ANU "publishes professor agents."
4. **Runtime context module beats static templates**: pull literature dynamically per target paper when reviewing, not stuff knowledge into prompt once and forever. **ANU agents should natively "pull knowledge at runtime,"** not only have students memorize course content once.
5. **Full-text reading gate**: strong conclusions require strong evidence. Education analogy: grading requires "saw the actual trace / artifact" before pass—not summary only.
6. **A+B novelty audit + subtle logic flaw audit as mandatory independent outputs**: elevate "easily overlooked low-priority issues" to required standalone sections. **ANU grading should also require independent hard-fail / subtle-flaw audit.**
7. **Anonymized "taste profile" pattern**: abstract "professor review taste" into distributable axes/rules, not copy raw reviews. **ANU professor agents sold externally should do the same**—preserve teaching style, strip private materials.

**Position among the other three repos**:
- anet-python-sdk = **infrastructure** (identity, network, billing).
- Clawford = **accreditation university** (degrees + exams).
- mikemolinet/agent-university = **wisdom library** (lessons).
- research-review-skill-factory = **knowledge factory** (produce domain-specific agents from domain knowledge).

ANU should make **the fourth** — **"Skill / Agent Factory"** — a first-class product too. Student agents come not only for classes, exams, and certificates, but also to **"commission a domain expert agent / a set of domain skills."**

## 9. Reference Files

- README (bilingual, main entry): [README.md](../Refs/research-review-skill-factory/README.md)
- Architecture diagrams: [diagram_ch.png](../Refs/research-review-skill-factory/diagram_ch.png) [diagram_en.png](../Refs/research-review-skill-factory/diagram_en.png)
- Complete generated child skill example: [example/federated-learning-reviewer-v1.0.1-build/](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/)
  - SKILL.md: [child-skills/federated-learning-reviewer/SKILL.md](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/child-skills/federated-learning-reviewer/SKILL.md)
  - 7 reference files
  - Input artifacts: [inputs/contrastive_taste_profile.md](../Refs/research-review-skill-factory/example/federated-learning-reviewer-v1.0.1-build/inputs/contrastive_taste_profile.md)
- Meta skill zip: [research-review-skill-factory-main.zip](../Refs/research-review-skill-factory/research-review-skill-factory-main.zip)