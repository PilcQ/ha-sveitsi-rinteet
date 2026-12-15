"""Datakoordinaattori: laskurit 15 min välein, aukioloajat tunnin välein."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import SveitsiApiError, SveitsiClient
from .const import DOMAIN, SCHEDULE_INTERVAL, UPDATE_INTERVAL, WEATHER_INTERVAL
from .parser import Hours, Schedule, SlopeStatus, SveitsiParseError, hours_for
from .weather_fmi import FmiParseError, Weather

_LOGGER = logging.getLogger(__name__)


@dataclass
class SveitsiData:
    status: SlopeStatus
    status_date: date
    schedule: Schedule = field(default_factory=Schedule)
    weather: Weather | None = None

    def hours(self, day: date) -> Hours | None:
        return hours_for(day, self.schedule, self.status.today, self.status_date)


class SveitsiCoordinator(DataUpdateCoordinator[SveitsiData]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: SveitsiClient) -> None:
        super().__init__(
            hass, _LOGGER, name=DOMAIN, update_interval=UPDATE_INTERVAL, config_entry=entry
        )
        self.client = client
        self._schedule = Schedule()
        self._schedule_fetched: datetime | None = None
        self._weather: Weather | None = None
        self._weather_fetched: datetime | None = None

    async def _refresh_schedule(self) -> None:
        now = dt_util.utcnow()
        if self._schedule_fetched and now - self._schedule_fetched < SCHEDULE_INTERVAL:
            return
        # Kumpikin lähde on valinnainen: virheessä pidetään edellinen tieto.
        try:
            self._schedule.weekly = await self.client.weekly_hours()
        except (SveitsiApiError, SveitsiParseError) as err:
            _LOGGER.warning("Viikkoaukioloja ei saatu: %s", err)
        try:
            today = dt_util.now().date()
            exceptions = await self.client.exceptions()
            self._schedule.exceptions = {d: h for d, h in exceptions.items() if d >= today}
        except (SveitsiApiError, SveitsiParseError) as err:
            _LOGGER.warning("Poikkeusaukioloja ei saatu: %s", err)
        self._schedule_fetched = now

    async def _refresh_weather(self) -> None:
        now = dt_util.utcnow()
        if self._weather_fetched and now - self._weather_fetched < WEATHER_INTERVAL:
            return
        # Sää on valinnainen: virheessä pidetään edellinen tieto.
        try:
            self._weather = await self.client.weather()
        except (SveitsiApiError, FmiParseError) as err:
            _LOGGER.warning("Säätietoa ei saatu Ilmatieteen laitokselta: %s", err)
        self._weather_fetched = now

    async def _async_update_data(self) -> SveitsiData:
        try:
            status = await self.client.slope_status()
        except (SveitsiApiError, SveitsiParseError) as err:
            raise UpdateFailed(str(err)) from err
        await self._refresh_schedule()
        await self._refresh_weather()
        return SveitsiData(status, dt_util.now().date(), self._schedule, self._weather)
