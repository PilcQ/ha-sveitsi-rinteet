"""Yhteinen pohja kaikille entiteeteille."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN, NAME
from .coordinator import SveitsiCoordinator
from .parser import SLOPES_URL, Hours

# Kiinteät entiteetti-id:t, jotta ohjeiden esimerkit toimivat HA:n kielestä riippumatta.
OBJECT_IDS = {
    "lifts": "hissit",
    "slopes": "rinteet",
    "meininki": "meininki",
    "hours_today": "aukiolo_tanaan",
    "hours_tomorrow": "aukiolo_huomenna",
    "open_now": "auki_nyt",
    "temperature": "lampotila",
    "feels_like": "tuntuu_kuin",
    "wind": "tuuli",
    "gust": "tuulen_puuska",
    "precipitation_probability": "sateen_todennakoisyys",
    "natural_snow": "luonnonlumi",
    "news": "tiedote",
}


class SveitsiEntity(CoordinatorEntity[SveitsiCoordinator]):
    _attr_has_entity_name = True
    # Kellonajasta riippuvat entiteetit päivitetään myös ilman uutta hakua.
    _track_every_minute = False
    _platform_domain = "sensor"

    def __init__(self, coordinator: SveitsiCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self.entity_id = f"{self._platform_domain}.sveitsi_{OBJECT_IDS[key]}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, DOMAIN)},
            name=NAME,
            manufacturer="Sveitsin hiihtokeskus, Hyvinkää",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=SLOPES_URL,
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if self._track_every_minute:
            self.async_on_remove(async_track_time_change(self.hass, self._tick, second=1))
        else:
            self.async_on_remove(
                async_track_time_change(self.hass, self._tick, hour=0, minute=0, second=5)
            )

    @callback
    def _tick(self, _now: datetime) -> None:
        self.async_write_ha_state()

    def _hours(self, day: date) -> Hours | None:
        return self.coordinator.data.hours(day) if self.coordinator.data else None


def as_datetime(day: date, hours: Hours) -> tuple[datetime | None, datetime | None]:
    if not hours.is_open_day:
        return None, None
    tz = dt_util.get_default_time_zone()
    opens = datetime.combine(day, hours.opens, tz)
    closes = datetime.combine(day, hours.closes, tz)
    if closes <= opens:  # esim. 10-00: suljetaan seuraavan vuorokauden puolella
        closes = datetime.combine(day + timedelta(days=1), hours.closes, tz)
    return opens, closes
