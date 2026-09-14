"""Core sidereal chart computation using the Swiss Ephemeris (Lahiri ayanamsa).

Works fully offline via the built-in Moshier ephemeris (no data files).
"""
import swisseph as swe
import tables as T

# Lahiri ayanamsa is the Indian government standard for Vedic astrology.
swe.set_sid_mode(swe.SIDM_LAHIRI)
_FLAGS = swe.FLG_SIDEREAL | swe.FLG_MOSEPH | swe.FLG_SPEED

_GRAHA_IDS = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN,
}
GRAHA_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

NAK_SPAN = 360.0 / 27.0        # 13 deg 20 min
PADA_SPAN = NAK_SPAN / 4.0     # 3 deg 20 min


def _dms(deg):
    d = int(deg)
    m_full = (deg - d) * 60
    m = int(m_full)
    s = int((m_full - m) * 60)
    return d, m, s


def position_detail(lon):
    """Break an ecliptic longitude into rasi / nakshatra / pada info."""
    lon = lon % 360.0
    rasi = int(lon // 30)
    deg_in_sign = lon - rasi * 30
    nak = int(lon // NAK_SPAN)
    pada = int((lon % NAK_SPAN) // PADA_SPAN) + 1
    d, m, s = _dms(deg_in_sign)
    return {
        "lon": round(lon, 4),
        "rasi": rasi,
        "rasi_name": T.RASIS[rasi],
        "deg_in_sign": f"{d:02d}°{m:02d}'{s:02d}\"",
        "nakshatra": nak,
        "nakshatra_name": T.NAKSHATRAS[nak],
        "pada": pada,
    }


def compute_chart(year, month, day, hour, minute, lat, lon, tz):
    """Return a full chart dict. `hour`/`minute` are LOCAL clock time; tz in hours."""
    ut_hour = hour + minute / 60.0 - tz
    jd = swe.julday(year, month, day, ut_hour, swe.GREG_CAL)

    planets = {}
    for name, pid in _GRAHA_IDS.items():
        vals = swe.calc_ut(jd, pid, _FLAGS)[0]
        lon_p, speed = vals[0], vals[3]
        det = position_detail(lon_p)
        det["retrograde"] = speed < 0 and name not in ("Sun", "Moon")
        planets[name] = det

    # Rahu (mean node) and Ketu (opposite)
    rahu_lon = swe.calc_ut(jd, swe.MEAN_NODE, _FLAGS)[0][0]
    planets["Rahu"] = position_detail(rahu_lon)
    planets["Rahu"]["retrograde"] = True  # nodes are always retrograde
    planets["Ketu"] = position_detail((rahu_lon + 180) % 360)
    planets["Ketu"]["retrograde"] = True

    # Ascendant (Lagna), sidereal
    cusps, ascmc = swe.houses_ex(jd, lat, lon, b"P", _FLAGS)
    asc = position_detail(ascmc[0])

    # House (bhava) of each planet counted from Lagna sign (whole-sign houses)
    lagna_sign = asc["rasi"]
    for name, det in planets.items():
        det["house"] = (det["rasi"] - lagna_sign) % 12 + 1

    return {
        "jd": jd,
        "ayanamsa": round(swe.get_ayanamsa_ut(jd), 4),
        "lagna": asc,
        "planets": planets,
    }


# ---------------------------------------------------------------------------
# D9 Navamsa (divisional chart for marriage & dharma) ------------------------
# ---------------------------------------------------------------------------
# First navamsa sign by the element of the D1 sign (sign % 4):
#   0 fire  -> Aries (0)   | 1 earth -> Capricorn (9)
#   2 air   -> Libra (6)   | 3 water -> Cancer (3)
_NAV_START = {0: 0, 1: 9, 2: 6, 3: 3}


def navamsa_sign(lon):
    """Return the navamsa (D9) rasi index for an ecliptic longitude."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = int((lon % 30) // (10.0 / 3.0))   # 3°20' each, parts 0..8
    return (_NAV_START[sign % 4] + part) % 12


def navamsa_chart(chart):
    """Build the D9 chart from a computed D1 chart."""
    lagna_nav = navamsa_sign(chart["lagna"]["lon"])
    planets_nav = {}
    vargottama = []
    for name, det in chart["planets"].items():
        ns = navamsa_sign(det["lon"])
        planets_nav[name] = {
            "rasi": ns,
            "rasi_name": T.RASIS[ns],
            "house": (ns - lagna_nav) % 12 + 1,
        }
        if ns == det["rasi"]:
            vargottama.append(name)
    return {
        "lagna": lagna_nav,
        "lagna_name": T.RASIS[lagna_nav],
        "planets": planets_nav,
        "vargottama": vargottama,
    }


# ---------------------------------------------------------------------------
# D4 Chaturthamsa (divisional chart for home, property & residence) ----------
# ---------------------------------------------------------------------------
# Each sign is split into four 7.5° parts, mapped to the sign and its kendras:
#   part 0 -> same sign, 1 -> 4th, 2 -> 7th, 3 -> 10th  (offsets 0,3,6,9)
_D4_OFFSET = [0, 3, 6, 9]


def chaturthamsa_sign(lon):
    """Return the D4 (Chaturthamsa) rasi index for an ecliptic longitude."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = int((lon % 30) // 7.5)   # 0..3
    return (sign + _D4_OFFSET[part]) % 12


def chaturthamsa_chart(chart):
    """Build the D4 chart from a computed D1 chart."""
    lagna_d4 = chaturthamsa_sign(chart["lagna"]["lon"])
    planets_d4 = {}
    for name, det in chart["planets"].items():
        cs = chaturthamsa_sign(det["lon"])
        planets_d4[name] = {
            "rasi": cs,
            "rasi_name": T.RASIS[cs],
            "house": (cs - lagna_d4) % 12 + 1,
        }
    return {
        "lagna": lagna_d4,
        "lagna_name": T.RASIS[lagna_d4],
        "planets": planets_d4,
    }


# ---------------------------------------------------------------------------
# D7 Saptamsa (children/progeny) & D10 Dasamsa (career) ----------------------
# ---------------------------------------------------------------------------
def _odd_sign(sign):
    """Odd rasi (Aries, Gemini, ...) — 0-based even index."""
    return sign % 2 == 0


def saptamsa_sign(lon):
    """D7: 7 parts of 30/7°. Odd signs count from self; even signs from the 7th."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = int((lon % 30) // (30.0 / 7.0))         # 0..6
    start = sign if _odd_sign(sign) else (sign + 6) % 12
    return (start + part) % 12


def dasamsa_sign(lon):
    """D10: 10 parts of 3°. Odd signs count from self; even signs from the 9th."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = int((lon % 30) // 3.0)                  # 0..9
    start = sign if _odd_sign(sign) else (sign + 8) % 12
    return (start + part) % 12


def _varga_chart(chart, fn):
    lagna = fn(chart["lagna"]["lon"])
    planets = {}
    vargottama = []
    for name, det in chart["planets"].items():
        vs = fn(det["lon"])
        planets[name] = {"rasi": vs, "rasi_name": T.RASIS[vs],
                         "house": (vs - lagna) % 12 + 1}
        if vs == det["rasi"]:
            vargottama.append(name)
    return {"lagna": lagna, "lagna_name": T.RASIS[lagna],
            "planets": planets, "vargottama": vargottama}


def saptamsa_chart(chart):
    return _varga_chart(chart, saptamsa_sign)


def dasamsa_chart(chart):
    return _varga_chart(chart, dasamsa_sign)


def hora_sign(lon):
    """D2 (wealth): 2 halves of 15°. Odd signs -> 1st half Sun(Leo)/2nd Moon(Cancer);
    even signs reversed. Returns 4 (Leo, Sun's hora) or 3 (Cancer, Moon's hora)."""
    lon = lon % 360.0
    sign = int(lon // 30)
    first_half = (lon % 30) < 15
    odd = sign % 2 == 0            # odd rasi (Aries, Gemini, ...) = 0-based even index
    if odd:
        return 4 if first_half else 3
    return 3 if first_half else 4


def hora_chart(chart):
    """Return each planet's hora (Sun/Leo or Moon/Cancer) + counts, for wealth reading."""
    planets = {}
    sun_c = moon_c = 0
    for name, det in chart["planets"].items():
        hs = hora_sign(det["lon"])
        planets[name] = {"hora": "Sun" if hs == 4 else "Moon", "rasi_name": T.RASIS[hs]}
        if hs == 4:
            sun_c += 1
        else:
            moon_c += 1
    return {"planets": planets, "sun_hora_count": sun_c, "moon_hora_count": moon_c}


def drekkana_sign(lon):
    """D3 (siblings/courage): 3 parts of 10°. 1st=self, 2nd=5th, 3rd=9th."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = int((lon % 30) // 10.0)                 # 0..2
    return (sign + [0, 4, 8][part]) % 12


def dwadasamsa_sign(lon):
    """D12 (parents/ancestry): 12 parts of 2.5°, counted forward from the sign."""
    lon = lon % 360.0
    sign = int(lon // 30)
    part = int((lon % 30) // 2.5)                  # 0..11
    return (sign + part) % 12


def drekkana_chart(chart):
    return _varga_chart(chart, drekkana_sign)


def dwadasamsa_chart(chart):
    return _varga_chart(chart, dwadasamsa_sign)


# ---------------------------------------------------------------------------
# Vimshottari dasha ----------------------------------------------------------
# ---------------------------------------------------------------------------
def vimshottari(moon_lon, birth_jd):
    """Return list of mahadashas as (lord, start_jd, end_jd) and the balance."""
    nak = int((moon_lon % 360) // NAK_SPAN)
    frac_elapsed = ((moon_lon % NAK_SPAN) / NAK_SPAN)
    start_lord_idx = nak % 9
    lord = T.DASHA_LORDS[start_lord_idx]
    full_years = T.DASHA_YEARS[lord]
    balance_years = full_years * (1 - frac_elapsed)

    seq = []
    cur_jd = birth_jd - (full_years - balance_years) * 365.25  # notional dasha start
    idx = start_lord_idx
    for _ in range(9):
        ld = T.DASHA_LORDS[idx % 9]
        yrs = T.DASHA_YEARS[ld]
        end_jd = cur_jd + yrs * 365.25
        seq.append((ld, cur_jd, end_jd))
        cur_jd = end_jd
        idx += 1
    return seq, balance_years, lord


def jd_to_ymd(jd):
    y, m, d, _ = swe.revjul(jd, swe.GREG_CAL)
    return y, m, d


def current_dasha(seq, now_jd):
    for lord, s, e in seq:
        if s <= now_jd < e:
            return lord, s, e
    return None


_DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]


def antardasha_seq(maha_lord, maha_start_jd):
    """Antardasha (bhukti) periods within a mahadasha: [(lord, start_jd, end_jd)]."""
    maha_years = T.DASHA_YEARS[maha_lord]
    idx = _DASHA_ORDER.index(maha_lord)
    out = []
    cur = maha_start_jd
    for k in range(9):
        ad = _DASHA_ORDER[(idx + k) % 9]
        length = maha_years * T.DASHA_YEARS[ad] / 120.0
        end = cur + length * 365.25
        out.append((ad, cur, end))
        cur = end
    return out
