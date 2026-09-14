"""Chevvai/Mangal dosha cancellation (parihara) and Papa Samyam.

Works off the compact planet data stored in each profile's JSON
(each planet has at least a 'rasi' index), plus the Lagna rasi.
"""
import tables as T

# Malefic ('papa') grahas counted in Papa Samyam.
PAPA_GRAHAS = ["Sun", "Mars", "Saturn", "Rahu", "Ketu"]

# Papa (affliction) points a malefic contributes by the house it occupies,
# counted from a reference point. Only the marriage-sensitive houses score.
# NOTE: one standard South-Indian convention — edit here to match your tradition.
PAPA_POINTS_BY_HOUSE = {1: 1, 2: 3, 4: 4, 7: 4, 8: 4, 12: 2}

# Houses (from Lagna/Moon/Venus) that constitute Chevvai/Mangal dosha for Mars.
MANGAL_HOUSES = {1, 2, 4, 7, 8, 12}


def house_from(ref_rasi, planet_rasi):
    return (planet_rasi - ref_rasi) % 12 + 1


# ---------------------------------------------------------------------------
# Mangal / Chevvai dosha + cancellation --------------------------------------
# ---------------------------------------------------------------------------
def mangal_analysis(planets, lagna_rasi):
    """Full Mangal-dosha picture: presence, from which references, cancellation."""
    mars_rasi = planets["Mars"]["rasi"]
    refs = {"Lagna": lagna_rasi,
            "Moon": planets["Moon"]["rasi"],
            "Venus": planets["Venus"]["rasi"]}
    hits = {}
    for ref, rr in refs.items():
        h = house_from(rr, mars_rasi)
        if h in MANGAL_HOUSES:
            hits[ref] = h
    present = "Lagna" in hits or "Moon" in hits

    factors = []
    primary = False
    if mars_rasi in T.OWN_SIGNS["Mars"]:
        factors.append("Mars is in its own sign (Aries/Scorpio) — a primary cancellation.")
        primary = True
    if T.EXALT["Mars"] == mars_rasi:
        factors.append("Mars is exalted in Capricorn — a primary cancellation.")
        primary = True
    if lagna_rasi in (0, 7):
        factors.append("Ascendant is Aries/Scorpio, so Mars is the Lagna lord — dosha strongly reduced.")
        primary = True
    for ben in ("Jupiter", "Moon"):
        if planets[ben]["rasi"] == mars_rasi:
            factors.append(f"Mars is conjunct {ben} — benefic company softens the dosha.")
    jr = planets["Jupiter"]["rasi"]
    if mars_rasi in ((jr + 6) % 12, (jr + 4) % 12, (jr + 8) % 12):
        factors.append("Jupiter aspects Mars — benefic aspect mitigates the dosha.")

    house = house_from(lagna_rasi, mars_rasi)
    house_cancel = {2: [2, 5], 4: [0, 7], 7: [3, 9], 8: [8, 11], 12: [1, 6]}
    if house in house_cancel and mars_rasi in house_cancel[house]:
        factors.append(f"In the {house}th house Mars sits in a cancelling sign for that house.")

    if not present:
        level = "none"
    elif primary:
        level = "strong"
    elif factors:
        level = "partial"
    else:
        level = "none-cancel"   # dosha present, no cancelling factor

    effective = present and level not in ("strong",)
    return {
        "present": present,
        "hits": hits,
        "mars_house_from_lagna": house,
        "cancellation": {"factors": factors, "level": level},
        "effective": effective,
    }


# ---------------------------------------------------------------------------
# Papa Samyam ----------------------------------------------------------------
# ---------------------------------------------------------------------------
def papa_points(planets, lagna_rasi):
    """Total papa points from Lagna, Moon and Venus references."""
    refs = {"Lagna": lagna_rasi,
            "Moon": planets["Moon"]["rasi"],
            "Venus": planets["Venus"]["rasi"]}
    breakdown = {}
    total = 0
    for ref, rr in refs.items():
        pts = 0
        details = []
        for m in PAPA_GRAHAS:
            h = house_from(rr, planets[m]["rasi"])
            p = PAPA_POINTS_BY_HOUSE.get(h, 0)
            if p:
                pts += p
                details.append((m, h, p))
        breakdown[ref] = {"points": pts, "details": details}
        total += pts
    return {"total": total, "breakdown": breakdown}


def papa_samyam(groom_papa_total, bride_papa_total):
    """Compare malefic affliction between groom and bride.

    Convention: the groom's papa should be >= the bride's for balance.
    """
    g, b = groom_papa_total, bride_papa_total
    if g == b:
        status = "Balanced"
        text = f"Papa points are equal (groom {g}, bride {b}) — perfectly balanced."
    elif g > b:
        status = "Balanced"
        text = (f"Groom's papa ({g}) exceeds the bride's ({b}) — traditionally acceptable "
                f"(the groom carrying more/equal affliction is fine).")
    else:
        status = "Not balanced"
        text = (f"Bride's papa ({b}) exceeds the groom's ({g}) by {b - g} — classically a "
                f"concern; review closely and consider remedies.")
    return {"status": status, "text": text, "groom": g, "bride": b}
