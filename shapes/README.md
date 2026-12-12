# Shelf Graph

A small personal library catalog built as an ontology-backed graph, with a simple web version for browsing.

## Contents
| Path | Purpose |
|---|---|
| `index.html` | Version 1: table plus interactive graph of the original ~55 records (data embedded) |
| `data/sample.ttl` | Curated RDF sample: 11 complete records (BIBFRAME + SKOS) |
| `data/test-fixture-wikidata.trig` | Synthetic Wikidata cache used only to test queries Q8 and Q9 |
| `shapes/shelf-shapes.ttl` | SHACL shapes that define a complete record |
| `queries/*.rq` | Ten SPARQL query templates |
| `templates.json` | Competency questions, trigger phrasings, test cases |

## Model
- **BIBFRAME:** Work, Instance and Item for each title, with contributions and publication activity.
- **SKOS:** working subject concepts (not LCSH).
- **Complete record:** title, creator, language, form, at least one subject, a UID, a verification status, and a publisher on the Instance.
- **Verification:** all records are unverified transcriptions from spine photos.

## Decisions
- Persistent URIs are out of scope. `sg:` (`https://example.org/shelfgraph/`) is a local namespace.
- The RDF sample is deliberately small and complete instead of covering every book.

## Status
1. Done: web prototype, model, sample data, SHACL shapes, ten query templates.
2. Next: Wikidata reconciliation and real cache (replaces the fixture).
3. Next: natural-language query layer that maps questions to the templates.
