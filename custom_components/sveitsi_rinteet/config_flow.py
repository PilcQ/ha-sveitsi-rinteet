"""Asetusvirta: yksi vahvistusvaihe, integraatio voidaan lisätä kerran."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SveitsiApiError, SveitsiClient
from .const import DOMAIN, NAME
from .parser import SveitsiParseError


class SveitsiConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await SveitsiClient(async_get_clientsession(self.hass)).slope_status()
            except SveitsiApiError:
                errors["base"] = "cannot_connect"
            except SveitsiParseError:
                errors["base"] = "no_status"
            else:
                return self.async_create_entry(title=NAME, data={})
        return self.async_show_form(step_id="user", errors=errors)
