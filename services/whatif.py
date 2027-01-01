"""Counterfactual 'What If?' chart comparison service.

Computes Real Chart vs. Alternate Chart (shifted birth time, birth date, or
birthplace) and produces a crisp human-readable diff of everything that flipped.
"""
import datetime
from typing import Any, Dict, List, Optional

import factsheet as FS
from services.claims import build_claims
from services.places_ext import resolve_place


def build_what_if_diff(
    name: str,
    gender: str,
    dob: str,
    time_str: str,
    place: Optional[str],
    lat: Optional[float],
    lon: Optional[float],
    tz: Optional[float],
    time_delta_minutes: int = 0,
    date_delta_days: int = 0,
    alt_place: Optional[str] = None,
    alt_lat: Optional[float] = None,
    alt_lon: Optional[float] = None,
    alt_tz: Optional[float] = None,
) -> Dict[str, Any]:
    r_lat, r_lon, r_tz, r_label, r_country = resolve_place(place, lat, lon, tz)
    real_fs = FS.build_factsheet(name or "You", gender, dob, time_str, r_lat, r_lon, r_tz, r_label)
    real_claims = build_claims(real_fs)

    base_dt = datetime.datetime.strptime(f"{dob} {time_str}", "%Y-%m-%d %H:%M")
    alt_dt = base_dt + datetime.timedelta(days=date_delta_days, minutes=time_delta_minutes)
    alt_dob = alt_dt.strftime("%Y-%m-%d")
    alt_time = alt_dt.strftime("%H:%M")

    if alt_place or (alt_lat is not None and alt_lon is not None):
        a_lat, a_lon, a_tz, a_label, a_country = resolve_place(alt_place, alt_lat, alt_lon, alt_tz)
    else:
        a_lat, a_lon, a_tz, a_label, a_country = r_lat, r_lon, r_tz, r_label, r_country

    alt_fs = FS.build_factsheet(
        f"{name or 'You'} (Alternate)", gender, alt_dob, alt_time, a_lat, a_lon, a_tz, a_label
    )
    alt_claims = build_claims(alt_fs)

    # Headline flips
    flips: List[Dict[str, Any]] = []

    def _chk(key: str, label: str, before: Any, after: Any, impact: str):
        changed = before != after
        flips.append({
            "key": key,
            "label": label,
            "before": before,
            "after": after,
            "changed": changed,
            "impact": impact,
        })

    _chk(
        "lagna",
        "Lagna (Ascendant)",
        real_fs["summary"]["lagna"],
        alt_fs["summary"]["lagna"],
        "Rotates all 12 houses — reshapes career, marriage & settlement readings",
    )
    _chk(
        "d9_lagna",
        "Navamsa (D9) Lagna",
        real_fs["d9_navamsa"]["lagna_name"],
        alt_fs["d9_navamsa"]["lagna_name"],
        "Ultra time-sensitive (~13 min per sign) — shifts marriage/dharma nuance",
    )
    _chk(
        "moon_rasi",
        "Moon Sign (Janma Rasi)",
        real_fs["summary"]["janma_rasi"],
        alt_fs["summary"]["janma_rasi"],
        "Changes emotional baseline and Porutham / Ashtakoota matching",
    )
    _chk(
        "nakshatra",
        "Birth Star (Nakshatra)",
        f"{real_fs['summary']['nakshatra']} (Pada {real_fs['summary']['pada']})",
        f"{alt_fs['summary']['nakshatra']} (Pada {alt_fs['summary']['pada']})",
        "Changes starting Vimshottari Mahadasha timeline",
    )
    _chk(
        "current_dasha",
        "Current Mahadasha",
        real_fs["summary"]["current_mahadasha"] or "—",
        alt_fs["summary"]["current_mahadasha"] or "—",
        "Shifts the dominant life chapter you are supposedly living right now",
    )
    _chk(
        "mangal_dosha",
        "Effective Mangal Dosha",
        "Yes" if real_fs["summary"]["mangal_dosha_effective"] else "No / Cancelled",
        "Yes" if alt_fs["summary"]["mangal_dosha_effective"] else "No / Cancelled",
        "Directly changes traditional matchmaking eligibility",
    )

    # Yogas diff
    real_yogas = {y["name"]: y for y in real_fs.get("yogas", [])}
    alt_yogas = {y["name"]: y for y in alt_fs.get("yogas", [])}
    yogas_gained = [alt_yogas[k] for k in alt_yogas if k not in real_yogas]
    yogas_lost = [real_yogas[k] for k in real_yogas if k not in alt_yogas]
    yogas_kept = [real_yogas[k] for k in real_yogas if k in alt_yogas]

    # Claims diff
    real_cmap = {c["id"]: c for c in real_claims}
    alt_cmap = {c["id"]: c for c in alt_claims}
    claims_gained = [alt_cmap[k] for k in alt_cmap if k not in real_cmap]
    claims_lost = [real_cmap[k] for k in real_cmap if k not in alt_cmap]
    claims_kept = [real_cmap[k] for k in real_cmap if k in alt_cmap]

    # Describe shift cleanly
    shift_parts = []
    if date_delta_days:
        sign = "+" if date_delta_days > 0 else ""
        shift_parts.append(f"{sign}{date_delta_days} day(s)")
    if time_delta_minutes:
        sign = "+" if time_delta_minutes > 0 else "-"
        abs_m = abs(time_delta_minutes)
        hrs, mins = divmod(abs_m, 60)
        t_str = f"{hrs}h {mins}m" if hrs and mins else (f"{hrs}h" if hrs else f"{mins}m")
        shift_parts.append(f"{sign}{t_str}")
    if a_label != r_label:
        shift_parts.append(f"born in {a_label} instead of {r_label}")
    shift_desc = ", ".join(shift_parts) if shift_parts else "No shift applied yet"

    shift_type = (
        "combined"
        if sum([bool(time_delta_minutes), bool(date_delta_days), a_label != r_label]) > 1
        else ("time" if time_delta_minutes else ("date" if date_delta_days else ("place" if a_label != r_label else "none")))
    )

    return {
        "shift": {
            "description": shift_desc,
            "type": shift_type,
            "time_delta_minutes": time_delta_minutes,
            "date_delta_days": date_delta_days,
            "real_dob": dob,
            "real_time": time_str,
            "real_place": r_label,
            "alt_dob": alt_dob,
            "alt_time": alt_time,
            "alt_place": a_label,
        },
        "flips": flips,
        "lagna_changed": real_fs["summary"]["lagna"] != alt_fs["summary"]["lagna"],
        "yogas": {
            "gained": yogas_gained,
            "lost": yogas_lost,
            "kept": yogas_kept,
        },
        "claims": {
            "gained": claims_gained,
            "lost": claims_lost,
            "kept_count": len(claims_kept),
        },
        "real_chart": {
            "summary": real_fs["summary"],
            "d1": real_fs["d1"],
            "d9_navamsa": real_fs["d9_navamsa"],
        },
        "alt_chart": {
            "summary": alt_fs["summary"],
            "d1": alt_fs["d1"],
            "d9_navamsa": alt_fs["d9_navamsa"],
        },
    }
