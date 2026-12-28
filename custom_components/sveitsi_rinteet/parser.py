"""Jäsentimet sveitsinhiihtokeskus.fi:n sivuille.

Ei riipu Home Assistantista, joten nämä voi testata erikseen.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

BASE_URL = "https://sveitsinhiihtokeskus.fi"
SLOPES_URL = f"{BASE_URL}/rinteet/"
HOURS_URL = f"{BASE_URL}/ota-yhteytta/"
POSTS_URL = f"{BASE_URL}/wp-json/wp/v2/posts?per_page=20&_fields=id,date,link,title,content"

WEEKDAYS = {"ma": 0, "ti": 1, "ke": 2, "to": 3, "pe": 4, "la": 5, "su": 6}

# Tiedotteet, joissa on aukioloaikoja. Muita (tapahtumat, kampanjat) ei lueta.
OPENING_POST = re.compile(r"aukiolo|suljettu|avoinna|\bauki\b", re.I)
# Rivit tai otsikot, jotka koskevat muuta kuin rinteitä.
NOT_SLOPES = re.compile(r"vuokraamo|parkki|ravintola(?! auki)|myynti|kahvila", re.I)
CLOSED = re.compile(r"suljettu|kiinni", re.I)

_HOURS = re.compile(
    r"(?<![\d.])(\d{1,2})(?:[.:](\d{2}))?\s*[-–—]\s*(\d{1,2})(?:[.:](\d{2}))?(?![\d.]*\d\.)"
)
_YEAR = r"(?:(\d{4})\b)?"
# 24.12. | 26.-27.12. | 31.12.-1.1. | 31.12.2025-1.1.2026 | 16.2.-22.2.2026
_DATES = re.compile(
    r"(?<![\d.])(\d{1,2})\.(?:(\d{1,2})\." + _YEAR + r")?"
    r"(?:\s*[-–]\s*(\d{1,2})\.(\d{1,2})\." + _YEAR + r")?"
)
_WEEKDAY_RANGE = re.compile(r"^\s*(ma|ti|ke|to|pe|la|su)(?:\s*[-–]\s*(ma|ti|ke|to|pe|la|su))?\b", re.I)


class SveitsiParseError(Exception):
    """Sivulta ei löytynyt odotettua tietoa."""


@dataclass(frozen=True)
class Hours:
    """Yhden päivän aukiolo. opens/closes None = suljettu."""

    opens: time | None
    closes: time | None
    source: str
    note: str | None = None
    link: str | None = None

    @property
    def is_open_day(self) -> bool:
        return self.opens is not None and self.closes is not None

    def text(self) -> str:
        if not self.is_open_day:
            return "Suljettu"
        return f"{_fmt(self.opens)}–{_fmt(self.closes)}"


def _fmt(value: time) -> str:
    return f"{value.hour}" if value.minute == 0 else f"{value.hour}.{value.minute:02d}"


@dataclass
class Counter:
    open: int
    total: int

    @property
    def text(self) -> str:
        return f"{self.open}/{self.total}"


@dataclass
class SlopeStatus:
    lifts: Counter | None = None
    slopes: Counter | None = None
    meininki: Counter | None = None
    today: Hours | None = None  # sivun yläkulman "TÄNÄÄN 16 - 20"


@dataclass
class Schedule:
    weekly: dict[int, Hours] = field(default_factory=dict)
    exceptions: dict[date, Hours] = field(default_factory=dict)


def _soup(page: str) -> BeautifulSoup:
    return BeautifulSoup(page, "html.parser")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text).replace("\xa0", " ")).strip()


def parse_counter(text: str) -> Counter | None:
    if m := re.search(r"(\d+)\s*/\s*(\d+)", text):
        return Counter(int(m[1]), int(m[2]))
    return None


def parse_hours_text(text: str, source: str, note: str | None = None, link: str | None = None) -> Hours | None:
    """'16 - 20', '12-20.30', 'Suljettu' -> Hours. Muuten None."""
    text = _clean(text)
    hours = _HOURS.search(text)
    closed = CLOSED.search(text)
    if closed and (not hours or closed.start() < hours.start()):
        return Hours(None, None, source, note, link)
    if not hours:
        return None
    h1, m1, h2, m2 = hours.groups()
    try:
        opens = time(int(h1), int(m1 or 0))
        closes = time(int(h2) % 24, int(m2 or 0))
    except ValueError:
        return None
    return Hours(opens, closes, source, note, link)


def parse_slopes_page(page: str) -> SlopeStatus:
    """Rinteet-sivun laskurit ja yläkulman päivän aukiolo."""
    soup = _soup(page)
    status = SlopeStatus()
    for column in soup.select(".card-grid__card--status-card__content__column"):
        label = column.find("h3")
        value = column.find("span")
        if not label or not value:
            continue
        name = _clean(label.get_text()).upper()
        counter = parse_counter(value.get_text())
        if "HISSI" in name:
            status.lifts = counter
        elif "RINTEE" in name:
            status.slopes = counter
        elif "MEININKI" in name:
            status.meininki = counter
    if status.lifts is None and status.slopes is None:
        raise SveitsiParseError("Hissi- ja rinnelaskureita ei löytynyt sivulta")
    status.today = parse_header_today(soup)
    return status


def parse_header_today(soup: BeautifulSoup) -> Hours | None:
    for box in soup.select(".page-header__cards--top .box--rectangle"):
        text = _clean(box.get_text())
        if text.upper().startswith(("TÄNÄÄN", "TANAAN")):
            return parse_hours_text(text, "sivu")
    return None


def parse_weekly_hours(page: str) -> dict[int, Hours]:
    """Ota yhteyttä -sivun aukiolotaulukko (Ma–Su)."""
    soup = _soup(page)
    heading = soup.find(id="aukiolot")
    table = heading.find_next("table") if heading else None
    if table is None:
        raise SveitsiParseError("Aukiolotaulukkoa ei löytynyt")
    weekly: dict[int, Hours] = {}
    for row in table.find_all("tr"):
        cells = row.find_all(["th", "td"])
        if len(cells) < 2:
            continue
        day = _clean(cells[0].get_text()).lower()[:2]
        if day not in WEEKDAYS:
            continue
        text = _clean(cells[1].get_text())
        hours = parse_hours_text(text, "viikko") or (
            Hours(None, None, "viikko") if text in ("", "-", "–") else None
        )
        if hours:
            weekly[WEEKDAYS[day]] = hours
    if not weekly:
        raise SveitsiParseError("Aukiolotaulukko oli tyhjä")
    return weekly


def _resolve_year(day: int, month: int, year: str | None, ref: date) -> date:
    if year:
        return date(int(year), month, day)
    candidate = date(ref.year, month, day)
    if candidate < ref - timedelta(days=60):
        candidate = date(ref.year + 1, month, day)
    return candidate


def _date_range(match: re.Match, ref: date) -> list[date] | None:
    d1, m1, y1, d2, m2, y2 = match.groups()
    try:
        if d2:  # alue
            end = _resolve_year(int(d2), int(m2), y2, ref)
            if m1:
                start = _resolve_year(int(d1), int(m1), y1 or (y2 if int(m1) <= int(m2) else None), ref)
            else:
                start = date(end.year, end.month, int(d1))
            if start > end:
                start = start.replace(year=end.year - 1) if start.year == end.year else start
            if start > end or (end - start).days > 120:
                return None
            return [start + timedelta(days=i) for i in range((end - start).days + 1)]
        if not m1:
            return None
        return [_resolve_year(int(d1), int(m1), y1, ref)]
    except ValueError:
        return None


_DAY_NAMES = re.compile(r"^(maanantai|tiistai|keskiviikko|torstai|perjantai|lauantai|sunnuntai)", re.I)
_SKIP_WORDS = {"rinteet", "klo", "auki", "avoinna", "jälleen", "taas"}


def _note(text: str) -> str | None:
    """'Jouluaatto Suljettu' -> 'Jouluaatto', 'TI Loppiainen' -> 'Loppiainen'."""
    run: list[str] = []
    for word in re.findall(r"[A-Za-zÅÄÖåäö]+", text):
        usable = (
            len(word) >= 3
            and word[0].isupper()
            and not CLOSED.fullmatch(word)
            and not _DAY_NAMES.match(word)
            and word.lower() not in _SKIP_WORDS
            and not word.lower().startswith(("sveitsi", "hiihtokesk"))
            and not word.isupper()
        )
        if usable:
            run.append(word)
        elif run:
            break
    return " ".join(run) or None


def _paragraphs(content: str) -> list[str]:
    soup = _soup(content)
    blocks = soup.find_all(["p", "li", "h2", "h3", "h4"]) or [soup]
    lines: list[str] = []
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in blocks:
        for part in block.get_text(" ").split("\n"):
            if text := _clean(part):
                lines.append(text)
    return lines


def parse_post(content: str, published: date, link: str | None = None) -> dict[date, Hours]:
    """Poimii tiedotteesta päiväkohtaiset poikkeusaukiolot.

    Tunnistaa esim. "24.12. Jouluaatto Suljettu", "26.-27.12. 10-18",
    "31.12.2025-1.1.2026 suljettu", "KE 25.2. 12-20.30" sekä jakson
    "Hiihtoloman aukioloajat 16.2.-22.2.2026" + "MA-PE 10-20" / "LA-SU 10-18".
    """
    result: dict[date, Hours] = {}
    skip_section = False
    period: list[date] | None = None
    for line in _paragraphs(content):
        # "23.12. rinteet SULJETTU / vuokraamo ... 18-20": vain ensimmäinen osa koskee rinteitä.
        line = line.split(" / ")[0]
        dates_match = _DATES.search(line)
        dates = _date_range(dates_match, published) if dates_match else None
        rest = (line[: dates_match.start()] + " " + line[dates_match.end():]) if dates_match else line
        hours = parse_hours_text(rest, "poikkeus", link=link)

        if not dates:
            weekday = _WEEKDAY_RANGE.match(line)
            if weekday and hours and period and not skip_section:
                first = WEEKDAYS[weekday[1].lower()]
                last = WEEKDAYS[(weekday[2] or weekday[1]).lower()]
                for day in period:
                    if first <= day.weekday() <= last:
                        result[day] = hours
                continue
            if line.endswith(":") or not hours:
                # Väliotsikko: "Snow Plaza parkki avoinna:", "Rinteet taas avoinna:"
                skip_section = bool(NOT_SLOPES.search(line))
                period = None
            continue

        if NOT_SLOPES.search(line) and not re.search(r"rintee", line, re.I):
            continue
        if skip_section:
            continue
        if hours is None:
            if len(dates) > 1 and re.search(r"aukiolo", line, re.I):
                period = dates  # jakson viikkoaukiolot seuraavilla riveillä
            continue
        hours = Hours(hours.opens, hours.closes, "poikkeus", _note(rest), link)
        for day in dates:
            result[day] = hours
    return result


def _safe_link(link: object) -> str | None:
    """Vain hiihtokeskuksen oma osoite kelpaa: linkki päätyy kortille ja ilmoituksiin."""
    return link if isinstance(link, str) and link.startswith(f"{BASE_URL}/") else None


def parse_posts(posts: list[dict]) -> dict[date, Hours]:
    """WordPressin REST-rajapinnan tiedotteet, vanhimmasta uusimpaan: uudempi voittaa."""
    exceptions: dict[date, Hours] = {}
    items = []
    for post in posts:
        try:
            published = datetime.fromisoformat(post["date"]).date()
        except (KeyError, TypeError, ValueError):
            continue
        title = _clean((post.get("title") or {}).get("rendered", ""))
        content = (post.get("content") or {}).get("rendered", "")
        if NOT_SLOPES.search(title) or not OPENING_POST.search(title + " " + content):
            continue
        items.append((published, post.get("id", 0), content, _safe_link(post.get("link"))))
    for published, _id, content, link in sorted(items):
        exceptions.update(parse_post(content, published, link))
    return exceptions


@dataclass(frozen=True)
class News:
    """Hiihtokeskuksen tiedote: vain otsikko ja linkki."""

    title: str
    published: datetime
    link: str


def parse_latest_news(posts: list[dict]) -> News | None:
    """Uusin tiedote. Sivusto kirjoittaa osan otsikoista pienellä alkukirjaimella."""
    found = []
    for post in posts:
        try:
            published = datetime.fromisoformat(post["date"])
            title = _clean(re.sub(r"<[^>]*>", "", post["title"]["rendered"]))
            link = _safe_link(post["link"])
        except (KeyError, TypeError, ValueError):
            continue
        if title and link:
            found.append((published, title, link))
    if not found:
        return None
    published, title, link = max(found)
    # WordPress antaa ajan Suomen aikana ilman aikavyöhykettä.
    return News(title[0].upper() + title[1:], published.replace(tzinfo=ZoneInfo("Europe/Helsinki")), link)


def hours_for(day: date, schedule: Schedule, header: Hours | None, header_date: date | None) -> Hours | None:
    """Päivän aukiolo.

    Järjestys: sivun 'TÄNÄÄN Suljettu' > tiedotteen poikkeus > sivun 'TÄNÄÄN x-y' > viikkotaulukko.
    """
    header_today = header if header is not None and header_date == day else None
    if header_today is not None and not header_today.is_open_day:
        return header_today
    if day in schedule.exceptions:
        return schedule.exceptions[day]
    if header_today is not None:
        return header_today
    return schedule.weekly.get(day.weekday())
