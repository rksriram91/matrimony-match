"""Yoga detection from a D1 chart (a well-defined, verifiable subset).

Covers the Pancha Mahapurusha yogas, Gajakesari, Budha-Aditya,
Chandra-Mangala, and conjunction-type Kendra-Trikona Raja yoga.
Each yoga is returned as {name, description}.
"""
import tables as T

KENDRA = {1, 4, 7, 10}
TRIKONA = {1, 5, 9}

# planet -> (yoga name) for the Pancha Mahapurusha yogas
_MAHAPURUSHA = {
    "Mars": "Ruchaka", "Mercury": "Bhadra", "Jupiter": "Hamsa",
    "Venus": "Malavya", "Saturn": "Sasa",
}


def _house_lords(lagna_rasi):
    """house(1..12) -> lord planet."""
    return {h: T.RASI_LORD[(lagna_rasi + h - 1) % 12] for h in range(1, 13)}


def detect(chart):
    planets = chart["planets"]
    lagna_rasi = chart["lagna"]["rasi"]
    found = []

    # --- Pancha Mahapurusha ---
    for p, yname in _MAHAPURUSHA.items():
        d = planets[p]
        dig = T.dignity(p, d["rasi"])
        if dig in ("own sign", "exalted") and d["house"] in KENDRA:
            found.append({"name": f"{yname} Yoga (Pancha Mahapurusha)",
                          "description": f"{p} is {dig} in kendra house {d['house']} — "
                                         f"a 'great person' yoga giving strength of its nature."})

    # --- Gajakesari (Jupiter in kendra from Moon) ---
    jfm = (planets["Jupiter"]["rasi"] - planets["Moon"]["rasi"]) % 12 + 1
    if jfm in KENDRA:
        found.append({"name": "Gajakesari Yoga",
                      "description": f"Jupiter is in a kendra ({jfm}th) from the Moon — "
                                     f"gives intelligence, respect and lasting reputation."})

    # --- Budha-Aditya (Sun + Mercury together) ---
    if planets["Sun"]["rasi"] == planets["Mercury"]["rasi"]:
        found.append({"name": "Budha-Aditya Yoga",
                      "description": "Sun and Mercury share a sign — sharp intellect and communication "
                                     "(note: Mercury may be combust, turning brilliance inward)."})

    # --- Chandra-Mangala (Moon + Mars together) ---
    if planets["Moon"]["rasi"] == planets["Mars"]["rasi"]:
        found.append({"name": "Chandra-Mangala Yoga",
                      "description": "Moon conjunct Mars — drive for wealth and enterprise."})

    # --- Kendra-Trikona Raja Yoga (conjunction type) ---
    lords = _house_lords(lagna_rasi)
    kendra_lord_p = {lords[h] for h in KENDRA}
    trikona_lord_p = {lords[h] for h in TRIKONA}
    # group planets by rasi
    by_rasi = {}
    for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        by_rasi.setdefault(planets[p]["rasi"], []).append(p)
    seen = set()
    for rasi, ps in by_rasi.items():
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                a, b = ps[i], ps[j]
                if ((a in kendra_lord_p and b in trikona_lord_p) or
                        (b in kendra_lord_p and a in trikona_lord_p)) and (a, b) not in seen:
                    seen.add((a, b))
                    found.append({"name": "Raja Yoga (Kendra-Trikona)",
                                  "description": f"{a} and {b} (a kendra lord and a trikona lord) conjoin "
                                                 f"in house {planets[a]['house']} — a combination for rise in status."})
    return found
