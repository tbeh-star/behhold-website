"""Vergleich mit dem letzten Lauf, um neue Listings zu finden (für --monitor)."""

import json
import os


def _load_previous(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {f"{item['source']}:{item['listing_id']}": item for item in data}


def find_new_listings(current_listings, previous_snapshot_path):
    previous = _load_previous(previous_snapshot_path)
    new = []
    for listing in current_listings:
        key = f"{listing.source}:{listing.listing_id}"
        if key not in previous:
            new.append(listing)
    return new
