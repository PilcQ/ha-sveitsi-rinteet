"""Jäsenninten testit oikeilla sivuilta tallennetuilla aineistoilla (14.12.2026)."""

import json
from datetime import date, time
from pathlib import Path

import pytest

from custom_components.sveitsi_rinteet.parser import (
    Hours,
    Schedule,
    SveitsiParseError,
    hours_for,
    parse_hours_text,
    parse_post,
    parse_posts,
    parse_slopes_page,
    parse_weekly_hours,
)

FIXTURES = Path(__file__).parent / "fixtures"
SLOPES = (FIXTURES / "rinteet.html").read_text(encoding="utf-8")
CONTACT = (FIXTURES / "ota-yhteytta.html").read_text(encoding="utf-8")
POSTS = json.loads((FIXTURES / "posts.json").read_text(encoding="utf-8"))


def test_slopes_page_counters_and_header() -> None:
    status = parse_slopes_page(SLOPES)
    assert status.lifts.text == "2/5"
    assert status.slopes.text == "2/10"
    assert status.meininki.text == "6/5"
    assert status.today.text() == "16–20"


def test_slopes_page_without_counters_raises() -> None:
    with pytest.raises(SveitsiParseError):
        parse_slopes_page("<html><body>Huoltokatko</body></html>")


def test_header_closed() -> None:
    page = SLOPES.replace("TÄNÄÄN 16 - 20", "TÄNÄÄN SULJETTU")
    assert parse_slopes_page(page).today.is_open_day is False


def test_weekly_hours() -> None:
    weekly = parse_weekly_hours(CONTACT)
    assert [weekly[i].text() for i in range(7)] == ["16–20"] * 5 + ["10–16"] * 2


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("16 - 20", "16–20"),
        ("12-20.30", "12–20.30"),
        ("klo 10.30–16", "10.30–16"),
        ("Suljettu", "Suljettu"),
        ("rinteet SULJETTU", "Suljettu"),
    ],
)
def test_hours_text(text: str, expected: str) -> None:
    assert parse_hours_text(text, "x").text() == expected


def test_christmas_post_2026() -> None:
    ex = parse_posts(POSTS)
    assert ex[date(2026, 12, 24)].text() == "Suljettu"
    assert ex[date(2026, 12, 24)].note == "Jouluaatto"
    assert ex[date(2026, 12, 25)].text() == "Suljettu"
    assert ex[date(2026, 12, 27)].text() == "10–18"
    assert ex[date(2026, 12, 30)].text() == "10–20"
    # Vuodenvaihde: 31.12.-1.1. jatkuu seuraavalle vuodelle
    assert ex[date(2026, 12, 31)].text() == "Suljettu"
    assert ex[date(2027, 1, 1)].text() == "Suljettu"
    assert ex[date(2027, 1, 2)].text() == "10–18"
    assert ex[date(2027, 1, 6)].note == "Loppiainen"
    assert ex[date(2027, 1, 8)].text() == "10–20"
    assert ex[date(2027, 1, 8)].link.endswith("/joulunajan-aukiolot-2/")


@pytest.mark.parametrize(
    ("link", "expected"),
    [
        ("https://sveitsinhiihtokeskus.fi/x/", "https://sveitsinhiihtokeskus.fi/x/"),
        ("javascript:alert(1)", None),
        ("http://sveitsinhiihtokeskus.fi/x/", None),
        ("https://sveitsinhiihtokeskus.fi.example.com/", None),
        ("https://example.com/", None),
        (["https://sveitsinhiihtokeskus.fi/"], None),
        (None, None),
    ],
)
def test_post_link_only_to_ski_centre(link, expected: str | None) -> None:
    post = {"id": 1, "date": "2026-12-01T10:00:00", "link": link, "title": {"rendered": "Aukiolot"},
            "content": {"rendered": "<p>24.12. Suljettu</p>"}}
    hours = parse_posts([post])[date(2026, 12, 24)]
    assert hours.text() == "Suljettu"  # aukiolo säilyy, vaikka linkki hylätään
    assert hours.link == expected


def test_rental_and_parking_hours_ignored() -> None:
    ex = parse_posts(POSTS)
    # Vuokraamon (24.-27.11.) ja parkkipaikan (2.4.) aukiolot eivät ole rinteiden.
    assert date(2026, 11, 24) not in ex
    assert date(2026, 4, 2) not in ex
    # 23.12.2025: rinteet suljettu, vaikka vuokraamo auki 18-20
    assert ex[date(2025, 12, 23)].text() == "Suljettu"


def test_holiday_period_with_weekday_lines() -> None:
    ex = parse_posts(POSTS)
    assert ex[date(2026, 2, 16)].text() == "10–20"  # ma
    assert ex[date(2026, 2, 21)].text() == "10–18"  # la
    assert ex[date(2026, 2, 25)].text() == "12–20.30"


def test_closed_range_with_years() -> None:
    ex = parse_post(
        '<p>Sveitsin Hiihtokeskus on suljettu 31.12.2025-1.1.2026. </p>', date(2025, 12, 30)
    )
    assert set(ex) == {date(2025, 12, 31), date(2026, 1, 1)}
    assert ex[date(2025, 12, 31)].note is None


def test_newer_post_wins() -> None:
    old = {"id": 1, "date": "2026-12-01T10:00:00", "title": {"rendered": "Aukiolot"},
           "content": {"rendered": "<p>24.12. 10-14</p>"}}
    new = {"id": 2, "date": "2026-12-10T10:00:00", "title": {"rendered": "Aukiolot"},
           "content": {"rendered": "<p>24.12. Suljettu</p>"}}
    assert parse_posts([new, old])[date(2026, 12, 24)].text() == "Suljettu"


def test_event_posts_without_opening_words_ignored() -> None:
    post = {"id": 3, "date": "2026-12-01T10:00:00", "title": {"rendered": "Lasten päivä"},
            "content": {"rendered": "<p>La 19.12. klo 12-14 ohjelmaa lapsille</p>"}}
    assert parse_posts([post]) == {}


def test_hours_for_precedence() -> None:
    weekly = {i: Hours(time(16), time(20), "viikko") for i in range(7)}
    xmas = date(2026, 12, 24)
    schedule = Schedule(weekly, {xmas: Hours(None, None, "poikkeus", "Jouluaatto")})
    header = Hours(time(16), time(20), "sivu")
    closed_header = Hours(None, None, "sivu")
    # Poikkeus voittaa sivun yläkulman kellonajat
    assert hours_for(xmas, schedule, header, xmas).source == "poikkeus"
    # Yläkulman "suljettu" voittaa kaiken
    monday = date(2026, 12, 14)
    assert hours_for(monday, schedule, closed_header, monday).text() == "Suljettu"
    # Eilinen yläkulma ei koske tätä päivää
    assert hours_for(monday, schedule, closed_header, date(2026, 12, 13)).source == "viikko"


def test_fmi_forecast_nearest_hour():
    from datetime import datetime, timezone

    from custom_components.sveitsi_rinteet.weather_fmi import forecast_url, nearest, parse_forecast

    hours = parse_forecast((FIXTURES / "fmi.xml").read_text(encoding="utf-8"))
    assert [hour.time.hour for hour in hours] == [9, 10, 11, 12]  # pelkkä lumihavainto klo 8 ei ole ennuste
    now = datetime(2026, 12, 15, 10, 20, tzinfo=timezone.utc)
    weather = nearest(hours, now)
    assert weather.time == datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
    assert weather.temperature == -6.77
    assert weather.symbol == 3 and weather.condition == "cloudy" and weather.description == "Pilvistä"
    assert (weather.feels_like, weather.wind, weather.gust, weather.precipitation_probability) == (-10.6, 2.8, 5.7, 12.4)
    # Liian kaukana nykyhetkestä: ei vanhentunutta säätä.
    assert nearest(hours, datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)) is None
    assert nearest([], now) is None
    url = forecast_url(now)
    assert "starttime=2026-12-15T10%3A00%3A00Z" in url and "latlon=60.634%2C24.836" in url
    assert "endtime=2026-12-23T10%3A00%3A00Z" in url  # 8 vrk viikkonäkymää varten


def test_fmi_snow():
    from datetime import datetime, timezone

    import pytest

    from custom_components.sveitsi_rinteet.weather_fmi import FmiParseError, parse_snow, snow_url

    xml = (FIXTURES / "fmi.xml").read_text(encoding="utf-8")
    snow = parse_snow(xml)  # klo 10 arvo puuttuu vielä
    assert snow.depth == 8.0 and snow.time == datetime(2026, 12, 15, 9, 0, tzinfo=timezone.utc)
    assert parse_snow(xml.replace(">8.0<", ">-1.0<")).depth == 0  # lumeton maa
    assert parse_snow(xml.replace("snow_aws", "muu")) is None
    with pytest.raises(FmiParseError):
        parse_snow("<ExceptionReport/>")
    with pytest.raises(FmiParseError):
        parse_snow("ei xml:ää")
    url = snow_url(datetime(2026, 12, 15, 10, 20, tzinfo=timezone.utc))
    assert "fmisid=101130" in url and "starttime=2026-12-15T04%3A00%3A00Z" in url


def test_latest_news():
    import json

    from custom_components.sveitsi_rinteet.parser import parse_latest_news

    posts = json.loads((FIXTURES / "posts.json").read_text(encoding="utf-8"))
    news = parse_latest_news(posts)
    assert news.title == "Joulunajan aukiolot"
    assert news.published.isoformat() == "2026-12-10T12:33:53+02:00"
    assert news.link == "https://sveitsinhiihtokeskus.fi/ajankohtaista/joulunajan-aukiolot-2/"
    assert parse_latest_news(posts[::-1]) == news
    post = {"date": "2026-12-17T08:00:00", "link": "https://sveitsinhiihtokeskus.fi/x/",
            "title": {"rendered": "lumi &amp; aurinko &#8211; <b>auki</b>"}}
    assert parse_latest_news([post, *posts]).title == "Lumi & aurinko – auki"
    assert parse_latest_news([{**post, "link": "javascript:alert(1)"}, {"title": None}]) is None


def test_fmi_day_summary():
    from datetime import datetime, timedelta, timezone

    from custom_components.sveitsi_rinteet.weather_fmi import Weather, day_summary

    start = datetime(2026, 12, 20, 8, 0, tzinfo=timezone.utc)

    def day(symbols, temps):
        return [Weather(start + timedelta(hours=i), t, s) for i, (s, t) in enumerate(zip(symbols, temps))]

    end = start + timedelta(hours=8)
    # Yleisin symboli voittaa, kun sadetta on vähän.
    summary = day_summary(day([3, 3, 3, 3, 3, 3, 3, 51], [-2, -1, 0, 1, 2, 1, 0, -1]), start, end)
    assert summary["condition"] == "cloudy" and summary["description"] == "Pilvistä"
    assert (summary["temperature"], summary["temp_min"], summary["temp_max"]) == (0.0, -2, 2)
    # Sade näkyy, jos sitä on ainakin neljänneksessä tunneista.
    summary = day_summary(day([3, 3, 3, 3, 3, 3, 51, 52], [0] * 8), start, end)
    assert summary["symbol"] in (51, 52) and summary["condition"] == "snowy"
    # Aukioloajan ulkopuoliset tunnit eivät vaikuta.
    hours = day([1, 1, 32, 32, 32, 32], [5, 5, 1, 1, 1, 1])
    assert day_summary(hours, start, start + timedelta(hours=2))["condition"] == "sunny"
    assert day_summary(hours, end, end + timedelta(hours=1)) is None


def test_fmi_uv_index():
    from datetime import datetime, timezone

    from custom_components.sveitsi_rinteet.weather_fmi import Uv, parse_uv, uv_index, uv_url

    uv = parse_uv((FIXTURES / "fmi-uv.xml").read_text(encoding="utf-8"))
    assert uv == Uv(datetime(2026, 6, 21, 9, 0, tzinfo=timezone.utc), 5.4)
    assert uv_index(uv, datetime(2026, 6, 21, 9, 5, tzinfo=timezone.utc)) == 5
    assert uv_index(Uv(uv.time, 2.5), uv.time) == 3
    assert uv_index(Uv(uv.time, 6.6), uv.time) == 7
    assert uv_index(uv, datetime(2026, 6, 21, 10, 30, tzinfo=timezone.utc)) is None  # vanha mittaus
    assert uv_index(None, uv.time) is None
    december = parse_uv((FIXTURES / "fmi-uv-joulukuu.xml").read_text(encoding="utf-8"))
    assert uv_index(december, datetime(2026, 12, 15, 10, 10, tzinfo=timezone.utc)) == 0
    url = uv_url(datetime(2026, 6, 21, 9, 7, tzinfo=timezone.utc))
    assert "fmi%3A%3Aobservations%3A%3Aradiation%3A%3Asimple" in url and "parameters=UVB_U" in url
    assert "endtime=2026-06-21T09%3A00%3A00Z" in url


def test_fmi_uv_missing():
    import pytest

    from custom_components.sveitsi_rinteet.weather_fmi import FmiParseError, parse_uv

    xml = (FIXTURES / "fmi-uv.xml").read_text(encoding="utf-8")
    import re

    assert parse_uv(re.sub(r"<BsWfs:ParameterValue>[^<]*<", "<BsWfs:ParameterValue>NaN<", xml)) is None
    assert parse_uv((FIXTURES / "fmi.xml").read_text(encoding="utf-8")) is None  # ei UV-arvoja
    with pytest.raises(FmiParseError):
        parse_uv("<ExceptionReport/>")
