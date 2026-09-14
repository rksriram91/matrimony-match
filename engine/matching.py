"""Marriage compatibility: 10 Porutham (Tamil) + Ashtakoota (36 Guna) + Dosham.

Each function takes the groom's and bride's core Moon-based data:
    rasi (0-11), nakshatra (0-26)
plus mangal-dosha flags computed at profile time.
"""
import tables as T

GOOD_TARA = {0, 1, 2, 4, 6, 8}   # remainders after count/9 that are auspicious


def _count(from_nak, to_nak):
    """1-based forward count from one nakshatra to another (inclusive)."""
    return ((to_nak - from_nak) % 27) + 1


def _rasi_count(from_rasi, to_rasi):
    return ((to_rasi - from_rasi) % 12) + 1


# ===========================================================================
# ASHTAKOOTA (36 Guna)
# ===========================================================================
def varna_koota(g_rasi, b_rasi):
    gv, bv = T.VARNA[g_rasi], T.VARNA[b_rasi]
    pts = 1 if gv >= bv else 0
    return pts, 1, f"Groom {T.VARNA_NAME[gv]} vs Bride {T.VARNA_NAME[bv]}"


def vashya_koota(g_rasi, b_rasi):
    gg, bg = T.VASHYA[g_rasi], T.VASHYA[b_rasi]
    if gg == bg:
        pts = 2.0
    else:
        pair = {gg, bg}
        if pair == {"Q", "V"}:            # wild vs quadruped — antagonistic
            pts = 0.0
        elif pair <= {"Q", "N", "J"}:     # domestic groups attract
            pts = 1.0
        else:
            pts = 0.5
    return pts, 2, f"{T.VASHYA_NAME[gg]} / {T.VASHYA_NAME[bg]}"


def tara_koota(g_nak, b_nak):
    r1 = _count(b_nak, g_nak) % 9   # boy from girl
    r2 = _count(g_nak, b_nak) % 9   # girl from boy
    s = (1.5 if r1 in GOOD_TARA else 0) + (1.5 if r2 in GOOD_TARA else 0)
    return s, 3, f"counts {_count(b_nak, g_nak)} / {_count(g_nak, b_nak)}"


def yoni_koota(g_nak, b_nak):
    ga, ba = T.YONI[g_nak], T.YONI[b_nak]
    if ga == ba:
        pts = 4
    elif frozenset([ga, ba]) in T.YONI_ENEMIES:
        pts = 0
    else:
        pts = 2   # neutral/friendly (simplified)
    return pts, 4, f"{ga} / {ba}"


_GM = {("F", "F"): 5, ("F", "N"): 4, ("N", "F"): 4, ("N", "N"): 3,
       ("F", "E"): 1, ("E", "F"): 1, ("N", "E"): 0.5, ("E", "N"): 0.5,
       ("E", "E"): 0}


def graha_maitri_koota(g_rasi, b_rasi):
    lg, lb = T.RASI_LORD[g_rasi], T.RASI_LORD[b_rasi]
    if lg == lb:
        return 5, 5, f"same lord ({lg})"
    r1 = T.relation(lg, lb)
    r2 = T.relation(lb, lg)
    pts = _GM.get((r1, r2), 3)
    return pts, 5, f"{lg}↔{lb} ({r1}/{r2})"


_GANA_MATRIX = {
    ("D", "D"): 6, ("D", "M"): 6, ("D", "R"): 0,
    ("M", "D"): 5, ("M", "M"): 6, ("M", "R"): 0,
    ("R", "D"): 1, ("R", "M"): 0, ("R", "R"): 6,
}


def gana_koota(g_nak, b_nak):
    gg, bg = T.GANA[g_nak], T.GANA[b_nak]
    pts = _GANA_MATRIX[(gg, bg)]
    return pts, 6, f"{T.GANA_NAME[gg]} / {T.GANA_NAME[bg]}"


def bhakoot_koota(g_rasi, b_rasi):
    d = _rasi_count(b_rasi, g_rasi)
    bad = d in {2, 12, 5, 9, 6, 8}
    pts = 0 if bad else 7
    rel = {2: "2/12", 12: "2/12", 5: "5/9", 9: "5/9", 6: "6/8", 8: "6/8"}.get(d, "favourable")
    return pts, 7, rel


def nadi_koota(g_nak, b_nak):
    gn, bn = T.NADI[g_nak], T.NADI[b_nak]
    pts = 0 if gn == bn else 8
    return pts, 8, f"{T.NADI_NAME[gn]} / {T.NADI_NAME[bn]}"


def ashtakoota(g, b):
    """g,b are dicts with 'rasi' and 'nakshatra'. Returns list + totals."""
    gr, gn = g["rasi"], g["nakshatra"]
    br, bn = b["rasi"], b["nakshatra"]
    rows = [
        ("Varna", *varna_koota(gr, br)),
        ("Vashya", *vashya_koota(gr, br)),
        ("Tara (Dina)", *tara_koota(gn, bn)),
        ("Yoni", *yoni_koota(gn, bn)),
        ("Graha Maitri", *graha_maitri_koota(gr, br)),
        ("Gana", *gana_koota(gn, bn)),
        ("Bhakoot", *bhakoot_koota(gr, br)),
        ("Nadi", *nadi_koota(gn, bn)),
    ]
    got = sum(r[1] for r in rows)
    total = sum(r[2] for r in rows)
    return rows, got, total


# ===========================================================================
# 10 PORUTHAM (Tamil system) — each returns (status, ok, note)
# status: "Uthamam" (best) / "Madhyamam" (medium) / "Illai" (absent)
# ===========================================================================
def p_dina(g_nak, b_nak):
    c = _count(b_nak, g_nak)
    r = c % 9
    if r in {2, 4, 6, 8, 0}:
        return "Uthamam", True, f"count {c}"
    if r in {1}:
        return "Madhyamam", True, f"count {c} (janma)"
    return "Illai", False, f"count {c}"


def p_gana(g_nak, b_nak):
    pts, _, note = gana_koota(g_nak, b_nak)
    if pts >= 6:
        return "Uthamam", True, note
    if pts >= 5:
        return "Madhyamam", True, note
    return "Illai", False, note


def p_mahendra(g_nak, b_nak):
    c = _count(b_nak, g_nak)
    ok = c in {4, 7, 10, 13, 16, 19, 22, 25}
    return ("Uthamam" if ok else "Illai"), ok, f"count {c}"


def p_stree_deergha(g_nak, b_nak):
    c = _count(b_nak, g_nak)
    if c > 13:
        return "Uthamam", True, f"count {c}"
    if c >= 7:
        return "Madhyamam", True, f"count {c}"
    return "Illai", False, f"count {c}"


def p_yoni(g_nak, b_nak):
    pts, _, note = yoni_koota(g_nak, b_nak)
    if pts == 4:
        return "Uthamam", True, note
    if pts >= 2:
        return "Madhyamam", True, note
    return "Illai", False, note


def p_rasi(g_rasi, b_rasi):
    d = _rasi_count(b_rasi, g_rasi)          # groom from bride
    d2 = _rasi_count(g_rasi, b_rasi)
    if d in {6, 8, 2, 12} or d2 in {6, 8}:
        return "Illai", False, f"{d}/{d2} (dosha)"
    if d >= 7 or d == 1:
        return "Uthamam", True, f"groom {d}th from bride"
    return "Madhyamam", True, f"groom {d}th from bride"


def p_rasyadhipathi(g_rasi, b_rasi):
    lg, lb = T.RASI_LORD[g_rasi], T.RASI_LORD[b_rasi]
    if lg == lb:
        return "Uthamam", True, f"same lord {lg}"
    r1, r2 = T.relation(lg, lb), T.relation(lb, lg)
    if "F" in (r1, r2) and "E" not in (r1, r2):
        return "Uthamam", True, f"{lg}↔{lb} friendly"
    if "E" in (r1, r2):
        return "Illai", False, f"{lg}↔{lb} inimical"
    return "Madhyamam", True, f"{lg}↔{lb} neutral"


def p_vasya(g_rasi, b_rasi):
    pts, _, note = vashya_koota(g_rasi, b_rasi)
    if pts >= 2:
        return "Uthamam", True, note
    if pts >= 1:
        return "Madhyamam", True, note
    return "Illai", False, note


def p_rajju(g_nak, b_nak):
    gr, br = T.RAJJU[g_nak], T.RAJJU[b_nak]
    if gr != br:
        return "Uthamam", True, f"{T.RAJJU_NAME[gr]} / {T.RAJJU_NAME[br]}"
    return "Illai", False, f"both {T.RAJJU_NAME[gr]} (rajju dosha)"


def p_vedha(g_nak, b_nak):
    if frozenset([g_nak, b_nak]) in T.VEDHA_PAIRS:
        return "Illai", False, "vedha pair (afflicting)"
    return "Uthamam", True, "no vedha"


def porutham(g, b):
    gr, gn = g["rasi"], g["nakshatra"]
    br, bn = b["rasi"], b["nakshatra"]
    rows = [
        ("Dina", *p_dina(gn, bn)),
        ("Gana", *p_gana(gn, bn)),
        ("Mahendra", *p_mahendra(gn, bn)),
        ("Stree Deergha", *p_stree_deergha(gn, bn)),
        ("Yoni", *p_yoni(gn, bn)),
        ("Rasi", *p_rasi(gr, br)),
        ("Rasyadhipathi", *p_rasyadhipathi(gr, br)),
        ("Vasya", *p_vasya(gr, br)),
        ("Rajju", *p_rajju(gn, bn)),
        ("Vedha", *p_vedha(gn, bn)),
    ]
    matched = sum(1 for r in rows if r[2])
    return rows, matched, 10


# ===========================================================================
# Dosham compatibility
# ===========================================================================
def dosham_compat(g_md, b_md):
    """Compare Mangal dosha using the EFFECTIVE (post-cancellation) status."""
    # `effective` = dosha present AND not strongly cancelled.
    ge = g_md.get("effective", g_md["present"])
    be = b_md.get("effective", b_md["present"])

    def _canc(md, who):
        if md["present"] and not md.get("effective", True):
            return f" ({who}'s dosha is effectively cancelled by parihara)"
        return ""

    if ge and be:
        return "Balanced", "Both effectively carry Chevvai/Mangal dosham — the doshas cancel each other. Compatible."
    if not ge and not be:
        note = _canc(g_md, "groom") + _canc(b_md, "bride")
        return "Clear", f"Neither has an effective Chevvai/Mangal dosham concern.{note}"
    who = "Groom" if ge else "Bride"
    return "Mismatch", (f"Only the {who.lower()} carries an effective Chevvai/Mangal dosham. "
                        f"Weigh cancellation/remedies before proceeding.")


# ===========================================================================
# Verdict
# ===========================================================================
def verdict(guna_got, guna_total, porutham_matched, dosha_status):
    pct = guna_got / guna_total
    if dosha_status == "Mismatch":
        base = "Caution"
    elif pct >= 0.75 and porutham_matched >= 7:
        base = "Excellent"
    elif pct >= 0.6 and porutham_matched >= 6:
        base = "Good"
    elif pct >= 0.5 and porutham_matched >= 5:
        base = "Average"
    else:
        base = "Weak"
    return base
