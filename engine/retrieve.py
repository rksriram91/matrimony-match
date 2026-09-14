#!/usr/bin/env python3
"""Fact-triggered retrieval over the structured rules KB.

Given a fact sheet, evaluate each rule's conditions against the ACTUAL chart
placements and return the matched rules with citations. No embeddings needed —
this is the precise, cheap half of the RAG layer (semantic/vector search over
source texts is the future addition).

    python3 retrieve.py --person sri
    python3 retrieve.py --person lavanya --domain children
    python3 retrieve.py --person sri --json      # machine-readable (feeds the LLM)
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FS_DIR = os.path.join(ROOT, "factsheets")
RULES_PATH = os.path.join(ROOT, "knowledge", "rules.json")

_CHART_KEY = {"d1": "d1", "d3": "d3_drekkana", "d9": "d9_navamsa",
              "d4": "d4_chaturthamsa", "d7": "d7_saptamsa",
              "d10": "d10_dasamsa", "d12": "d12_dwadasamsa"}


def _planets(fs, chart):
    return fs[_CHART_KEY[chart]]["planets"]


def _as_list(v):
    return v if isinstance(v, list) else [v]


def eval_condition(cond, fs):
    t = cond["type"]
    chart = cond.get("chart", "d1")

    if t == "planet_in_house":
        p = _planets(fs, chart).get(cond["planet"])
        return bool(p) and p["house"] in _as_list(cond["house"])

    if t == "planet_in_sign":
        p = _planets(fs, chart).get(cond["planet"])
        return bool(p) and cond["sign"].lower() in p["rasi_name"].lower()

    if t == "dignity":
        p = _planets(fs, chart).get(cond["planet"])
        return bool(p) and p.get("dignity") == cond["dignity"]

    if t == "lord_in_house":
        h = fs["houses"][cond["house"] - 1]
        return h["lord_house"] in _as_list(cond["in_house"])

    if t == "conjunction":
        ps = _planets(fs, chart)
        rasis = {ps[pl]["rasi"] for pl in cond["planets"] if pl in ps}
        return len(rasis) == 1 and len(cond["planets"]) > 1

    if t == "vargottama":
        block = fs[_CHART_KEY[cond.get("chart", "d9")]]
        return cond["planet"] in block.get("vargottama", [])

    if t == "yoga":
        return any(cond["name"].lower() in y["name"].lower() for y in fs.get("yogas", []))

    if t == "hora":
        p = fs["d2_hora"]["planets"].get(cond["planet"])
        return bool(p) and p["hora"] == cond["hora"]

    if t == "hora_majority":
        d2 = fs["d2_hora"]
        if cond["hora"] == "Sun":
            return d2["sun_hora_count"] > d2["moon_hora_count"]
        return d2["moon_hora_count"] > d2["sun_hora_count"]

    if t == "mangal_dosha":
        md = fs["dosha"]["mangal"]
        ok = True
        if "present" in cond:
            ok = ok and md["present"] == cond["present"]
        if "effective" in cond:
            ok = ok and md["effective"] == cond["effective"]
        return ok

    return False


def _why(cond, fs):
    """Human-readable summary of a matched condition."""
    t = cond["type"]
    chart = cond.get("chart", "d1")
    tag = "" if chart == "d1" else f" [{chart.upper()}]"
    if t == "planet_in_house":
        return f"{cond['planet']} in house {cond['house']}{tag}"
    if t == "planet_in_sign":
        return f"{cond['planet']} in {cond['sign']}{tag}"
    if t == "dignity":
        return f"{cond['planet']} is {cond['dignity']}{tag}"
    if t == "lord_in_house":
        return f"lord of house {cond['house']} in house {cond['in_house']}"
    if t == "conjunction":
        return f"{' + '.join(cond['planets'])} conjunct{tag}"
    if t == "vargottama":
        return f"{cond['planet']} vargottama"
    if t == "yoga":
        return f"{cond['name']} yoga present"
    if t == "hora":
        return f"{cond['planet']} in {cond['hora']}'s hora [D2]"
    if t == "hora_majority":
        return f"majority of planets in {cond['hora']}'s hora [D2]"
    if t == "mangal_dosha":
        return "Mangal dosha " + ("present" if cond.get("present") else "") + \
               (" but cancelled" if cond.get("effective") is False else "")
    return t


def retrieve(fs, domain=None):
    rules = json.load(open(RULES_PATH))["rules"]
    matched = []
    for r in rules:
        if domain and domain not in r.get("domain", []):
            continue
        if all(eval_condition(c, fs) for c in r["conditions"]):
            matched.append({
                "id": r["id"],
                "effect": r["effect"],
                "domain": r["domain"],
                "source": r["source"],
                "tradition": r["tradition"],
                "weight": r["weight"],
                "matched_on": [_why(c, fs) for c in r["conditions"]],
            })
    matched.sort(key=lambda x: x["weight"], reverse=True)
    return matched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--person", required=True)
    ap.add_argument("--domain", help="filter: marriage/children/career/temperament/settlement")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    fs = json.load(open(os.path.join(FS_DIR, f"{args.person}.json")))
    hits = retrieve(fs, args.domain)

    if args.json:
        print(json.dumps(hits, indent=2))
        return

    dom = f" [{args.domain}]" if args.domain else ""
    print(f"Rules triggered for {fs['meta']['name']}{dom}: {len(hits)}\n")
    for h in hits:
        print(f"• ({h['weight']}) {h['effect']}")
        print(f"    ↳ triggered by: {', '.join(h['matched_on'])}")
        print(f"    ↳ source: {h['source']} [{', '.join(h['domain'])}]\n")


if __name__ == "__main__":
    main()
