"""Muutos edelliseen aukiolopäivään."""

from datetime import date

from custom_components.sveitsi_rinteet.history import change, record
from custom_components.sveitsi_rinteet.parser import Counter, SlopeStatus

WED, SAT, SUN = date(2026, 12, 23), date(2026, 12, 26), date(2026, 12, 27)


def _status(lifts: int | None, slopes: int | None) -> SlopeStatus:
    return SlopeStatus(Counter(lifts, 5) if lifts is not None else None, Counter(slopes, 10) if slopes is not None else None)


def test_change_to_previous_open_day() -> None:
    counts = record({}, WED, _status(3, 4))
    assert change(counts, "slopes", 4, WED) is None  # ensimmäinen päivä
    counts = record(counts, SAT, _status(3, 5))
    assert change(counts, "slopes", 5, SAT) == (1, WED)
    assert change(counts, "lifts", 3, SAT) == (0, WED)
    counts = record(counts, SUN, _status(2, 5))
    assert list(counts) == ["2026-12-26", "2026-12-27"]
    assert change(counts, "lifts", 2, SUN) == (-1, SAT)


def test_last_count_of_the_day_wins_and_missing_counter_keeps_old() -> None:
    counts = record(record({}, WED, _status(3, 4)), WED, _status(None, 5))
    assert counts == {"2026-12-23": {"lifts": 3, "slopes": 5}}


def test_long_break_is_not_compared() -> None:
    assert change(record({}, WED, _status(3, 4)), "slopes", 2, date(2027, 1, 7)) is None
