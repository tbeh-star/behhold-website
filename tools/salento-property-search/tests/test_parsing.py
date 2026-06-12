from salento_search import parsing_utils
from salento_search.scrapers import idealista, immobiliare

IMMOBILIARE_HTML = """
<html><body>
<div class="results">
  <div class="listing-card">
    <a href="/annunci/12345678/" title="Villa indipendente in Via Roma, Casarano">
      Villa indipendente in Via Roma, Casarano
    </a>
    <div class="price">&euro; 95.000</div>
    <div class="details">100 m&sup2; &middot; 4 locali &middot; ottimo stato</div>
  </div>
  <div class="listing-card">
    <a href="/annunci/87654321/" title="Masseria in Otranto">
      Masseria in Otranto
    </a>
    <div class="price">&euro; 350.000</div>
    <div class="details">110 mq &middot; 5 vani &middot; da ristrutturare</div>
  </div>
</div>
</body></html>
"""

IDEALISTA_HTML = """
<html><body>
<div class="items-list">
  <article class="item">
    <a class="item-link" href="/immobile/11111111/" title="Casa indipendente a Galatina">
      Casa indipendente a Galatina
    </a>
    <span class="item-price">&euro; 80.000</span>
    <span class="item-detail">85 m&sup2;</span>
    <span class="item-detail">3 vani</span>
    <span class="item-detail">buono stato</span>
  </article>
</div>
</body></html>
"""


def test_extract_price_handles_thousands_separator():
    assert parsing_utils.extract_price("Prezzo: € 95.000 trattabili") == 95000.0


def test_extract_surface_matches_m2_and_mq():
    assert parsing_utils.extract_surface("Superficie 100 m²") == 100.0
    assert parsing_utils.extract_surface("110 mq totali") == 110.0


def test_extract_condition_recognizes_keywords():
    raw, flag = parsing_utils.extract_condition("Appartamento da ristrutturare in centro")
    assert raw == "da ristrutturare"
    assert flag == "renovierungsbeduerftig"


def test_extract_location_finds_known_comune():
    assert parsing_utils.extract_location("Villa in Via Roma, Casarano", "") == "Casarano"


def test_immobiliare_parse_search_page():
    listings = immobiliare.parse_search_page(IMMOBILIARE_HTML, immobiliare.ImmobiliareScraper.base_url)
    assert len(listings) == 2

    first = listings[0]
    assert first.listing_id == "12345678"
    assert first.price_eur == 95000
    assert first.surface_sqm == 100
    assert first.price_per_sqm == 950.0
    assert first.location == "Casarano"
    assert first.condition_flag == "sehr gut"
    assert first.property_type == "villa"
    assert first.url == "https://www.immobiliare.it/annunci/12345678/"

    second = listings[1]
    assert second.surface_sqm == 110
    assert second.location == "Otranto"
    assert second.condition_flag == "renovierungsbeduerftig"
    assert second.property_type == "masseria"


def test_idealista_parse_search_page():
    listings = idealista.parse_search_page(IDEALISTA_HTML, idealista.IdealistaScraper.base_url)
    assert len(listings) == 1

    listing = listings[0]
    assert listing.listing_id == "11111111"
    assert listing.price_eur == 80000
    assert listing.surface_sqm == 85
    assert listing.location == "Galatina"
    assert listing.condition_flag == "gut"
    assert listing.url == "https://www.idealista.it/immobile/11111111/"
