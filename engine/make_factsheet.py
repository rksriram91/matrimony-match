#!/usr/bin/env python3
"""Build the structured Chart Fact Sheet (JSON) — the contract for the LLM layer.

Usage:
    python3 make_factsheet.py --name "Sri" --gender M \
            --dob 1991-12-03 --time 05:25 --place Chennai
    python3 make_factsheet.py --name "X" --gender F \
            --dob 1990-01-01 --time 06:00 --lat 13.08 --lon 80.27 --tz 5.5
"""
import argparse
import json
import os
import re
import sys

import factsheet
import places

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FS_DIR = os.path.join(ROOT, "factsheets")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def resolve(args):
    if args.lat is not None and args.lon is not None:
        return args.lat, args.lon, (args.tz if args.tz is not None else 5.5), (args.place or f"{args.lat},{args.lon}")
    if args.place:
        found = places.lookup(args.place)
        if found:
            lat, lon, tz = found
            return lat, lon, (args.tz if args.tz is not None else tz), args.place
    sys.exit(f"ERROR: could not resolve place '{args.place}'. Pass --lat --lon (--tz).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--gender", required=True)
    ap.add_argument("--dob", required=True)
    ap.add_argument("--time", required=True)
    ap.add_argument("--place")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tz", type=float)
    args = ap.parse_args()

    lat, lon, tz, label = resolve(args)
    fs = factsheet.build_factsheet(args.name, args.gender, args.dob, args.time, lat, lon, tz, label)

    os.makedirs(FS_DIR, exist_ok=True)
    slug = slugify(args.name)
    path = os.path.join(FS_DIR, f"{slug}.json")
    with open(path, "w") as f:
        json.dump(fs, f, indent=2)
    print(f"✓ factsheets/{slug}.json")
    print(f"  {len(fs['houses'])} houses · {len(fs['yogas'])} yogas · "
          f"dasha now: {fs['summary']['current_mahadasha']} · "
          f"papa {fs['summary']['papa_total']} · "
          f"mangal effective: {fs['summary']['mangal_dosha_effective']}")


if __name__ == "__main__":
    main()
