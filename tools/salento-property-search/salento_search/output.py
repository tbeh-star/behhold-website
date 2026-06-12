"""CSV/JSON-Output für die deduplizierte, angereicherte Listing-Tabelle."""

import csv
import json
import os

FIELDNAMES = [
    "source",
    "listing_id",
    "title",
    "location",
    "price_eur",
    "surface_sqm",
    "price_per_sqm",
    "property_type",
    "condition_flag",
    "rooms",
    "distance_to_sea_km",
    "zone_avg_price_sqm",
    "below_zone_avg_pct",
    "flagged_deal",
    "url",
    "merged_sources",
]


def write_csv(path, listings):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for listing in listings:
            row = listing.to_dict()
            row["merged_sources"] = "; ".join(row.get("merged_sources") or [])
            writer.writerow({key: row.get(key, "") for key in FIELDNAMES})


def write_json(path, listings):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump([listing.to_dict() for listing in listings], f, ensure_ascii=False, indent=2)
