
# Vietherb GraphRAG — Project Context

## Research objective
Develop an advanced GraphRAG system grounded in the
Vietherb OWL/RDF ontology to reduce hallucinations
in Vietnamese medicinal plant question answering.

Target: Q1/Q2 peer-reviewed publication.

## Research priorities
1. Faithful RDF/OWL parsing and graph transformation.
2. Ontology-aware knowledge graph construction.
3. Evidence-grounded hybrid retrieval.
4. Provenance-aware answer generation.
5. Reproducible experiments and ablation studies.

## Technology
Windows 11, Python 3.15, RDFLib 7.6.0,
Neo4j driver 6.4.1, Neo4j Desktop, Git, VS Code.

Project root: D:\KGVHerb (formerly D:\vietherb_rag)
Ontology source: src/VHO.owl
Research roadmap: docs/RESEARCH_ROADMAP.md
Neo4j data: D:\Neo4jData

## Current status
See docs/HANDOFF.md (single source of truth for status).
- VHO.owl analysed: a taxonomy (1262 classes, 0 object
  properties), not a full entity-relation KG.
- RDF-faithful parser/importer implemented; VHO imported
  into vietherb-test and validated on the real server
  (2026-12-10).
- Layer 2 (enrichment with provenance) in progress (P2):
  see docs/KG_LAYER2_PILOT.md. A trial plan of 300 species
  is in vietherb-test and validated (2026-12-28); the pilot
  of about 80 species waits for the book annotation.
- Benchmark design is a draft: docs/BENCHMARK_DESIGN.md.
  Question templates, scoring and tests exist; no question
  has been selected yet.
- Method design (systems to compare, criteria set in advance,
  closest related work) is a draft: docs/METHOD_DESIGN.md.
  No LLM has been run yet.
- A CC0 source of recorded plant uses was found and is not
  used yet: docs/USES_DATA.md. A recorded use is never
  evidence that a plant works.
- Read docs/PAPER_SPECIES_CHECK.md before using LOTUS
  records as gold answers: some cited papers name another
  species than the record.
- Audit of all conclusions so far: docs/AUDIT_2026-12-14.md.

## Next milestone
See docs/RESEARCH_ROADMAP.md: finish P2 (book names, pilot
species), then P3 evidence-annotated benchmark.

## Research integrity
No experimental result is accepted without evidence.
No medical claim is considered clinically validated
solely because it exists in the ontology.
