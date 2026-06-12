from salento_search import geo


def test_haversine_zero_distance():
    assert geo.haversine_km(40.35, 18.17, 40.35, 18.17) == 0


def test_haversine_known_distance_lecce_otranto():
    # Lecce <-> Otranto Luftlinie ist ca. 38-40 km.
    dist = geo.haversine_km(40.3515, 18.1750, 40.1459, 18.4901)
    assert 35 < dist < 45


def test_normalize_place_strips_accents_and_parens():
    assert geo.normalize_place("Nardò (LE)") == "nardo"
    assert geo.normalize_place("  Galatina ") == "galatina"


def test_distance_to_sea_coastal_town_is_near_zero():
    lat, lon = geo.COMUNE_COORDS["otranto"]
    assert geo.distance_to_sea_km(lat, lon) < 2


def test_distance_to_sea_inland_town_is_larger():
    lat, lon = geo.COMUNE_COORDS["ruffano"]
    assert geo.distance_to_sea_km(lat, lon) > 5


def test_lookup_comune_coords_known_place():
    assert geo.lookup_comune_coords("Casarano") == geo.COMUNE_COORDS["casarano"]


def test_lookup_comune_coords_unknown_without_nominatim_returns_none():
    assert geo.lookup_comune_coords("Nichtexistierendesdorf", enable_nominatim=False) is None


def test_lookup_comune_coords_uses_cache(tmp_path):
    cache_file = tmp_path / "geocode_cache.json"
    cache_file.write_text('{"nichtexistierendesdorf": [40.0, 18.0]}', encoding="utf-8")
    coords = geo.lookup_comune_coords(
        "Nichtexistierendesdorf", cache_path=str(cache_file), enable_nominatim=False
    )
    assert coords == (40.0, 18.0)
