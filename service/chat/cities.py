"""
Indian city name normalisation.

Different platforms report the same city under different names (Bengaluru vs
Bangalore, Bombay vs Mumbai, New Delhi vs Delhi, etc.). Without normalisation,
cross-platform city joins in metrics.compute_city_profitability silently split
a single city into two rows, undercounting revenue per city.

Canonical form is lowercase, stripped. Display uses .title() downstream.
"""


# alias → canonical. Keys and values both lowercased + stripped.
CITY_ALIASES: dict[str, str] = {
    # Metros with official renames / common variants
    "bengaluru": "bangalore",
    "bombay": "mumbai",
    "calcutta": "kolkata",
    "madras": "chennai",
    "new delhi": "delhi",
    "delhi ncr": "delhi",
    "ncr": "delhi",
    # NCR suburbs — keep as distinct cities (not aliased to Delhi)
    # because their logistics/RTO profile genuinely differs.
    "gurugram": "gurgaon",
    # Tier-2 city renames / spellings
    "prayagraj": "allahabad",
    "mysuru": "mysore",
    "cochin": "kochi",
    "ernakulam": "kochi",
    "poona": "pune",
    "baroda": "vadodara",
    "trivandrum": "thiruvananthapuram",
    "ahmadabad": "ahmedabad",
    "cawnpore": "kanpur",
    "benares": "varanasi",
    "banaras": "varanasi",
    "kashi": "varanasi",
    "panaji": "panjim",  # Goa capital spellings
    # Common misspellings / shorthand
    "blr": "bangalore",
    "bom": "mumbai",
    "mum": "mumbai",
    "del": "delhi",
    "hyd": "hyderabad",
    "chn": "chennai",
}


def canonical_city(name: str | None) -> str:
    """
    Return a canonical lowercased city name for cross-platform matching.
    Empty / None input returns an empty string (caller should skip).
    """
    if not name:
        return ""
    key = name.lower().strip()
    return CITY_ALIASES.get(key, key)
