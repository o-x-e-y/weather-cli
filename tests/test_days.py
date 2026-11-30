import datetime as dt

import pytest

from weather.days import in_window, parse_window, resolve_date
from weather.errors import WeatherError

TODAY = dt.date(2026, 11, 28)


@pytest.mark.parametrize(
    ("text", "day"),
    [
        ("today", TODAY),
        ("tomorrow", dt.date(2026, 11, 29)),
        ("yesterday", dt.date(2026, 11, 27)),
        ("+3", dt.date(2026, 12, 1)),
        ("-28", dt.date(2026, 10, 31)),
        ("2026-08-13", dt.date(2026, 8, 13)),
    ],
)
def test_resolve_date(text, day):
    assert resolve_date(text, TODAY) == day


@pytest.mark.parametrize("text", ["soon", "2026-02-30", "13-08-2026", "+"])
def test_bad_date(text):
    with pytest.raises(WeatherError, match=r"cannot read date"):
        resolve_date(text, TODAY)


def test_window():
    assert parse_window("08-10") == (8, 10)
    assert parse_window("8-10") == (8, 10)


@pytest.mark.parametrize("text", ["8", "10-08", "8-24", "a-b"])
def test_bad_window(text):
    with pytest.raises(WeatherError, match=r"cannot read window"):
        parse_window(text)


def test_in_window_is_inclusive():
    rows = [{"time": f"{h:02}:00"} for h in range(24)]
    assert [r["time"] for r in in_window(rows, (8, 10))] == ["08:00", "09:00", "10:00"]
    assert in_window(rows, None) == rows
