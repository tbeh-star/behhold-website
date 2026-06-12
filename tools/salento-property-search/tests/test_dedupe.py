from salento_search.dedupe import dedupe_listings
from salento_search.models import Listing


def make_listing(**overrides):
    base = dict(
        source="immobiliare",
        listing_id="1",
        title="Villa in Casarano",
        location="Casarano",
        price_eur=90000,
        surface_sqm=100,
        price_per_sqm=900,
        property_type="villa",
        condition_raw="",
        condition_flag="unbekannt",
        rooms="4",
        url="https://www.immobiliare.it/annunci/1/",
    )
    base.update(overrides)
    return Listing(**base)


def test_keeps_distinct_listings_separate():
    a = make_listing(listing_id="1", location="Casarano", price_eur=90000, surface_sqm=100)
    b = make_listing(listing_id="2", location="Lecce", price_eur=200000, surface_sqm=100, source="idealista")
    result = dedupe_listings([a, b])
    assert len(result) == 2


def test_merges_same_listing_across_portals():
    a = make_listing(listing_id="1", location="Casarano", price_eur=90000, surface_sqm=100, source="immobiliare", url="https://www.immobiliare.it/annunci/1/")
    b = make_listing(listing_id="999", location="Casarano", price_eur=91000, surface_sqm=102, source="idealista", url="https://www.idealista.it/immobile/999/")
    result = dedupe_listings([a, b])
    assert len(result) == 1
    assert len(result[0].merged_sources) == 2


def test_does_not_merge_when_price_differs_too_much():
    a = make_listing(listing_id="1", location="Casarano", price_eur=90000, surface_sqm=100)
    b = make_listing(listing_id="2", location="Casarano", price_eur=150000, surface_sqm=100, source="idealista")
    result = dedupe_listings([a, b])
    assert len(result) == 2


def test_does_not_merge_when_location_missing():
    a = make_listing(listing_id="1", location="", price_eur=90000, surface_sqm=100)
    b = make_listing(listing_id="2", location="", price_eur=90000, surface_sqm=100, source="idealista")
    result = dedupe_listings([a, b])
    assert len(result) == 2
