# Shelf Graph

A personal library catalog built as a linked-data graph. It has a browsable catalog with an interactive graph (`index.html`), a natural-language question page that runs real SPARQL in the browser (`query.html`), and an RDF model with validation and Wikidata links. Everything is static and free to host on GitHub Pages.

**Version:** 2.0 (compact model). See `CHANGELOG.md`.

**Status:** prototype. All records are unverified transcriptions from spine photos. Built with AI assistance (Claude).

## 1. Architecture

| Layer | What it does | Files |
|---|---|---|
| Catalog app | Table and graph over 63 records, with UIDs, zoom, pan, draggable nodes and a stable full-graph layout | `index.html` |
| RDF data | 12 complete records in the compact model (used by the ask page); all 63 records in `catalog-full.ttl` | `data/sample.ttl`, `data/catalog-full.ttl` |
| Validation | SHACL shapes that define a complete record | `shapes/shelf-shapes.ttl` |
| External links | Wikidata matches plus a cache of movement and influence facts | `data/wikidata-*.ttl/.trig`, `data/wikidata-overrides.csv`, `data/authority-links.json` |
| Query templates | 10 competency questions as SPARQL files | `queries/*.rq`, `templates.json` |
| Question page | Matches a question to a template, runs it in the browser | `query.html` |

## 2. Standards and tools

| Area | Used |
|---|---|
| Bibliographic model | BIBFRAME 2.0 Work class with Dublin Core Terms (creator, publisher), RDF Schema labels for titles; RDA-style element names in the web UI |
| Subjects | SKOS concepts (working labels, not LCSH) |
| Identifiers | Local UIDs: BK (book), AU (author), SU (subject), PB (publisher), SR (series) |
| Validation | SHACL, run with pySHACL |
| Query | SPARQL 1.1 |
| Formats | Turtle, TriG, JSON |
| External data | Wikidata (CC0): `skos:exactMatch` links; properties P135 (movement), P737 (influenced by) |
| Tooling | Python rdflib, GitHub Actions, GitHub Pages, Oxigraph (WebAssembly, v0.5.13) |

## 3. How it was built

1. **Capture:** two shelves were photographed and titles transcribed from the spines (AI-assisted).
2. **Prototype:** a web catalog was created with UIDs, last-name-first author headings, and a relationship graph with zoom, pan and draggable nodes.
3. **Model:** a curated subset was converted to RDF using a compact model (BIBFRAME Work, Dublin Core, SKOS). Only complete records (creator, language, form, subject, publisher) were kept.
4. **Validate:** SHACL shapes define a complete record; the sample passes, and an incomplete test record is rejected.
5. **Link:** a GitHub Actions workflow searches Wikidata for each person. It matches automatically only on a single exact human match. Others go to a review file, and decisions go in `data/wikidata-overrides.csv`. For matched people it also records direct VIAF, Library of Congress and Wikipedia links when Wikidata has them (`data/authority-links.json`); otherwise the pages fall back to search links.
6. **Query:** ten SPARQL query templates were generated with AI assistance from the competency questions, with test cases in `templates.json`.
7. **Ask:** `query.html` loads the data into Oxigraph in the browser and answers questions through the templates.
8. **Deploy:** GitHub Pages serves the static files.

Code, queries and shapes were generated with AI assistance (Claude) and checked with automated tests. Scope, requirements and review were set by the owner.

## 4. Data model

- **Work** is the only bibliographic class. It carries its title (`rdfs:label`), creators (`dcterms:creator`), publisher (`dcterms:publisher`), language, form, subjects, series, UID and verification status.
- **Agents** (people, organizations) are linked from a Work by creator, or by subject when the work is about them.
- **Subjects** are SKOS concepts; **Series** link to Works.
- **Compact by design (v2):** the Instance, Item, Title and Contribution nodes of v1 were removed. A personal catalog has no editions or separate copies to tell apart, so this gives about a third fewer triples and titles that tools can display. Trade-off: editions and translations are not modeled separately.

**Identifiers and URIs (design decision)**
- Persistent, resolvable URIs were deliberately not adopted. This is a single-owner catalog on static hosting, with no service to resolve identifiers or serve linked data.
- Records are keyed by local UIDs (BK, AU, SU, PB, SR) inside a placeholder namespace, `https://example.org/shelfgraph/` (`sg:`). The UIDs are the stable keys; the namespace is not meant to resolve.
- Consequences: no dereferencing or content negotiation, and other datasets cannot link in reliably. Links out to Wikidata, VIAF, Library of Congress and Wikipedia work normally.
- If the data is later published as linked data, replace the namespace in the data, queries, shapes and pages and keep the UIDs unchanged.

## 5. How an answer is built

1. The page loads the Turtle and TriG files into an in-browser Oxigraph store.
2. It builds an index of names from the data: authors (full name and surname), titles, subjects, publishers, languages, forms, movements.
3. The question is normalized (lowercase, accents removed) and entity mentions are found, longest first.
4. Each template is scored: the slot types it needs must be present, plus keyword cues from its trigger phrases. Ties go to the template that uses the most mentions.
5. The entity IRIs are filled into the template's `.rq` file.
6. The query runs and the results are shown with the SPARQL and any other readings. A **Copy SPARQL** button copies the exact query that ran. Clicking a result row opens a detail panel (record, connections, external links) built from the same graph.

No language model is involved at query time. Example, "Who influenced Bukowski that I own?": the query follows Bukowski's link to his Wikidata item, reads his cached "influenced by" list, keeps only influencers that are also linked to an author in your catalog, then returns that author's works (E. E. Cummings, *No Thanks*).

## 6. Unverified records

A record is a transcription from a spine photo that has not been checked against the title page. It carries `sg:verificationStatus` of `Unverified` (or `NeedsReview` if something is missing or doubtful). Question 10 lists every record whose status is not `Verified`. To verify one, check the title page (title, creator, publisher, edition) and change its status in `data/sample.ttl` to `sg:Verified`. Edition, year and ISBN are not captured yet.

## 7. Scaling the query layer

| Option | Effort | Trade-off |
|---|---|---|
| More templates | One `.rq` plus a `templates.json` entry each | Reliable and free; you write each question |
| SPARQL box | A text area that runs any query | Free; needs SPARQL knowledge |
| AI-written SPARQL | A model turns any question into a query from the model description | Most flexible; needs an API key or in-browser model; less reliable |
| Precomputed answers | Build step saves answers as JSON | Fast, no engine; covers only prepared questions |
| Other engines | Comunica (JavaScript) or Pyodide (rdflib) | Alternatives to Oxigraph; heavier |
| Hosted endpoint | Fuseki or Oxigraph server | Public SPARQL address; needs hosting and upkeep |

If adding AI-written queries: give the model the class and property list, allow `SELECT` only, parse before running, add a `LIMIT`, always show the query, and fall back to templates on failure.

## 8. Moving to another graph database

**RDF stores** (Apache Jena Fuseki, Oxigraph server, GraphDB, Virtuoso, Stardog, Amazon Neptune): queries are standard SPARQL 1.1 and move unchanged.
1. Create a repository or dataset.
2. Load `sample.ttl` and `wikidata-matches.ttl` into the default graph.
3. Load `wikidata-cache.trig` so its triples land in the named graph `https://example.org/shelfgraph/wikidata-cache`.
4. Run each `.rq` file with its slots filled and compare counts with the tests in `templates.json`.
5. Validate with SHACL (built in on some stores, otherwise pySHACL).
6. To keep `query.html`, replace the in-browser `store.query` call with a request to the store's `/sparql` endpoint, and configure CORS and read-only access.
- *Watch for:* some stores treat the default graph as the union of all graphs, which changes results.

**Property graph** (Neo4j): not SPARQL. Import the RDF with the neosemantics plugin, rewrite each query in Cypher, and map SHACL rules to constraints. Better for graph algorithms and visuals, but the BIBFRAME and SKOS semantics become labels and properties. Check current free-tier terms before choosing a hosted option.

## 9. Known limits

- The ask page reads the 12-record sample; the web catalog and `data/catalog-full.ttl` have all 63 records, 47 of which have no publisher yet.
- The publisher of *Translating Neruda* comes from title knowledge, not the spine.
- Subjects are working labels, not LCSH.
- Editions, translations and individual copies are not modeled (v2).
- No OWL reasoning is used; inference is limited to SPARQL property paths such as `skos:narrower*`.
- The question page covers ten question shapes, for any entity in the data.
- Wikidata facts are claims from a snapshot dated 2026-12-12.
- `query.html` loads Oxigraph from a CDN (jsDelivr).
- Identifiers are local and do not resolve on the web (see section 4).

## Repository layout

```
index.html                  catalog + graph
query.html                  ask questions
templates.json              question templates and tests
CHANGELOG.md                version history
data/                       sample.ttl, catalog-full.ttl, wikidata-matches.ttl, wikidata-cache.trig,
                            wikidata-overrides.csv, reconciliation-review.csv
shapes/shelf-shapes.ttl     SHACL
queries/q01..q10-*.rq       SPARQL templates
scripts/reconcile_wikidata.py
.github/workflows/          reconcile.yml, pages.yml
```

## Challenges encountered and resolved

- Angled or partly hidden spines in photos: uncertain titles and missing publishers
- Full graph too crowded to read
- Full graph nearly invisible: low-contrast colors and widely spread nodes
- Graph nodes not clickable after a rebuild of the catalog page
- Ask page showing nine example questions for ten question types
- Result rows on the ask page not opening a detail panel
- GitHub Pages not deploying (greyed-out Save button, missing workflow)
- Wikidata SPARQL service returning 502 errors during reconciliation
- Wikidata rate limiting (429 errors) from shared GitHub servers
- Ambiguous or incorrect automatic matches (common names, label mismatches, no Wikidata item for one author)
- No owned influencer available to demonstrate the influence question
- Movement and influence queries untestable before real Wikidata data existed
- Browser-side database not testable in the build environment
- VIAF and Library of Congress links opening search pages
- Site serving stale data after reconciliation updated the repository
- Titles hidden behind nested resources, so database browsers showed only identifiers
- Model heavier than a personal catalog needs
