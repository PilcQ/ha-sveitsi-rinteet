"""Datakoordinaattori: laskurit 15 min välein, aukioloajat tunnin välein."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import SveitsiApiError, SveitsiClient
from .const import DOMAIN, MAX_STATUS_AGE, SCHEDULE_INTERVAL, UPDATE_INTERVAL, WEATHER_INTERVAL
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
        self._status: tuple[SlopeStatus, date, datetime] | None = None  # viimeisin tilanne, sen päivä ja hakuaika
        self._schedule = Schedule()
        self._forecast: list[Weather] = []
        self._snow: Snow | None = None
        self._news: News | None = None
        self._uv: Uv | None = None
        self._fetched: dict[str, datetime] = {}  # lähde → viimeisin onnistunut haku
        self._failed: set[str] = set()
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

    async def _refresh_optional[T](
        self, what: str, interval: timedelta, fetch: Callable[[], Awaitable[T]], store: Callable[[T], None]
    ) -> None:
        """Hakee valinnaisen lähteen, jos edellinen haku on vanhentunut.

        Virheessä pidetään edellinen tieto, kunnes se vanhenee, ja yritetään uudelleen seuraavalla kierroksella.
        Virhe ei koskaan vaikuta muihin lähteisiin. Siitä kirjataan yksi varoitus, kunnes haku taas onnistuu.
        """
        now = dt_util.utcnow()
        if (fetched := self._fetched.get(what)) and now - fetched < interval:
            return
        try:
            store(await fetch())
        except Exception as err:  # noqa: BLE001 - myös odottamaton sisältö koskee vain tätä lähdettä
            self._warn_once(what, err)
            return
        self._fetched[what] = now
        self._recovered(what)

    def _warn_once(self, what: str, err: Exception) -> None:
        if what not in self._failed:
            expected = isinstance(err, (SveitsiApiError, SveitsiParseError, FmiParseError))
            _LOGGER.warning("%s: haku epäonnistui: %r", what, err, exc_info=None if expected else err)
            self._failed.add(what)

    def _recovered(self, what: str) -> None:
        if what in self._failed:
            self._failed.discard(what)
            _LOGGER.info("%s: haku onnistuu taas", what)

    def _store_weekly(self, weekly: dict[int, Hours]) -> None:
        self._schedule.weekly = weekly

    def _store_posts(self, posts: tuple[dict[date, Hours], News | None]) -> None:
        exceptions, self._news = posts
        today = dt_util.now().date()
        self._schedule.exceptions = {d: h for d, h in exceptions.items() if d >= today}

    def _store_forecast(self, forecast: list[Weather]) -> None:
        self._forecast = forecast

    def _store_uv(self, uv: Uv | None) -> None:
        self._uv = uv

    def _store_snow(self, snow: Snow | None) -> None:
        self._snow = snow

    async def _async_update_data(self) -> SveitsiData:
        # Kaikki haetaan rinnakkain: hidas lähde ei pidennä muiden odotusta.
        status, *_ = await asyncio.gather(
            self.client.slope_status(),
            self._refresh_optional("Viikkoaukiolot", SCHEDULE_INTERVAL, self.client.weekly_hours, self._store_weekly),
            self._refresh_optional("Tiedotteet", SCHEDULE_INTERVAL, self.client.posts, self._store_posts),
            self._refresh_optional("Sääennuste", WEATHER_INTERVAL, self.client.forecast, self._store_forecast),
            self._refresh_optional("UV-indeksi", WEATHER_INTERVAL, self.client.uv, self._store_uv),
            self._refresh_optional("Lumensyvyys", WEATHER_INTERVAL, self.client.snow, self._store_snow),
            return_exceptions=True,
        )
        fresh = isinstance(status, SlopeStatus)
        if fresh:
            self._status = (status, dt_util.now().date(), dt_util.utcnow())
            self._recovered("Rinteet")
        elif not isinstance(status, Exception):
            raise status  # peruutus
        elif self._status and dt_util.utcnow() - self._status[2] <= MAX_STATUS_AGE:
            self._warn_once("Rinteet", status)
        elif isinstance(status, (SveitsiApiError, SveitsiParseError)):
            raise UpdateFailed(str(status)) from status
        else:
            raise status
        status, status_date, _ = self._status
        data = SveitsiData(status, status_date, self._schedule, self._forecast, self._snow, self._news, self._uv)
        if fresh:
            await self._record_counts(data)
        data.counts = self._counts
        return data
