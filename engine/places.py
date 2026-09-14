"""Offline place -> (latitude, longitude, timezone-offset-hours) lookup.

Covers major Indian cities (IST = +5.5) plus a few common non-Indian cities.
If a place is not found, pass coordinates explicitly to the profile builder:
    --lat 13.08 --lon 80.27 --tz 5.5
"""

# name -> (lat, lon, tz_offset_hours)
CITIES = {
    # Tamil Nadu
    "chennai": (13.0827, 80.2707, 5.5),
    "madras": (13.0827, 80.2707, 5.5),
    "coimbatore": (11.0168, 76.9558, 5.5),
    "madurai": (9.9252, 78.1198, 5.5),
    "tiruchirappalli": (10.7905, 78.7047, 5.5),
    "trichy": (10.7905, 78.7047, 5.5),
    "salem": (11.6643, 78.1460, 5.5),
    "tirunelveli": (8.7139, 77.7567, 5.5),
    "erode": (11.3410, 77.7172, 5.5),
    "vellore": (12.9165, 79.1325, 5.5),
    "thanjavur": (10.7870, 79.1378, 5.5),
    "tanjore": (10.7870, 79.1378, 5.5),
    "kumbakonam": (10.9617, 79.3881, 5.5),
    "kanchipuram": (12.8342, 79.7036, 5.5),
    "tuticorin": (8.7642, 78.1348, 5.5),
    "dindigul": (10.3624, 77.9695, 5.5),
    "nagercoil": (8.1780, 77.4287, 5.5),
    "karur": (10.9601, 78.0766, 5.5),
    "cuddalore": (11.7480, 79.7714, 5.5),
    "sivakasi": (9.4533, 77.7970, 5.5),
    # Other South
    "bengaluru": (12.9716, 77.5946, 5.5),
    "bangalore": (12.9716, 77.5946, 5.5),
    "mysore": (12.2958, 76.6394, 5.5),
    "hyderabad": (17.3850, 78.4867, 5.5),
    "secunderabad": (17.4399, 78.4983, 5.5),
    "vijayawada": (16.5062, 80.6480, 5.5),
    "visakhapatnam": (17.6868, 83.2185, 5.5),
    "tirupati": (13.6288, 79.4192, 5.5),
    "kochi": (9.9312, 76.2673, 5.5),
    "cochin": (9.9312, 76.2673, 5.5),
    "thiruvananthapuram": (8.5241, 76.9366, 5.5),
    "trivandrum": (8.5241, 76.9366, 5.5),
    "kozhikode": (11.2588, 75.7804, 5.5),
    "calicut": (11.2588, 75.7804, 5.5),
    "thrissur": (10.5276, 76.2144, 5.5),
    "mangalore": (12.9141, 74.8560, 5.5),
    # West / North / East
    "mumbai": (19.0760, 72.8777, 5.5),
    "bombay": (19.0760, 72.8777, 5.5),
    "pune": (18.5204, 73.8567, 5.5),
    "nagpur": (21.1458, 79.0882, 5.5),
    "nashik": (19.9975, 73.7898, 5.5),
    "ahmedabad": (23.0225, 72.5714, 5.5),
    "surat": (21.1702, 72.8311, 5.5),
    "vadodara": (22.3072, 73.1812, 5.5),
    "rajkot": (22.3039, 70.8022, 5.5),
    "delhi": (28.7041, 77.1025, 5.5),
    "new delhi": (28.6139, 77.2090, 5.5),
    "gurgaon": (28.4595, 77.0266, 5.5),
    "noida": (28.5355, 77.3910, 5.5),
    "jaipur": (26.9124, 75.7873, 5.5),
    "lucknow": (26.8467, 80.9462, 5.5),
    "kanpur": (26.4499, 80.3319, 5.5),
    "chandigarh": (30.7333, 76.7794, 5.5),
    "amritsar": (31.6340, 74.8723, 5.5),
    "ludhiana": (30.9010, 75.8573, 5.5),
    "bhopal": (23.2599, 77.4126, 5.5),
    "indore": (22.7196, 75.8577, 5.5),
    "patna": (25.5941, 85.1376, 5.5),
    "kolkata": (22.5726, 88.3639, 5.5),
    "calcutta": (22.5726, 88.3639, 5.5),
    "guwahati": (26.1445, 91.7362, 5.5),
    "bhubaneswar": (20.2961, 85.8245, 5.5),
    "ranchi": (23.3441, 85.3096, 5.5),
    "raipur": (21.2514, 81.6296, 5.5),
    "dehradun": (30.3165, 78.0322, 5.5),
    "varanasi": (25.3176, 82.9739, 5.5),
    # A few common international
    "colombo": (6.9271, 79.8612, 5.5),
    "singapore": (1.3521, 103.8198, 8.0),
    "dubai": (25.2048, 55.2708, 4.0),
    "abu dhabi": (24.4539, 54.3773, 4.0),
    "london": (51.5074, -0.1278, 0.0),
    "new york": (40.7128, -74.0060, -5.0),
    "san francisco": (37.7749, -122.4194, -8.0),
    "toronto": (43.6532, -79.3832, -5.0),
    "sydney": (-33.8688, 151.2093, 10.0),
    "kuala lumpur": (3.1390, 101.6869, 8.0),
}


def lookup(place):
    """Return (lat, lon, tz) for a place string, or None if not found."""
    if not place:
        return None
    key = place.strip().lower()
    if key in CITIES:
        return CITIES[key]
    # try first token before a comma (e.g. "Madurai, Tamil Nadu")
    first = key.split(",")[0].strip()
    if first in CITIES:
        return CITIES[first]
    # partial contains match
    for name, coords in CITIES.items():
        if name in key or key in name:
            return coords
    return None
