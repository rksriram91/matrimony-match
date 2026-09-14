"""Generates 'general' and 'marriage-life' prediction text from a chart.

Interpretations are classical (rasi/nakshatra qualities, 7th-house analysis,
karaka planets, dosham). They are template-driven from the computed positions,
not free-form guesses.
"""
import tables as T

# Lagna (ascendant) personality
LAGNA_TRAITS = [
    "Energetic, pioneering, courageous; direct and quick to act, sometimes impulsive.",
    "Steady, patient, comfort-loving; values security, food and beauty; determined but stubborn.",
    "Communicative, witty, adaptable; curious and social, can be restless or dual-minded.",
    "Emotional, nurturing, home-loving; intuitive and protective, sensitive to moods.",
    "Confident, dignified, generous; natural leader who enjoys recognition and warmth.",
    "Analytical, practical, meticulous; service-minded and modest, prone to over-worry.",
    "Charming, balanced, relationship-oriented; diplomatic and refined, dislikes conflict.",
    "Intense, secretive, willful; deeply loyal and passionate, investigative and resilient.",
    "Optimistic, philosophical, freedom-loving; honest, generous and ever the seeker.",
    "Ambitious, disciplined, responsible; patient climber who values status and structure.",
    "Independent, humanitarian, original; friendly yet detached, drawn to ideas and causes.",
    "Compassionate, imaginative, spiritual; gentle and selfless, can be impressionable.",
]

# Moon-sign (rasi) emotional nature
MOON_TRAITS = [
    "quick, restless emotions and a bold, action-first temperament",
    "a calm, sensual, security-seeking heart that dislikes upheaval",
    "a curious, talkative, mentally busy inner life",
    "deep feelings, strong family attachment and a caring instinct",
    "a proud, warm, generous emotional core that needs appreciation",
    "a careful, discriminating mind that finds peace in order and usefulness",
    "a harmony-seeking heart that thrives in partnership and beauty",
    "powerful, private emotions and unwavering loyalty once committed",
    "a cheerful, hopeful, truth-seeking disposition that needs freedom",
    "a serious, self-reliant emotional nature focused on goals",
    "a friendly but independent mind attracted to the unconventional",
    "a tender, dreamy, empathetic heart easily moved by others",
]

# Short nakshatra keynote
NAK_KEY = {
    "Ashwini": "swift, healing, youthful pioneer",
    "Bharani": "disciplined bearer of responsibility, strong-willed",
    "Krittika": "sharp, purifying, determined and honest",
    "Rohini": "charming, creative, materially blessed and alluring",
    "Mrigashira": "seeking, gentle, curious and romantic",
    "Ardra": "intense, transformative, sharp-minded",
    "Punarvasu": "wise, forgiving, ever-renewing optimist",
    "Pushya": "nourishing, devoted, dependable and caring",
    "Ashlesha": "penetrating, shrewd, magnetic and intuitive",
    "Magha": "regal, tradition-honoring, proud and generous",
    "Purva Phalguni": "warm, pleasure-loving, sociable and artistic",
    "Uttara Phalguni": "helpful, reliable, honorable in dealings",
    "Hasta": "skilled, clever, resourceful with the hands and mind",
    "Chitra": "brilliant, design-minded, charismatic",
    "Swati": "independent, balanced, adaptable and self-made",
    "Vishakha": "goal-driven, ambitious, determined achiever",
    "Anuradha": "devoted, friendly, cooperative organizer",
    "Jyeshtha": "protective, senior-minded, courageous",
    "Mula": "investigative, root-seeking, transformative",
    "Purva Ashadha": "invincible optimist, persuasive and proud",
    "Uttara Ashadha": "principled, enduring, victory-oriented",
    "Shravana": "learned, listening, connected and traditional",
    "Dhanishta": "wealthy, rhythmic, ambitious and lively",
    "Shatabhisha": "healing, secretive, independent thinker",
    "Purva Bhadrapada": "idealistic, intense, spiritually driven",
    "Uttara Bhadrapada": "wise, patient, deep and compassionate",
    "Revati": "gentle, nurturing, protective guide",
}

# Houses considered Mangal/Chevvai dosha positions (from Lagna, Moon, Venus)
_MANGAL_HOUSES = {1, 2, 4, 7, 8, 12}


def mangal_dosha(chart):
    """Detect Chevvai/Mangal dosham from Lagna, Moon and Venus references."""
    mars_rasi = chart["planets"]["Mars"]["rasi"]
    refs = {
        "Lagna": chart["lagna"]["rasi"],
        "Moon": chart["planets"]["Moon"]["rasi"],
        "Venus": chart["planets"]["Venus"]["rasi"],
    }
    hits = {}
    for ref_name, ref_rasi in refs.items():
        house = (mars_rasi - ref_rasi) % 12 + 1
        if house in _MANGAL_HOUSES:
            hits[ref_name] = house
    # 2nd house exemption is minor; keep it simple and report all hits.
    present = "Lagna" in hits or "Moon" in hits
    return {"present": present, "hits": hits, "mars_house_from_lagna": chart["planets"]["Mars"]["house"]}


def general_predictions(chart, gender):
    lagna = chart["lagna"]
    moon = chart["planets"]["Moon"]
    sun = chart["planets"]["Sun"]
    lines = []
    lines.append(f"- **Lagna (Ascendant) — {lagna['rasi_name']}:** {LAGNA_TRAITS[lagna['rasi']]}")
    lines.append(f"- **Moon sign — {moon['rasi_name']} ({T.NAKSHATRAS[moon['nakshatra']]} nakshatra):** "
                 f"Gives {MOON_TRAITS[moon['rasi']]}. Nakshatra keynote — {NAK_KEY[moon['nakshatra_name']]}.")
    lines.append(f"- **Sun sign — {sun['rasi_name']} (house {sun['house']}):** Shapes the core drive, "
                 f"vitality and sense of self; strongest expression through house-{sun['house']} matters.")
    # Notable placements
    jup = chart["planets"]["Jupiter"]
    sat = chart["planets"]["Saturn"]
    lines.append(f"- **Jupiter in {jup['rasi_name']} (house {jup['house']}):** governs wisdom, growth, luck and dharma; "
                 f"blessings flow through house-{jup['house']} affairs.")
    lines.append(f"- **Saturn in {sat['rasi_name']} (house {sat['house']}):** brings discipline, delay-then-reward and "
                 f"life lessons via house-{sat['house']} matters.")
    return "\n".join(lines)


def marriage_predictions(chart, gender):
    lagna_sign = chart["lagna"]["rasi"]
    seventh_sign = (lagna_sign + 6) % 12
    seventh_lord = T.RASI_LORD[seventh_sign]
    lines = []
    lines.append(f"- **7th house (partnership) sign — {T.RASIS[seventh_sign]}**, lord **{seventh_lord}**.")

    # Where is the 7th lord placed?
    lord_pos = chart["planets"][seventh_lord]
    lines.append(f"- **7th-lord {seventh_lord}** sits in {lord_pos['rasi_name']} (house {lord_pos['house']}) — "
                 f"the marriage's focus and the spouse's environment lean toward house-{lord_pos['house']} themes.")

    # Planets sitting in the 7th house
    in_seventh = [p for p, d in chart["planets"].items() if d["house"] == 7]
    if in_seventh:
        lines.append(f"- **Planets in the 7th house:** {', '.join(in_seventh)} — these strongly color married life "
                     f"and the partner's nature.")
    else:
        lines.append("- **7th house is unoccupied** — partnership matters are read mainly through its lord and aspects (steadier, fewer sudden swings).")

    # Karaka: Venus (spouse/marriage for men, love for all); Jupiter (husband karaka for women)
    venus = chart["planets"]["Venus"]
    lines.append(f"- **Venus (Kalatra karaka) in {venus['rasi_name']} (house {venus['house']}):** "
                 f"indicates attraction style, romance and — especially for the husband's view of the wife — "
                 f"comforts and affection through house-{venus['house']}.")
    if gender.upper().startswith("F"):
        jup = chart["planets"]["Jupiter"]
        lines.append(f"- **Jupiter (husband karaka for women) in {jup['rasi_name']} (house {jup['house']}):** "
                     f"describes the husband's character — guided by house-{jup['house']} qualities; "
                     f"a well-placed Jupiter favors a wise, principled partner.")

    # Mangal dosha
    md = mangal_dosha(chart)
    if md["present"]:
        where = ", ".join(f"{k} (house {v})" for k, v in md["hits"].items())
        lines.append(f"- **Chevvai / Mangal Dosham: PRESENT** — Mars falls in a dosha house from {where}. "
                     f"Best matched with a partner who also has (or cancels) the dosha; classical remedies apply.")
    else:
        lines.append("- **Chevvai / Mangal Dosham: Not present** (Mars is clear of the sensitive houses from Lagna/Moon).")

    return "\n".join(lines), md, seventh_sign, seventh_lord


def practical_note(chart, gender):
    """Plain-language summary."""
    moon = chart["planets"]["Moon"]
    lagna = chart["lagna"]
    md = mangal_dosha(chart)
    bits = [
        f"Comes across as {LAGNA_TRAITS[lagna['rasi']].split(';')[0].lower()}",
        f"with {MOON_TRAITS[moon['rasi']]} underneath",
    ]
    marr = ("carries Chevvai dosham, so pairing with another Manglik (or a chart that cancels it) keeps things smooth"
            if md["present"] else
            "has no Mangal dosham, giving flexibility in matching")
    return (f"In plain terms: {bits[0]}, {bits[1]}. For marriage, this person {marr}. "
            f"Look for a partner whose temperament balances the {moon['rasi_name']} Moon rather than clashing with it.")
