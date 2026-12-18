"""HTTP-haku sveitsinhiihtokeskus.fi:stä."""

from __future__ import annotations

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import USER_AGENT
from .parser import (
    HOURS_URL,
    POSTS_URL,
    SLOPES_URL,
    SlopeStatus,
    parse_posts,
    parse_slopes_page,
    parse_weekly_hours,
)
from .weather_fmi import Weather, forecast_url, parse_forecast


class SveitsiApiError(Exception):
    """Haku epäonnistui."""


class SveitsiClient:
    """Hakee sivut ja jäsentää ne.

    Jäsennys on hidasta, joten se ajetaan aina säikeessä eikä tapahtumasilmukassa.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._session = async_get_clientsession(hass)

    async def _get(self, url: str, json: bool = False):
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept-Language": "fi"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status != 200:
                    raise SveitsiApiError(f"{url} palautti HTTP {resp.status}")
                if json:
                    return await resp.json(content_type=None)
                return await resp.text()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise SveitsiApiError(f"{url}: {err}") from err

    async def slope_status(self) -> SlopeStatus:
        page = await self._get(SLOPES_URL)
        return await self._hass.async_add_executor_job(parse_slopes_page, page)

    async def weekly_hours(self):
        page = await self._get(HOURS_URL)
        return await self._hass.async_add_executor_job(parse_weekly_hours, page)

    async def exceptions(self):
        posts = await self._get(POSTS_URL, json=True)
        if not isinstance(posts, list):
            raise SveitsiApiError("Tiedotteiden vastaus ei ollut lista")
        return await self._hass.async_add_executor_job(parse_posts, posts)

    async def weather(self) -> Weather | None:
        now = dt_util.utcnow()
        xml = await self._get(forecast_url(now))
        return await self._hass.async_add_executor_job(parse_forecast, xml, now)
