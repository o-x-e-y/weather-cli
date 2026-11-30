import datetime as dt

import pytest

from weather.errors import WeatherError
from weather.places import Place
from weather.render import compass, header, mean_direction, summary, table, window_label


def row(time, **kw):
    return {
        "time": time,
        "temp": 1.0,
        "feels": -3.0,
        "rh": 80,
        "rain": 0.0,
        "prob": 0,
        "cloud": 100,
        "wind": 9.7,
        "gust": 16.9,
        "dir": 112,
    } | kw


@pytest.mark.parametrize(
    ("deg", "name"),
    [(0, "N"), (11.2, "N"), (11.25, "NNE"), (112, "ESE"), (350, "N"), (359.9, "N"), (270, "W")],
)
def test_compass(deg, name):
    assert compass(deg) == name


def test_mean_direction_wraps_around_north():
    assert compass(mean_direction([350, 10])) == "N"
    assert round(mean_direction([80, 100])) == 90


def test_header():
    assert (
        header(Place("home", 0, 0), dt.date(2026, 11, 28), window_label((8, 10)), "forecast")
        == "home · Sat 28 Nov 2026 · 08:00–10:00 · forecast\n"
    )


def test_table():
    assert table([row("08:00"), row("09:00", temp=-10.5, rain=1.2, prob=None, dir=270)]) == (
        "time   temp     feels   rain    prob  cloud  wind  gust  dir\n"
        "08:00  1.0 C    -3.0 C  -       0%    100%   9.7   16.9  ESE\n"
        "09:00  -10.5 C  -3.0 C  1.2 mm  -     100%   9.7   16.9  W"
    )


def test_summary_forecast():
    rows = [
        row(
            "12:00",
            temp=20.0,
            feels=19.0,
            rain=0.2,
            prob=30,
            cloud=40,
            rh=60,
            wind=10.0,
            gust=25.0,
            dir=350,
        ),
        row(
            "13:00",
            temp=23.0,
            feels=22.5,
            rain=0.3,
            prob=55,
            cloud=61,
            rh=71,
            wind=14.0,
            gust=30.0,
            dir=10,
        ),
    ]
    assert summary(rows) == (
        "  temp     20.0-23.0 C   mean 21.5\n"
        "  feels    19.0-22.5 C\n"
        "  rain     0.5 mm total, peak probability 55%\n"
        "  wind     10.0-14.0 km/h from N, gusting 30.0\n"
        "  cloud    50%   humidity 66%\n"
        "\n"
        "  head unit will read roughly 22.5 C over this window."
    )


def test_summary_archive_is_measured():
    assert "0.0 mm (measured)" in summary([row("12:00", prob=None)])


def test_summary_needs_hours():
    with pytest.raises(WeatherError, match=r"no hours"):
        summary([])
