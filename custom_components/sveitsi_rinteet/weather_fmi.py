"""Sää Ilmatieteen laitoksen avoimesta datasta (CC BY 4.0).

Tuntiennuste Sveitsin rinteille, luonnonlumen syvyys lähimmältä sääasemalta
ja UV-indeksi lähimmältä UV:ta mittaavalta asemalta.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import urlencode

from homeassistant.util import dt as dt_util

# Sveitsin hiihtokeskus, Hyvinkää. FMI:n ennustehila on n. 2,5 km, joten tarkkuus riittää.
LATLON = "60.634,24.836"
FMI_URL = "https://opendata.fmi.fi/wfs"
STORED_QUERY = "fmi::forecast::edited::weather::scandinavia::point::simple"
OBSERVATION_QUERY = "fmi::observations::weather::simple"
# Lähin lumensyvyyttä mittaava asema, noin 5 km rinteiltä.
STATION_ID = "101130"
STATION_NAME = "Hyvinkää Hyvinkäänkylä"
# FMI:n ennusteissa UV-indeksi (UVIndex) on aina tyhjä, joten käytetään mitattua arvoa.
# Lähin UV:ta mittaava asema on Helsinki Kumpula, noin 48 km rinteiltä. UV vaihtelee alueellisesti vähän.
UV_QUERY = "fmi::observations::radiation::simple"
UV_STATION_ID = "101004"
MAX_UV_AGE = timedelta(hours=1)
PARAMETERS = "Temperature,WeatherSymbol3,FeelsLike,WindSpeedMS,HourlyMaximumGust,PoP"
FORECAST_HOURS = 24
# Viikkonäkymän päiväennusteisiin haetaan 8 vuorokautta. FMI:n ennuste ulottuu noin 10 vuorokauteen.
FORECAST_FETCH_HOURS = 8 * 24
# Sadetta näytetään päivän kuvakkeena, jos sitä on ainakin näin suuressa osassa tunneista.
PRECIP_SHARE = 0.25
ATTRIBUTION = "Ilmatieteen laitos, avoin data (CC BY 4.0)"
_NS = "{http://xml.fmi.fi/schema/wfs/2.0}"
# Lähin ennusteaika saa olla korkeintaan tämän verran nykyhetkestä.
MAX_AGE = timedelta(hours=3)
MAX_SNOW_AGE = timedelta(hours=6)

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


@dataclass(frozen=True)
class Weather:
    """Yhden tunnin ennuste."""

    time: datetime
    temperature: float
    symbol: int | None = None
    feels_like: float | None = None
    wind: float | None = None
    gust: float | None = None
    precipitation_probability: float | None = None

    @property
    def condition(self) -> str | None:
        return SYMBOLS[self.symbol][0] if self.symbol in SYMBOLS else None

    @property
    def description(self) -> str | None:
        return SYMBOLS[self.symbol][1] if self.symbol in SYMBOLS else None

    @property
    def icon(self) -> str:
        return ICONS.get(self.condition or "", "mdi:thermometer")


@dataclass(frozen=True)
class Snow:
    """Luonnonlumen syvyys sääasemalla, ei rinteillä."""

    time: datetime
    depth: float


@dataclass(frozen=True)
class Uv:
    """Mitattu UV-indeksi (UVB_U, 10 minuutin keskiarvo)."""

    time: datetime
    value: float


def forecast_url(now: datetime) -> str:
    start = now.astimezone(dt_util.UTC).replace(minute=0, second=0, microsecond=0)
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "getFeature",
        "storedquery_id": STORED_QUERY,
        "latlon": LATLON,
        "parameters": PARAMETERS,
        "timestep": "60",
        "starttime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endtime": (start + timedelta(hours=FORECAST_FETCH_HOURS)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return f"{FMI_URL}?{urlencode(params)}"


def snow_url(now: datetime) -> str:
    end = now.astimezone(dt_util.UTC).replace(minute=0, second=0, microsecond=0)
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "getFeature",
        "storedquery_id": OBSERVATION_QUERY,
        "fmisid": STATION_ID,
        "parameters": "snow_aws",
        "timestep": "60",
        "starttime": (end - MAX_SNOW_AGE).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endtime": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return f"{FMI_URL}?{urlencode(params)}"


def uv_url(now: datetime) -> str:
    utc = now.astimezone(dt_util.UTC)
    end = utc.replace(minute=utc.minute - utc.minute % 10, second=0, microsecond=0)
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "getFeature",
        "storedquery_id": UV_QUERY,
        "fmisid": UV_STATION_ID,
        "parameters": "UVB_U",
        "timestep": "10",
        "starttime": (end - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endtime": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return f"{FMI_URL}?{urlencode(params)}"


def _number(text: str | None) -> float | None:
    try:
        value = float(text or "")
    except ValueError:
        return None
    return None if value != value else value  # NaN = puuttuva arvo


def _rows(xml: str) -> dict[datetime, dict[str, float | None]]:
    """Vastauksen arvot ajanhetkittäin."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as err:
        raise FmiParseError(str(err)) from err
    if root.tag.endswith("ExceptionReport"):
        raise FmiParseError("FMI palautti virheen")
    rows: dict[datetime, dict[str, float | None]] = {}
    for el in root.iter(f"{_NS}BsWfsElement"):
        when = dt_util.parse_datetime(el.findtext(f"{_NS}Time") or "")
        name = el.findtext(f"{_NS}ParameterName")
        if when is not None and name:
            rows.setdefault(when, {})[name] = _number(el.findtext(f"{_NS}ParameterValue"))
    return rows


def parse_forecast(xml: str) -> list[Weather]:
    """Tuntiennuste aikajärjestyksessä. Tunti ilman lämpötilaa jätetään pois."""
    hours = []
    for when, values in sorted(_rows(xml).items()):
        if (temperature := values.get("Temperature")) is None:
            continue
        symbol = values.get("WeatherSymbol3")
        hours.append(
            Weather(
                when,
                temperature,
                int(symbol) if symbol is not None else None,
                values.get("FeelsLike"),
                values.get("WindSpeedMS"),
                values.get("HourlyMaximumGust"),
                values.get("PoP"),
            )
        )
    return hours


def nearest(hours: list[Weather], now: datetime) -> Weather | None:
    """Nykyhetkeä lähin ennustetunti, tai None jos tuoretta ei ole."""
    found = min(hours, key=lambda hour: abs(hour.time - now), default=None)
    return found if found and abs(found.time - now) <= MAX_AGE else None


def parse_snow(xml: str) -> Snow | None:
    """Uusin lumensyvyys. FMI merkitsee lumettoman maan arvolla -1."""
    depths = [(when, v["snow_aws"]) for when, v in _rows(xml).items() if v.get("snow_aws") is not None]
    if not depths:
        return None
    when, depth = max(depths)
    return Snow(when, max(0.0, depth))


def parse_uv(xml: str) -> Uv | None:
    """Uusin UV-mittaus."""
    values = [(when, v["UVB_U"]) for when, v in _rows(xml).items() if v.get("UVB_U") is not None]
    if not values:
        return None
    when, value = max(values)
    return Uv(when, max(0.0, value))


def uv_index(uv: Uv | None, now: datetime) -> int | None:
    """Nykyhetken UV-indeksi kokonaislukuna, tai None jos mittaus puuttuu tai on vanha."""
    if uv is None or abs(now - uv.time) > MAX_UV_AGE:
        return None
    return int(uv.value + 0.5)  # pyöristys ylöspäin puolikkaista, kuten sovelluksessa


def _is_precipitation(symbol: int) -> bool:
    return symbol >= 21 and symbol < 91


def day_summary(hours: list[Weather], start: datetime, end: datetime) -> dict | None:
    """Yhden päivän sää aikavälillä start–end (aukioloaika): kuvake ja keskilämpötila.

    Kuvake on yleisin sääsymboli. Sade voittaa, jos sitä on ainakin neljänneksessä tunneista,
    jotta sadepäivä ei näy pilvisenä.
    """
    window = [hour for hour in hours if start <= hour.time < end]
    if not window:
        return None
    temps = [hour.temperature for hour in window]
    symbols = [hour.symbol for hour in window if hour.symbol in SYMBOLS]
    symbol = None
    if symbols:
        wet = [s for s in symbols if _is_precipitation(s)]
        pool = wet if len(wet) >= max(1, len(symbols) * PRECIP_SHARE) else symbols
        symbol = Counter(pool).most_common(1)[0][0]
    condition, description = SYMBOLS[symbol] if symbol is not None else (None, None)
    return {
        "condition": condition,
        "description": description,
        "symbol": symbol,
        "temperature": round(sum(temps) / len(temps), 1),
        "temp_min": round(min(temps), 1),
        "temp_max": round(max(temps), 1),
    }
