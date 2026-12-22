# Changelog

## v2.0.0: compact model
- Removed the Instance, Item, Title and Contribution nodes. A Work now carries its title (`rdfs:label`), `dcterms:creator` and `dcterms:publisher` directly.
- About a third fewer triples: full catalog 1,499 to 961, sample 369 to 245.
- Updated the SHACL shapes, nine query files and the ask page to match. All ten template questions return the same results as in v1.
- Added a Copy SPARQL button to the ask page.
- Breaking: v1 data, queries and shapes do not work with v2 files, and the reverse. Replace them together.
- Unchanged: the catalog page, Wikidata reconciliation, authority links, `templates.json`, `q08-movement-members.rq`.

## v1.0.0: original model
- BIBFRAME Work, Instance and Item model.
- 63-record web catalog, 12-record RDF sample, ten query templates, SHACL shapes.
- Wikidata reconciliation and authority links, ask page running Oxigraph in the browser.
