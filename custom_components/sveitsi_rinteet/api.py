"""HTTP-haku sveitsinhiihtokeskus.fi:stä."""

from __future__ import annotations

from datetime import date
import json

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import USER_AGENT
from .parser import (
    HOURS_URL,
    POSTS_URL,
    SLOPES_URL,
    Hours,
    News,
    SlopeStatus,
    parse_latest_news,
    parse_posts,
    parse_slopes_page,
    parse_weekly_hours,
)
from .weather_fmi import Snow, Uv, Weather, forecast_url, parse_forecast, parse_snow, parse_uv, snow_url, uv_url


class SveitsiApiError(Exception):
    """Haku epäonnistui."""


def _parse_news_and_exceptions(posts: list[dict]) -> tuple[dict[date, Hours], News | None]:
    return parse_posts(posts), parse_latest_news(posts)


def _decode_text(raw: bytes, encoding: str) -> str:
    return raw.decode(encoding, errors="replace")


def _load_json(raw: bytes) -> object:
    return json.loads(raw)


class SveitsiClient:
    """Hakee sivut ja jäsentää ne.

    Jäsennys on hidasta, joten se ajetaan aina säikeessä eikä tapahtumasilmukassa.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._session = async_get_clientsession(hass)

    async def _get(self, url: str, as_json: bool = False):
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept-Language": "fi"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    raise SveitsiApiError(f"{url} palautti HTTP {resp.status}")
                raw = await resp.read()
                if as_json:
                    return await self._hass.async_add_executor_job(_load_json, raw)
                encoding = resp.charset or "utf-8"
                return await self._hass.async_add_executor_job(_decode_text, raw, encoding)
        except (aiohttp.ClientError, TimeoutError, ValueError, LookupError) as err:
            # LookupError = palvelin ilmoitti tuntemattoman merkistön. Aikakatkaisulla ei ole omaa tekstiä.
            raise SveitsiApiError(f"{url}: {str(err) or type(err).__name__}") from err

    async def slope_status(self) -> SlopeStatus:
        page = await self._get(SLOPES_URL)
        return await self._hass.async_add_executor_job(parse_slopes_page, page)

    async def weekly_hours(self):
        page = await self._get(HOURS_URL)
        return await self._hass.async_add_executor_job(parse_weekly_hours, page)

    async def posts(self) -> tuple[dict[date, Hours], News | None]:
        """Tiedotteista luetut poikkeusaukiolot ja uusin tiedote."""
        posts = await self._get(POSTS_URL, as_json=True)
        if not isinstance(posts, list):
            raise SveitsiApiError("Tiedotteiden vastaus ei ollut lista")
        return await self._hass.async_add_executor_job(_parse_news_and_exceptions, posts)

    async def forecast(self) -> list[Weather]:
        xml = await self._get(forecast_url(dt_util.utcnow()))
        return await self._hass.async_add_executor_job(parse_forecast, xml)

    async def snow(self) -> Snow | None:
        xml = await self._get(snow_url(dt_util.utcnow()))
        return await self._hass.async_add_executor_job(parse_snow, xml)

    async def uv(self) -> Uv | None:
        xml = await self._get(uv_url(dt_util.utcnow()))
        return await self._hass.async_add_executor_job(parse_uv, xml)
