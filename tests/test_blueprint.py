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


SLOPE_PATH = PATH.with_name("uusi_rinne.yaml")
LIFTS, SLOPES = "sensor.sveitsi_hissit", "sensor.sveitsi_rinteet"
OPEN = "binary_sensor.sveitsi_auki_nyt"


def test_slope_blueprint_valid() -> None:
    blueprint = Blueprint(load_yaml_dict(SLOPE_PATH), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA)
    assert set(blueprint.inputs) == {"notify_device", "slopes_sensor", "lifts_sensor", "open_sensor"}


async def test_notifies_slope_and_lift_changes(hass: HomeAssistant) -> None:
    raw = load_yaml_dict(SLOPE_PATH)
    raw.pop("blueprint")
    config = substitute(raw, {"notify_device": "abc", "slopes_sensor": SLOPES, "lifts_sensor": LIFTS, "open_sensor": OPEN})
    notify = config["actions"][0]
    config["actions"] = [{"event": "notified", "event_data": {"title": notify["title"], "message": notify["message"]}}]
    events = async_capture_events(hass, "notified")

    async def put(entity: str, total: int, state: str, change: int | None = None) -> None:
        hass.states.async_set(entity, state, {"total": total, "change": change})
        await hass.async_block_till_done()

    hass.states.async_set(OPEN, "off")
    await put(LIFTS, 5, "2")
    await put(SLOPES, 10, "2")
    assert await async_setup_component(hass, "automation", {"automation": config})
    await hass.async_block_till_done()

    # Suljettuna: katko, illan nollaus ja samojen rinteiden avaaminen eivät ilmoita.
    await put(SLOPES, 10, "unavailable")
    await put(SLOPES, 10, "2", 0)
    await put(SLOPES, 10, "0", -2)
    await put(SLOPES, 10, "2", 0)
    assert events == []
    await put(SLOPES, 10, "3", 1)  # uusi rinne kerrottiin ennen avaamista
    assert events[0].data == {"title": "Rinteitä auki 3/10 (+1)", "message": "Hissejä auki 2/5."}

    hass.states.async_set(OPEN, "on")
    await put(LIFTS, 5, "1", -1)
    assert events[1].data == {"title": "Hissejä auki 1/5 (−1)", "message": "Rinteitä auki 3/10."}
    await put(LIFTS, 5, "2", 0)  # sama hissi avattiin uudelleen kesken päivän
    assert events[2].data["title"] == "Hissejä auki 2/5 (+1)"
    await put(LIFTS, 5, "2", 1)  # vain attribuutti muuttui
    assert len(events) == 3

    # Laskuri nousee nollasta vasta avaamisen jälkeen: verrataan edelliseen aukiolopäivään.
    await put(LIFTS, 5, "0", -2)
    assert len(events) == 4
    await put(LIFTS, 5, "2", 0)
    assert len(events) == 4
    await put(LIFTS, 5, "0", -2)
    await put(LIFTS, 5, "3", 1)
    assert events[-1].data["title"] == "Hissejä auki 3/5 (+1)"
