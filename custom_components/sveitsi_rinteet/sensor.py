"""Sensorit: avoimet hissit ja rinteet sekä tämän ja huomisen päivän aukiolo."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import SveitsiConfigEntry
from .coordinator import SveitsiCoordinator
from .entity import SveitsiEntity, as_datetime
from .parser import Counter

CLOSED = "Suljettu"
WEEKDAY_NAMES = ["ma", "ti", "ke", "to", "pe", "la", "su"]


async def async_setup_entry(
    hass: HomeAssistant, entry: SveitsiConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            CounterSensor(coordinator, "lifts", "mdi:ski-lift"),
            CounterSensor(coordinator, "slopes", "mdi:ski"),
            CounterSensor(coordinator, "meininki", "mdi:party-popper", enabled=False),
            HoursSensor(coordinator, "hours_today", 0),
            HoursSensor(coordinator, "hours_tomorrow", 1),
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
        return {"total": counter.total, "text": counter.text} if counter else {}


class HoursSensor(SveitsiEntity, SensorEntity):
    """Tila: '16–20' tai 'Suljettu'."""

    _attr_icon = "mdi:clock-outline"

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
            opens, closes = as_datetime(day, hours)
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
            for i in range(7):
                d = day + timedelta(days=i)
                h = self._hours(d)
                week.append(
                    {"date": d.isoformat(), "weekday": WEEKDAY_NAMES[d.weekday()],
                     "hours": h.text() if h else None, "note": h.note if h else None}
                )
            attrs["week"] = week
        return attrs
