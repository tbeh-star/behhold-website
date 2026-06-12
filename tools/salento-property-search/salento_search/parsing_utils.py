"""Gemeinsame, bewusst robuste Parsing-Helfer für beide Portale.

Immobiliare.it und Idealista.it ändern ihre CSS-Klassennamen regelmäßig,
aber die URL-Muster für Anzeigen-Detailseiten (z.B. /annunci/12345/ bzw.
/immobile/12345/) sind seit Jahren stabil. Strategie deshalb:

1. Alle Links auf Detailseiten im Suchergebnis finden.
2. Vom Link aus im DOM nach oben laufen, bis ein Container-Element sowohl
   einen Preis (€) als auch eine Fläche (m²/mq) enthält -> das ist die Karte.
3. Preis/Fläche/Zimmer/Zustand per Regex aus dem reinen Text der Karte lesen.
4. Den Ort über einen Abgleich gegen die bekannten Comuni (geo.COMUNE_COORDS)
   in Titel/Kartentext finden.

Falls eine Suchseite 0 Treffer liefert, liegt das meist an geänderten
URL-Mustern -> --save-html nutzen und PARSING anpassen.
"""

import re
import urllib.parse

from .geo import COMUNE_COORDS

PRICE_RE = re.compile(r"€\s*([\d.,]{2,12})")
SURFACE_RE = re.compile(r"(\d{2,4})\s*(?:m²|mq|m2)\b", re.IGNORECASE)
ROOMS_RE = re.compile(r"(\d+)\s*(?:locali|vani|camere|stanze)", re.IGNORECASE)

# (Regex auf den Kartentext, italienisches Schlüsselwort, Anzeige-Flag)
CONDITION_PATTERNS = [
    (re.compile(r"nuov[oa]\b|nuova costruzione|in costruzione", re.IGNORECASE), "nuovo/in costruzione", "neuwertig/Neubau"),
    (re.compile(r"ottim[oe] stat|ottime condizioni", re.IGNORECASE), "ottimo stato", "sehr gut"),
    (re.compile(r"buon[oe] stat|buone condizioni", re.IGNORECASE), "buono stato", "gut"),
    (re.compile(r"da ristrutturare|da rinnovare", re.IGNORECASE), "da ristrutturare", "renovierungsbeduerftig"),
    (re.compile(r"rustico|rudere|da demolire|grezzo", re.IGNORECASE), "rustico/rudere", "Rohbau/Ruine"),
]

PROPERTY_TYPE_PATTERNS = {
    "masseria": re.compile(r"masseria", re.IGNORECASE),
    "trullo": re.compile(r"trullo", re.IGNORECASE),
    "villa": re.compile(r"\bvilla\b|villetta", re.IGNORECASE),
    "rustico": re.compile(r"\brustico\b|casale", re.IGNORECASE),
    "casa indipendente": re.compile(r"casa indipendente|indipendente", re.IGNORECASE),
}

_NORMALIZED_COMUNI = sorted(COMUNE_COORDS.keys(), key=len, reverse=True)


def extract_price(text):
    match = PRICE_RE.search(text)
    if not match:
        return None
    raw = match.group(1).replace(".", "").replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def extract_surface(text):
    match = SURFACE_RE.search(text)
    if not match:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def extract_rooms(text):
    match = ROOMS_RE.search(text)
    return match.group(1) if match else None


def extract_condition(text):
    for pattern, raw_label, flag in CONDITION_PATTERNS:
        if pattern.search(text):
            return raw_label, flag
    return "", "unbekannt"


def extract_property_type(text):
    for type_name, pattern in PROPERTY_TYPE_PATTERNS.items():
        if pattern.search(text):
            return type_name
    return ""


def extract_location(title, text):
    """Bekannten Comune-Namen in Titel/Kartentext suchen.

    Vergleich erfolgt case-insensitive gegen die normalisierten Namen aus
    geo.COMUNE_COORDS (längste Namen zuerst, damit z.B. 'Santa Maria di
    Leuca' vor 'Maria' greift).
    """
    haystack = f"{title} {text}".lower()
    for normalized in _NORMALIZED_COMUNI:
        if normalized in haystack:
            return normalized.title()
    # Fallback: erster Teil des Titels vor einem Komma (oft "Typ in Ort").
    if "," in title:
        return title.split(",")[-1].strip()
    return title.strip()[:60]


def find_listing_card(anchor, max_levels=6, min_text_len=20):
    """Vom Link-Tag im DOM nach oben laufen, bis ein 'Karten'-Element gefunden ist.

    Eine Karte enthält sowohl ein '€' (Preis) als auch 'm²'/'mq' (Fläche).
    Wird keine solche Karte gefunden, wird das ursprüngliche Element-Eltern
    mit der längsten Textmenge innerhalb max_levels zurückgegeben.
    """
    node = anchor
    best = anchor
    for _ in range(max_levels):
        if node.parent is None:
            break
        node = node.parent
        text = node.get_text(" ", strip=True)
        if len(text) > len(best.get_text(" ", strip=True)):
            best = node
        if "€" in text and re.search(r"m²|mq|m2", text, re.IGNORECASE):
            return node
    return best


def absolute_url(base_url, href):
    return urllib.parse.urljoin(base_url, href)
