"""House-by-house (Bhava) analysis for a D1 chart.

For each of the 12 bhavas it synthesises:
  - the sign on the house and its lord's placement (+ the lord's dignity)
  - planets occupying the house (with dignity) and their classic results
  - planets aspecting the house (Vedic drishti)
  - a plain-language takeaway
"""
import tables as T

ORD = ["", "1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th",
       "9th", "10th", "11th", "12th"]

HOUSE_TITLE = [
    "", "Self, body & personality", "Wealth, family & speech",
    "Siblings, courage & communication", "Home, mother, property & happiness",
    "Children, intellect & romance", "Health, enemies, debts & service",
    "Marriage, spouse & partnerships", "Longevity, transformation & the occult",
    "Fortune, dharma, father & higher learning", "Career, status & karma",
    "Gains, income, friends & aspirations", "Losses, expenses, foreign lands & moksha",
]
HOUSE_SHORT = [
    "", "self & health", "wealth & family", "courage & siblings", "home & happiness",
    "children & intellect", "health & obstacles", "marriage & partnership",
    "longevity & upheaval", "fortune & dharma", "career & status",
    "gains & fulfilment", "expenses & liberation",
]

KENDRA = {1, 4, 7, 10}
TRIKONA = {1, 5, 9}
DUSTHANA = {6, 8, 12}
UPACHAYA = {3, 6, 10, 11}

# 9 planets x 12 houses — classical results (concise).
PLANET_IN_HOUSE = {
    "Sun": [
        "", "strong will and leadership, robust vitality, but pride/ego",
        "authoritative speech and gains via government, sometimes blunt words",
        "courage and self-made success, influence over siblings",
        "gains via authority/property, but some strain to domestic peace",
        "sharp intellect, authority in creativity, few or delayed children",
        "defeats enemies and wins competition, strong in service",
        "authority in partnerships, but ego clashes or a dominant/delayed spouse",
        "interest in the occult, ups-and-downs in vitality, inheritance matters",
        "fortunate and dharmic, prominent father, rising status",
        "powerful career, authority, fame and government success",
        "strong gains, influential circle, ambitions fulfilled",
        "expenses via authority, foreign links, spiritual leanings",
    ],
    "Moon": [
        "", "emotional, attractive, changeable mind; health tied to mood",
        "wealth, sweet speech, family attachment, fluctuating finances",
        "creative courage, closeness to siblings, a restless mind",
        "happy home, property and a content, mother-blessed emotional life",
        "warm intellect, love of children, romance and imagination",
        "emotional stress or worry over health/enemies, service-minded",
        "a charming, popular partnership; emotional bond in marriage",
        "sensitivity and intuition, health swings, love of mysteries",
        "fortunate, devotional, fond of travel; luck through the mother",
        "public-facing career and popularity, career changes",
        "strong gains, many friends, desires fulfilled",
        "expenses, foreign/spiritual pull, rich imagination, withdrawal",
    ],
    "Mars": [
        "", "energetic, bold and competitive; a sharp temper (Manglik)",
        "aggressive earning and spending, blunt speech, family friction",
        "great courage and effort-driven success, dominance over siblings",
        "property and land, but domestic tension and restlessness (Manglik)",
        "risk-taking intellect, sporty, some tension over children",
        "crushes enemies, wins litigation, tireless worker; injury-prone",
        "passionate but conflict-prone marriage, drive in business (Manglik)",
        "accident/surgery themes, occult interest, sudden events (Manglik)",
        "energy in dharma, fortune through effort, friction with father/authority",
        "strong career in engineering/defence/leadership; ambitious",
        "gains through effort and land, bold friends, goals achieved",
        "hidden enemies, foreign action, secret drive, expenses (Manglik)",
    ],
    "Mercury": [
        "", "intelligent, witty, youthful, an able communicator",
        "eloquence and wealth via commerce/writing, clever with money",
        "skilled in writing/media, clever siblings, self-made",
        "educated, gains via intellect, happy learning, vehicles",
        "sharp intellect, skill with education and speculation",
        "clever in disputes, good in accounts/service, a nervous streak",
        "business acumen, a youthful/intelligent spouse, trade ties",
        "a research mind, secretive intellect, interest in the occult",
        "learned and philosophical, a good teacher/advisor",
        "career in communication/business/writing, adaptable success",
        "gains via commerce and network, income from ideas",
        "imaginative, foreign trade, research and some nervousness",
    ],
    "Jupiter": [
        "", "wise, optimistic, respected, moral and fortunate",
        "wealth, learned speech, strong family values",
        "generous and principled, success through counsel",
        "happy home, property, education and mother's blessings",
        "wise children, strong intellect, devotion and merit",
        "overcomes enemies through wisdom, good in law/service",
        "an excellent, ethical spouse and harmonious marriage",
        "love of scripture/occult, good longevity, inheritance",
        "highly fortunate, dharmic, guru-blessed, higher learning",
        "an honoured career in teaching/advice/law, ethical status",
        "strong gains, wealthy friends, aspirations fulfilled",
        "charitable, spiritual, moksha-inclined, good expenses",
    ],
    "Venus": [
        "", "attractive, charming, artistic and comfort-loving",
        "wealth, sweet speech, refined tastes and family luxury",
        "artistic talent, pleasant siblings, creative expression",
        "luxuries, vehicles, a beautiful home and domestic happiness",
        "romantic and creative, loving children, artistic intellect",
        "indulgence-linked issues, artistic work amid service",
        "a happy marriage and a beautiful, refined spouse",
        "sensual, spouse-linked gains, sudden money, occult pleasures",
        "fortunate, loves arts and travel, refined values",
        "career in arts/luxury/beauty, a pleasant public image",
        "gains via arts and relationships, luxurious circle",
        "bed comforts, foreign/luxury spending, spiritual love",
    ],
    "Saturn": [
        "", "serious and disciplined; early delays, matures and rises late",
        "careful with money, delayed but steady wealth, measured speech",
        "patient courage and disciplined effort, distant/older siblings",
        "early domestic hardship, property and stability later in life",
        "delayed or few children, a serious intellect, karmic romance",
        "superb at defeating enemies, excels in service/labour",
        "delayed marriage to a mature/older or dutiful spouse",
        "good longevity if strong, chronic issues, occult and karma",
        "fortune after hardship, duty-bound dharma, a strict father",
        "a disciplined career, authority via persistence, a slow steady rise",
        "steady long-term gains, older/influential friends",
        "expenses, isolation, a foreign/spiritual retreat, moksha discipline",
    ],
    "Rahu": [
        "", "ambitious, magnetic and unconventional; a restless identity",
        "fluctuating and foreign-linked wealth, unusual speech",
        "bold, ambitious courage; talent in media/tech",
        "domestic restlessness, foreign property, an unconventional home",
        "unconventional intellect, speculation, anxiety over children",
        "excellent at defeating enemies, gains via foreign/service",
        "an unconventional or foreign spouse, an intense marriage",
        "occult interest, sudden events, foreign/inheritance upheavals",
        "unorthodox beliefs, foreign fortune, questioning of dharma",
        "an ambitious, image-driven career; foreign/tech success and fame",
        "strong gains, a large network, foreign income",
        "foreign settlement, occult/spiritual pull, high expenses",
    ],
    "Ketu": [
        "", "detached and spiritual, intuitive, with some self-doubt",
        "detachment from wealth/family, unusual speech, spiritual values",
        "detached courage, intuitive skills, few or distant siblings",
        "detachment from home, mother-linked karma, spiritual home life",
        "a sharp, spiritual intellect and past-life talent; detached romance",
        "excellent at defeating enemies, healing and sudden relief from debts",
        "karmic lessons in marriage, a spiritual spouse",
        "strong occult/spiritual insight, sudden events, moksha",
        "spiritual dharma, questioning of belief, past-life fortune",
        "detachment from status, an unconventional/spiritual career",
        "gains with detachment, a spiritual network, sudden fulfilment",
        "strong pull to moksha, foreign/isolation, liberation",
    ],
}


def _aspecting_planets(chart, house):
    """List planets casting a Vedic aspect onto `house`."""
    out = []
    for p, d in chart["planets"].items():
        ph = d["house"]
        offsets = [7] + T.SPECIAL_ASPECTS.get(p, [])
        for off in offsets:
            target = ((ph - 1) + (off - 1)) % 12 + 1
            if target == house:
                out.append((p, off))
                break
    return out


def _house_class(h):
    tags = []
    if h in KENDRA:
        tags.append("kendra")
    if h in TRIKONA:
        tags.append("trikona")
    if h in DUSTHANA:
        tags.append("dusthana")
    if h in UPACHAYA:
        tags.append("upachaya")
    return "/".join(tags) if tags else "neutral"


def house_by_house(chart):
    lagna = chart["lagna"]["rasi"]
    planets = chart["planets"]
    blocks = []

    for h in range(1, 13):
        sign = (lagna + h - 1) % 12
        lord = T.RASI_LORD[sign]
        lord_house = planets[lord]["house"]
        lord_dig = T.dignity(lord, planets[lord]["rasi"])
        lord_dig_s = f", {lord_dig}" if lord_dig else ""

        occupants = [p for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter",
                                 "Venus", "Saturn", "Rahu", "Ketu"]
                     if planets[p]["house"] == h]
        aspects = _aspecting_planets(chart, h)

        lines = [f"### {h}. {HOUSE_TITLE[h]}",
                 f"*{T.RASIS[sign]} on the cusp · house type: {_house_class(h)}*", ""]

        # Lord placement
        if lord_house == h:
            lines.append(f"- **Lord {lord}{lord_dig_s}** sits in its own house — a strong, "
                         f"self-anchored placement for {HOUSE_SHORT[h]}.")
        else:
            note = ""
            if lord_house in DUSTHANA:
                note = f" — a testing placement; expect effort or delay in {HOUSE_SHORT[h]}."
            elif lord_house in (KENDRA | TRIKONA):
                note = f" — a supportive placement that strengthens {HOUSE_SHORT[h]}."
            lines.append(f"- **Lord {lord}{lord_dig_s}** sits in the {ORD[lord_house]} house, "
                         f"linking {HOUSE_SHORT[h]} with {HOUSE_SHORT[lord_house]}{note}")

        # Occupants
        if occupants:
            for p in occupants:
                dig = T.dignity(p, planets[p]["rasi"])
                dig_s = f" (*{dig}*)" if dig else ""
                nat = T.PLANET_NATURE[p]
                lines.append(f"- **{p}**{dig_s} [{nat}] here — {PLANET_IN_HOUSE[p][h]}.")
        else:
            lines.append(f"- No planet occupies this house — read chiefly through its lord {lord} and aspects.")

        # Aspects
        if aspects:
            asp_s = ", ".join(f"{p} ({ORD[off]} aspect)" for p, off in aspects)
            lines.append(f"- Aspected by: {asp_s}.")

        blocks.append("\n".join(lines))

    return "\n\n".join(blocks)
