"""HTTP-haku sveitsinhiihtokeskus.fi:stä."""

from __future__ import annotations

import aiohttp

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


class SveitsiApiError(Exception):
    """Haku epäonnistui."""


class SveitsiClient:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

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
        return parse_slopes_page(await self._get(SLOPES_URL))

    async def weekly_hours(self):
        return parse_weekly_hours(await self._get(HOURS_URL))

    async def exceptions(self):
        posts = await self._get(POSTS_URL, json=True)
        if not isinstance(posts, list):
            raise SveitsiApiError("Tiedotteiden vastaus ei ollut lista")
        return parse_posts(posts)
