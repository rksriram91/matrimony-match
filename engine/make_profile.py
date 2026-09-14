#!/usr/bin/env python3
"""Build a person's jathagam profile (.md) and raw data (.json) from birth details.

Usage:
    python3 make_profile.py --name "Priya" --gender F \
            --dob 1995-06-14 --time 09:25 --place Madurai

    # if the place isn't in the built-in list, give coordinates:
    python3 make_profile.py --name "Ravi" --gender M \
            --dob 1990-03-02 --time 22:10 --lat 9.17 --lon 77.87 --tz 5.5
"""
import argparse
import datetime
import json
import os
import re
import sys

import astro
import dosha
import interpret
import interpret_house
import places
import tables as T

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROFILE_DIR = os.path.join(ROOT, "profiles")
DATA_DIR = os.path.join(ROOT, "data")


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--gender", required=True, help="M or F")
    ap.add_argument("--dob", required=True, help="YYYY-MM-DD")
    ap.add_argument("--time", required=True, help="HH:MM (24h, local birth time)")
    ap.add_argument("--place", help="city name (looked up offline)")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tz", type=float, help="timezone offset hours (default 5.5 IST)")
    return ap.parse_args()


def resolve_location(args):
    if args.lat is not None and args.lon is not None:
        tz = args.tz if args.tz is not None else 5.5
        return args.lat, args.lon, tz, (args.place or f"{args.lat},{args.lon}")
    if args.place:
        found = places.lookup(args.place)
        if found:
            lat, lon, tz = found
            if args.tz is not None:
                tz = args.tz
            return lat, lon, tz, args.place
    sys.exit(f"ERROR: could not resolve place '{args.place}'. "
             f"Pass --lat --lon (and --tz) explicitly.")


def planet_table(chart):
    lines = ["| Graha | Rasi (sign) | Degree | Nakshatra | Padam | House | Retro |",
             "|-------|-------------|--------|-----------|-------|-------|-------|"]
    # Lagna first
    L = chart["lagna"]
    lines.append(f"| **Lagna** | {L['rasi_name']} | {L['deg_in_sign']} | "
                 f"{L['nakshatra_name']} | {L['pada']} | 1 | — |")
    for name in astro.GRAHA_ORDER:
        d = chart["planets"][name]
        retro = "℞" if d.get("retrograde") else "—"
        lines.append(f"| {name} | {d['rasi_name']} | {d['deg_in_sign']} | "
                     f"{d['nakshatra_name']} | {d['pada']} | {d['house']} | {retro} |")
    return "\n".join(lines)


def navamsa_table(nav):
    lines = ["| Graha | D9 Rasi | D9 House | Vargottama |",
             "|-------|---------|----------|------------|"]
    lines.append(f"| **Lagna** | {nav['lagna_name']} | 1 | — |")
    for name in astro.GRAHA_ORDER:
        d = nav["planets"][name]
        vg = "✓" if name in nav["vargottama"] else "—"
        lines.append(f"| {name} | {d['rasi_name']} | {d['house']} | {vg} |")
    return "\n".join(lines)


def navamsa_marriage_note(nav, gender):
    """Read the D9 for marriage: D9 7th house + spouse karaka in D9."""
    lagna = nav["lagna"]
    seventh = (lagna + 6) % 12
    seventh_lord = T.RASI_LORD[seventh]
    occ = [p for p in astro.GRAHA_ORDER if nav["planets"][p]["house"] == 7]
    lines = [f"- **D9 Lagna:** {T.RASIS[lagna]}. **D9 7th house (spouse):** {T.RASIS[seventh]}, lord {seventh_lord}."]
    if occ:
        lines.append(f"- Planets in the D9 7th house: {', '.join(occ)} — strongly shape the spouse and married life.")
    else:
        lines.append("- D9 7th house is unoccupied — read via its lord and aspects.")
    karaka = "Venus" if gender.upper().startswith("M") else "Jupiter"
    kd = nav["planets"][karaka]
    lines.append(f"- **{karaka}** (spouse karaka) in D9 sits in {kd['rasi_name']} (D9 house {kd['house']}).")
    if nav["vargottama"]:
        lines.append(f"- **Vargottama (same sign in D1 & D9), i.e. strengthened:** {', '.join(nav['vargottama'])}.")
    return "\n".join(lines)


def d4_table(d4):
    lines = ["| Graha | D4 Rasi | D4 House |", "|-------|---------|----------|"]
    lines.append(f"| **Lagna** | {d4['lagna_name']} | 1 |")
    for name in astro.GRAHA_ORDER:
        dd = d4["planets"][name]
        lines.append(f"| {name} | {dd['rasi_name']} | {dd['house']} |")
    return "\n".join(lines)


def d4_residence_note(d4):
    """Read the D4 for home vs away/foreign residence."""
    lagna = d4["lagna"]
    fourth = (lagna + 3) % 12
    fourth_lord = T.RASI_LORD[fourth]
    fl_house = d4["planets"][fourth_lord]["house"]
    in_4th = [p for p in astro.GRAHA_ORDER if d4["planets"][p]["house"] == 4]
    in_12th = [p for p in astro.GRAHA_ORDER if d4["planets"][p]["house"] == 12]
    moon_h = d4["planets"]["Moon"]["house"]

    lines = [f"- **D4 Lagna:** {T.RASIS[lagna]}. **D4 4th house (home/property):** {T.RASIS[fourth]}, lord {fourth_lord} (in D4 house {fl_house})."]
    lines.append(f"- **Home (D4 4th):** {', '.join(in_4th) if in_4th else 'no planets'}. "
                 f"**Away/foreign (D4 12th):** {', '.join(in_12th) if in_12th else 'no planets'}.")
    lines.append(f"- The Moon (comfort/where one settles) is in D4 house {moon_h}.")

    # Simple synthesis: weigh 4th (rooted) vs 9th/12th (away/foreign)
    malefics = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
    away_flags = len(in_12th) + (1 if moon_h in (9, 12) else 0) + (1 if fl_house in (9, 12) else 0)
    root_flags = len(in_4th) + (1 if moon_h in (1, 4) else 0) + (1 if fl_house in (1, 4, 10) else 0)
    if away_flags > root_flags:
        verdict = "leans toward **residence away from birthplace / possibly foreign** (12th–9th emphasis in D4)."
    elif root_flags > away_flags:
        verdict = "leans toward **rooted at home / native soil** (strong D4 4th emphasis)."
    else:
        verdict = "is **mixed** — capable of settling either at home or away depending on circumstances."
    lines.append(f"- **Net (D4):** residence {verdict}")
    return "\n".join(lines)


def dosha_section(md, papa):
    lines = []
    if md["present"]:
        where = ", ".join(f"{k} (house {v})" for k, v in md["hits"].items())
        lines.append(f"- **Chevvai / Mangal Dosham: PRESENT** — Mars in a dosha house from {where}.")
        canc = md["cancellation"]
        if canc["factors"]:
            lines.append(f"- **Cancellation (parihara) — {canc['level']}:**")
            for f in canc["factors"]:
                lines.append(f"    - {f}")
            if md["effective"]:
                lines.append("- **Net:** dosha is *reduced but not fully cancelled* — still weigh it in matching.")
            else:
                lines.append("- **Net:** dosha is *effectively cancelled* by the above.")
        else:
            lines.append("- **Cancellation:** none found — dosha stands; match with a Manglik or seek remedies.")
    else:
        lines.append("- **Chevvai / Mangal Dosham: Not present.**")
    lines.append(f"- **Papa points (malefic affliction):** total **{papa['total']}** "
                 f"— from Lagna {papa['breakdown']['Lagna']['points']}, "
                 f"Moon {papa['breakdown']['Moon']['points']}, "
                 f"Venus {papa['breakdown']['Venus']['points']} "
                 f"(used for Papa Samyam balancing in matches).")
    return "\n".join(lines)


def build():
    args = parse_args()
    lat, lon, tz, place_label = resolve_location(args)

    y, m, d = map(int, args.dob.split("-"))
    hh, mm = map(int, args.time.split(":"))
    chart = astro.compute_chart(y, m, d, hh, mm, lat, lon, tz)

    moon = chart["planets"]["Moon"]

    # Dasha
    seq, balance, start_lord = astro.vimshottari(moon["lon"], chart["jd"])
    now = datetime.date.today()
    import swisseph as swe
    now_jd = swe.julday(now.year, now.month, now.day, 12.0, swe.GREG_CAL)
    cur = astro.current_dasha(seq, now_jd)

    gen = interpret.general_predictions(chart, args.gender)
    marr_text, _md_txt, seventh_sign, seventh_lord = interpret.marriage_predictions(chart, args.gender)
    note = interpret.practical_note(chart, args.gender)
    houses = interpret_house.house_by_house(chart)

    # Richer dosha picture (single source of truth for matching)
    md = dosha.mangal_analysis(chart["planets"], chart["lagna"]["rasi"])
    papa = dosha.papa_points(chart["planets"], chart["lagna"]["rasi"])
    nav = astro.navamsa_chart(chart)
    d4 = astro.chaturthamsa_chart(chart)

    slug = slugify(args.name)
    os.makedirs(PROFILE_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    # ---- JSON (used by the matcher) ----
    data = {
        "name": args.name, "slug": slug, "gender": args.gender.upper()[0],
        "dob": args.dob, "time": args.time, "place": place_label,
        "lat": lat, "lon": lon, "tz": tz,
        "rasi": moon["rasi"], "rasi_name": moon["rasi_name"],
        "nakshatra": moon["nakshatra"], "nakshatra_name": moon["nakshatra_name"],
        "pada": moon["pada"],
        "lagna_rasi": chart["lagna"]["rasi"], "lagna_name": chart["lagna"]["rasi_name"],
        "mangal_dosha": md,
        "papa": papa,
        "navamsa": nav,
        "chaturthamsa": d4,
        "planets": {k: {"rasi": v["rasi"], "nakshatra": v["nakshatra"],
                        "house": v["house"], "lon": v["lon"]}
                    for k, v in chart["planets"].items()},
    }
    with open(os.path.join(DATA_DIR, f"{slug}.json"), "w") as f:
        json.dump(data, f, indent=2)

    # ---- Markdown profile ----
    cur_line = "—"
    if cur:
        ly, lm, ld = astro.jd_to_ymd(cur[1])
        ey, em, ed = astro.jd_to_ymd(cur[2])
        cur_line = f"{cur[0]} Mahadasha ({ly}-{lm:02d} → {ey}-{em:02d})"

    md_out = f"""# Jathagam — {args.name}

| Field | Value |
|-------|-------|
| Gender | {'Female' if data['gender']=='F' else 'Male'} |
| Date of birth | {args.dob} |
| Time of birth | {args.time} |
| Place | {place_label}  ({lat:.4f}, {lon:.4f}, TZ {tz:+.1f}) |
| Ayanamsa (Lahiri) | {chart['ayanamsa']}° |
| **Janma Rasi (Moon sign)** | **{moon['rasi_name']}** ({T.RASIS_TAMIL[moon['rasi']]}) |
| **Janma Nakshatra** | **{moon['nakshatra_name']}** ({T.NAKSHATRAS_TAMIL[moon['nakshatra']]}), Padam {moon['pada']} |
| Lagna (Ascendant) | {chart['lagna']['rasi_name']} |
| Current Dasha | {cur_line} |
| Chevvai / Mangal Dosham | {('PRESENT — ' + ('effectively cancelled' if not md['effective'] else md['cancellation']['level'] + ' cancellation') if md['present'] else 'Not present')} |
| Papa points | {papa['total']} |

## Planetary Positions (Rasi chart, sidereal / Lahiri)

{planet_table(chart)}

*℞ = retrograde. House counted from Lagna (whole-sign).*

## General Predictions

{gen}

## House-by-House Analysis (Bhava)

Each house is read through (1) the sign on it and where its lord sits, (2) any planets placed in it, and (3) planets aspecting it.

{houses}

## Marriage-Life Predictions

7th house is the house of marriage and partnership.

{marr_text}

## Dosha Analysis (Chevvai / Mangal + Papa)

{dosha_section(md, papa)}

## Navamsa (D9) — the marriage & dharma chart

The D9 refines marriage, spouse and the "fruit" of the chart. Planets vargottama (same sign in D1 & D9) are notably strengthened.

{navamsa_table(nav)}

{navamsa_marriage_note(nav, args.gender)}

## Chaturthamsa (D4) — home, property & residence

The D4 is the classical chart for home, land, fixed assets and where one settles. The 4th house = homeland/roots; the 12th = residence away/foreign.

{d4_table(d4)}

{d4_residence_note(d4)}

## Practical Note

{note}

---
*Generated by the matrimony-match engine (Swiss Ephemeris, Lahiri ayanamsa). For guidance/analysis, not a substitute for a professional astrologer.*
"""
    path = os.path.join(PROFILE_DIR, f"{slug}.md")
    with open(path, "w") as f:
        f.write(md_out)

    print(f"✓ Profile written: profiles/{slug}.md")
    print(f"✓ Data written:    data/{slug}.json")
    print(f"  Rasi: {moon['rasi_name']}  |  Nakshatra: {moon['nakshatra_name']} padam {moon['pada']}  |  "
          f"Mangal dosha: {'yes' if md['present'] else 'no'}")


if __name__ == "__main__":
    build()
