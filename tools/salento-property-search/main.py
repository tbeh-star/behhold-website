#!/usr/bin/env python3
"""CLI: Salento (Provincia di Lecce) Immobiliensuche über mehrere Portale.

Beispiel:
    python main.py --config config.yaml --save-html --monitor
"""

import argparse
import logging
import os
import shutil

from salento_search import monitor, output
from salento_search.config import load_config
from salento_search.dedupe import dedupe_listings
from salento_search.geo import distance_to_sea_km, lookup_comune_coords
from salento_search.pricing import evaluate_deal, expected_price_per_sqm
from salento_search.scrapers.idealista import IdealistaScraper
from salento_search.scrapers.immobiliare import ImmobiliareScraper

logger = logging.getLogger(__name__)


def enrich_listings(listings, cfg):
    for listing in listings:
        coords = lookup_comune_coords(
            listing.location,
            cache_path=cfg.geocoding.cache_file if cfg.geocoding.enable_nominatim_fallback else None,
            enable_nominatim=cfg.geocoding.enable_nominatim_fallback,
            contact_email=cfg.geocoding.contact_email,
            delay=cfg.geocoding.nominatim_delay_seconds,
        )
        if coords:
            listing.distance_to_sea_km = round(distance_to_sea_km(*coords), 1)

        expected = expected_price_per_sqm(listing.location, listing.distance_to_sea_km)
        if expected:
            listing.zone_avg_price_sqm = round(expected, 0)
            pct_diff, flagged = evaluate_deal(listing.price_per_sqm, expected, cfg.flagging.below_avg_threshold)
            if pct_diff is not None:
                listing.below_zone_avg_pct = round(pct_diff, 1)
                listing.flagged_deal = flagged
    return listings


def parse_args():
    parser = argparse.ArgumentParser(description="Salento (Provincia di Lecce) Immobiliensuche")
    parser.add_argument("--config", default="config.yaml", help="Pfad zur config.yaml")
    parser.add_argument("--save-html", action="store_true", help="Rohes HTML der Suchseiten speichern (Selektor-Debugging)")
    parser.add_argument("--skip-immobiliare", action="store_true", help="Immobiliare.it nicht durchsuchen")
    parser.add_argument("--skip-idealista", action="store_true", help="Idealista.it nicht durchsuchen")
    parser.add_argument("--monitor", action="store_true", help="Zusätzlich neue Listings seit dem letzten Lauf nach data/new_listings.json schreiben")
    return parser.parse_args()


def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    cfg = load_config(args.config)
    debug_dir = cfg.output.debug_html_dir if args.save_html else None

    all_listings = []
    if not args.skip_immobiliare:
        all_listings.extend(ImmobiliareScraper(cfg).search(debug_html_dir=debug_dir))
    if not args.skip_idealista:
        all_listings.extend(IdealistaScraper(cfg).search(debug_html_dir=debug_dir))

    logger.info("Insgesamt %d Listings gefunden (vor Dedupe)", len(all_listings))

    deduped = dedupe_listings(all_listings)
    logger.info("%d Listings nach Dedupe", len(deduped))

    enriched = enrich_listings(deduped, cfg)
    flagged_count = sum(1 for l in enriched if l.flagged_deal)
    logger.info("%d Listings >%.0f%% unter Zonen-Durchschnitt geflaggt", flagged_count, cfg.flagging.below_avg_threshold * 100)

    csv_path = os.path.join(cfg.output.dir, cfg.output.csv_filename)
    json_path = os.path.join(cfg.output.dir, cfg.output.json_filename)
    output.write_csv(csv_path, enriched)
    output.write_json(json_path, enriched)
    logger.info("Output geschrieben: %s, %s", csv_path, json_path)

    snapshot_path = json_path + ".prev"
    if args.monitor:
        new_listings = monitor.find_new_listings(enriched, snapshot_path)
        new_path = os.path.join(cfg.output.dir, "new_listings.json")
        output.write_json(new_path, new_listings)
        logger.info("%d neue Listings seit letztem Lauf -> %s", len(new_listings), new_path)

    if os.path.exists(json_path):
        shutil.copy(json_path, snapshot_path)


if __name__ == "__main__":
    main()
