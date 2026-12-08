import math
import re
import logging
from typing import Tuple, Optional

logger = logging.getLogger(__name__)

# Earth's average radius in kilometers
EARTH_RADIUS_KM = 6371.0

# Known city coordinates for fast, reliable, offline-first geocoding
KNOWN_CITY_COORDINATES: dict[str, Tuple[float, float]] = {
    # Bengaluru and surrounding localities
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "whitefield": (12.9698, 77.7499),
    "kadugodi": (12.9982, 77.7610),
    "byadarahalli": (12.9822, 77.4815),
    "koramangala": (12.9352, 77.6245),
    "indiranagar": (12.9784, 77.6408),
    "jayanagar": (12.9308, 77.5838),
    "electronic city": (12.8452, 77.6602),
    "marathahalli": (12.9591, 77.6974),
    "hebbal": (13.0358, 77.5970),
    "yelahanka": (13.1007, 77.5963),
    "mysuru": (12.2958, 76.6394),
    "mysore": (12.2958, 76.6394),
    "mangaluru": (12.9141, 74.8560),
    "mangalore": (12.9141, 74.8560),
    "hubballi": (15.3647, 75.1240),
    "hubli": (15.3647, 75.1240),

    # Major Indian Cities
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "kolkata": (22.5726, 88.3639),
    "pune": (18.5204, 73.8567),
    "ahmedabad": (23.0225, 72.5714),
    "jaipur": (26.9124, 75.7873),
    "surat": (21.1702, 72.8311),
    "lucknow": (26.8467, 80.9462),
    "kanpur": (26.4499, 80.3319),
    "nagpur": (21.1458, 79.0882),
    "indore": (22.7196, 75.8577),
    "thane": (19.2183, 72.9781),
    "bhopal": (23.2599, 77.4126),
    "visakhapatnam": (17.6868, 83.2185),
    "patna": (25.5941, 85.1376),
    "vadodara": (22.3072, 73.1812),
    "ghaziabad": (28.6692, 77.4538),
    "ludhiana": (30.9010, 75.8573),
    "coimbatore": (11.0168, 76.9558),
    "kochi": (9.9312, 76.2673),
    "cochin": (9.9312, 76.2673),
    "thiruvananthapuram": (8.5241, 76.9366),
    "chandigarh": (30.7333, 76.7794),
    "guwahati": (26.1445, 91.7362),
    "bhubaneswar": (20.2961, 85.8245),
    "dehradun": (30.3165, 78.0322),
    "noida": (28.5355, 77.3910),
    "gurugram": (28.4595, 77.0266),
    "gurgaon": (28.4595, 77.0266),
}


CITY_ALIAS_GROUPS: list[tuple[str, ...]] = [
    ("bengaluru", "bangalore"),
    ("mumbai", "bombay"),
    ("chennai", "madras"),
    ("kolkata", "calcutta"),
    ("gurugram", "gurgaon"),
    ("mysuru", "mysore"),
    ("mangaluru", "mangalore"),
    ("hubballi", "hubli"),
    ("kochi", "cochin"),
    ("thiruvananthapuram", "trivandrum"),
    ("new delhi", "delhi"),
]


def get_city_aliases(city: str) -> list[str]:
    """Return normalized city name plus common spelling/legacy aliases."""
    norm = normalize_city_name(city)
    if not norm:
        return []
    aliases = {norm}
    for group in CITY_ALIAS_GROUPS:
        if norm in group:
            aliases.update(group)
    return list(aliases)


def normalize_city_name(name: str) -> str:
    """Normalize city or locality name for matching."""
    if not name:
        return ""
    clean = re.sub(r"[^a-zA-Z\s]", "", name).strip().lower()
    return " ".join(clean.split())


def geocode_location(city: str, locality: Optional[str] = None) -> Optional[Tuple[float, float]]:
    """
    Resolve coordinates for a city and optional locality.
    Uses fast local dictionary first, with locality preference.
    """
    if locality:
        norm_loc = normalize_city_name(locality)
        if norm_loc in KNOWN_CITY_COORDINATES:
            return KNOWN_CITY_COORDINATES[norm_loc]

    if city:
        norm_city = normalize_city_name(city)
        if norm_city in KNOWN_CITY_COORDINATES:
            return KNOWN_CITY_COORDINATES[norm_city]

        # Partial matching against known cities
        for key, coords in KNOWN_CITY_COORDINATES.items():
            if norm_city and (norm_city in key or key in norm_city):
                return coords

    # Try online Nominatim geocoding as dynamic fallback
    if city:
        try:
            import httpx
            query = f"{locality}, {city}" if locality else city
            url = f"https://nominatim.openstreetmap.org/search?q={query}&format=json&limit=1"
            headers = {"User-Agent": "BloodLife-App/1.0 (bloodlife@example.com)"}
            with httpx.Client(timeout=3.0) as client:
                res = client.get(url, headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    if data and len(data) > 0:
                        lat = float(data[0]["lat"])
                        lon = float(data[0]["lon"])
                        return (lat, lon)
        except Exception as exc:
            logger.debug(f"Nominatim geocoding skipped or failed: {exc}")

    return None


def calculate_distance_km(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float
) -> float:
    """
    Calculate the distance between two geographic
    coordinates using the Haversine formula.
    """
    lat1 = math.radians(latitude1)
    lon1 = math.radians(longitude1)

    lat2 = math.radians(latitude2)
    lon2 = math.radians(longitude2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    c = 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )

    distance = EARTH_RADIUS_KM * c
    return round(distance, 2)


def is_within_radius(
    distance_km: float,
    radius_km: float
) -> bool:
    """
    Check whether a donor is within the requested search radius.
    """
    if distance_km < 0 or radius_km <= 0:
        return False

    return distance_km <= radius_km
