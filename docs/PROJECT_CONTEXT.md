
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
- RDF-faithful parser/importer implemented and validated
  offline; real Neo4j import not yet executed.

## Next milestone
See docs/RESEARCH_ROADMAP.md: P1 (stable snapshot
identity, then import into vietherb-test), P2 enrichment
layer with provenance, P3 evidence-annotated benchmark.

## Research integrity
No experimental result is accepted without evidence.
No medical claim is considered clinically validated
solely because it exists in the ontology.
