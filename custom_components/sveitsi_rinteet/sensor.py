"""Sensorit: avoimet hissit ja rinteet sekä tämän ja huomisen päivän aukiolo."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    MAX_LENGTH_STATE_STATE,
    PERCENTAGE,
    UnitOfLength,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.sun import is_up
from homeassistant.util import dt as dt_util

from . import SveitsiConfigEntry
from .coordinator import SveitsiCoordinator, opening_times
from .entity import SveitsiEntity
from .history import KEYS
from .parser import Counter
from .weather_fmi import ATTRIBUTION, FORECAST_HOURS, ICONS, STATION_NAME, Weather, day_summary

# Koordinaattori hakee tiedot kaikille entiteeteille.
PARALLEL_UPDATES = 0

CLOSED = "Suljettu"
# Suljetun päivän sää lasketaan tältä päiväsaikaan osuvalta väliltä.
DAYTIME = (time(10), time(18))
WEEKDAY_NAMES = ["ma", "ti", "ke", "to", "pe", "la", "su"]

# Avain on samalla Weather-luokan kenttä.
FORECAST_SENSORS = (
    SensorEntityDescription(
        key="feels_like",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="wind",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        suggested_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="gust",
        icon="mdi:weather-windy",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        suggested_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        suggested_display_precision=0,
    ),
    SensorEntityDescription(
        key="precipitation_probability",
        icon="mdi:umbrella-outline",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
    ),
)

NIGHT = {"sunny": "clear-night", "partlycloudy": "partlycloudy-night"}


def _condition_at(hass: HomeAssistant, hour: Weather) -> str | None:
    """Tunnin sääolosuhde. Pimeällä selkeä ja puolipilvinen saavat yökuvakkeen."""
    condition = hour.condition
    return NIGHT[condition] if condition in NIGHT and not is_up(hass, hour.time) else condition


async def async_setup_entry(
    hass: HomeAssistant, entry: SveitsiConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            CounterSensor(coordinator, "lifts", "mdi:gondola"),
            CounterSensor(coordinator, "slopes", "mdi:ski"),
            CounterSensor(coordinator, "meininki", "mdi:party-popper", enabled=False),
            HoursSensor(coordinator, "hours_today", 0),
            HoursSensor(coordinator, "hours_tomorrow", 1),
            TemperatureSensor(coordinator, "temperature"),
            *(ForecastSensor(coordinator, description) for description in FORECAST_SENSORS),
            NaturalSnowSensor(coordinator, "natural_snow"),
            NewsSensor(coordinator, "news"),
        ]
    )


class CounterSensor(SveitsiEntity, SensorEntity):
    """Tila: avoimien määrä. Attribuuteissa kokonaismäärä ja teksti 'x/y'."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: SveitsiCoordinator, key: str, icon: str, enabled: bool = True) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_icon = icon
        self._attr_entity_registry_enabled_default = enabled

    def _counter(self) -> Counter | None:
        data = self.coordinator.data
        return getattr(data.status, self._key) if data else None

    @property
    def available(self) -> bool:
        return super().available and self._counter() is not None

    @property
    def native_value(self) -> int | None:
        counter = self._counter()
        return counter.open if counter else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        counter = self._counter()
        if not counter:
            return {}
        attrs: dict[str, Any] = {"total": counter.total, "text": counter.text}
        if self._key in KEYS:
            change = self.coordinator.data.change(self._key)
            # Muutos edelliseen aukiolopäivään, jotta suljettu päivä ei näy hissien katoamisena.
            attrs["change"] = change[0] if change else None
            attrs["change_since"] = change[1].isoformat() if change else None
        return attrs


class HoursSensor(SveitsiEntity, SensorEntity):
    """Tila: '16–20' tai 'Suljettu'."""

    _attr_icon = "mdi:clock-outline"
    # Viikkonäkymä sääennusteineen on kortille. Historiaan sitä ei tarvitse tallentaa.
    _unrecorded_attributes = frozenset({"week"})

    def __init__(self, coordinator: SveitsiCoordinator, key: str, offset: int) -> None:
        super().__init__(coordinator, key)
        self._offset = offset

    def _day(self) -> date:
        return dt_util.now().date() + timedelta(days=self._offset)

    @property
    def native_value(self) -> str | None:
        hours = self._hours(self._day())
        return hours.text() if hours else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        day = self._day()
        hours = self._hours(day)
        attrs: dict[str, Any] = {"date": day.isoformat(), "open": None, "opens": None, "closes": None,
                                 "source": None, "note": None, "link": None}
        if hours:
            opens, closes = opening_times(day, hours)
            attrs.update(
                open=hours.is_open_day,
                opens=opens.isoformat() if opens else None,
                closes=closes.isoformat() if closes else None,
                source=hours.source,
                note=hours.note,
                link=hours.link,
            )
        if self._offset == 0:
            week = []
            forecast = self.coordinator.data.forecast if self.coordinator.data else []
            tz = dt_util.get_default_time_zone()
            for i in range(7):
                d = day + timedelta(days=i)
                h = self._hours(d)
                start, end = opening_times(d, h) if h else (None, None)
                if not start or not end:
                    start, end = (datetime.combine(d, t, tz) for t in DAYTIME)
                summary = day_summary(forecast, start, end)
                if summary is None and i == 0:
                    # Tämän päivän aukiolo on jo ohi: näytetään loppuillan sää.
                    start, end = dt_util.now(), datetime.combine(d + timedelta(days=1), time(0), tz)
                    summary = day_summary(forecast, start, end)
                week.append(
                    {"date": d.isoformat(), "weekday": WEEKDAY_NAMES[d.weekday()],
                     "hours": h.text() if h else None, "note": h.note if h else None,
                     "weather": summary, "hourly": self._hourly(forecast, start, end)}
                )
            attrs["week"] = week
        return attrs

    def _hourly(self, forecast: list[Weather], start: datetime, end: datetime) -> list[dict[str, Any]]:
        """Päivän tuntiennuste kortille samalta väliltä kuin päivän yhteenveto."""
        return [
            {
                "time": hour.time.isoformat(),
                "condition": _condition_at(self.hass, hour),
                "temperature": round(hour.temperature, 1),
                "precipitation_probability": hour.precipitation_probability,
            }
            for hour in forecast
            if start <= hour.time < end
        ]


NIGHT_ICONS = {"clear-night": ICONS["clear-night"], "partlycloudy-night": "mdi:weather-night-partly-cloudy"}


class TemperatureSensor(SveitsiEntity, SensorEntity):
    """Lämpötila ja sääsymboli Ilmatieteen laitoksen ennusteesta rinteiden kohdalle."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 0
    _attr_attribution = ATTRIBUTION
    # Kortti lukee tuntiennusteen tästä. Historiaan sitä ei tarvitse tallentaa.
    _unrecorded_attributes = frozenset({"forecast"})

    def _weather(self) -> Weather | None:
        data = self.coordinator.data
        return data.weather if data else None

    def _condition(self) -> str | None:
        weather = self._weather()
        if not weather or not weather.condition:
            return None
        if weather.condition in NIGHT and not is_up(self.hass):
            return NIGHT[weather.condition]
        return weather.condition

    @property
    def available(self) -> bool:
        weather = self._weather()
        return super().available and weather is not None

    @property
    def native_value(self) -> float | None:
        weather = self._weather()
        return round(weather.temperature, 1) if weather else None

    @property
    def icon(self) -> str:
        condition = self._condition()
        return NIGHT_ICONS.get(condition) or ICONS.get(condition or "", "mdi:thermometer")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        weather = self._weather()
        if not weather:
            return {}
        return {
            "condition": self._condition(),
            "description": weather.description,
            "symbol": weather.symbol,
            "forecast_time": weather.time.isoformat(),
            # Kortti näyttää UV-indeksin, kun se on vähintään 3.
            "uv_index": self.coordinator.data.uv_index,
            "forecast": [
                {
                    "time": hour.time.isoformat(),
                    "temperature": hour.temperature,
                    "feels_like": hour.feels_like,
                    "wind": hour.wind,
                    "gust": hour.gust,
                    "precipitation_probability": hour.precipitation_probability,
                }
                for hour in self.coordinator.data.forecast
                if hour.time < weather.time + timedelta(hours=FORECAST_HOURS)
            ],
        }


class ForecastSensor(SveitsiEntity, SensorEntity):
    """Kuluvan tunnin ennuste rinteiden kohdalle: tuntuu kuin, tuuli, puuska tai sateen todennäköisyys."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: SveitsiCoordinator, description: SensorEntityDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        weather = self.coordinator.data.weather
        value = getattr(weather, self.entity_description.key) if weather else None
        return round(value, 1) if value is not None else None

    @property
    def available(self) -> bool:
        return super().available and self.native_value is not None


class NaturalSnowSensor(SveitsiEntity, SensorEntity):
    """Luonnonlumen syvyys lähimmällä sääasemalla. Ei kerro rinteiden lumesta."""

    _attr_icon = "mdi:snowflake"
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfLength.CENTIMETERS
    _attr_suggested_display_precision = 0
    _attr_attribution = ATTRIBUTION

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.fresh_snow is not None

    @property
    def native_value(self) -> float | None:
        snow = self.coordinator.data.fresh_snow
        return snow.depth if snow else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        snow = self.coordinator.data.fresh_snow
        return {"station": STATION_NAME, "observation_time": snow.time.isoformat()} if snow else {}


class NewsSensor(SveitsiEntity, SensorEntity):
    """Hiihtokeskuksen uusimman tiedotteen otsikko."""

    _attr_icon = "mdi:bullhorn-outline"

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.news is not None

    @property
    def native_value(self) -> str | None:
        news = self.coordinator.data.news
        return news.title[:MAX_LENGTH_STATE_STATE] if news else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        news = self.coordinator.data.news
        return {"published": news.published.isoformat(), "link": news.link} if news else {}
