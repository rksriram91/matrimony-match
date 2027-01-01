"""Personalized divisional (Shodashavarga — all 16 BPHS charts) summary builder.

Covers D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60.
For each divisional chart returns:
  - What the division is classically used for
  - Exact birth-time accuracy needed (in seconds!) for a decent interpretation,
    plus exact seconds until YOUR Lagna flips earlier/later
  - What it specifically says about THIS person
"""
from typing import Any, Dict, List

import interpret as IP
import interpret_house as IH
import tables as T

_GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
_KENDRA = {1, 4, 7, 10}
_TRIKONA = {1, 5, 9}
_DUSTHANA = {6, 8, 12}


def _fmt_sec(sec: int) -> str:
    if sec < 60:
        return f"{sec} sec"
    mins, rem = divmod(sec, 60)
    if mins < 60:
        return f"{mins}m {rem}s" if rem else f"{mins} min"
    hrs, rem_m = divmod(mins, 60)
    return f"{hrs}h {rem_m}m" if rem_m else f"{hrs} hr"


def _precision_block(key: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    decent = int(raw["decent_accuracy_seconds"])
    nearest = int(raw["nearest_flip_seconds"])
    earlier = int(raw["flip_earlier_seconds"])
    later = int(raw["flip_later_seconds"])
    full_w = int(raw["full_window_seconds"])

    if nearest <= 30 or decent <= 45:
        tier = "critical"
        verdict = (
            f"Razor-thin precision needed: stay within ±{decent} seconds ({_fmt_sec(decent)}). "
            f"Hospital memory rounded to 5 minutes is usually unreliable here."
        )
    elif nearest <= 120 or decent <= 180:
        tier = "high"
        verdict = (
            f"Strict accuracy needed: within ±{decent} seconds ({_fmt_sec(decent)}) for a decent reading. "
            f"Verify exact recorded birth minute (and test ±2 min in What If?)."
        )
    elif decent <= 600:
        tier = "moderate"
        verdict = (
            f"Moderate precision needed: within ±{decent} seconds ({_fmt_sec(decent)}). "
            f"A birth certificate / hospital wristband time is usually solid."
        )
    else:
        tier = "relaxed"
        verdict = (
            f"Forgiving window: within ±{decent} seconds ({_fmt_sec(decent)}) is plenty "
            f"for a dependable interpretation."
        )

    borderline = nearest < max(45, round(full_w * 0.12))
    return {
        "slice_degrees": raw["slice_degrees"],
        "full_window_seconds": full_w,
        "full_window_human": _fmt_sec(full_w),
        "decent_accuracy_seconds": decent,
        "decent_accuracy_human": _fmt_sec(decent),
        "flip_earlier_seconds": earlier,
        "flip_earlier_human": _fmt_sec(earlier),
        "flip_later_seconds": later,
        "flip_later_human": _fmt_sec(later),
        "nearest_flip_seconds": nearest,
        "nearest_flip_human": _fmt_sec(nearest),
        "borderline": borderline,
        "tier": tier,
        "verdict": verdict,
    }


def _dignity_phrase(planet: str, pdata: Dict[str, Any]) -> str:
    dig = pdata.get("dignity") or ""
    sign = pdata["rasi_name"]
    h = pdata["house"]
    if dig:
        return f"{planet} is {dig} in {sign} (house {h})"
    return f"{planet} sits in {sign} (house {h})"


def _strong_and_watch(planets: Dict[str, Any], vargottama: List[str]) -> tuple:
    strong = []
    watch = []
    for p in _GRAHAS:
        d = planets[p]
        dig = d.get("dignity") or ""
        tags = []
        if dig in ("exalted", "own sign"):
            tags.append(dig)
        if p in vargottama:
            tags.append("matches D1")
        if tags:
            strong.append(f"{p} ({', '.join(tags)})")
        if dig == "debilitated":
            watch.append(f"{p} (debilitated in H{d['house']})")
    return strong, watch


def _house_tone(house: int) -> str:
    if house == 1:
        return "highly anchored in the 1st house (direct personal expression)"
    if house in _KENDRA:
        return f"placed in a kendra (house {house} — {IH.HOUSE_SHORT[house]}), giving strong visible traction"
    if house in _TRIKONA:
        return f"placed in a trikona (house {house} — {IH.HOUSE_SHORT[house]}), giving supportive flow and natural ease"
    if house in _DUSTHANA:
        return f"placed in house {house} ({IH.HOUSE_SHORT[house]}), pointing to growth through friction, effort, or unconventional paths"
    return f"placed in house {house} ({IH.HOUSE_SHORT[house]})"


def _analyze_varga(
    key: str,
    code: str,
    name: str,
    short_focus: str,
    used_for: str,
    domain: str,
    lagna_rasi: int,
    lagna_name: str,
    planets: Dict[str, Any],
    vargottama: List[str],
    precision_raw: Dict[str, Any],
    gender: str,
    extra: Dict[str, Any] = None,
) -> Dict[str, Any]:
    extra = extra or {}
    lagna_lord = T.RASI_LORD[lagna_rasi]
    ll_data = planets[lagna_lord]
    strong, watch = _strong_and_watch(planets, vargottama)
    highlights: List[str] = []

    highlights.append(
        f"{code} Ascendant is {lagna_name} (lord {lagna_lord} is {_house_tone(ll_data['house'])}"
        + (f", {ll_data['dignity']}" if ll_data.get("dignity") else "")
        + ")."
    )

    headline = ""

    if key == "d1":
        moon = planets["Moon"]
        headline = f"{lagna_name} Lagna with {moon['rasi_name']} Moon sets your visible life baseline and outward temperament."
        highlights.append(f"Lagna style: {IP.LAGNA_TRAITS[lagna_rasi]}")
        highlights.append(f"Moon in {moon['rasi_name']} (house {moon['house']}): {IP.MOON_TRAITS[moon['rasi']]}.")
        if strong:
            highlights.append(f"Anchor planetary strengths in D1: {', '.join(strong[:4])}.")

    elif key == "d2":
        sun_c = extra.get("sun_hora_count", 0)
        moon_c = extra.get("moon_hora_count", 0)
        if sun_c > moon_c:
            headline = f"Sun-Hora dominant ({sun_c} vs {moon_c}) — favors self-made earnings, initiative, and active wealth building."
        elif moon_c > sun_c:
            headline = f"Moon-Hora dominant ({moon_c} vs {sun_c}) — favors collaborative, network-driven, or steady accumulated wealth."
        else:
            headline = f"Balanced Sun/Moon Hora ({sun_c} vs {moon_c}) — blends independent earning with cooperative financial growth."
        highlights.append(
            f"Jupiter (wealth karaka) sits in {planets['Jupiter'].get('hora', 'Sun')} Hora; Venus sits in {planets['Venus'].get('hora', 'Moon')} Hora."
        )
        highlights.append(
            "Classical BPHS reading: planets in Leo (Sun Hora) reward direct effort; planets in Cancer (Moon Hora) reward partnerships, service, and patience."
        )

    elif key == "d3":
        mars = planets["Mars"]
        h3_lord = T.RASI_LORD[(lagna_rasi + 2) % 12]
        h3_ld = planets[h3_lord]
        headline = f"Drekkana ({lagna_name} D3) shows initiative & courage steered by Mars in house {mars['house']} and 3rd lord {h3_lord} in house {h3_ld['house']}."
        highlights.append(f"Courage & sibling significator: {_dignity_phrase('Mars', mars)}.")
        highlights.append(f"D3 3rd lord {h3_lord} is {_house_tone(h3_ld['house'])}.")
        if strong:
            highlights.append(f"Strongest action/drive markers in D3: {', '.join(strong[:3])}.")

    elif key == "d4":
        h4_lord = T.RASI_LORD[(lagna_rasi + 3) % 12]
        h4_ld = planets[h4_lord]
        occ4 = [p for p in _GRAHAS if planets[p]["house"] == 4]
        occ12 = [p for p in _GRAHAS if planets[p]["house"] == 12]
        abroad_pull = bool(occ12) or h4_ld["house"] in (9, 12)
        headline = (
            "D4 leans toward living away from birthplace or building assets across regions."
            if abroad_pull
            else "D4 leans toward grounded domestic stability, property, and roots near home."
        )
        highlights.append(
            f"D4 4th lord {h4_lord} is in house {h4_ld['house']} ({IH.HOUSE_SHORT[h4_ld['house']]})"
            + (f"; {', '.join(occ4)} occupy the 4th house." if occ4 else ".")
        )
        if occ12:
            highlights.append(f"Foreign-settlement axis active: {', '.join(occ12)} in D4 12th house.")
        elif strong:
            highlights.append(f"Supportive property/comfort planets in D4: {', '.join(strong[:3])}.")

    elif key == "d7":
        jup = planets["Jupiter"]
        h5_lord = T.RASI_LORD[(lagna_rasi + 4) % 12]
        h5_ld = planets[h5_lord]
        occ5 = [p for p in _GRAHAS if planets[p]["house"] == 5]
        headline = f"Saptamsa ({lagna_name} D7) reads children & creative legacy via Jupiter in house {jup['house']} and 5th lord {h5_lord}."
        highlights.append(f"Progeny & creativity significator: {_dignity_phrase('Jupiter', jup)}.")
        highlights.append(
            f"D7 5th lord {h5_lord} is {_house_tone(h5_ld['house'])}"
            + (f", with {', '.join(occ5)} in the D7 5th house." if occ5 else ".")
        )

    elif key == "d9":
        spouse_karaka = "Venus" if gender.upper().startswith("M") else "Jupiter"
        sk = planets[spouse_karaka]
        seventh_lord = T.RASI_LORD[(lagna_rasi + 6) % 12]
        sl = planets[seventh_lord]
        occ7 = [p for p in _GRAHAS if planets[p]["house"] == 7]
        headline = (
            f"Your D9 ({lagna_name}) shows partnership & inner maturity guided by {lagna_lord} in house {ll_data['house']}"
            + (f" and {len(vargottama)} Vargottama planet(s)." if vargottama else ".")
        )
        highlights.append(
            f"D9 7th lord is {seventh_lord} (house {sl['house']} — {IH.HOUSE_SHORT[sl['house']]})"
            + (f", with {', '.join(occ7)} occupying the D9 7th house." if occ7 else ".")
        )
        highlights.append(
            f"Spouse significator {_dignity_phrase(spouse_karaka, sk)} — shapes emotional harmony and partnership resilience."
        )
        if vargottama:
            highlights.append(
                f"Vargottama (same sign in D1 & D9): {', '.join(vargottama)} — classically considered deeply stable and reliable over time."
            )

    elif key == "d10":
        h10_lord = T.RASI_LORD[(lagna_rasi + 9) % 12]
        h10_ld = planets[h10_lord]
        occ10 = [p for p in _GRAHAS if planets[p]["house"] == 10]
        sun = planets["Sun"]
        sat = planets["Saturn"]
        headline = (
            f"Career chart ({lagna_name} D10) channels ambition through {IH.HOUSE_SHORT[h10_ld['house']]} "
            f"(10th lord {h10_lord} in house {h10_ld['house']})."
        )
        if occ10:
            highlights.append(f"Planets directly in D10 10th house: {', '.join(occ10)} — gives strong visibility and direct career drive.")
        else:
            highlights.append(f"D10 10th lord {h10_lord} sits in house {h10_ld['house']} ({IH.HOUSE_SHORT[h10_ld['house']]}), tying career rise to that arena.")
        highlights.append(f"Authority & work-ethic markers: {_dignity_phrase('Sun', sun)}; {_dignity_phrase('Saturn', sat)}.")

    elif key == "d12":
        sun = planets["Sun"]
        moon = planets["Moon"]
        h4_occ = [p for p in _GRAHAS if planets[p]["house"] == 4]
        h9_occ = [p for p in _GRAHAS if planets[p]["house"] == 9]
        headline = (
            f"Parental & lineage chart ({lagna_name} D12) highlights Sun in house {sun['house']} (paternal line) "
            f"and Moon in house {moon['house']} (maternal line)."
        )
        highlights.append(f"Father significator: {_dignity_phrase('Sun', sun)} — reflects paternal influence, values, and inherited discipline.")
        highlights.append(f"Mother significator: {_dignity_phrase('Moon', moon)} — reflects maternal warmth, emotional upbringing, and family bonds.")
        if h4_occ or h9_occ:
            parts = []
            if h4_occ:
                parts.append(f"4th house (mother): {', '.join(h4_occ)}")
            if h9_occ:
                parts.append(f"9th house (father/ancestors): {', '.join(h9_occ)}")
            highlights.append(f"Key lineage houses occupied — {'; '.join(parts)}.")

    elif key == "d16":
        ven = planets["Venus"]
        h4_lord = T.RASI_LORD[(lagna_rasi + 3) % 12]
        h4_ld = planets[h4_lord]
        headline = f"Shodasamsa ({lagna_name} D16) gauges material comfort & inner contentment via Venus in house {ven['house']} and 4th lord {h4_lord}."
        highlights.append(f"Comfort & vehicles karaka: {_dignity_phrase('Venus', ven)}.")
        highlights.append(f"D16 4th lord {h4_lord} is {_house_tone(h4_ld['house'])}.")
        if strong:
            highlights.append(f"Comfort-enhancing placements in D16: {', '.join(strong[:3])}.")

    elif key == "d20":
        jup = planets["Jupiter"]
        ket = planets["Ketu"]
        h9_lord = T.RASI_LORD[(lagna_rasi + 8) % 12]
        headline = f"Vimsamsa ({lagna_name} D20) reflects contemplative & spiritual style via Jupiter in house {jup['house']} and Ketu in house {ket['house']}."
        highlights.append(f"Wisdom/devotion marker: {_dignity_phrase('Jupiter', jup)}.")
        highlights.append(f"Inner detachment/meditation marker: {_dignity_phrase('Ketu', ket)}; 9th lord {h9_lord} sits in house {planets[h9_lord]['house']}.")

    elif key == "d24":
        mer = planets["Mercury"]
        jup = planets["Jupiter"]
        h4_lord = T.RASI_LORD[(lagna_rasi + 3) % 12]
        headline = f"Siddhamsa ({lagna_name} D24) maps learning style & formal education via Mercury in house {mer['house']} and Jupiter in house {jup['house']}."
        highlights.append(f"Analytical learning karaka: {_dignity_phrase('Mercury', mer)}.")
        highlights.append(f"Higher wisdom & mentorship karaka: {_dignity_phrase('Jupiter', jup)}; 4th lord {h4_lord} is in house {planets[h4_lord]['house']}.")

    elif key == "d27":
        mars = planets["Mars"]
        sun = planets["Sun"]
        headline = f"Bhamsa ({lagna_name} D27) examines baseline stamina & stress recovery via Sun in house {sun['house']} and Mars in house {mars['house']}."
        highlights.append(f"Vitality & physical drive: {_dignity_phrase('Sun', sun)}; {_dignity_phrase('Mars', mars)}.")
        if strong:
            highlights.append(f"Resilient strengths in D27: {', '.join(strong[:3])}.")
        if watch:
            highlights.append(f"Fatigue/vulnerability points in D27: {', '.join(watch[:3])}.")

    elif key == "d30":
        mars = planets["Mars"]
        sat = planets["Saturn"]
        jup = planets["Jupiter"]
        dusthana_occ = [p for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn") if planets[p]["house"] in _DUSTHANA]
        headline = (
            f"Trimsamsa ({lagna_name} D30) shows resilience anchored by {lagna_lord} in house {ll_data['house']}, "
            + (f"with Jupiter protecting from house {jup['house']}." if jup["house"] in (_KENDRA | _TRIKONA) else f"with stress lessons routed via {IH.HOUSE_SHORT[sat['house']]}.")
        )
        highlights.append(f"Friction & endurance markers: {_dignity_phrase('Mars', mars)} (acute conflict) and {_dignity_phrase('Saturn', sat)} (long-haul strain).")
        highlights.append(
            f"Protective buffer: {_dignity_phrase('Jupiter', jup)} — "
            + ("well-placed in a pillar house to soften setbacks." if jup["house"] in (_KENDRA | _TRIKONA) else "asks for conscious habits during tough phases.")
        )
        if dusthana_occ:
            highlights.append(f"Planets in D30 challenge houses (6/8/12): {', '.join(dusthana_occ[:4])} — areas where stress surfaces first.")

    elif key == "d40":
        moon = planets["Moon"]
        headline = f"Khavedamsa ({lagna_name} D40) tracks maternal-line subtle tendencies with Moon in house {moon['house']} and {lagna_lord} in house {ll_data['house']}."
        highlights.append(f"Maternal lineage marker: {_dignity_phrase('Moon', moon)}.")
        if strong:
            highlights.append(f"Supportive subtle strengths in D40: {', '.join(strong[:3])}.")
        if watch:
            highlights.append(f"Sensitive friction points in D40: {', '.join(watch[:3])}.")

    elif key == "d45":
        sun = planets["Sun"]
        headline = f"Akshavedamsa ({lagna_name} D45) examines character & paternal-line themes with Sun in house {sun['house']} and {lagna_lord} in house {ll_data['house']}."
        highlights.append(f"Character & paternal ethics marker: {_dignity_phrase('Sun', sun)}.")
        if strong:
            highlights.append(f"Fortified character strengths in D45: {', '.join(strong[:3])}.")
        if watch:
            highlights.append(f"Sensitive points in D45: {', '.join(watch[:3])}.")

    elif key == "d60":
        benefics_strong = [p for p in ("Jupiter", "Venus", "Mercury", "Moon") if planets[p].get("dignity") in ("exalted", "own sign") or planets[p]["house"] in (_KENDRA | _TRIKONA)]
        headline = (
            f"Shashtiamsa ({lagna_name} D60) reveals your finest-grain karmic emphasis via {lagna_lord} in house {ll_data['house']}"
            + (f" and {len(strong)} deeply dignified planet(s)." if strong else ".")
        )
        if strong:
            highlights.append(f"Deeply fortified planets in D60: {', '.join(strong[:4])} — classically deliver lasting results even if modest in D1.")
        else:
            highlights.append(f"Relies more on house placement than sign exaltation; key pillars are {', '.join(benefics_strong[:3]) or lagna_lord}.")
        if watch:
            highlights.append(f"Vulnerable points in D60: {', '.join(watch[:3])} — classical texts caution D60 debilitation can undercut D1 promises.")

    precision = _precision_block(key, precision_raw)

    return {
        "key": key,
        "code": code,
        "name": name,
        "short_focus": short_focus,
        "used_for": used_for,
        "domain": domain,
        "lagna_name": lagna_name,
        "lagna_lord": {
            "planet": lagna_lord,
            "house": ll_data["house"],
            "rasi_name": ll_data["rasi_name"],
            "dignity": ll_data.get("dignity") or "",
        },
        "headline": headline,
        "highlights": highlights,
        "strong_planets": strong,
        "watch_planets": watch,
        "vargottama": vargottama,
        "precision": precision,
    }


def build_varga_summaries(fs: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    gender = fs["meta"].get("gender", "M")
    d1 = fs["d1"]
    tp = fs["varga_time_precision"]

    # Normalize D2 planets so they have standard dignity field
    d2 = fs["d2_hora"]
    d2_planets = {
        p: {
            "rasi": x["rasi"],
            "rasi_name": x["rasi_name"],
            "house": x["house"],
            "hora": x["hora"],
            "dignity": T.dignity(p, x["rasi"]),
        }
        for p, x in d2["planets"].items()
    }

    specs = [
        (
            "d1", "D1", "Rasi (D1)", "Whole Life & Baseline",
            "The primary natal chart mapping your overall life canvas, physical vitality, visible circumstances, and baseline planetary placements.",
            "temperament", d1["lagna"]["rasi"], d1["lagna"]["rasi_name"], d1["planets"], [], {},
        ),
        (
            "d2", "D2", "Hora (D2)", "Wealth & Earning Style",
            "Divides each sign into two 15° halves (Sun's Leo vs. Moon's Cancer) to examine earning style, financial self-reliance, and resource accumulation.",
            "career", d2["lagna"], d2["lagna_name"], d2_planets, d2.get("vargottama", []),
            {"sun_hora_count": d2["sun_hora_count"], "moon_hora_count": d2["moon_hora_count"]},
        ),
        (
            "d3", "D3", "Drekkana (D3)", "Courage, Siblings & Initiative",
            "Divides each sign into three 10° decans to read willpower, enterprise, communication drive, and relationship with siblings/peers.",
            "temperament", fs["d3_drekkana"]["lagna"], fs["d3_drekkana"]["lagna_name"],
            fs["d3_drekkana"]["planets"], fs["d3_drekkana"].get("vargottama", []), {},
        ),
        (
            "d4", "D4", "Chaturthamsa (D4)", "Home, Property & Relocation",
            "Magnifies the 4th house of home, fixed assets, and contentment. Used to gauge domestic peace, real estate, and staying rooted vs. settling abroad.",
            "settlement", fs["d4_chaturthamsa"]["lagna"], fs["d4_chaturthamsa"]["lagna_name"],
            fs["d4_chaturthamsa"]["planets"], fs["d4_chaturthamsa"].get("vargottama", []), {},
        ),
        (
            "d7", "D7", "Saptamsa (D7)", "Children & Creative Legacy",
            "Divides each sign into 7 parts to assess children, progeny timing/support, and the creative legacy you bring into the world.",
            "children", fs["d7_saptamsa"]["lagna"], fs["d7_saptamsa"]["lagna_name"],
            fs["d7_saptamsa"]["planets"], fs["d7_saptamsa"].get("vargottama", []), {},
        ),
        (
            "d9", "D9", "Navamsa (D9)", "Marriage, Dharma & True Strength",
            "The most important divisional chart in Vedic astrology. Assesses marriage & partnership quality, inner values (dharma), and the true underlying strength of planets as life matures.",
            "marriage", fs["d9_navamsa"]["lagna"], fs["d9_navamsa"]["lagna_name"],
            fs["d9_navamsa"]["planets"], fs["d9_navamsa"].get("vargottama", []), {},
        ),
        (
            "d10", "D10", "Dasamsa (D10)", "Career, Status & Public Role",
            "Magnifies the 10th house of work and karma. Used to examine career trajectory, leadership style, professional rise, and public recognition.",
            "career", fs["d10_dasamsa"]["lagna"], fs["d10_dasamsa"]["lagna_name"],
            fs["d10_dasamsa"]["planets"], fs["d10_dasamsa"].get("vargottama", []), {},
        ),
        (
            "d12", "D12", "Dwadasamsa (D12)", "Parents, Lineage & Roots",
            "Divides each sign into 12 parts (2°30' each) to examine parents, ancestry, family conditioning, and inherited emotional or material legacy.",
            "lineage", fs["d12_dwadasamsa"]["lagna"], fs["d12_dwadasamsa"]["lagna_name"],
            fs["d12_dwadasamsa"]["planets"], fs["d12_dwadasamsa"].get("vargottama", []), {},
        ),
        (
            "d16", "D16", "Shodasamsa (D16)", "Comforts, Vehicles & Happiness",
            "Divides each sign into 16 parts to read material comforts, vehicles, lifestyle ease, and inner emotional contentment.",
            "settlement", fs["d16_shodasamsa"]["lagna"], fs["d16_shodasamsa"]["lagna_name"],
            fs["d16_shodasamsa"]["planets"], fs["d16_shodasamsa"].get("vargottama", []), {},
        ),
        (
            "d20", "D20", "Vimsamsa (D20)", "Spirituality & Inner Practice",
            "Divides each sign into 20 parts to explore spiritual inclination, contemplation, devotion, and inner meaning-making.",
            "temperament", fs["d20_vimsamsa"]["lagna"], fs["d20_vimsamsa"]["lagna_name"],
            fs["d20_vimsamsa"]["planets"], fs["d20_vimsamsa"].get("vargottama", []), {},
        ),
        (
            "d24", "D24", "Chaturvimsamsa (D24)", "Education, Learning & Wisdom",
            "Also called Siddhamsa (24 parts of 1°15'). Used to evaluate formal education, intellectual mastery, curiosity, and academic/skill achievement.",
            "career", fs["d24_chaturvimsamsa"]["lagna"], fs["d24_chaturvimsamsa"]["lagna_name"],
            fs["d24_chaturvimsamsa"]["planets"], fs["d24_chaturvimsamsa"].get("vargottama", []), {},
        ),
        (
            "d27", "D27", "Saptavimsamsa (D27)", "Stamina, Strengths & Blind Spots",
            "Also called Bhamsa (27 lunar-like parts). Used to assess baseline physical stamina, constitutional vitality, and hidden endurance vs. burnout spots.",
            "resilience", fs["d27_saptavimsamsa"]["lagna"], fs["d27_saptavimsamsa"]["lagna_name"],
            fs["d27_saptavimsamsa"]["planets"], fs["d27_saptavimsamsa"].get("vargottama", []), {},
        ),
        (
            "d30", "D30", "Trimsamsa (D30)", "Resilience, Stress & Vulnerabilities",
            "Uses Parashari unequal planetary divisions traditionally read for Arishta — hidden weaknesses, stress patterns, health/emotional friction, and adversity handling.",
            "resilience", fs["d30_trimsamsa"]["lagna"], fs["d30_trimsamsa"]["lagna_name"],
            fs["d30_trimsamsa"]["planets"], fs["d30_trimsamsa"].get("vargottama", []), {},
        ),
        (
            "d40", "D40", "Khavedamsa (D40)", "Maternal Line & Subtle Karma",
            "Divides each sign into 40 parts (0°45' each) to examine fine-grained auspicious/inauspicious tendencies and maternal-lineage conditioning.",
            "lineage", fs["d40_khavedamsa"]["lagna"], fs["d40_khavedamsa"]["lagna_name"],
            fs["d40_khavedamsa"]["planets"], fs["d40_khavedamsa"].get("vargottama", []), {},
        ),
        (
            "d45", "D45", "Akshavedamsa (D45)", "Paternal Line & Moral Character",
            "Divides each sign into 45 parts (0°40' each) to read deep character, ethical instincts, and paternal-lineage impressions.",
            "lineage", fs["d45_akshavedamsa"]["lagna"], fs["d45_akshavedamsa"]["lagna_name"],
            fs["d45_akshavedamsa"]["planets"], fs["d45_akshavedamsa"].get("vargottama", []), {},
        ),
        (
            "d60", "D60", "Shashtiamsa (D60)", "Fine Karmic Blueprint & Tie-Breaker",
            "Divides each sign into 60 half-degree slices. Classically treated as the highest-resolution chart — used to distinguish twins and verify whether a planet truly delivers.",
            "karma", fs["d60_shashtiamsa"]["lagna"], fs["d60_shashtiamsa"]["lagna_name"],
            fs["d60_shashtiamsa"]["planets"], fs["d60_shashtiamsa"].get("vargottama", []), {},
        ),
    ]

    return {
        s[0]: _analyze_varga(
            s[0], s[1], s[2], s[3], s[4], s[5],
            s[6], s[7], s[8], s[9],
            precision_raw=tp[s[0]],
            gender=gender,
            extra=s[10],
        )
        for s in specs
    }
