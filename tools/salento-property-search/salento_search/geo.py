"""Geo-Hilfsfunktionen: Distanz-zum-Meer-Schätzung für Provincia di Lecce.

Strategie:
1. Bekannte Comuni/Frazioni -> feste Koordinaten (COMUNE_COORDS).
2. Unbekannte Orte -> optional Nominatim (OpenStreetMap) geocodieren,
   Ergebnis in einer lokalen JSON-Cache-Datei persistieren.
3. Distanz zum Meer = minimale Haversine-Distanz zu einer Reihe von
   Referenzpunkten entlang der Salento-Küstenlinie (Adria + Ionisches Meer).
"""

import json
import math
import os
import re
import time
import unicodedata

import requests

EARTH_RADIUS_KM = 6371.0

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def haversine_km(lat1, lon1, lat2, lon2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


# Referenzpunkte entlang der Küste des Salento (Adria-Seite + Ionisches Meer),
# grob im Uhrzeigersinn. Genug Dichte für eine brauchbare Näherung per
# Minimal-Distanz, ohne eine vollständige Küstenlinie zu benötigen.
COASTAL_POINTS = [
    ("San Foca", 40.3722, 18.4256),
    ("Torre dell'Orso", 40.3186, 18.4178),
    ("Sant'Andrea / Melendugno", 40.2978, 18.4256),
    ("Otranto", 40.1459, 18.4901),
    ("Porto Badisco", 40.1067, 18.4694),
    ("Santa Cesarea Terme", 40.0333, 18.4642),
    ("Castro Marina", 40.0086, 18.4314),
    ("Marina di Andrano", 39.9989, 18.4319),
    ("Marittima / Castiglione", 39.9847, 18.4178),
    ("Marina di Novaglie", 39.9486, 18.3878),
    ("Santa Maria di Leuca", 39.7972, 18.3406),
    ("Punta Ristola", 39.7967, 18.3294),
    ("Torre Pali", 39.8631, 18.2389),
    ("Pescoluse / Torre Vado", 39.8497, 18.2453),
    ("Lido Marini", 39.8964, 18.1739),
    ("Torre San Giovanni", 39.8908, 18.1700),
    ("Gallipoli", 40.0559, 17.9919),
    ("Sant'Isidoro", 40.2353, 17.9367),
    ("Porto Cesareo", 40.2589, 17.8956),
    ("Punta Prosciutto", 40.2853, 17.8669),
]


def distance_to_sea_km(lat, lon):
    return min(haversine_km(lat, lon, clat, clon) for _, clat, clon in COASTAL_POINTS)


# Bekannte Comuni/Frazioni in der Provincia di Lecce (Schwerpunkt Salento).
# Schlüssel = normalisierter Name (siehe normalize_place). Unbekannte Orte
# fallen auf Nominatim zurück (sofern aktiviert).
COMUNE_COORDS = {
    "lecce": (40.3515, 18.1750),
    "casarano": (40.0042, 18.1667),
    "ruffano": (39.9333, 18.2500),
    "galatina": (40.1761, 18.1733),
    "galatone": (40.1442, 18.0664),
    "nardo": (40.1813, 17.9789),
    "copertino": (40.2667, 18.0500),
    "gallipoli": (40.0559, 17.9919),
    "otranto": (40.1459, 18.4901),
    "porto cesareo": (40.2589, 17.8956),
    "santa cesarea terme": (40.0333, 18.4500),
    "castro": (40.0119, 18.4225),
    "melendugno": (40.3372, 18.3219),
    "vernole": (40.3231, 18.3119),
    "squinzano": (40.4406, 18.0306),
    "trepuzzi": (40.4014, 18.0664),
    "surbo": (40.3936, 18.1486),
    "san cesario di lecce": (40.3217, 18.1492),
    "lequile": (40.2972, 18.1772),
    "cavallino": (40.3214, 18.2017),
    "san donato di lecce": (40.2528, 18.1639),
    "carmiano": (40.3306, 18.0844),
    "salice salentino": (40.3953, 17.9744),
    "veglie": (40.3556, 17.9069),
    "leverano": (40.2706, 17.9842),
    "arnesano": (40.3097, 18.1242),
    "monteroni di lecce": (40.2942, 18.1364),
    "lizzanello": (40.3025, 18.2156),
    "calimera": (40.3267, 18.2606),
    "martignano": (40.2742, 18.2233),
    "sternatia": (40.2719, 18.2900),
    "zollino": (40.2486, 18.2783),
    "soleto": (40.2403, 18.2161),
    "sogliano cavour": (40.2244, 18.2206),
    "cutrofiano": (40.1900, 18.1900),
    "aradeo": (40.1364, 18.1206),
    "neviano": (40.1336, 18.1719),
    "secli": (40.1456, 18.1444),
    "sannicola": (40.1078, 18.0322),
    "alezio": (40.0844, 18.0306),
    "tuglie": (40.1042, 18.0594),
    "taviano": (39.9947, 18.0667),
    "racale": (39.9603, 18.0883),
    "melissano": (39.9694, 18.0386),
    "matino": (40.0258, 18.0958),
    "parabita": (40.0497, 18.1322),
    "collepasso": (40.1228, 18.1894),
    "maglie": (40.1117, 18.1656),
    "alliste": (39.9744, 18.0319),
    "ugento": (39.9322, 18.1592),
    "supersano": (39.9981, 18.2272),
    "nociglia": (40.0394, 18.2917),
    "surano": (40.0531, 18.3144),
    "giuggianello": (40.0686, 18.3289),
    "botrugno": (40.0631, 18.2611),
    "san cassiano": (40.0394, 18.2569),
    "muro leccese": (40.0758, 18.3192),
    "sanarica": (40.0931, 18.3328),
    "minervino di lecce": (40.1422, 18.4150),
    "andrano": (40.0667, 18.4189),
    "diso": (40.0900, 18.4225),
    "ortelle": (40.0822, 18.3964),
    "tricase": (39.9314, 18.3589),
    "tiggiano": (39.9389, 18.3517),
    "specchia": (39.9686, 18.2742),
    "alessano": (39.8856, 18.3306),
    "montesano salentino": (39.9669, 18.3175),
    "miggiano": (39.9925, 18.3019),
    "corsano": (39.9119, 18.3717),
    "castrignano del capo": (39.8483, 18.3261),
    "salve": (39.9039, 18.2742),
    "morciano di leuca": (39.9006, 18.2814),
    "patu": (39.8636, 18.3092),
    "gagliano del capo": (39.8625, 18.3683),
    "santa maria di leuca": (39.7972, 18.3406),
    "acquarica del capo": (39.9469, 18.2208),
    "presicce": (39.8989, 18.2611),
    "torre dell'orso": (40.3186, 18.4178),
    "san foca": (40.3722, 18.4256),
    "torre san giovanni": (39.8908, 18.1700),
    "torre pali": (39.8631, 18.2389),
    "pescoluse": (39.8497, 18.2453),
    "lido marini": (39.8964, 18.1739),
}


def normalize_place(name):
    if not name:
        return ""
    # Klammer-Zusätze wie "(LE)" entfernen, Akzente normalisieren, lowercase.
    name = re.sub(r"\(.*?\)", "", name)
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    return name.strip().lower()


def _load_cache(cache_path):
    if cache_path and os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_cache(cache_path, cache):
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def _geocode_nominatim(name, contact_email, delay):
    headers = {
        "User-Agent": f"salento-property-search/1.0 ({contact_email or 'no-contact-provided'})"
    }
    params = {"q": f"{name}, Provincia di Lecce, Italia", "format": "json", "limit": 1}
    try:
        resp = requests.get(NOMINATIM_URL, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        results = resp.json()
    except (requests.RequestException, ValueError):
        results = []
    # Nominatim Usage Policy: max. 1 Request/Sekunde.
    time.sleep(delay)
    if not results:
        return None
    return float(results[0]["lat"]), float(results[0]["lon"])


def lookup_comune_coords(name, cache_path=None, enable_nominatim=False, contact_email="", delay=1.1):
    """Koordinaten für einen Ort ermitteln (bekannte Liste -> Cache -> Nominatim)."""
    key = normalize_place(name)
    if not key:
        return None
    if key in COMUNE_COORDS:
        return COMUNE_COORDS[key]

    cache = _load_cache(cache_path) if cache_path else {}
    if key in cache:
        return tuple(cache[key]) if cache[key] else None

    if not enable_nominatim:
        return None

    coords = _geocode_nominatim(name, contact_email, delay)
    if cache_path:
        cache[key] = list(coords) if coords else None
        _save_cache(cache_path, cache)
    return coords
