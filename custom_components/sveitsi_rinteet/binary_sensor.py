"""Binäärisensori: onko rinne auki juuri nyt."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import SveitsiConfigEntry
from .coordinator import SveitsiCoordinator, opening_times
from .entity import SveitsiEntity

# Koordinaattori hakee tiedot kaikille entiteeteille.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: SveitsiConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([OpenNowSensor(entry.runtime_data, "open_now")])


class OpenNowSensor(SveitsiEntity, BinarySensorEntity):
    _attr_icon = "mdi:clock-check-outline"
    _track_every_minute = True
    _platform_domain = "binary_sensor"

    @property
    def is_on(self) -> bool | None:
        now = dt_util.now()
        hours = self._hours(now.date())
        if hours is None:
            return None
        opens, closes = opening_times(now.date(), hours)
        return opens is not None and opens <= now < closes

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        hours = self._hours(dt_util.now().date())
        return {"hours_today": hours.text() if hours else None}
