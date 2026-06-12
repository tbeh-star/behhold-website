"""Scraper für immobiliare.it (Suche: case in vendita, Provincia di Lecce).

WICHTIG: Diese Selektoren/URL-Muster basieren auf dem Aufbau der Seite zum
Trainingsstand des Modells und konnten in dieser Sandbox NICHT live getestet
werden (ausgehende Verbindungen sind hier blockiert, HTTP 403 auch für
google.com). Vor dem ersten produktiven Lauf bitte mit `--save-html`
prüfen, ob Treffer geparst werden. Falls 0 Treffer trotz sichtbarer
Ergebnisse im Browser: das gespeicherte HTML in data/debug_html/ ansehen
und ggf. parsing_utils.LISTING_URL_RE / find_listing_card anpassen.
"""

import logging
import re
import urllib.parse

from bs4 import BeautifulSoup

from .. import parsing_utils
from ..models import Listing
from .base import BaseScraper

logger = logging.getLogger(__name__)

LISTING_URL_RE = re.compile(r"/annunci/(\d+)/?")


def build_search_url(cfg, page=1):
    params = {
        "criterio": "rilevanza",
        "superficieMinima": cfg.search.surface_min,
        "superficieMassima": cfg.search.surface_max,
    }
    if cfg.search.price_min:
        params["prezzoMinimo"] = cfg.search.price_min
    if cfg.search.price_max:
        params["prezzoMassimo"] = cfg.search.price_max
    if page > 1:
        params["pag"] = page
    query = urllib.parse.urlencode(params)
    return f"https://www.immobiliare.it/vendita-case/{cfg.search.region_immobiliare}/?{query}"


def parse_search_page(html, base_url):
    soup = BeautifulSoup(html, "lxml")
    listings = []
    seen_ids = set()

    for anchor in soup.find_all("a", href=LISTING_URL_RE):
        match = LISTING_URL_RE.search(anchor["href"])
        listing_id = match.group(1)
        if listing_id in seen_ids:
            continue
        seen_ids.add(listing_id)

        card = parsing_utils.find_listing_card(anchor)
        text = card.get_text(" ", strip=True)
        title = anchor.get("title") or anchor.get_text(strip=True) or text[:80]

        price = parsing_utils.extract_price(text)
        surface = parsing_utils.extract_surface(text)
        condition_raw, condition_flag = parsing_utils.extract_condition(text)

        listings.append(
            Listing(
                source="immobiliare",
                listing_id=listing_id,
                title=title,
                location=parsing_utils.extract_location(title, text),
                price_eur=price,
                surface_sqm=surface,
                price_per_sqm=round(price / surface, 1) if price and surface else None,
                property_type=parsing_utils.extract_property_type(f"{title} {text}"),
                condition_raw=condition_raw,
                condition_flag=condition_flag,
                rooms=parsing_utils.extract_rooms(text),
                url=parsing_utils.absolute_url(base_url, anchor["href"]),
            )
        )
    return listings


class ImmobiliareScraper(BaseScraper):
    name = "immobiliare"
    base_url = "https://www.immobiliare.it"

    def search(self, debug_html_dir=None):
        results = []
        seen_ids = set()
        for page in range(1, self.cfg.search.max_pages + 1):
            url = build_search_url(self.cfg, page)
            try:
                resp = self.get(url)
            except Exception as exc:
                logger.error("%s: Abbruch bei Seite %d: %s", self.name, page, exc)
                break

            if debug_html_dir:
                self.save_debug_html(debug_html_dir, page, resp.text)

            page_listings = parse_search_page(resp.text, self.base_url)
            new_listings = [l for l in page_listings if l.listing_id not in seen_ids]

            if not page_listings:
                logger.info("%s: Seite %d ohne Treffer, Suche beendet", self.name, page)
                break
            if not new_listings:
                logger.info("%s: Seite %d brachte keine neuen Treffer, Suche beendet", self.name, page)
                break

            for listing in new_listings:
                seen_ids.add(listing.listing_id)
            results.extend(new_listings)
            logger.info("%s: Seite %d -> %d neue Treffer (gesamt %d)", self.name, page, len(new_listings), len(results))

            if page < self.cfg.search.max_pages:
                self._sleep_between_requests()

        return results
