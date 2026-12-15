"""Sää Ilmatieteen laitoksen avoimesta datasta (CC BY 4.0): lämpötila ja sääsymboli Sveitsin rinteille."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import urlencode

from homeassistant.util import dt as dt_util

# Sveitsin hiihtokeskus, Hyvinkää. FMI:n ennustehila on n. 2,5 km, joten tarkkuus riittää.
LATLON = "60.634,24.836"
FMI_URL = "https://opendata.fmi.fi/wfs"
STORED_QUERY = "fmi::forecast::edited::weather::scandinavia::point::simple"
ATTRIBUTION = "Ilmatieteen laitos, avoin data (CC BY 4.0)"
_NS = "{http://xml.fmi.fi/schema/wfs/2.0}"
# Lähin ennusteaika saa olla korkeintaan tämän verran nykyhetkestä.
MAX_AGE = timedelta(hours=3)

# WeatherSymbol3 → (Home Assistantin sääolosuhde, suomenkielinen kuvaus)
SYMBOLS: dict[int, tuple[str, str]] = {
    1: ("sunny", "Selkeää"),
    2: ("partlycloudy", "Puolipilvistä"),
    3: ("cloudy", "Pilvistä"),
    21: ("rainy", "Heikkoja sadekuuroja"),
    22: ("rainy", "Sadekuuroja"),
    23: ("pouring", "Voimakkaita sadekuuroja"),
    31: ("rainy", "Heikkoa vesisadetta"),
    32: ("rainy", "Vesisadetta"),
    33: ("pouring", "Voimakasta vesisadetta"),
    41: ("snowy", "Heikkoja lumikuuroja"),
    42: ("snowy", "Lumikuuroja"),
    43: ("snowy", "Voimakkaita lumikuuroja"),
    51: ("snowy", "Heikkoa lumisadetta"),
    52: ("snowy", "Lumisadetta"),
    53: ("snowy", "Voimakasta lumisadetta"),
    61: ("lightning-rainy", "Ukkoskuuroja"),
    62: ("lightning-rainy", "Voimakkaita ukkoskuuroja"),
    63: ("lightning", "Ukkosta"),
    64: ("lightning", "Voimakasta ukkosta"),
    71: ("snowy-rainy", "Heikkoja räntäkuuroja"),
    72: ("snowy-rainy", "Räntäkuuroja"),
    73: ("snowy-rainy", "Voimakkaita räntäkuuroja"),
    81: ("snowy-rainy", "Heikkoa räntäsadetta"),
    82: ("snowy-rainy", "Räntäsadetta"),
    83: ("snowy-rainy", "Voimakasta räntäsadetta"),
    91: ("fog", "Utua"),
    92: ("fog", "Sumua"),
}

ICONS = {
    "sunny": "mdi:weather-sunny",
    "clear-night": "mdi:weather-night",
    "partlycloudy": "mdi:weather-partly-cloudy",
    "cloudy": "mdi:weather-cloudy",
    "rainy": "mdi:weather-rainy",
    "pouring": "mdi:weather-pouring",
    "snowy": "mdi:weather-snowy",
    "snowy-rainy": "mdi:weather-snowy-rainy",
    "lightning": "mdi:weather-lightning",
    "lightning-rainy": "mdi:weather-lightning-rainy",
    "fog": "mdi:weather-fog",
}


class FmiParseError(Exception):
    """FMI:n vastausta ei voitu lukea."""


@dataclass
class Weather:
    time: datetime
    temperature: float | None
    symbol: int | None

    @property
    def condition(self) -> str | None:
        return SYMBOLS[self.symbol][0] if self.symbol in SYMBOLS else None

    @property
    def description(self) -> str | None:
        return SYMBOLS[self.symbol][1] if self.symbol in SYMBOLS else None

    @property
    def icon(self) -> str:
        return ICONS.get(self.condition or "", "mdi:thermometer")


def forecast_url(now: datetime) -> str:
    start = now.astimezone(dt_util.UTC).replace(minute=0, second=0, microsecond=0)
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "getFeature",
        "storedquery_id": STORED_QUERY,
        "latlon": LATLON,
        "parameters": "Temperature,WeatherSymbol3",
        "timestep": "60",
        "starttime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endtime": (start + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return f"{FMI_URL}?{urlencode(params)}"


def _number(text: str | None) -> float | None:
    try:
        value = float(text or "")
    except ValueError:
        return None
    return None if value != value else value  # NaN = puuttuva arvo


def parse_forecast(xml: str, now: datetime) -> Weather | None:
    """Palauttaa nykyhetkeä lähimmän ennustetunnin."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as err:
        raise FmiParseError(str(err)) from err
    rows: dict[datetime, dict[str, float | None]] = {}
    for el in root.iter(f"{_NS}BsWfsElement"):
        when = dt_util.parse_datetime(el.findtext(f"{_NS}Time") or "")
        name = el.findtext(f"{_NS}ParameterName")
        if when is None or not name:
            continue
        rows.setdefault(when, {})[name] = _number(el.findtext(f"{_NS}ParameterValue"))
    if not rows:
        if root.tag.endswith("ExceptionReport"):
            raise FmiParseError("FMI palautti virheen")
        return None
    when = min(rows, key=lambda t: abs(t - now))
    if abs(when - now) > MAX_AGE:
        return None
    values = rows[when]
    symbol = values.get("WeatherSymbol3")
    return Weather(when, values.get("Temperature"), int(symbol) if symbol is not None else None)
