"""Hissi- ja rinnemäärien muutos edelliseen aukiolopäivään."""

from __future__ import annotations

from datetime import date, timedelta

from .parser import SlopeStatus

KEYS = ("lifts", "slopes")
# Tätä vanhempaan päivään ei verrata: tauko on silloin ollut pitkä tai kausi on vaihtunut.
MAX_AGE = timedelta(days=14)

# Päivä (ISO) → viimeksi aukioloaikana nähdyt määrät.
type Counts = dict[str, dict[str, int]]


def record(counts: Counts, day: date, status: SlopeStatus) -> Counts:
    """Lisää päivän määrät. Kaksi viimeisintä päivää riittää: tämä ja edellinen aukiolopäivä."""
    seen = {key: counter.open for key in KEYS if (counter := getattr(status, key))}
    merged = {**counts, day.isoformat(): {**counts.get(day.isoformat(), {}), **seen}}
    return {d: merged[d] for d in sorted(merged)[-2:]}


def change(counts: Counts, key: str, current: int, day: date) -> tuple[int, date] | None:
    """Muutos ja vertailupäivä, tai None jos vertailtavaa ei ole."""
    earlier = [d for d in counts if d < day.isoformat() and key in counts[d]]
    if not earlier:
        return None
    since = max(earlier)
    since_day = date.fromisoformat(since)
    if day - since_day > MAX_AGE:
        return None
    return current - counts[since][key], since_day
