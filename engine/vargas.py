#!/usr/bin/env python3
"""Show ALL divisional (varga) charts for a person in one go.

The vargas are already computed and stored in each factsheet — this reader just
displays them nicely so we never hand-write a throwaway script again.

    python3 vargas.py sumana                # all vargas for sumana
    python3 vargas.py sri --chart d9        # just one chart
    python3 vargas.py sri --dasha           # + current dasha/bhukti
    python3 vargas.py --all                 # quick one-line summary of everyone
"""
import argparse
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FS_DIR = os.path.join(os.path.dirname(HERE), "factsheets")

# varga key in factsheet  ->  (label, what it governs)
VARGAS = {
    "d1":              ("D1  Rasi",        "body, whole life"),
    "d2_hora":         ("D2  Hora",        "wealth"),
    "d3_drekkana":     ("D3  Drekkana",    "siblings, courage"),
    "d4_chaturthamsa": ("D4  Chaturthamsa","home, property, settlement"),
    "d7_saptamsa":     ("D7  Saptamsa",    "children, progeny"),
    "d9_navamsa":      ("D9  Navamsa",     "spouse, marriage, dharma, strength"),
    "d10_dasamsa":     ("D10 Dasamsa",     "career, status, karma"),
    "d12_dwadasamsa":  ("D12 Dwadasamsa",  "parents, lineage"),
    "d30_trimsamsa":   ("D30 Trimsamsa",   "resilience, stress, hidden vulnerabilities"),
    "d60_shashtiamsa": ("D60 Shashtiamsa", "fine karmic blueprint, deep planetary strength"),
}
ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def _short(name):
    return name.split()[0] if name else name


def load(name):
    path = os.path.join(FS_DIR, f"{name.lower()}.json")
    if not os.path.exists(path):
        raise SystemExit(f"No factsheet for '{name}'. Available: "
                         + ", ".join(sorted(os.path.basename(p)[:-5]
                                            for p in glob.glob(os.path.join(FS_DIR, "*.json")))))
    return json.load(open(path))


def show_chart(fs, key):
    label, governs = VARGAS[key]
    block = fs[key]

    if key == "d2_hora":  # hora is a 2-value chart, not a sign chart
        print(f"\n=== {label} — {governs} ===")
        print(f"  Sun-hora: {block['sun_hora_count']}   Moon-hora: {block['moon_hora_count']}"
              f"   ({'self-made/active earner' if block['sun_hora_count'] > block['moon_hora_count'] else 'accumulated/mixed'})")
        for p in ORDER:
            print(f"    {p:8} -> {block['planets'][p]['hora']} hora")
        return

    if key == "d1":
        pls = fs["d1"]["planets"]
        lag = fs["d1"]["lagna"]
        print(f"\n=== {label} — {governs} ===  Lagna {_short(lag['rasi_name'])} "
              f"{lag['degree']} {lag['nakshatra']}")
        for p in ORDER:
            x = pls[p]
            r = "R" if x.get("retrograde") else ""
            print(f"  {p:8}{_short(x['rasi_name']):10}h{x['house']:<3}"
                  f"{x['nakshatra']:14}{x.get('dignity') or '':11}{r}")
        return

    # standard varga block (d3/d4/d7/d9/d10/d12)
    vg = block.get("vargottama", [])
    print(f"\n=== {label} — {governs} ===  Lagna {_short(block['lagna_name'])}")
    for p in ORDER:
        x = block["planets"][p]
        tag = " [vargottama]" if p in vg else ""
        print(f"  {p:8}{_short(x['rasi_name']):10}h{x['house']:<3}{x.get('dignity') or '':11}{tag}")


def show_dasha(fs):
    d = fs.get("dashas", {})
    md, ad = d.get("current_mahadasha"), d.get("current_antardasha")
    print("\n=== DASHA (Vimshottari) ===")
    if md:
        print(f"  Mahadasha: {md['lord']}  {md['start']} -> {md['end']}")
    if ad:
        print(f"  Bhukti:    {md['lord']}-{ad['lord']}  {ad['start']} -> {ad['end']}")


def main():
    ap = argparse.ArgumentParser(description="Display all divisional charts for a person.")
    ap.add_argument("name", nargs="?", help="profile name (e.g. sri, sumana)")
    ap.add_argument("--chart", help="show only one: d1,d2,d3,d4,d7,d9,d10,d12")
    ap.add_argument("--dasha", action="store_true", help="also show current dasha/bhukti")
    ap.add_argument("--all", action="store_true", help="one-line summary of everyone")
    args = ap.parse_args()

    if args.all:
        for path in sorted(glob.glob(os.path.join(FS_DIR, "*.json"))):
            fs = json.load(open(path))
            s, d = fs["summary"], fs.get("dashas", {}).get("current_mahadasha", {})
            print(f"  {os.path.basename(path)[:-5]:14} Lagna {_short(s['lagna']):9} "
                  f"Moon {_short(s['janma_rasi']):9}/{s['nakshatra']:12} "
                  f"MD {d.get('lord','?')}")
        return

    if not args.name:
        ap.error("give a name, or use --all")

    fs = load(args.name)
    print(f"{fs['meta']['name']} — {fs['meta']['dob']} {fs['meta']['time']} {fs['meta']['place']}")

    if args.chart:
        key = next((k for k in VARGAS if k.split("_")[0] == args.chart.lower()
                    or k == args.chart.lower()), None)
        if not key:
            ap.error(f"unknown chart '{args.chart}'. Options: d1 d2 d3 d4 d7 d9 d10 d12")
        show_chart(fs, key)
    else:
        for key in VARGAS:
            show_chart(fs, key)

    if args.dasha:
        show_dasha(fs)


if __name__ == "__main__":
    main()
