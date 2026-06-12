"""robots.txt-Prüfung pro Domain, mit Caching des Parsers."""

import urllib.parse
import urllib.robotparser

_parsers = {}


def _get_parser(base_url):
    if base_url not in _parsers:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(base_url + "/robots.txt")
        try:
            rp.read()
        except OSError:
            rp = None
        _parsers[base_url] = rp
    return _parsers[base_url]


def can_fetch(url, user_agent):
    parsed = urllib.parse.urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    rp = _get_parser(base_url)
    if rp is None:
        # robots.txt nicht lesbar -> fail open, aber Caller sollte das loggen.
        return True
    return rp.can_fetch(user_agent, url)


def crawl_delay(url, user_agent):
    parsed = urllib.parse.urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    rp = _parsers.get(base_url)
    if rp is None:
        return None
    return rp.crawl_delay(user_agent)
