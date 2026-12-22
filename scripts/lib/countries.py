"""Country → timezone zone lookup.

Country names come from lib/data/timezones/country.csv; each country's zones come
from the system's zone.tab.
"""

from __future__ import annotations

import csv
import os

from lib import DATA_DIR

TIMEZONE_DATA_DIR = str(DATA_DIR / "timezones")
ZONE_TAB = "/usr/share/zoneinfo/zone.tab"


def _country_code(input_country: str) -> str:
    """The code for a two-letter code or a country name, or "" when none fits.

    An exact name wins; a partial name counts only when one country contains it.
    """
    wanted = input_country.strip().lower()
    if len(wanted) == 2:
        return wanted.upper()
    if not wanted:
        return ""
    with open(os.path.join(TIMEZONE_DATA_DIR, "country.csv"), encoding="utf-8") as f:
        countries = [(row[0], row[1].lower()) for row in csv.reader(f) if len(row) >= 2]
    exact = [code for code, name in countries if name == wanted]
    matches = exact or [code for code, name in countries if wanted in name]
    return matches[0] if len(matches) == 1 else ""


def get_zones_for_country(input_country: str) -> list[str]:
    """The IANA zone names of a country code or name; empty when it names none."""
    code = _country_code(input_country)
    if not code:
        return []
    with open(ZONE_TAB, encoding="utf-8") as f:
        rows = [line.rstrip("\n").split("\t") for line in f if not line.startswith("#")]
    # Columns: country code, coordinates, zone name, comment.
    return [row[2] for row in rows if len(row) >= 3 and row[0] == code]


def get_country_name(input_country: str) -> str:
    """Get full country name for display"""
    country_csv = os.path.join(TIMEZONE_DATA_DIR, "country.csv")

    if len(input_country) == 2:
        try:
            with open(country_csv, 'r') as f:
                for line in f:
                    if line.startswith(input_country.upper() + ","):
                        return line.split(',', 1)[1].strip().strip('"')
        except OSError:
            pass

    return input_country
