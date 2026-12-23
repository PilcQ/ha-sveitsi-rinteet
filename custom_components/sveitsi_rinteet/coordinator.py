"""Datakoordinaattori: laskurit 15 min välein, aukioloajat tunnin välein."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import SveitsiApiError, SveitsiClient
from .const import DOMAIN, SCHEDULE_INTERVAL, UPDATE_INTERVAL, WEATHER_INTERVAL
from .history import Counts, change, record
from .parser import Hours, News, Schedule, SlopeStatus, SveitsiParseError, hours_for
from .weather_fmi import MAX_SNOW_AGE, FmiParseError, Snow, Uv, Weather, nearest, uv_index

_LOGGER = logging.getLogger(__name__)



def opening_times(day: date, hours: Hours) -> tuple[datetime | None, datetime | None]:
    """Päivän avaamis- ja sulkemishetki, tai (None, None) kun rinne on kiinni."""
    if not hours.is_open_day:
        return None, None
    tz = dt_util.get_default_time_zone()
    opens = datetime.combine(day, hours.opens, tz)
    closes = datetime.combine(day, hours.closes, tz)
    if closes <= opens:  # esim. 10-00: suljetaan seuraavan vuorokauden puolella
        closes = datetime.combine(day + timedelta(days=1), hours.closes, tz)
    return opens, closes


@dataclass
class SveitsiData:
    status: SlopeStatus
    status_date: date
    schedule: Schedule = field(default_factory=Schedule)
    forecast: list[Weather] = field(default_factory=list)
    snow: Snow | None = None
    news: News | None = None
    uv: Uv | None = None
    counts: Counts = field(default_factory=dict)

    def change(self, key: str) -> tuple[int, date] | None:
        """Laskurin muutos edelliseen aukiolopäivään ja vertailupäivä."""
        counter = getattr(self.status, key)
        return change(self.counts, key, counter.open, self.status_date) if counter else None

    @property
    def uv_index(self) -> int | None:
        """UV-indeksi kokonaislukuna, ellei mittaus puutu tai ole vanhentunut."""
        return uv_index(self.uv, dt_util.utcnow())

    @property
    def weather(self) -> Weather | None:
        """Kuluvan tunnin ennuste."""
        return nearest(self.forecast, dt_util.utcnow())

    @property
    def fresh_snow(self) -> Snow | None:
        """Lumensyvyys, ellei mittaus ole vanhentunut."""
        return self.snow if self.snow and dt_util.utcnow() - self.snow.time <= MAX_SNOW_AGE else None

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
        self._forecast: list[Weather] = []
        self._snow: Snow | None = None
        self._news: News | None = None
        self._uv: Uv | None = None
        self._weather_fetched: datetime | None = None
        self._store: Store[Counts] = Store(hass, 1, DOMAIN)
        self._counts: Counts = {}

    async def _async_setup(self) -> None:
        self._counts = await self._store.async_load() or {}

    async def _record_counts(self, data: SveitsiData) -> None:
        """Tallentaa määrät vain aukioloaikana: silloin ne kertovat, mitä sinä päivänä oli auki."""
        now = dt_util.now()
        hours = data.hours(data.status_date)
        opens, closes = opening_times(data.status_date, hours) if hours else (None, None)
        if not opens or not closes or not opens <= now < closes:
            return
        counts = record(self._counts, data.status_date, data.status)
        if counts != self._counts:
            self._counts = counts
            await self._store.async_save(counts)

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
            exceptions, self._news = await self.client.posts()
            self._schedule.exceptions = {d: h for d, h in exceptions.items() if d >= today}
        except (SveitsiApiError, SveitsiParseError) as err:
            _LOGGER.warning("Tiedotteita ei saatu: %s", err)
        self._schedule_fetched = now

    async def _refresh_weather(self) -> None:
        now = dt_util.utcnow()
        if self._weather_fetched and now - self._weather_fetched < WEATHER_INTERVAL:
            return
        # Kaikki ovat valinnaisia: virheessä pidetään edellinen tieto, kunnes se vanhenee.
        # UV haetaan rinnakkain ennusteen kanssa, eikä sen virhe vaikuta muuhun säähän.
        forecast, uv = await asyncio.gather(self.client.forecast(), self.client.uv(), return_exceptions=True)
        if isinstance(forecast, (SveitsiApiError, FmiParseError)):
            _LOGGER.warning("Säätietoa ei saatu Ilmatieteen laitokselta: %s", forecast)
        elif isinstance(forecast, BaseException):
            raise forecast
        else:
            self._forecast = forecast
        if isinstance(uv, (SveitsiApiError, FmiParseError)):
            _LOGGER.debug("UV-indeksiä ei saatu Ilmatieteen laitokselta: %s", uv)
            self._uv = None
        elif isinstance(uv, BaseException):
            raise uv
        else:
            self._uv = uv
        try:
            self._snow = await self.client.snow()
        except (SveitsiApiError, FmiParseError) as err:
            _LOGGER.warning("Lumensyvyyttä ei saatu Ilmatieteen laitokselta: %s", err)
        self._weather_fetched = now

    async def _async_update_data(self) -> SveitsiData:
        try:
            status = await self.client.slope_status()
        except (SveitsiApiError, SveitsiParseError) as err:
            raise UpdateFailed(str(err)) from err
        await self._refresh_schedule()
        await self._refresh_weather()
        data = SveitsiData(status, dt_util.now().date(), self._schedule, self._forecast, self._snow, self._news, self._uv)
        await self._record_counts(data)
        data.counts = self._counts
        return data
