"""Tiedoteblueprint: kelvollinen, ja ilmoittaa vain aidosti uudesta tiedotteesta."""

from pathlib import Path

import pytest

from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml_dict, substitute
from pytest_homeassistant_custom_component.common import async_capture_events

PATH = Path(__file__).parents[1] / "blueprints/automation/sveitsi_rinteet/uusi_tiedote.yaml"
SENSOR = "sensor.sveitsi_tiedote"


def test_blueprint_valid() -> None:
    blueprint = Blueprint(load_yaml_dict(PATH), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA)
    assert set(blueprint.inputs) == {"news_sensor", "notify_device", "words"}


def _news(hass: HomeAssistant, title: str, published: str) -> None:
    hass.states.async_set(SENSOR, title, {"published": published, "link": f"https://x/{title}"})


async def _automation(hass: HomeAssistant, words: str = ""):
    raw = load_yaml_dict(PATH)
    raw.pop("blueprint")
    config = substitute(raw, {"news_sensor": SENSOR, "notify_device": "abc", "words": words})
    notify = config["actions"][0]  # puhelimen sijasta tapahtuma, jossa on sama sisältö
    config["actions"] = [{"event": "notified", "event_data": {"message": notify["message"], "url": notify["data"]["url"]}}]
    assert await async_setup_component(hass, "automation", {"automation": config})
    await hass.async_block_till_done()
    return async_capture_events(hass, "notified")


async def test_notifies_only_newer_news(hass: HomeAssistant) -> None:
    events = await _automation(hass)
    _news(hass, "Vanha", "2026-12-13T06:46:53+02:00")  # ensimmäinen tieto asennuksen jälkeen
    hass.states.async_set(SENSOR, "unavailable")
    _news(hass, "Vanha", "2026-12-13T06:46:53+02:00")  # uudelleenkäynnistys
    await hass.async_block_till_done()
    assert events == []

    _news(hass, "Isomäki auki", "2026-12-16T08:38:38+02:00")
    await hass.async_block_till_done()
    assert [e.data for e in events] == [{"message": "Isomäki auki", "url": "https://x/Isomäki auki"}]

    _news(hass, "Isomäki auki!", "2026-12-16T08:38:38+02:00")  # otsikkoa korjattiin
    _news(hass, "Vanha", "2026-12-13T06:46:53+02:00")  # uusin poistettiin
    await hass.async_block_till_done()
    assert len(events) == 1

    _news(hass, "Vanha", "2026-12-17T08:00:00+02:00")  # sama otsikko, uusi tiedote
    await hass.async_block_till_done()
    assert len(events) == 2


@pytest.mark.parametrize(("title", "expected"), [("Perherinne auki", 1), ("Aitoa juustofondueta", 0), ("Joulunajan AUKIOLOT", 1)])
async def test_words(hass: HomeAssistant, title: str, expected: int) -> None:
    events = await _automation(hass, "rinne, Aukiolo,")
    _news(hass, "Vanha", "2026-12-13T06:46:53+02:00")
    _news(hass, title, "2026-12-16T08:38:38+02:00")
    await hass.async_block_till_done()
    assert len(events) == expected
