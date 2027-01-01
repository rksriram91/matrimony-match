"""Extended offline city directory + resolver wrapping engine/places.py."""
from typing import Dict, List, Optional, Tuple
import places as engine_places

# Extra global & regional cities (name_lower -> (display_name, country, lat, lon, tz))
GLOBAL_CITIES: Dict[str, Tuple[str, str, float, float, float]] = {
    "chennai": ("Chennai", "India", 13.0827, 80.2707, 5.5),
    "bengaluru": ("Bengaluru", "India", 12.9716, 77.5946, 5.5),
    "mumbai": ("Mumbai", "India", 19.0760, 72.8777, 5.5),
    "new delhi": ("New Delhi", "India", 28.6139, 77.2090, 5.5),
    "hyderabad": ("Hyderabad", "India", 17.3850, 78.4867, 5.5),
    "madurai": ("Madurai", "India", 9.9252, 78.1198, 5.5),
    "coimbatore": ("Coimbatore", "India", 11.0168, 76.9558, 5.5),
    "kochi": ("Kochi", "India", 9.9312, 76.2673, 5.5),
    "kolkata": ("Kolkata", "India", 22.5726, 88.3639, 5.5),
    "pune": ("Pune", "India", 18.5204, 73.8567, 5.5),
    "ahmedabad": ("Ahmedabad", "India", 23.0225, 72.5714, 5.5),
    "jaipur": ("Jaipur", "India", 26.9124, 75.7873, 5.5),
    "tiruchirappalli": ("Tiruchirappalli", "India", 10.7905, 78.7047, 5.5),
    "salem": ("Salem", "India", 11.6643, 78.1460, 5.5),
    "thiruvananthapuram": ("Thiruvananthapuram", "India", 8.5241, 76.9366, 5.5),
    "mysore": ("Mysuru", "India", 12.2958, 76.6394, 5.5),
    "london": ("London", "United Kingdom", 51.5074, -0.1278, 0.0),
    "new york": ("New York", "United States", 40.7128, -74.0060, -5.0),
    "san francisco": ("San Francisco", "United States", 37.7749, -122.4194, -8.0),
    "los angeles": ("Los Angeles", "United States", 34.0522, -118.2437, -8.0),
    "chicago": ("Chicago", "United States", 41.8781, -87.6298, -6.0),
    "seattle": ("Seattle", "United States", 47.6062, -122.3321, -8.0),
    "austin": ("Austin", "United States", 30.2672, -97.7431, -6.0),
    "boston": ("Boston", "United States", 42.3601, -71.0589, -5.0),
    "toronto": ("Toronto", "Canada", 43.6532, -79.3832, -5.0),
    "vancouver": ("Vancouver", "Canada", 49.2827, -123.1207, -8.0),
    "singapore": ("Singapore", "Singapore", 1.3521, 103.8198, 8.0),
    "dubai": ("Dubai", "UAE", 25.2048, 55.2708, 4.0),
    "abu dhabi": ("Abu Dhabi", "UAE", 24.4539, 54.3773, 4.0),
    "doha": ("Doha", "Qatar", 25.2854, 51.5310, 3.0),
    "tokyo": ("Tokyo", "Japan", 35.6762, 139.6503, 9.0),
    "seoul": ("Seoul", "South Korea", 37.5665, 126.9780, 9.0),
    "hong kong": ("Hong Kong", "China", 22.3193, 114.1694, 8.0),
    "sydney": ("Sydney", "Australia", -33.8688, 151.2093, 10.0),
    "melbourne": ("Melbourne", "Australia", -37.8136, 144.9631, 10.0),
    "auckland": ("Auckland", "New Zealand", -36.8509, 174.7645, 12.0),
    "paris": ("Paris", "France", 48.8566, 2.3522, 1.0),
    "berlin": ("Berlin", "Germany", 52.5200, 13.4050, 1.0),
    "frankfurt": ("Frankfurt", "Germany", 50.1109, 8.6821, 1.0),
    "amsterdam": ("Amsterdam", "Netherlands", 52.3676, 4.9041, 1.0),
    "zurich": ("Zurich", "Switzerland", 47.3769, 8.5417, 1.0),
    "dublin": ("Dublin", "Ireland", 53.3498, -6.2603, 0.0),
    "kuala lumpur": ("Kuala Lumpur", "Malaysia", 3.1390, 101.6869, 8.0),
    "bangkok": ("Bangkok", "Thailand", 13.7563, 100.5018, 7.0),
    "colombo": ("Colombo", "Sri Lanka", 6.9271, 79.8612, 5.5),
    "kathmandu": ("Kathmandu", "Nepal", 27.7172, 85.3240, 5.75),
    "nairobi": ("Nairobi", "Kenya", -1.2921, 36.8219, 3.0),
    "johannesburg": ("Johannesburg", "South Africa", -26.2041, 28.0473, 2.0),
    "sao paulo": ("São Paulo", "Brazil", -23.5505, -46.6333, -3.0),
    "mexico city": ("Mexico City", "Mexico", 19.4326, -99.1332, -6.0),
}


def _all_entries() -> List[Dict]:
    seen = set()
    entries = []
    for k, (display, country, lat, lon, tz) in GLOBAL_CITIES.items():
        seen.add(k)
        entries.append({
            "key": k,
            "name": display,
            "country": country,
            "label": f"{display}, {country}",
            "lat": lat,
            "lon": lon,
            "tz": tz,
        })
    for k, (lat, lon, tz) in engine_places.CITIES.items():
        if k in seen:
            continue
        seen.add(k)
        country = "India" if tz == 5.5 and k not in ("colombo",) else "International"
        display = k.title()
        entries.append({
            "key": k,
            "name": display,
            "country": country,
            "label": f"{display}, {country}",
            "lat": lat,
            "lon": lon,
            "tz": tz,
        })
    return entries


_CATALOG = _all_entries()


def search_places(query: str = "", limit: int = 15) -> List[Dict]:
    q = (query or "").strip().lower()
    if not q:
        return _CATALOG[:limit]
    starts = [c for c in _CATALOG if c["key"].startswith(q) or c["name"].lower().startswith(q)]
    contains = [
        c for c in _CATALOG
        if c not in starts and (q in c["key"] or q in c["label"].lower())
    ]
    return (starts + contains)[:limit]


def resolve_place(
    place: Optional[str],
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    tz: Optional[float] = None,
) -> Tuple[float, float, float, str, str]:
    """Return (lat, lon, tz, display_label, country_region)."""
    if lat is not None and lon is not None:
        tz_val = 5.5 if tz is None else float(tz)
        label = (place or f"{lat:.2f}, {lon:.2f}").strip()
        return float(lat), float(lon), tz_val, label, "Custom"

    if place:
        key = place.split(",")[0].strip().lower()
        if key in GLOBAL_CITIES:
            display, country, la, lo, t = GLOBAL_CITIES[key]
            return la, lo, (float(tz) if tz is not None else t), f"{display}, {country}", country
        found = engine_places.lookup(key)
        if found:
            la, lo, t = found
            country = "India" if t == 5.5 and key != "colombo" else "International"
            return la, lo, (float(tz) if tz is not None else t), f"{key.title()}, {country}", country
        # Fuzzy prefix match
        matches = search_places(key, limit=1)
        if matches:
            m = matches[0]
            return m["lat"], m["lon"], (float(tz) if tz is not None else m["tz"]), m["label"], m["country"]

    # Default fallback: Chennai
    return 13.0827, 80.2707, 5.5, "Chennai, India", "India"
