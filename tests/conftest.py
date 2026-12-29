import asyncio
import functools
import importlib
import importlib.util

import pytest

if importlib.util.find_spec("pytest_homeassistant_custom_component"):
    pytest_plugins = "pytest_homeassistant_custom_component"


# Slow parsing that must run in an executor thread, never in Home Assistant's event loop.
# Add every new parser here as "module used from.function".
PARSERS = [
    "custom_components.sveitsi_rinteet.api._decode_text",
    "custom_components.sveitsi_rinteet.api._load_json",
    "custom_components.sveitsi_rinteet.api.parse_slopes_page",
    "custom_components.sveitsi_rinteet.api.parse_weekly_hours",
    "custom_components.sveitsi_rinteet.api.parse_posts",
    "custom_components.sveitsi_rinteet.api.parse_latest_news",
    "custom_components.sveitsi_rinteet.api.parse_forecast",
    "custom_components.sveitsi_rinteet.api.parse_snow",
    "custom_components.sveitsi_rinteet.parser.BeautifulSoup",
]


def _only_outside_event_loop(func, name):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return func(*args, **kwargs)
        raise AssertionError(f"{name} ran in the event loop; use an executor job")

    return wrapper


@pytest.fixture(autouse=True)
def no_parsing_in_event_loop(monkeypatch):
    """Fail every test in which a parser blocks the event loop."""
    for name in PARSERS:
        module, _, attribute = name.rpartition(".")
        owner = importlib.import_module(module)
        guarded = _only_outside_event_loop(getattr(owner, attribute), name)
        monkeypatch.setattr(owner, attribute, guarded)
