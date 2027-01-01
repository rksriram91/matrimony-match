"""Phase 1 — the Chart Fact Sheet.

Assembles EVERYTHING the deterministic engine computes into one structured,
machine-readable dict: the single contract the interpretation (LLM) layer reads.
Facts only — no verdicts. Questions like marriage / settlement / harmony are
made *derivable* via the `indicators` block (structured pointers, not judgments).
"""
import datetime
import swisseph as swe

import astro
import dosha
import interpret_house as IH
import tables as T
import yogas


def _date(jd):
    y, m, d = astro.jd_to_ymd(jd)
    return f"{y}-{m:02d}-{d:02d}"


def build_factsheet(name, gender, dob, time_str, lat, lon, tz, place_label):
    y, m, d = map(int, dob.split("-"))
    hh, mm = map(int, time_str.split(":"))
    chart = astro.compute_chart(y, m, d, hh, mm, lat, lon, tz)
    nav = astro.navamsa_chart(chart)
    d4 = astro.chaturthamsa_chart(chart)
    d7 = astro.saptamsa_chart(chart)
    d10 = astro.dasamsa_chart(chart)
    d3 = astro.drekkana_chart(chart)
    d12 = astro.dwadasamsa_chart(chart)
    d2 = astro.hora_chart(chart)
    d16 = astro.shodasamsa_chart(chart)
    d20 = astro.vimsamsa_chart(chart)
    d24 = astro.chaturvimsamsa_chart(chart)
    d27 = astro.saptavimsamsa_chart(chart)
    d30 = astro.trimsamsa_chart(chart)
    d40 = astro.khavedamsa_chart(chart)
    d45 = astro.akshavedamsa_chart(chart)
    d60 = astro.shashtiamsa_chart(chart)
    lagna_dps = astro.lagna_speed_deg_per_sec(chart["jd"], lat, lon)
    time_precision = astro.varga_time_precision(chart["lagna"]["lon"], lagna_dps)
    planets = chart["planets"]
    lagna_rasi = chart["lagna"]["rasi"]

    def varga_block(v):
        return {
            "lagna": v["lagna"], "lagna_name": v["lagna_name"],
            "planets": {p: {"rasi": x["rasi"], "rasi_name": x["rasi_name"],
                            "house": x["house"], "dignity": T.dignity(p, x["rasi"])}
                        for p, x in v["planets"].items()},
            "vargottama": v.get("vargottama", []),
        }

    # ---- D1 planets (with dignity + nature) ----
    d1_planets = {}
    for pname, det in planets.items():
        d1_planets[pname] = {
            "lon": det["lon"], "rasi": det["rasi"], "rasi_name": det["rasi_name"],
            "degree": det["deg_in_sign"], "nakshatra": det["nakshatra_name"],
            "pada": det["pada"], "house": det["house"],
            "retrograde": bool(det.get("retrograde", False)),
            "dignity": T.dignity(pname, det["rasi"]),
            "nature": T.PLANET_NATURE[pname],
        }

    # ---- Houses ----
    houses = []
    for h in range(1, 13):
        sign = (lagna_rasi + h - 1) % 12
        lord = T.RASI_LORD[sign]
        occ = [p for p in astro.GRAHA_ORDER if planets[p]["house"] == h]
        asp = [{"planet": p, "aspect": f"{off}th"} for p, off in IH._aspecting_planets(chart, h)]
        houses.append({
            "house": h, "sign": sign, "sign_name": T.RASIS[sign],
            "type": IH._house_class(h), "significations": IH.HOUSE_TITLE[h],
            "lord": lord, "lord_house": planets[lord]["house"],
            "lord_dignity": T.dignity(lord, planets[lord]["rasi"]),
            "occupants": occ, "aspected_by": asp,
        })

    # ---- Dashas ----
    seq, balance, start_lord = astro.vimshottari(planets["Moon"]["lon"], chart["jd"])
    today = datetime.date.today()
    now_jd = swe.julday(today.year, today.month, today.day, 12.0, swe.GREG_CAL)
    cur = astro.current_dasha(seq, now_jd)
    current_maha = current_antar = None
    if cur:
        current_maha = {"lord": cur[0], "start": _date(cur[1]), "end": _date(cur[2])}
        ad_seq = astro.antardasha_seq(cur[0], cur[1])
        for adlord, s, e in ad_seq:
            if s <= now_jd < e:
                current_antar = {"lord": adlord, "start": _date(s), "end": _date(e)}
                break
    dashas = {
        "system": "Vimshottari",
        "balance_years_at_birth": round(balance, 3),
        "sequence": [{"lord": l, "start": _date(s), "end": _date(e)} for l, s, e in seq],
        "current_mahadasha": current_maha,
        "current_antardasha": current_antar,
    }

    # ---- Dosha + Papa ----
    md = dosha.mangal_analysis(planets, lagna_rasi)
    papa = dosha.papa_points(planets, lagna_rasi)

    # ---- Yogas ----
    yoga_list = yogas.detect(chart)

    # ---- Karakas ----
    spouse_karaka = "Venus" if gender.upper().startswith("M") else "Jupiter"

    # ---- Indicators (structured pointers only; NO verdicts) ----
    seventh = (lagna_rasi + 6) % 12
    twelfth = (lagna_rasi + 11) % 12
    d4_4th = [p for p in astro.GRAHA_ORDER if d4["planets"][p]["house"] == 4]
    d4_12th = [p for p in astro.GRAHA_ORDER if d4["planets"][p]["house"] == 12]
    indicators = {
        "marriage": {
            "seventh_sign": T.RASIS[seventh],
            "seventh_lord": T.RASI_LORD[seventh],
            "seventh_lord_house": planets[T.RASI_LORD[seventh]]["house"],
            "planets_in_7th": [p for p in astro.GRAHA_ORDER if planets[p]["house"] == 7],
            "venus_house": planets["Venus"]["house"],
            "jupiter_house": planets["Jupiter"]["house"],
            "spouse_karaka": spouse_karaka,
            "spouse_karaka_house": planets[spouse_karaka]["house"],
            "spouse_karaka_vargottama": spouse_karaka in nav["vargottama"],
            "d9_seventh_sign": T.RASIS[(nav["lagna"] + 6) % 12],
            "d9_seventh_lord": T.RASI_LORD[(nav["lagna"] + 6) % 12],
            "mangal_dosha_effective": md["effective"],
            "papa_total": papa["total"],
        },
        "settlement": {
            "twelfth_sign": T.RASIS[twelfth],
            "twelfth_lord": T.RASI_LORD[twelfth],
            "twelfth_lord_house": planets[T.RASI_LORD[twelfth]]["house"],
            "planets_in_12th": [p for p in astro.GRAHA_ORDER if planets[p]["house"] == 12],
            "moon_house": planets["Moon"]["house"],
            "rahu_house": planets["Rahu"]["house"],
            "d4_4th_occupants": d4_4th,
            "d4_12th_occupants": d4_12th,
            "d4_12th_lord": T.RASI_LORD[(d4["lagna"] + 11) % 12],
        },
        "temperament": {
            "lagna_sign": T.RASIS[lagna_rasi],
            "moon_sign": planets["Moon"]["rasi_name"],
            "moon_nakshatra": planets["Moon"]["nakshatra_name"],
            "sun_sign": planets["Sun"]["rasi_name"],
            "moon_lord": T.RASI_LORD[planets["Moon"]["rasi"]],
        },
    }

    return {
        "version": 1,
        "meta": {
            "name": name, "gender": gender.upper()[0],
            "dob": dob, "time": time_str, "place": place_label,
            "lat": lat, "lon": lon, "tz": tz,
        },
        "computation": {
            "ayanamsa": "Lahiri", "ayanamsa_value": chart["ayanamsa"],
            "node": "Mean", "house_system": "whole-sign",
            "ephemeris": "Swiss Ephemeris (Moshier)",
            "zodiac": "sidereal",
        },
        "summary": {
            "janma_rasi": planets["Moon"]["rasi_name"],
            "nakshatra": planets["Moon"]["nakshatra_name"],
            "pada": planets["Moon"]["pada"],
            "lagna": chart["lagna"]["rasi_name"],
            "current_mahadasha": current_maha["lord"] if current_maha else None,
            "mangal_dosha_present": md["present"],
            "mangal_dosha_effective": md["effective"],
            "papa_total": papa["total"],
        },
        "d1": {
            "lagna": {"rasi": lagna_rasi, "rasi_name": chart["lagna"]["rasi_name"],
                      "degree": chart["lagna"]["deg_in_sign"],
                      "nakshatra": chart["lagna"]["nakshatra_name"],
                      "pada": chart["lagna"]["pada"]},
            "planets": d1_planets,
        },
        "houses": houses,
        "d2_hora": d2,
        "d3_drekkana": varga_block(d3),
        "d9_navamsa": varga_block(nav),
        "d4_chaturthamsa": varga_block(d4),
        "d7_saptamsa": varga_block(d7),
        "d10_dasamsa": varga_block(d10),
        "d12_dwadasamsa": varga_block(d12),
        "d16_shodasamsa": varga_block(d16),
        "d20_vimsamsa": varga_block(d20),
        "d24_chaturvimsamsa": varga_block(d24),
        "d27_saptavimsamsa": varga_block(d27),
        "d30_trimsamsa": varga_block(d30),
        "d40_khavedamsa": varga_block(d40),
        "d45_akshavedamsa": varga_block(d45),
        "d60_shashtiamsa": varga_block(d60),
        "varga_time_precision": time_precision,
        "dashas": dashas,
        "dosha": {"mangal": md, "papa": papa},
        "yogas": yoga_list,
        "karakas": {"spouse_karaka": spouse_karaka},
        "indicators": indicators,
    }
