# Salento Property Search

Recherche-Tool für Häuser (~80-120m²) in der Provincia di Lecce (Salento),
durchsucht Immobiliare.it und Idealista.it, dedupliziert Treffer über beide
Portale und flaggt Objekte, die >20% unter dem geschätzten Zonen-Durchschnitt
liegen.

## ⚠️ Wichtiger Hinweis zum Status

Dieses Tool wurde in einer Sandbox ohne ausgehenden Internetzugriff entwickelt
(selbst `https://www.google.com` lieferte HTTP 403). Die URL-Muster und
HTML-Parsing-Strategie basieren auf dem bekannten Aufbau beider Portale,
konnten aber **nicht live getestet werden**. Beim ersten Lauf:

```bash
python main.py --save-html
```

Damit wird das rohe HTML jeder Suchseite unter `data/debug_html/` abgelegt.
Falls `0 Treffer` gemeldet werden, obwohl im Browser Ergebnisse sichtbar sind:

1. `data/debug_html/*.html` öffnen und prüfen, ob die Seite überhaupt
   Suchergebnisse enthält (oder z.B. einen Cookie-/Bot-Check zeigt).
2. Falls Ergebnisse vorhanden sind, aber das Link-Muster nicht (mehr) passt:
   `LISTING_URL_RE` in `salento_search/scrapers/immobiliare.py` bzw.
   `idealista.py` anpassen (aktuell `/annunci/<id>/` bzw. `/immobile/<id>/`).
3. Preis-/Flächen-/Zustands-Erkennung läuft textbasiert über Regex in
   `salento_search/parsing_utils.py` (`PRICE_RE`, `SURFACE_RE`,
   `CONDITION_PATTERNS`) – diese sind robuster gegen Layout-Änderungen als
   CSS-Klassen, aber bei Bedarf dort anpassen.

## Setup

```bash
cd tools/salento-property-search
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Nutzung

```bash
python main.py                          # beide Portale, Standard-Config
python main.py --config config.yaml     # explizite Config
python main.py --save-html              # HTML zur Diagnose mitspeichern
python main.py --skip-idealista         # nur Immobiliare.it
python main.py --monitor                # zusätzlich data/new_listings.json
```

Output landet in `data/`:

- `listings.csv` / `listings.json` – alle deduplizierten Treffer mit:
  Ort, Preis, €/m², Zustand, Distanz zum Meer (km), Zonen-Durchschnitt,
  Abweichung in %, `flagged_deal` (True/False), Link, Quelle(n)
- `new_listings.json` – nur bei `--monitor`: Treffer, die seit dem
  vorherigen Lauf neu hinzugekommen sind
- `geocode_cache.json` – Cache für Nominatim-Geocoding unbekannter Orte
- `debug_html/` – nur bei `--save-html`

## Konfiguration (`config.yaml`)

- `search.surface_min` / `surface_max`: Flächenfilter (Default 80-120m²)
- `search.price_min` / `price_max`: Preisfilter (0 = kein Limit)
- `search.property_type_keywords`: nur informativ – wird gegen Titel/Text
  geprüft und in der Spalte `property_type` ausgegeben (Portale haben keine
  stabilen Typ-IDs in der URL, daher kein serverseitiger Filter)
- `search.max_pages`: maximale Seitenzahl pro Portal
- `scraping.delay_min_seconds` / `delay_max_seconds`: zufällige Pause
  zwischen Requests (Default 3-8s)
- `scraping.respect_robots`: prüft `robots.txt` vor jedem Request
  (`urllib.robotparser`) – bei `Disallow` wird die Anfrage abgebrochen
- `flagging.below_avg_threshold`: Schwelle für "Schnäppchen"-Flag (Default 20%)
- `geocoding.enable_nominatim_fallback`: für Orte, die nicht in
  `salento_search/geo.py:COMUNE_COORDS` hinterlegt sind, wird einmalig via
  [Nominatim](https://nominatim.openstreetmap.org) (OpenStreetMap) geocodiert
  und das Ergebnis lokal gecacht (max. 1 Request/s gemäß Nutzungsbedingungen).
  Bitte `geocoding.contact_email` setzen.

## Preis-/Zonen-Modell

Basierend auf den Marktdaten aus dem Handoff (Stand 06/2026):

- Lecce Stadt: fix 1.750 €/m² (Mittelwert 1.500-2.000)
- Alle anderen Orte: `3.150 €/m² × 0,5^(Distanz_zum_Meer_km / 10)`,
  nach unten begrenzt auf 665 €/m² (Hinterland-Mittelwert 580-750)
  → das ist exakt die im Handoff genannte Faustregel "10km vom Meer ≈ halber
  Preis", verankert am Küsten-Mittelwert (1.800-4.500 €/m²)

Ein Listing wird als `flagged_deal=True` markiert, wenn sein €/m² mehr als
`below_avg_threshold` (Default 20%) unter diesem Schätzwert liegt.

## Dedupe-Logik

Zwei Treffer (egal von welchem Portal) werden zusammengeführt, wenn:

- der erkannte Ort übereinstimmt (normalisiert, ohne Akzente/Klammern), **und**
- die Fläche um max. 5m² abweicht, **und**
- der Preis um max. 5% abweicht

Fehlende Werte auf einer Seite verhindern ein Merge (lieber zwei separate
Zeilen als fälschlich zusammengeführte unterschiedliche Objekte). Der
zusammengeführte Eintrag listet beide Quell-URLs in `merged_sources`.

## Tägliches Monitoring

Einfachster Weg: Cronjob auf einem Rechner mit normalem Internetzugriff, z.B.
täglich um 8 Uhr:

```cron
0 8 * * * cd /pfad/zu/tools/salento-property-search && .venv/bin/python main.py --monitor >> data/run.log 2>&1
```

`--monitor` vergleicht den aktuellen Lauf mit dem vorherigen
(`data/listings.json.prev`) und schreibt neue Treffer nach
`data/new_listings.json`. Für Benachrichtigungen kann das Cron-Skript um
z.B. einen E-Mail-/ntfy-Aufruf erweitert werden, falls diese Datei nicht leer
ist.

## Rechtliches / Anti-Scraping

- `robots.txt` wird vor jedem Request geprüft (`scraping.respect_robots: true`)
- Rate-Limiting mit zufälliger Pause zwischen Requests
- Keine Logins/Accounts, nur öffentlich zugängliche Suchseiten
- Nur für persönliche Recherche – Nutzung auf eigenes Risiko, ggf. ToS der
  Portale vorab prüfen

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Die Tests decken Geo-Distanzen, Preis-/Flagging-Logik, Dedupe, CSV/JSON-Output
und das Parsing (gegen synthetisches HTML, das die angenommene Struktur
abbildet) ab – sie laufen ohne Netzwerkzugriff.
