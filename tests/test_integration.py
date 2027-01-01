"""Home Assistant -tason testit (vaativat pytest-homeassistant-custom-component)."""

import asyncio
import json
from datetime import timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from freezegun.api import FrozenDateTimeFactory

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.sveitsi_rinteet.api import SveitsiApiError, SveitsiClient
from custom_components.sveitsi_rinteet.const import DOMAIN
from custom_components.sveitsi_rinteet.diagnostics import async_get_config_entry_diagnostics
from custom_components.sveitsi_rinteet.parser import HOURS_URL, POSTS_URL, SLOPES_URL
from custom_components.sveitsi_rinteet.weather_fmi import FMI_URL

FIXTURES = Path(__file__).parent / "fixtures"
SLOPES = (FIXTURES / "rinteet.html").read_text(encoding="utf-8")
CONTACT = (FIXTURES / "ota-yhteytta.html").read_text(encoding="utf-8")
POSTS = (FIXTURES / "posts.json").read_text(encoding="utf-8")
FMI = (FIXTURES / "fmi.xml").read_text(encoding="utf-8")
UV = (FIXTURES / "fmi-uv-joulukuu.xml").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


def _mock_all(aioclient_mock, slopes: str = SLOPES) -> None:
    aioclient_mock.get(SLOPES_URL, text=slopes)
    aioclient_mock.get(HOURS_URL, text=CONTACT)
    aioclient_mock.get(POSTS_URL, text=POSTS)
    aioclient_mock.get(FMI_URL, text=FMI)  # vastaa mitä tahansa kyselyparametreja


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _entity_id(hass: HomeAssistant, domain: str, key: str) -> str:
    return er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{DOMAIN}_{key}")


async def test_config_flow(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_all(aioclient_mock)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Sveitsin hiihtokeskus"


async def test_config_flow_cannot_connect(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(SLOPES_URL, status=503)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {"base": "cannot_connect"}


async def test_config_flow_single_instance(hass: HomeAssistant, aioclient_mock) -> None:
    MockConfigEntry(domain=DOMAIN, unique_id=DOMAIN, data={}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT


async def test_sensors(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 15:00:00+02:00")  # maanantai
    _mock_all(aioclient_mock)
    await _setup(hass)

    lifts = hass.states.get(_entity_id(hass, "sensor", "lifts"))
    assert lifts.state == "2"
    assert lifts.attributes["total"] == 5
    assert lifts.attributes["text"] == "2/5"
    slopes = hass.states.get(_entity_id(hass, "sensor", "slopes"))
    assert slopes.state == "2" and slopes.attributes["text"] == "2/10"
    assert _entity_id(hass, "sensor", "meininki") is not None  # oletuksena pois päältä

    today = hass.states.get(_entity_id(hass, "sensor", "hours_today"))
    assert today.state == "16–20"
    assert today.attributes["opens"] == "2026-12-14T16:00:00+02:00"
    assert today.attributes["source"] == "sivu"
    assert len(today.attributes["week"]) == 7
    tomorrow = hass.states.get(_entity_id(hass, "sensor", "hours_tomorrow"))
    assert tomorrow.state == "16–20" and tomorrow.attributes["source"] == "viikko"

    open_now = _entity_id(hass, "binary_sensor", "open_now")
    assert hass.states.get(open_now).state == "off"
    freezer.move_to("2026-12-14 16:00:30+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(open_now).state == "on"


async def test_christmas_eve_closed(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-23 12:00:00+02:00")
    _mock_all(aioclient_mock)
    await _setup(hass)
    tomorrow = hass.states.get(_entity_id(hass, "sensor", "hours_tomorrow"))
    assert tomorrow.state == "Suljettu"
    assert tomorrow.attributes["note"] == "Jouluaatto"
    assert tomorrow.attributes["open"] is False

    # Puolenyön jälkeen "huomenna" siirtyy: 25.12. myös suljettu, "tänään" = 24.12.
    freezer.move_to("2026-12-24 00:00:06+02:00")
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    today = hass.states.get(_entity_id(hass, "sensor", "hours_today"))
    assert today.state == "Suljettu"
    assert today.attributes["date"] == "2026-12-24"


async def test_optional_sources_fail(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 12:00:00+02:00")
    aioclient_mock.get(SLOPES_URL, text=SLOPES)
    aioclient_mock.get(HOURS_URL, status=500)
    aioclient_mock.get(POSTS_URL, status=500)
    aioclient_mock.get(FMI_URL, status=500)
    await _setup(hass)
    assert hass.states.get(_entity_id(hass, "sensor", "lifts")).state == "2"
    assert hass.states.get(_entity_id(hass, "sensor", "hours_today")).state == "16–20"
    assert hass.states.get(_entity_id(hass, "sensor", "hours_tomorrow")).state == "unknown"
    assert hass.states.get("sensor.sveitsi_tiedote").state == "unavailable"


async def test_missing_counter_unavailable(hass: HomeAssistant, aioclient_mock) -> None:
    page = SLOPES.replace("<h3>AVOIMET HISSIT</h3>", "<h3>JOTAIN MUUTA</h3>")
    _mock_all(aioclient_mock, page)
    await _setup(hass)
    assert hass.states.get(_entity_id(hass, "sensor", "lifts")).state == "unavailable"
    assert hass.states.get(_entity_id(hass, "sensor", "slopes")).state == "2"


async def test_fixed_entity_ids(hass: HomeAssistant, aioclient_mock) -> None:
    _mock_all(aioclient_mock)
    await _setup(hass)
    for entity_id in (
        "sensor.sveitsi_hissit",
        "sensor.sveitsi_rinteet",
        "sensor.sveitsi_aukiolo_tanaan",
        "sensor.sveitsi_aukiolo_huomenna",
        "binary_sensor.sveitsi_auki_nyt",
    ):
        assert hass.states.get(entity_id) is not None, entity_id


async def test_readme_markdown_card_renders(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """README:n Markdown-kortti löytää sensorin entiteetti-id:stä riippumatta."""
    import yaml
    from homeassistant.helpers.template import Template

    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-23 12:00:00+02:00")
    _mock_all(aioclient_mock)
    await _setup(hass)
    # Vanhoissa asennuksissa id voi olla eri: nimetään sensori uudelleen.
    er.async_get(hass).async_update_entity(
        "sensor.sveitsi_aukiolo_tanaan", new_entity_id="sensor.sveitsin_hiihtokeskus_aukiolo_tanaan"
    )
    await hass.async_block_till_done()

    readme = (Path(__file__).parents[1] / "README.md").read_text(encoding="utf-8")
    block = readme.split("Viikon aukiolot Markdown-korttina")[1].split("```yaml")[1].split("```")[0]
    card = yaml.safe_load(block)
    rendered = Template(card["content"], hass).async_render()
    assert "**Ke 23.12.** 16–20" in rendered
    assert "**To 24.12.** Suljettu (Jouluaatto)" in rendered


async def test_card_registered(hass: HomeAssistant, aioclient_mock) -> None:
    """Kojelautakortti rekisteröidään automaattisesti, ja sen URL:ssa on versio välimuistin ohittamiseksi."""
    from unittest.mock import AsyncMock, MagicMock, patch

    from custom_components.sveitsi_rinteet import frontend

    _mock_all(aioclient_mock)
    hass.config.components.add("frontend")
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch.object(frontend, "add_extra_js_url") as add_js:
        await _setup(hass)
        assert await frontend.async_register_card(hass) == add_js.call_args.args[1]  # vain kerran

    url = add_js.call_args.args[1]
    assert url.startswith("/sveitsi_rinteet/sveitsi-rinteet-card.js?v=")
    # Sekä moderni että legacy (vanhat puhelimet / mobiilisovellus) käyttöliittymä lataa kortin.
    assert [c.kwargs.get("es5", False) for c in add_js.call_args_list] == [False, True]
    (static,) = hass.http.async_register_static_paths.call_args.args[0]
    assert static.url_path == "/sveitsi_rinteet/sveitsi-rinteet-card.js"
    assert Path(static.path).is_file()


async def test_temperature(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """Lämpötila ja sääsymboli Ilmatieteen laitoksen ennusteesta."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")  # päivä, ennusteen 10:00Z on lähin
    _mock_all(aioclient_mock)
    await _setup(hass)

    state = hass.states.get("sensor.sveitsi_lampotila")
    assert state is not None
    assert float(state.state) == -6.8
    assert state.attributes["unit_of_measurement"] == "°C"
    assert state.attributes["condition"] == "cloudy"
    assert state.attributes["description"] == "Pilvistä"
    assert state.attributes["icon"] == "mdi:weather-cloudy"
    assert "Ilmatieteen laitos" in state.attributes["attribution"]
    assert [hour["precipitation_probability"] for hour in state.attributes["forecast"]] == [2.0, 12.4, 35.0, 20.0]

    # Viikkonäkymän päiväennuste: tämän päivän aukiolo (16–20) on fixturen ulkopuolella,
    # joten näytetään loppupäivän sää. Muille päiville fixturessa ei ole ennustetta.
    week = hass.states.get("sensor.sveitsi_aukiolo_tanaan").attributes["week"]
    assert week[0]["weather"]["condition"] is not None
    assert week[0]["weather"]["temp_min"] <= week[0]["weather"]["temperature"] <= week[0]["weather"]["temp_max"]
    assert all(d["weather"] is None for d in week[1:])


async def test_uv_index(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """UV-indeksi lämpötila-anturin attribuuttina. Muut FMI-kyselyt eivät sisällä UV-arvoja."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    aioclient_mock.get(FMI_URL, text=UV, params={"storedquery_id": "fmi::observations::radiation::simple"})
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    assert hass.states.get("sensor.sveitsi_lampotila").attributes["uv_index"] == 0
    assert (await async_get_config_entry_diagnostics(hass, entry))["weather"]["uv_index"] == 0


async def test_uv_failure_keeps_weather(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """UV-kyselyn virhe ei kaada säätä: UV on tyhjä ja lämpötila näkyy."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    aioclient_mock.get(FMI_URL, status=503, params={"storedquery_id": "fmi::observations::radiation::simple"})
    _mock_all(aioclient_mock)
    await _setup(hass)
    state = hass.states.get("sensor.sveitsi_lampotila")
    assert float(state.state) == -6.8
    assert state.attributes["uv_index"] is None
    assert len(state.attributes["forecast"]) == 4


async def test_conditions(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """Tuntuu kuin, tuuli, puuska, sade ja luonnonlumi."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    _mock_all(aioclient_mock)
    await _setup(hass)
    for object_id, value, unit in (
        ("tuntuu_kuin", -10.6, "°C"),
        ("tuuli", 2.8, "m/s"),
        ("tuulen_puuska", 5.7, "m/s"),
        ("sateen_todennakoisyys", 12.4, "%"),
        ("luonnonlumi", 8.0, "cm"),
    ):
        state = hass.states.get(f"sensor.sveitsi_{object_id}")
        assert float(state.state) == value, object_id
        assert state.attributes["unit_of_measurement"] == unit, object_id
    assert hass.states.get("sensor.sveitsi_luonnonlumi").attributes["station"] == "Hyvinkää Hyvinkäänkylä"


async def test_news(hass: HomeAssistant, aioclient_mock) -> None:
    """Uusimman tiedotteen otsikko ja linkki. Ilman tiedotteita sensori ei ole saatavilla."""
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    state = hass.states.get("sensor.sveitsi_tiedote")
    assert state.state == "Joulunajan aukiolot"
    assert state.attributes["link"].endswith("/joulunajan-aukiolot-2/")
    assert state.attributes["published"].startswith("2026-12-10T12:33:53")
    assert (await async_get_config_entry_diagnostics(hass, entry))["news"]["title"] == "Joulunajan aukiolot"


async def test_old_weather_is_dropped(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """Jos FMI lakkaa vastaamasta, tiedot säilyvät hetken mutta eivät jää vanhoina näkyviin."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(SLOPES_URL, text=SLOPES)
    for url in (HOURS_URL, POSTS_URL, FMI_URL):
        aioclient_mock.get(url, status=503)

    freezer.move_to("2026-12-15 13:10:00+02:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.sveitsi_tuntuu_kuin").state) == -10.1  # seuraava ennustetunti
    assert hass.states.get("sensor.sveitsi_luonnonlumi").state == "8.0"

    freezer.move_to("2026-12-15 18:00:00+02:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    for object_id in ("lampotila", "tuntuu_kuin", "tuuli", "luonnonlumi"):
        assert hass.states.get(f"sensor.sveitsi_{object_id}").state == "unavailable", object_id
    assert hass.states.get("sensor.sveitsi_hissit").state == "2"


async def test_temperature_failure_is_optional(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    """Jos FMI ei vastaa, muut sensorit toimivat ja lämpötila on ei saatavilla."""
    freezer.move_to("2026-12-15 12:10:00+02:00")
    aioclient_mock.get(SLOPES_URL, text=SLOPES)
    aioclient_mock.get(HOURS_URL, text=CONTACT)
    aioclient_mock.get(POSTS_URL, text=POSTS)
    aioclient_mock.get(FMI_URL, status=503)
    await _setup(hass)

    assert hass.states.get("sensor.sveitsi_lampotila").state == "unavailable"
    assert hass.states.get("sensor.sveitsi_luonnonlumi").state == "unavailable"
    assert hass.states.get("sensor.sveitsi_hissit").state == "2"


async def test_change_since_previous_open_day(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory, hass_storage) -> None:
    """Muutos verrataan edelliseen aukiolopäivään, ja se säilyy uudelleenkäynnistyksen yli."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 17:00:00+02:00")  # auki 16–20
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    assert hass.states.get("sensor.sveitsi_rinteet").attributes["change"] is None
    assert hass_storage[DOMAIN]["data"] == {"2026-12-14": {"lifts": 2, "slopes": 2}}

    async def count(slopes: int, when: str):
        freezer.move_to(when)
        aioclient_mock.clear_requests()
        _mock_all(aioclient_mock, SLOPES.replace("2/10", f"{slopes}/10"))
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        return hass.states.get("sensor.sveitsi_rinteet").attributes

    # Sulkemisen jälkeen nollattu laskuri ei muutu vertailuluvuksi.
    await count(0, "2026-12-14 21:00:00+02:00")
    assert hass_storage[DOMAIN]["data"]["2026-12-14"]["slopes"] == 2

    assert await hass.config_entries.async_reload(entry.entry_id)
    attrs = await count(3, "2026-12-15 17:00:00+02:00")
    assert (attrs["change"], attrs["change_since"]) == (1, "2026-12-14")


async def test_hourly_forecast_in_week(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    _mock_all(aioclient_mock)
    await _setup(hass)
    week = hass.states.get("sensor.sveitsi_aukiolo_tanaan").attributes["week"]
    assert [h["precipitation_probability"] for h in week[0]["hourly"]] == [35.0, 20.0]
    assert set(week[0]["hourly"][0]) == {"time", "condition", "temperature", "precipitation_probability"}
    assert week[1]["hourly"] == []


async def test_diagnostics(hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["counters"]["lifts"] == "2/5"
    assert result["hours"]["2026-12-16"]["source"] == "viikko"
    assert "2026-12-24" in result["exceptions"]
    assert result["weather"]["temperature"] == -6.77
    assert result["weather"]["gust"] == 5.7 and result["natural_snow"]["depth"] == 8.0
    json.dumps(result)


async def test_diagnostics_without_optional_sources(hass: HomeAssistant, aioclient_mock) -> None:
    aioclient_mock.get(SLOPES_URL, text=SLOPES)
    for url in (HOURS_URL, POSTS_URL, FMI_URL):
        aioclient_mock.get(url, status=503)
    result = await async_get_config_entry_diagnostics(hass, await _setup(hass))
    assert result["weather"] is None and result["natural_snow"] is None and result["exceptions"] == []


def test_translations_have_the_same_keys() -> None:
    def keys(value, prefix=""):
        if not isinstance(value, dict):
            return {prefix}
        return {k for name, item in value.items() for k in keys(item, f"{prefix}.{name}")}

    folder = Path(__file__).parent.parent / "custom_components" / DOMAIN / "translations"
    english, finnish = (keys(json.loads((folder / f"{x}.json").read_text(encoding="utf-8"))) for x in ("en", "fi"))
    assert english == finnish


async def test_removing_entry_deletes_history(hass: HomeAssistant, aioclient_mock, hass_storage) -> None:
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    hass_storage[DOMAIN] = {"version": 1, "key": DOMAIN, "data": {}}
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert DOMAIN not in hass_storage


async def test_sources_are_fetched_in_parallel(hass: HomeAssistant, aioclient_mock) -> None:
    """Hidas lähde ei pidennä muiden odotusta: kaikki kuusi hakua ovat käynnissä yhtä aikaa."""
    _mock_all(aioclient_mock)
    running = 0
    all_running = asyncio.Event()
    real_get = SveitsiClient._get

    async def slow_get(self, *args, **kwargs):
        nonlocal running
        running += 1
        if running == 6:
            all_running.set()
        async with asyncio.timeout(5):
            await all_running.wait()
        return await real_get(self, *args, **kwargs)

    with patch.object(SveitsiClient, "_get", slow_get):
        await _setup(hass)
    assert hass.states.get("sensor.sveitsi_hissit").state == "2"


async def test_failed_source_is_retried_on_next_round(
    hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory, caplog
) -> None:
    """Epäonnistunut lähde haetaan uudelleen vartin kuluttua, ja varoitus kirjataan vain kerran."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-15 12:10:00+02:00")
    aioclient_mock.get(SLOPES_URL, text=SLOPES)
    for url in (HOURS_URL, POSTS_URL, FMI_URL):
        aioclient_mock.get(url, exc=TimeoutError())
    entry = await _setup(hass)
    assert hass.states.get("sensor.sveitsi_aukiolo_huomenna").state == "unknown"

    freezer.move_to("2026-12-15 12:25:00+02:00")
    await entry.runtime_data.async_refresh()
    assert caplog.text.count("Viikkoaukiolot: haku epäonnistui") == 1
    assert "TimeoutError" in caplog.text

    aioclient_mock.clear_requests()
    _mock_all(aioclient_mock)
    freezer.move_to("2026-12-15 12:40:00+02:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.sveitsi_aukiolo_huomenna").state == "16–20"
    assert hass.states.get("sensor.sveitsi_lampotila").state != "unavailable"

    # Onnistunut haku ei toistu ennen kuin tieto on vanhentunut.
    aioclient_mock.clear_requests()
    aioclient_mock.get(SLOPES_URL, text=SLOPES)
    freezer.move_to("2026-12-15 12:55:00+02:00")
    await entry.runtime_data.async_refresh()
    assert aioclient_mock.call_count == 1


async def test_unexpected_content_stays_in_its_source(hass: HomeAssistant, aioclient_mock) -> None:
    """Tiedotteiden muuttunut rakenne ei vie rinnetietoja."""
    aioclient_mock.get(POSTS_URL, text='[{"date": "2026-12-10T12:00:00", "title": "aukiolot"}]')
    _mock_all(aioclient_mock)
    await _setup(hass)
    assert hass.states.get("sensor.sveitsi_hissit").state == "2"
    assert hass.states.get("sensor.sveitsi_tiedote").state == "unavailable"


async def test_last_status_is_kept_for_an_hour(
    hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory, hass_storage
) -> None:
    """Häiriössä viimeisin tilanne näkyy enintään tunnin, eikä sitä tallenneta uutena. Haku toipuu itsestään."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 15:30:00+02:00")  # aukeaa klo 16
    _mock_all(aioclient_mock)
    await _setup(hass)

    async def state_at(when: str, **slopes) -> str:
        aioclient_mock.clear_requests()
        aioclient_mock.get(SLOPES_URL, **slopes)
        _mock_all(aioclient_mock)
        freezer.move_to(when)
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        return hass.states.get("sensor.sveitsi_hissit").state

    assert await state_at("2026-12-14 15:50:00+02:00", exc=TimeoutError()) == "2"
    assert await state_at("2026-12-14 16:10:00+02:00", text="<html></html>") == "2"
    assert hass.states.get("binary_sensor.sveitsi_auki_nyt").state == "on"
    assert DOMAIN not in hass_storage
    assert await state_at("2026-12-14 16:35:00+02:00", status=503) == "unavailable"
    assert await state_at("2026-12-14 16:55:00+02:00", text=SLOPES) == "2"


async def test_old_status_does_not_change_the_next_day(
    hass: HomeAssistant, aioclient_mock, freezer: FrozenDateTimeFactory
) -> None:
    """Keskiyön yli säilytetyn sivun "Tänään" koskee yhä hakupäivää."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    freezer.move_to("2026-12-14 23:50:00+02:00")
    _mock_all(aioclient_mock)
    entry = await _setup(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(SLOPES_URL, exc=TimeoutError())
    _mock_all(aioclient_mock)
    freezer.move_to("2026-12-15 00:10:00+02:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    today = hass.states.get("sensor.sveitsi_aukiolo_tanaan")
    assert today.attributes["date"] == "2026-12-15" and today.attributes["source"] == "viikko"


async def test_unknown_charset_is_an_api_error(hass: HomeAssistant) -> None:
    client = SveitsiClient(hass)
    response = MagicMock(status=200, charset="x-outo", read=AsyncMock(return_value=b"x"))
    client._session = MagicMock()
    client._session.get.return_value.__aenter__ = AsyncMock(return_value=response)
    client._session.get.return_value.__aexit__ = AsyncMock(return_value=False)
    with pytest.raises(SveitsiApiError):
        await client.slope_status()
