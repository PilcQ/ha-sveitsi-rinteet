"""Vianmääritystiedot: mitä hiihtokeskuksen sivuilta on luettu. Ei henkilötietoja."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant

from . import SveitsiConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SveitsiConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data
    error = coordinator.last_exception
    counters = {key: getattr(data.status, key) for key in ("lifts", "slopes", "meininki")}
    hours = {}
    for offset in range(7):
        day = data.status_date + timedelta(days=offset)
        if found := data.hours(day):
            hours[day.isoformat()] = {
                "text": found.text(),
                "source": found.source,
                "note": found.note,
                "link": found.link,
            }
    weather = data.weather
    return {
        "last_update_success": coordinator.last_update_success,
        "last_error": repr(error) if error else None,
        "counters": {key: c.text if c else None for key, c in counters.items()},
        "hours": hours,
        "exceptions": sorted(day.isoformat() for day in data.schedule.exceptions),
        "weather": {
            "temperature": weather.temperature,
            "symbol": weather.symbol,
            "forecast_time": weather.time.isoformat(),
        }
        if weather
        else None,
    }
