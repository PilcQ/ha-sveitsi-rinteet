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
    snow = data.fresh_snow
    news = data.news
    return {
        "last_update_success": coordinator.last_update_success,
        "last_error": repr(error) if error else None,
        "counters": {key: c.text if c else None for key, c in counters.items()},
        "hours": hours,
        "exceptions": sorted(day.isoformat() for day in data.schedule.exceptions),
        "weather": {
            "temperature": weather.temperature,
            "symbol": weather.symbol,
            "feels_like": weather.feels_like,
            "wind": weather.wind,
            "gust": weather.gust,
            "precipitation_probability": weather.precipitation_probability,
            "forecast_time": weather.time.isoformat(),
            "forecast_hours": len(data.forecast),
            "uv_index": data.uv_index,
        }
        if weather
        else None,
        "natural_snow": {"depth": snow.depth, "time": snow.time.isoformat()} if snow else None,
        "news": {"title": news.title, "published": news.published.isoformat(), "link": news.link} if news else None,
    }
