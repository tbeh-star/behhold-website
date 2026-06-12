"""Dedupe von Listings über Immobiliare.it und Idealista.it.

Ein Objekt wird als Duplikat behandelt, wenn Ort, Wohnfläche (+/- Toleranz)
und Preis (+/- Toleranz) übereinstimmen. Fehlende Werte zählen NICHT als
Übereinstimmung (lieber ein Duplikat zu wenig zusammenführen als zwei
unterschiedliche Objekte fälschlich verschmelzen).
"""

from .geo import normalize_place

DEFAULT_SURFACE_TOL_SQM = 5
DEFAULT_PRICE_TOL_PCT = 0.05


def _same_location(a, b):
    if not a or not b:
        return False
    return normalize_place(a) == normalize_place(b)


def _within_abs_tol(a, b, tol):
    if a is None or b is None:
        return False
    return abs(a - b) <= tol


def _within_rel_tol(a, b, tol):
    if a is None or b is None:
        return False
    return abs(a - b) / max(a, b) <= tol


def _is_duplicate(a, b, surface_tol, price_tol_pct):
    if not _same_location(a.location, b.location):
        return False
    return _within_abs_tol(a.surface_sqm, b.surface_sqm, surface_tol) and _within_rel_tol(
        a.price_eur, b.price_eur, price_tol_pct
    )


def dedupe_listings(listings, surface_tol=DEFAULT_SURFACE_TOL_SQM, price_tol_pct=DEFAULT_PRICE_TOL_PCT):
    groups = []
    for listing in listings:
        match_group = None
        for group in groups:
            if _is_duplicate(group[0], listing, surface_tol, price_tol_pct):
                match_group = group
                break
        if match_group is not None:
            match_group.append(listing)
        else:
            groups.append([listing])

    deduped = []
    for group in groups:
        primary = group[0]
        if len(group) > 1:
            primary.merged_sources = [f"{l.source}:{l.url}" for l in group]
        deduped.append(primary)
    return deduped
