"""Claim extraction & Blind-Test builder on top of the deterministic engine.

Turns a computed factsheet into discrete, testable, cited Claim Cards so users
can vote "Spot on / Partially / Bullshit / Too early" and take a Barnum-proof
Blind Test (Real Chart vs. Decoy Chart).
"""
import datetime
import random
import re
from typing import Any, Dict, List, Tuple

import astro
import factsheet as FS
import interpret as IP
import interpret_house as IH
import retrieve as RT
import tables as T

# Conditions that flip quickly if birth time is off by ±15-60 minutes
_MINUTE_SENSITIVE_HINTS = ("house", "lagna", "lord of house", "[D9]", "[D10]", "[D7]", "[D4]", "[D2]", "vargottama")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _strip_jargon_for_blind(text: str) -> str:
    """Remove explicit sign/house/planet prefixes so blind-test users judge the
    life claim purely on accuracy rather than recognizing their own Lagna/Rasi."""
    # Remove leading "X in the Nth: " or "7th lord in 12th: " style prefixes
    cleaned = re.sub(
        r"^(?:[A-Z][a-z]+(?:\s+and\s+[A-Z][a-z]+)?|\d+(?:st|nd|rd|th)\s+lord|Chevvai/Mangal\s*\(Kuja\)\s*dosha|Though\s+Mangal\s+dosha)[^:]{0,65}:\s*",
        "",
        text.strip(),
    )
    if cleaned and cleaned[0].islower():
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned or text


def _is_minute_sensitive(matched_on: List[str]) -> bool:
    joined = " ".join(matched_on).lower()
    return any(h.lower() in joined for h in _MINUTE_SENSITIVE_HINTS)


# Concise sign-level behavioral profiles (100% time-stable — valid even without birth time)
_SIGN_STYLE = [
    "bold, direct, first-mover energy that prefers action over waiting",
    "steady, grounded, comfort- and security-valuing persistence",
    "curious, witty, adaptable, and mentally agile communication",
    "protective, intuitive, emotionally loyal, and family-oriented depth",
    "warm, expressive, proud, and naturally visible leadership",
    "analytical, detail-focused, methodical, and pragmatic refinement",
    "diplomatic, fairness-driven, aesthetic, and partnership-oriented grace",
    "intense, private, investigative, and fiercely resilient commitment",
    "optimistic, big-picture, freedom-loving, and principle-driven exploration",
    "disciplined, ambitious, long-horizon, and structure-building focus",
    "independent, unconventional, systems-minded, and future-oriented thinking",
    "empathetic, imaginative, reflective, and compassionate sensitivity",
]


def build_claims(fs: Dict[str, Any], time_uncertain: bool = False) -> List[Dict[str, Any]]:
    """Build rich, deduplicated, testable Claim Cards from a factsheet.

    When `time_uncertain=True`, skips Lagna/house/divisional-dependent claims
    and includes extra time-stable planetary-sign claims (Moon, Sun, Venus,
    Mars, Mercury, Jupiter) so users without an exact birth time get an honest
    chart & Blind Test.
    """
    claims: List[Dict[str, Any]] = []
    seen_ids = set()

    # 1. Classical rules triggered from knowledge/rules.json
    for hit in RT.retrieve(fs):
        cid = hit["id"]
        if cid in seen_ids:
            continue
        is_min_sens = _is_minute_sensitive(hit.get("matched_on", []))
        if time_uncertain and is_min_sens:
            continue
        seen_ids.add(cid)
        primary_domain = hit["domain"][0] if hit.get("domain") else "temperament"
        claims.append({
            "id": cid,
            "title": cid.replace("-", " ").title(),
            "claim": hit["effect"],
            "blind_text": _strip_jargon_for_blind(hit["effect"]),
            "domain": primary_domain,
            "domains": hit.get("domain", [primary_domain]),
            "source": hit.get("source", "Classical Jyotish"),
            "tradition": hit.get("tradition", "Parashari"),
            "weight": hit.get("weight", 0.7),
            "triggered_by": hit.get("matched_on", []),
            "minute_sensitive": is_min_sens,
            "claim_type": "rule",
        })

    # 2. Yogas detected
    for y in fs.get("yogas", []):
        yid = f"yoga-{_slug(y['name'])}"
        if yid in seen_ids:
            continue
        is_min_sens = "house" in y["description"].lower() or "kendra" in y["description"].lower()
        if time_uncertain and is_min_sens:
            continue
        seen_ids.add(yid)
        claims.append({
            "id": yid,
            "title": y["name"],
            "claim": y["description"],
            "blind_text": _strip_jargon_for_blind(y["description"]),
            "domain": "career" if any(k in y["name"].lower() for k in ("raja", "budha", "mahapurusha")) else "temperament",
            "domains": ["career", "temperament"],
            "source": "BPHS (Yoga Adhyaya)",
            "tradition": "Parashari",
            "weight": 0.75,
            "triggered_by": [y["name"]],
            "minute_sensitive": is_min_sens,
            "claim_type": "yoga",
        })

    # 3. Core Lagna, Moon/Nakshatra, Career (10th), Marriage (7th), Settlement (4th/12th), Timing (Dasha)
    lagna = fs["d1"]["lagna"]
    moon = fs["d1"]["planets"]["Moon"]
    sun = fs["d1"]["planets"]["Sun"]

    # Lagna trait (skip if birth time unknown)
    if not time_uncertain:
        lagna_text = IP.LAGNA_TRAITS[lagna["rasi"]]
        claims.append({
            "id": f"lagna-{_slug(lagna['rasi_name'])}",
            "title": f"Ascendant Archetype ({lagna['rasi_name']})",
            "claim": f"Core outward style & first-impression temperament: {lagna_text}",
            "blind_text": f"In how you move through the world and handle decisions: {lagna_text}",
            "domain": "temperament",
            "domains": ["temperament"],
            "source": "BPHS · Lagna Phala",
            "tradition": "Parashari",
            "weight": 0.8,
            "triggered_by": [f"Lagna in {lagna['rasi_name']} ({lagna['degree']})"],
            "minute_sensitive": True,
            "claim_type": "trait",
        })

    # Moon + Nakshatra emotional core (time-stable across most of the day)
    moon_text = IP.MOON_TRAITS[moon["rasi"]]
    nak_key = IP.NAK_KEY.get(moon["nakshatra"], "")
    claims.append({
        "id": f"moon-{_slug(moon['rasi_name'])}-{_slug(moon['nakshatra'])}",
        "title": f"Emotional Core ({moon['rasi_name']} · {moon['nakshatra']})",
        "claim": f"Inner emotional wiring shows {moon_text}. Star keynote: {nak_key}.",
        "blind_text": f"Emotionally under the surface, you tend to have {moon_text}, with a streak of being {nak_key}.",
        "domain": "temperament",
        "domains": ["temperament"],
        "source": "Saravali · Chandra & Nakshatra Phala",
        "tradition": "Parashari",
        "weight": 0.85,
        "triggered_by": [f"Moon in {moon['rasi_name']} ({moon['nakshatra']} Pada {moon['pada']})"],
        "minute_sensitive": False,
        "claim_type": "trait",
    })

    if time_uncertain:
        # Add 100% birth-time-independent planetary sign claims so Blind Test & My Chart stay rich
        ven = fs["d1"]["planets"]["Venus"]
        mar = fs["d1"]["planets"]["Mars"]
        mer = fs["d1"]["planets"]["Mercury"]
        jup = fs["d1"]["planets"]["Jupiter"]
        sign_specs = [
            ("sun-sign", f"Core Identity (Sun in {sun['rasi_name']})", "career",
             f"In ambition and self-expression, you bring {_SIGN_STYLE[sun['rasi']]}.",
             f"Sun in {sun['rasi_name']}", "Saravali · Surya Rasi Phala", 0.78),
            ("venus-sign", f"Love & Aesthetics (Venus in {ven['rasi_name']})", "marriage",
             f"In romance, affection, and taste, you gravitate toward {_SIGN_STYLE[ven['rasi']]}.",
             f"Venus in {ven['rasi_name']}", "Saravali · Shukra Rasi Phala", 0.76),
            ("mars-sign", f"Drive & Conflict Style (Mars in {mar['rasi_name']})", "temperament",
             f"Under pressure or pursuing goals, your energy shows {_SIGN_STYLE[mar['rasi']]}.",
             f"Mars in {mar['rasi_name']}", "Phaladeepika · Kuja Rasi Phala", 0.74),
            ("mercury-sign", f"Thinking & Communication (Mercury in {mer['rasi_name']})", "career",
             f"In problem-solving and communication, you lean toward {_SIGN_STYLE[mer['rasi']]}.",
             f"Mercury in {mer['rasi_name']}", "Saravali · Budha Rasi Phala", 0.74),
            ("jupiter-sign", f"Growth & Belief Style (Jupiter in {jup['rasi_name']})", "settlement",
             f"When seeking meaning, growth, and long-term direction, you favor {_SIGN_STYLE[jup['rasi']]}.",
             f"Jupiter in {jup['rasi_name']}", "BPHS · Guru Rasi Phala", 0.72),
        ]
        for prefix, title, dom, text, trig, src, wt in sign_specs:
            rasi_slug = _slug(trig)
            cid = f"{prefix}-{rasi_slug}"
            if cid not in seen_ids:
                seen_ids.add(cid)
                claims.append({
                    "id": cid,
                    "title": title,
                    "claim": text,
                    "blind_text": text,
                    "domain": dom,
                    "domains": [dom],
                    "source": src,
                    "tradition": "Parashari",
                    "weight": wt,
                    "triggered_by": [trig],
                    "minute_sensitive": False,
                    "claim_type": "sign",
                })
        return claims

    # 10th house (Career)
    h10 = fs["houses"][9]
    h10_lord = h10["lord"]
    h10_lord_house = h10["lord_house"]
    h10_occ = h10["occupants"]
    career_bits = []
    if h10_occ:
        for p in h10_occ[:2]:
            career_bits.append(IH.PLANET_IN_HOUSE[p][10])
    else:
        career_bits.append(
            f"work & public standing connect strongly with {IH.HOUSE_SHORT[h10_lord_house]} matters"
        )
    career_sentence = "; ".join(career_bits)
    claims.append({
        "id": f"career-10th-lord-in-{h10_lord_house}" + (f"-occ-{'-'.join(h10_occ).lower()}" if h10_occ else ""),
        "title": "Career & Public Path (10th Bhava)",
        "claim": f"Career trajectory points toward {career_sentence}.",
        "blind_text": f"In your career and public life, your path leans toward {career_sentence}.",
        "domain": "career",
        "domains": ["career"],
        "source": "BPHS · Karma Bhava (10th House)",
        "tradition": "Parashari",
        "weight": 0.72,
        "triggered_by": [f"10th lord {h10_lord} in house {h10_lord_house}"] + ([f"{', '.join(h10_occ)} in 10th"] if h10_occ else []),
        "minute_sensitive": True,
        "claim_type": "house",
    })

    # 7th house (Relationships & Marriage)
    h7 = fs["houses"][6]
    h7_lord = h7["lord"]
    h7_lord_house = h7["lord_house"]
    h7_occ = h7["occupants"]
    rel_bits = []
    if h7_occ:
        for p in h7_occ[:2]:
            rel_bits.append(IH.PLANET_IN_HOUSE[p][7])
    else:
        rel_bits.append(
            f"partnership and marriage themes intertwine with {IH.HOUSE_SHORT[h7_lord_house]}"
        )
    rel_sentence = "; ".join(rel_bits)
    claims.append({
        "id": f"marriage-7th-lord-in-{h7_lord_house}" + (f"-occ-{'-'.join(h7_occ).lower()}" if h7_occ else ""),
        "title": "Partnership Pattern (7th Bhava)",
        "claim": f"Relationship & marriage pattern reflects {rel_sentence}.",
        "blind_text": f"In close partnerships or marriage, a recurring pattern is {rel_sentence}.",
        "domain": "marriage",
        "domains": ["marriage"],
        "source": "Phaladeepika · Kalatra Bhava (7th House)",
        "tradition": "Parashari",
        "weight": 0.74,
        "triggered_by": [f"7th lord {h7_lord} in house {h7_lord_house}"] + ([f"{', '.join(h7_occ)} in 7th"] if h7_occ else []),
        "minute_sensitive": True,
        "claim_type": "house",
    })

    # Settlement / Home vs Abroad (4th & 12th)
    sett = fs["indicators"]["settlement"]
    abroad_signals = []
    if sett["twelfth_lord_house"] in (1, 4, 7, 9, 10, 12):
        abroad_signals.append(f"12th lord in house {sett['twelfth_lord_house']}")
    if sett["planets_in_12th"]:
        abroad_signals.append(f"{', '.join(sett['planets_in_12th'])} in 12th")
    if sett["rahu_house"] in (4, 9, 12):
        abroad_signals.append(f"Rahu in house {sett['rahu_house']}")
    if len(abroad_signals) >= 2:
        sett_id = "settlement-relocation-strong"
        sett_text = "Strong pull toward living far from your birthplace, relocating across regions/countries, or building life in a different culture."
    else:
        sett_id = "settlement-home-rooted"
        sett_text = "Stronger pull toward staying anchored near family, home roots, or familiar community rather than permanent distant uprooting."
    claims.append({
        "id": sett_id,
        "title": "Roots vs. Relocation",
        "claim": sett_text,
        "blind_text": sett_text,
        "domain": "settlement",
        "domains": ["settlement"],
        "source": "BPHS · 4th/12th Bhava & D4 Chaturthamsa",
        "tradition": "Parashari",
        "weight": 0.68,
        "triggered_by": abroad_signals if abroad_signals else [f"12th lord {sett['twelfth_lord']} in house {sett['twelfth_lord_house']}"],
        "minute_sensitive": True,
        "claim_type": "house",
    })

    # Current Dasha timing claim
    maha = fs["dashas"].get("current_mahadasha")
    antar = fs["dashas"].get("current_antardasha")
    if maha:
        mlord = maha["lord"]
        m_house = fs["d1"]["planets"][mlord]["house"]
        m_theme = IH.PLANET_IN_HOUSE[mlord][m_house]
        antar_str = f" / {antar['lord']} sub-period ({antar['start'][:7]} to {antar['end'][:7]})" if antar else ""
        claims.append({
            "id": f"dasha-current-{mlord.lower()}-h{m_house}",
            "title": f"Current Life Chapter ({mlord} Mahadasha)",
            "claim": f"From {maha['start'][:4]} to {maha['end'][:4]}{antar_str}, life themes center on {IH.HOUSE_SHORT[m_house]} — specifically: {m_theme}.",
            "blind_text": f"Your current multi-year chapter ({maha['start'][:4]}–{maha['end'][:4]}) strongly emphasizes {IH.HOUSE_SHORT[m_house]}: {m_theme}.",
            "domain": "timing",
            "domains": ["timing"],
            "source": "BPHS · Vimshottari Dasha",
            "tradition": "Parashari",
            "weight": 0.82,
            "triggered_by": [f"{mlord} Mahadasha ({maha['start'][:4]}–{maha['end'][:4]})", f"{mlord} in house {m_house}"],
            "minute_sensitive": False,
            "claim_type": "dasha",
        })

    return claims


def build_decoy_chart_and_claims(
    dob: str,
    time_str: str,
    lat: float,
    lon: float,
    tz: float,
    gender: str,
    real_claims: List[Dict[str, Any]],
    time_uncertain: bool = False,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], str]:
    """Generate a plausible counterfactual 'decoy' chart whose claims do not
    overlap with the real chart — used as the scientific control in Blind Test."""
    base_dt = datetime.datetime.strptime(f"{dob} {time_str}", "%Y-%m-%d %H:%M")
    real_ids = {c["id"] for c in real_claims}

    # Try meaningful shifts (larger date shift when time_uncertain so inner planets also change signs)
    if time_uncertain:
        candidates = [
            (137, 0, 51.5074, -0.1278, 0.0, "Born ~4.5 months later (time-stable decoy)"),
            (-163, 0, 40.7128, -74.0060, -5.0, "Born ~5.5 months earlier (time-stable decoy)"),
            (211, 0, 35.6762, 139.6503, 9.0, "Born ~7 months later (time-stable decoy)"),
        ]
    else:
        candidates = [
            (17, 340, 51.5074, -0.1278, 0.0, "Born 17 days & +5h40m shifted in London"),
            (-23, 475, 40.7128, -74.0060, -5.0, "Born 23 days earlier & +7h55m shifted in New York"),
            (41, -310, 35.6762, 139.6503, 9.0, "Born 41 days later & -5h10m shifted in Tokyo"),
        ]
    best = None
    for d_days, d_mins, d_lat, d_lon, d_tz, desc in candidates:
        dt = base_dt + datetime.timedelta(days=d_days, minutes=d_mins)
        fs_decoy = FS.build_factsheet(
            "Control Chart",
            gender,
            dt.strftime("%Y-%m-%d"),
            dt.strftime("%H:%M"),
            d_lat,
            d_lon,
            d_tz,
            "Control",
        )
        d_claims = [c for c in build_claims(fs_decoy, time_uncertain=time_uncertain) if c["id"] not in real_ids]
        if best is None or len(d_claims) > len(best[1]):
            best = (fs_decoy, d_claims, desc)
    return best


def generate_blind_test_cards(
    real_fs: Dict[str, Any],
    real_claims: List[Dict[str, Any]],
    dob: str,
    time_str: str,
    lat: float,
    lon: float,
    tz: float,
    gender: str,
    per_side: int = 5,
    time_uncertain: bool = False,
) -> Tuple[List[Dict[str, Any]], str]:
    """Return shuffled blind-test cards (with hidden ground-truth key) and shift description."""
    decoy_fs, decoy_claims, shift_desc = build_decoy_chart_and_claims(
        dob, time_str, lat, lon, tz, gender, real_claims, time_uncertain=time_uncertain
    )

    def _pick_diverse(pool: List[Dict[str, Any]], n: int) -> List[Dict[str, Any]]:
        # Prefer one from each domain first, then fill by weight
        by_dom: Dict[str, List[Dict[str, Any]]] = {}
        for c in pool:
            by_dom.setdefault(c["domain"], []).append(c)
        picked = []
        used = set()
        for dom in ("temperament", "career", "marriage", "settlement", "timing"):
            if dom in by_dom and by_dom[dom]:
                c = by_dom[dom][0]
                picked.append(c)
                used.add(c["id"])
        rest = [c for c in pool if c["id"] not in used]
        rest.sort(key=lambda x: x["weight"], reverse=True)
        for c in rest:
            if len(picked) >= n:
                break
            picked.append(c)
        return picked[:n]

    real_pick = _pick_diverse(real_claims, per_side)
    decoy_pick = _pick_diverse(decoy_claims, min(per_side, len(decoy_claims)))

    cards = []
    for idx, c in enumerate(real_pick):
        cards.append({
            "card_id": f"c_{idx}_r",
            "domain": c["domain"],
            "blind_text": c["blind_text"],
            "is_real_chart": True,
            "rule_id": c["id"],
            "rule_title": c["title"],
            "rule_source": c["source"],
            "triggered_by": c["triggered_by"],
            "claim_type": c["claim_type"],
            "weight": c["weight"],
            "minute_sensitive": c["minute_sensitive"],
            "full_claim": c["claim"],
        })
    for idx, c in enumerate(decoy_pick):
        cards.append({
            "card_id": f"c_{idx}_d",
            "domain": c["domain"],
            "blind_text": c["blind_text"],
            "is_real_chart": False,
            "rule_id": c["id"],
            "rule_title": c["title"],
            "rule_source": c["source"],
            "triggered_by": c["triggered_by"],
            "claim_type": c["claim_type"],
            "weight": c["weight"],
            "minute_sensitive": c["minute_sensitive"],
            "full_claim": c["claim"],
        })

    rng = random.SystemRandom()
    rng.shuffle(cards)
    # Assign opaque sequential IDs so card_id never leaks real vs decoy!
    for i, card in enumerate(cards):
        card["card_id"] = f"card_{i + 1}"
    return cards, shift_desc
