"""Zonen-Preisschätzung und 'unter Durchschnitt'-Flagging.

Basiert auf den Marktdaten aus dem Handoff (Stand 06/2026):
- Hinterland (Grecìa Salentina, Menhir-Zone, Casarano/Ruffano): 580-750 EUR/m^2
- Lecce Stadt: 1500-2000 EUR/m^2
- Küste (Otranto, Gallipoli, Porto Cesareo): 1800-4500 EUR/m^2
- Faustregel: 10km Distanz zum Meer ~= halber Preis

Lecce Stadt ist ein Sonderfall (teuer trotz Lage im Hinterland) und wird
deshalb separat behandelt; alle anderen Orte folgen der Distanz-Faustregel
mit dem Hinterland-Mittelwert als Untergrenze.
"""

from .geo import normalize_place

COASTAL_BASELINE_PRICE_SQM = 3150.0   # Mittelwert 1800-4500
HINTERLAND_FLOOR_PRICE_SQM = 665.0    # Mittelwert 580-750
LECCE_CITY_PRICE_SQM = 1750.0         # Mittelwert 1500-2000
DISTANCE_HALVING_KM = 10.0            # Faustregel: 10km -> halber Preis


def expected_price_per_sqm(location, distance_km):
    """Erwarteter EUR/m^2-Wert für einen Ort, basierend auf der Faustregel."""
    if normalize_place(location) == "lecce":
        return LECCE_CITY_PRICE_SQM
    if distance_km is None:
        return None
    estimated = COASTAL_BASELINE_PRICE_SQM * (0.5 ** (distance_km / DISTANCE_HALVING_KM))
    return max(estimated, HINTERLAND_FLOOR_PRICE_SQM)


def evaluate_deal(price_per_sqm, expected_price_per_sqm_value, threshold):
    """Liefert (Abweichung in %, ob >threshold unter Durchschnitt geflaggt)."""
    if not price_per_sqm or not expected_price_per_sqm_value:
        return None, False
    pct_diff = (price_per_sqm - expected_price_per_sqm_value) / expected_price_per_sqm_value
    flagged = pct_diff <= -threshold
    return pct_diff * 100, flagged
