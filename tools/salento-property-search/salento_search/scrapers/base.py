"""Gemeinsame HTTP-Logik: robots.txt-Check, Rate-Limiting, Retries."""

import logging
import os
import random
import time

import requests

from .. import robots

logger = logging.getLogger(__name__)


class FetchBlockedError(Exception):
    """robots.txt verbietet das Abrufen dieser URL."""


class BaseScraper:
    name = "base"
    base_url = ""

    def __init__(self, cfg):
        self.cfg = cfg
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": cfg.scraping.user_agent,
                "Accept-Language": "it-IT,it;q=0.9,en;q=0.8,de;q=0.7",
            }
        )

    def _sleep_between_requests(self):
        time.sleep(random.uniform(self.cfg.scraping.delay_min_seconds, self.cfg.scraping.delay_max_seconds))

    def get(self, url):
        if self.cfg.scraping.respect_robots and not robots.can_fetch(url, self.cfg.scraping.user_agent):
            raise FetchBlockedError(f"robots.txt verbietet Zugriff auf {url}")

        last_exc = None
        for attempt in range(1, self.cfg.scraping.max_retries + 1):
            try:
                resp = self.session.get(url, timeout=self.cfg.scraping.timeout_seconds)
                if resp.status_code == 200:
                    return resp
                logger.warning("%s: GET %s -> HTTP %s (Versuch %d/%d)", self.name, url, resp.status_code, attempt, self.cfg.scraping.max_retries)
            except requests.RequestException as exc:
                last_exc = exc
                logger.warning("%s: GET %s fehlgeschlagen: %s (Versuch %d/%d)", self.name, url, exc, attempt, self.cfg.scraping.max_retries)
            if attempt < self.cfg.scraping.max_retries:
                self._sleep_between_requests()

        if last_exc:
            raise last_exc
        return None

    def save_debug_html(self, debug_dir, page, html):
        os.makedirs(debug_dir, exist_ok=True)
        path = os.path.join(debug_dir, f"{self.name}_page{page}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        logger.info("%s: HTML von Seite %d gespeichert -> %s", self.name, page, path)

    def search(self, debug_html_dir=None):
        raise NotImplementedError
