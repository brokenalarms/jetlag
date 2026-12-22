"""Country → timezone lookup.

Country codes and names come from lib/data/timezones/country.csv; the zones each
country has come from the system's tz database. Zones whose clocks have agreed
since 2000 count as one.
"""

from __future__ import annotations

import csv
from datetime import date, datetime
from zoneinfo import ZoneInfo

from lib import DATA_DIR

COUNTRY_CSV = DATA_DIR / "timezones" / "country.csv"
ZONE_TAB = "/usr/share/zoneinfo/zone.tab"


def _country_names() -> dict[str, str]:
    """Country code → name."""
    with open(COUNTRY_CSV, newline="", encoding="utf-8") as f:
        return {code: name for code, name in csv.reader(f)}


def get_matching_countries(input_country: str) -> dict[str, str]:
    """Code → name of each country that a two-letter code or a name could mean.

    A name matches exactly first, then in part.
    """
    wanted = input_country.lower()
    names = _country_names()
    if len(wanted) == 2:
        code = wanted.upper()
        return {code: names[code]} if code in names else {}
    exact = {code: name for code, name in names.items() if name.lower() == wanted}
    return exact or {code: name for code, name in names.items() if wanted in name.lower()}


def _country_code(input_country: str) -> str | None:
    """The code of the one country the input means, or None."""
    matches = get_matching_countries(input_country)
    return next(iter(matches)) if len(matches) == 1 else None


def _monthly_offsets(zone: str) -> tuple:
    """A zone's UTC offset in every month from 2000 to the end of next year."""
    tz = ZoneInfo(zone)
    return tuple(datetime(year, month, 15, 12, tzinfo=tz).utcoffset()
                 for year in range(2000, date.today().year + 2)
                 for month in range(1, 13))


def get_zones_for_country(input_country: str) -> list[str]:
    """The IANA zone names of a country, given its code or name.

    A zone that keeps the same time as one listed before it is left out; zone.tab
    lists a country's main zone first.
    Empty when the input names no single country or the country has no zone.
    """
    code = _country_code(input_country)
    if not code:
        return []
    with open(ZONE_TAB, encoding="utf-8") as f:
        rows = (line.rstrip("\n").split("\t") for line in f if not line.startswith("#"))
        zones = [row[2] for row in rows if row[0] == code]
    distinct: dict[tuple, str] = {}
    for zone in zones:
        distinct.setdefault(_monthly_offsets(zone), zone)
    return list(distinct.values())


def get_country_name(input_country: str) -> str:
    """Get full country name for display"""
    code = _country_code(input_country)
    return _country_names()[code] if code else input_country
