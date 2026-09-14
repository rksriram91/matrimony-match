# Matrimony Match — Jathagam analysis & compatibility

Turns birth details (DOB / time / place) into an accurate **sidereal Vedic chart**,
writes a per-person profile, and scores any **groom × bride** pairing using
**both** the 10-Porutham (Tamil) and Ashtakoota (36-Guna) systems plus
Chevvai/Mangal-dosham analysis.

Charts are computed with the **Swiss Ephemeris** using the **Lahiri ayanamsa**
(the Indian standard). Works fully offline.

## Setup (one time)

```bash
pip3 install pyswisseph
```

## 1. Create a profile per person

```bash
cd "engine"
python3 make_profile.py --name "Priya" --gender F \
        --dob 1995-06-14 --time 09:25 --place Madurai
```

- `--dob YYYY-MM-DD`, `--time HH:MM` (24-hour, **local birth time**)
- `--place` is looked up in the built-in city list (`places.py`).
- If a city isn't found, pass coordinates instead:
  `--lat 9.92 --lon 78.12 --tz 5.5`

Produces:
- `profiles/<name>.md` — planetary-position table, general predictions, marriage-life predictions
- `data/<name>.json` — raw numbers used by the matcher

## 2. Match a groom against one or more brides

```bash
python3 make_match.py --groom priya --bride arjun
# one groom vs many brides -> a file each + a ranking summary
python3 make_match.py --groom arjun --bride priya --bride meena --bride divya
```

Produces `matches/<groom>-x-<bride>.md` with the full Porutham + Ashtakoota
breakdown and a verdict, and (for multiple brides) `matches/<groom>-ranking.md`.

## Folder layout

```
matrimony match/
├── engine/          # the Python engine (see below)
├── profiles/        # generated <name>.md profiles
├── data/            # generated <name>.json (chart data)
├── matches/         # generated pairing reports + rankings
└── README.md
```

## Engine modules

| File | Purpose |
|------|---------|
| `astro.py` | Sidereal chart calc (planets, Lagna, nakshatra/pada, Vimshottari dasha) |
| `tables.py` | Reference data (nakshatra gana/nadi/yoni/rajju, koota rules) |
| `places.py` | Offline city → lat/lon/timezone |
| `interpret.py` | Prediction text (traits, 7th-house, karakas, dosham) |
| `matching.py` | 10 Porutham + Ashtakoota (36 Guna) + dosham scoring |
| `make_profile.py` | CLI: birth details → profile |
| `make_match.py` | CLI: two profiles → compatibility report |

## Notes on method

- **Ashtakoota** max 36: Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5,
  Gana 6, Bhakoot 7, Nadi 8. ≥18 is the traditional minimum; Nadi & Bhakoot weigh most.
- **10 Porutham**: Dina, Gana, Mahendra, Stree Deergha, Yoni, Rasi,
  Rasyadhipathi, Vasya, Rajju, Vedha. Rajju & Vedha are the critical ones.
- Predictions and scores are decision *support*, following classical rules —
  not a substitute for a professional astrologer.
```
