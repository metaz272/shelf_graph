#!/usr/bin/env python3
"""Reconcile catalog people against Wikidata and cache a few properties.

Reads   data/sample.ttl, optional data/wikidata-overrides.csv (columns: uid,qid)
Writes  data/wikidata-matches.ttl      skos:exactMatch links (Wikidata, VIAF, LC) + status
        data/authority-links.json      direct links per person, used by index.html
        data/wikidata-cache.trig       movement (P135) and influenced-by (P737) facts
        data/reconciliation-review.csv candidates for people needing a human decision

A person is matched automatically only when exactly one human on Wikidata has an
identical label. Anything else goes to the review file; fix it by adding a row
(uid,qid) to data/wikidata-overrides.csv and re-running.
Use qid "none" for a person who has no Wikidata item; they are then marked NoMatch.
"""
import csv, datetime, json, pathlib, sys, time, urllib.parse
import requests
from rdflib import Dataset, Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD
from rdflib.namespace import FOAF, SKOS

SG = Namespace("https://example.org/shelfgraph/")
BF = Namespace("http://id.loc.gov/ontologies/bibframe/")
WD = Namespace("http://www.wikidata.org/entity/")
WDT = Namespace("http://www.wikidata.org/prop/direct/")
API = "https://www.wikidata.org/w/api.php"
HEAD = {"User-Agent": "shelf-graph/0.1 (https://github.com/metaz272/shelf_graph; personal library catalog)"}
PROPS = ["P135", "P737"]  # movement, influenced by
PAUSE = 1.0               # seconds between calls, to stay polite


def get(**params):
    """Call the Wikidata API, retrying politely on rate limits and server errors."""
    for attempt in range(6):
        try:
            r = requests.get(API, params=params, headers=HEAD, timeout=30)
        except (requests.ConnectionError, requests.Timeout):
            time.sleep(min(2 ** attempt * 3, 60))
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            ra = r.headers.get("Retry-After", "")
            wait = int(ra) if ra.isdigit() else 2 ** attempt * 3
            print(f"Wikidata returned {r.status_code}; waiting {min(wait, 60)}s", flush=True)
            time.sleep(min(wait, 60))
            continue
        r.raise_for_status()
        time.sleep(PAUSE)
        return r.json()
    raise RuntimeError("Wikidata kept refusing requests; try again later")


def search(name):
    d = get(action="wbsearchentities", search=name, language="en", type="item", limit=7, format="json")
    return [{"id": x["id"], "label": x.get("label", ""), "description": x.get("description", "")} for x in d.get("search", [])]


def entities(ids, props, **extra):
    out = {}
    ids = sorted(set(ids))
    for i in range(0, len(ids), 50):
        d = get(action="wbgetentities", ids="|".join(ids[i:i + 50]), props=props, languages="en", format="json", **extra)
        out.update(d.get("entities", {}))
    return out


def claim_ids(entity, prop):
    ids = []
    for c in entity.get("claims", {}).get(prop, []):
        v = (c.get("mainsnak", {}).get("datavalue") or {}).get("value")
        if isinstance(v, dict) and "id" in v:
            ids.append(v["id"])
    return ids


def claim_values(entity, prop):
    vals = []
    for c in entity.get("claims", {}).get(prop, []):
        v = (c.get("mainsnak", {}).get("datavalue") or {}).get("value")
        if isinstance(v, str):
            vals.append(v)
    return vals


def people(g):
    for s in g.subjects(RDF.type, BF.Person):
        yield s, str(g.value(s, SKOS.altLabel) or g.value(s, RDFS.label))


def main(root):
    g = Graph().parse(root / "data" / "sample.ttl")
    over_file = root / "data" / "wikidata-overrides.csv"
    over = {}
    if over_file.exists():
        with over_file.open(encoding="utf-8") as f:
            over = {r["uid"].strip(): r["qid"].strip() for r in csv.DictReader(f) if r.get("qid")}

    # 1. search once per person
    todo = []
    for uri, name in people(g):
        uid = str(uri).rsplit("/", 1)[1]
        todo.append((uri, uid, name, None if uid in over else search(name)))

    # 2. one batched lookup of every candidate (and override) to learn who is human and what they link to
    ids = [c["id"] for *_, cands in todo for c in (cands or [])] + [q for q in over.values() if q.lower() != "none"]
    ents = entities(ids, "claims")
    human = {i for i, e in ents.items() if "Q5" in claim_ids(e, "P31")}

    matched, review, nomatch = {}, [], []
    for uri, uid, name, cands in todo:
        if cands is None:
            if over[uid].lower() == "none":
                nomatch.append(uri)
            else:
                matched[uri] = (over[uid], name)
            continue
        cands = [c for c in cands if c["id"] in human]
        exact = [c for c in cands if c["label"].lower() == name.lower()]
        if len(exact) == 1:
            matched[uri] = (exact[0]["id"], name)
        else:
            review.append((uri, uid, name, cands))

    # authority links for matched people: VIAF (P214), Library of Congress name authority (P244), English Wikipedia
    sl = entities([q for q, _ in matched.values()], "sitelinks", sitefilter="enwiki") if matched else {}
    auth = {}
    for uri, (qid, _) in matched.items():
        e = ents.get(qid, {})
        rec = {"wikidata": "https://www.wikidata.org/wiki/" + qid}
        viaf, lc = claim_values(e, "P214"), claim_values(e, "P244")
        title = sl.get(qid, {}).get("sitelinks", {}).get("enwiki", {}).get("title", "")
        if viaf: rec["viaf"] = "https://viaf.org/viaf/" + viaf[0]
        if lc: rec["lc"] = "https://id.loc.gov/authorities/names/" + lc[0]
        if title: rec["wikipedia"] = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
        auth[str(uri).rsplit("/", 1)[1]] = rec

    today = Literal(datetime.date.today().isoformat(), datatype=XSD.date)
    m = Graph()
    m.bind("sg", SG); m.bind("skos", SKOS)
    for uri, (qid, _) in matched.items():
        m.add((uri, SKOS.exactMatch, WD[qid]))
        m.add((uri, SG.reconciliationStatus, SG.Matched))
        m.add((uri, SG.reconciledOn, today))
        rec = auth[str(uri).rsplit("/", 1)[1]]
        for key in ("viaf", "lc"):
            if key in rec:
                m.add((uri, SKOS.exactMatch, URIRef(rec[key])))
        if "wikipedia" in rec:
            m.add((uri, FOAF.isPrimaryTopicOf, URIRef(rec["wikipedia"])))
    for uri, *_ in review:
        m.add((uri, SG.reconciliationStatus, SG.NeedsReview))
    for uri in nomatch:
        m.add((uri, SG.reconciliationStatus, SG.NoMatch))
    (root / "data" / "wikidata-matches.ttl").write_text(
        "# Generated by scripts/reconcile_wikidata.py\n\n" + m.serialize(format="turtle"), encoding="utf-8")

    # 3. cache movement / influence facts for matched people, with labels for the targets
    (root / "data" / "authority-links.json").write_text(json.dumps(auth, ensure_ascii=False, indent=2), encoding="utf-8")

    ds = Dataset()
    ds.bind("sg", SG); ds.bind("wd", WD); ds.bind("rdfs", RDFS); ds.bind("wdt", WDT)
    cache = ds.graph(SG["wikidata-cache"])
    targets = set()
    for qid, _ in matched.values():
        for prop in PROPS:
            for t in claim_ids(ents.get(qid, {}), prop):
                cache.add((WD[qid], WDT[prop], WD[t]))
                targets.add(t)
    if targets:
        for t, e in entities(targets, "labels").items():
            lab = e.get("labels", {}).get("en", {}).get("value")
            if lab:
                cache.add((WD[t], RDFS.label, Literal(lab, lang="en")))
    (root / "data" / "wikidata-cache.trig").write_text(
        "# Generated by scripts/reconcile_wikidata.py (data from Wikidata, CC0)\n\n" + ds.serialize(format="trig"), encoding="utf-8")

    with (root / "data" / "reconciliation-review.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["uid", "name", "candidate_qid", "candidate_label", "candidate_description"])
        for _, uid, name, cands in review:
            for c in cands or [{"id": "", "label": "", "description": "no human candidates found"}]:
                w.writerow([uid, name, c["id"], c["label"], c["description"]])
    print(f"matched {len(matched)}, no match {len(nomatch)}, need review {len(review)}, cache triples {len(cache)}")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1])
