"""Sveitsin hiihtokeskuksen (Hyvinkää) rinnetilanne Home Assistantiin."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .api import SveitsiClient
from .const import DOMAIN
from .coordinator import SveitsiCoordinator
from .frontend import async_register_card

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]

type SveitsiConfigEntry = ConfigEntry[SveitsiCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: SveitsiConfigEntry) -> bool:
    await async_register_card(hass)
    coordinator = SveitsiCoordinator(hass, entry, SveitsiClient(hass))
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SveitsiConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SveitsiConfigEntry) -> None:
    """Poista tallennetut aukiolomäärät integraation mukana."""
    await Store(hass, 1, DOMAIN).async_remove()
