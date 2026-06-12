"""Datenmodell für eine Immobilien-Anzeige."""

from dataclasses import asdict, dataclass, field
from typing import List, Optional


@dataclass
class Listing:
    source: str               # "immobiliare" | "idealista"
    listing_id: str           # numerische ID aus der Detail-URL
    title: str
    location: str             # Comune/Frazione
    price_eur: Optional[float]
    surface_sqm: Optional[float]
    price_per_sqm: Optional[float]
    property_type: str        # erkannter Typ-Keyword oder ""
    condition_raw: str         # erkanntes Schlüsselwort (italienisch)
    condition_flag: str        # menschenlesbares Flag für die Tabelle
    rooms: Optional[str]
    url: str
    distance_to_sea_km: Optional[float] = None
    zone_avg_price_sqm: Optional[float] = None
    below_zone_avg_pct: Optional[float] = None
    flagged_deal: bool = False
    merged_sources: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)
