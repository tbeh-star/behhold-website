import json
import os

from salento_search import monitor, output
from salento_search.models import Listing


def make_listing(listing_id, source="immobiliare"):
    return Listing(
        source=source,
        listing_id=listing_id,
        title=f"Villa {listing_id}",
        location="Casarano",
        price_eur=90000,
        surface_sqm=100,
        price_per_sqm=900,
        property_type="villa",
        condition_raw="",
        condition_flag="unbekannt",
        rooms="4",
        url=f"https://www.immobiliare.it/annunci/{listing_id}/",
    )


def test_write_csv_and_json(tmp_path):
    listings = [make_listing("1"), make_listing("2")]
    csv_path = tmp_path / "out" / "listings.csv"
    json_path = tmp_path / "out" / "listings.json"

    output.write_csv(str(csv_path), listings)
    output.write_json(str(json_path), listings)

    assert csv_path.exists()
    assert json_path.exists()

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)
    assert len(data) == 2
    assert data[0]["listing_id"] == "1"

    csv_content = csv_path.read_text(encoding="utf-8")
    assert "listing_id" in csv_content.splitlines()[0]


def test_find_new_listings_without_previous_snapshot(tmp_path):
    listings = [make_listing("1"), make_listing("2")]
    snapshot_path = str(tmp_path / "listings.json.prev")
    new = monitor.find_new_listings(listings, snapshot_path)
    assert {l.listing_id for l in new} == {"1", "2"}


def test_find_new_listings_with_previous_snapshot(tmp_path):
    previous = [make_listing("1").to_dict()]
    snapshot_path = tmp_path / "listings.json.prev"
    snapshot_path.write_text(json.dumps(previous), encoding="utf-8")

    current = [make_listing("1"), make_listing("2")]
    new = monitor.find_new_listings(current, str(snapshot_path))
    assert {l.listing_id for l in new} == {"2"}
