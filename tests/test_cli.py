import datetime as dt

import pytest
from conftest import hourly

from weather import cli
from weather.cli import TZ, main

FORECAST = "api.open-meteo.com"
ARCHIVE = "archive-api.open-meteo.com"
GEO = "geocoding-api.open-meteo.com"


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(cli, "now", lambda: dt.datetime(2026, 11, 28, 14, 35, tzinfo=TZ))


@pytest.fixture
def places(monkeypatch, tmp_path):
    (tmp_path / "home").write_text("52.3731,4.8932\n")
    (tmp_path / "places").write_text("groningen 53.2194,6.5665\ngron 53.2194,6.5665\n")
    monkeypatch.setenv("WEATHER_HOME_FILE", str(tmp_path / "home"))
    monkeypatch.setenv("WEATHER_PLACES_FILE", str(tmp_path / "places"))


def test_help_lists_the_names(places, capsys):
    with pytest.raises(SystemExit) as exit_:
        main(["--help"])
    assert exit_.value.code == 0
    out = capsys.readouterr().out
    assert "home, groningen, gron" in out and "default home" in out


def test_help_command(places, capsys):
    assert main(["help"]) == 0
    assert "home, groningen, gron" in capsys.readouterr().out


def test_defaults_to_today_at_home(places, api, capsys):
    api.answer(FORECAST, hourly("2026-11-28"))
    assert main([]) == 0
    out = capsys.readouterr().out
    assert out.startswith("home · Sat 28 Nov 2026 · forecast\n\ntime ")
    assert out.count("\n") == 2 + 1 + 24
    assert api.calls[0][1]["latitude"] == "52.3731"


def test_now_is_the_current_hour(places, api, capsys):
    api.answer(FORECAST, hourly("2026-11-28"))
    assert main(["now", "-l", "gron"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "gron · Sat 28 Nov 2026 · 14:35 · forecast"
    assert len(lines) == 4 and lines[3].startswith("14:00")


def test_window_summary_with_location_first(places, api, capsys):
    api.answer(FORECAST, hourly("2026-11-28", days=2))
    assert main(["-l", "groningen", "window", "+1", "8-10"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("groningen · Sun 29 Nov 2026 · 08:00–10:00 · forecast\n\n")
    assert "temp     8.0-10.0 C   mean 9.0" in out


def test_negative_day_is_a_date_not_a_flag(places, api, capsys):
    api.answer(ARCHIVE, hourly("2026-11-25", prob=False))
    assert main(["day", "-3", "12-13"]) == 0
    assert capsys.readouterr().out.startswith("home · Wed 25 Nov 2026 · 12:00–13:00 · archive")


def test_geocodes_what_it_does_not_know(places, api, capsys):
    api.answer(
        GEO,
        {
            "results": [
                {
                    "name": "Zwolle",
                    "admin1": "Overijssel",
                    "country_code": "NL",
                    "latitude": 52.5125,
                    "longitude": 6.09444,
                }
            ]
        },
    )
    api.answer(FORECAST, hourly("2026-11-28"))
    assert main(["today", "-l", "Zwolle"]) == 0
    assert capsys.readouterr().out.startswith("Zwolle, Overijssel · Sat 28 Nov")
    assert api.calls[1][1]["latitude"] == "52.5125"


def test_unknown_place(places, api, capsys):
    api.answer(GEO, {}, {})
    assert main(["-l", "Qwxz"]) == 1
    assert (
        capsys.readouterr().err
        == "weather: no place called 'Qwxz' (try home, groningen, gron, lat,lon)\n"
    )


def test_no_home_needs_a_location(capsys):
    assert main([]) == 1
    assert "WEATHER_HOME_FILE" in capsys.readouterr().err


def test_bad_input_fails_before_any_request(places, api, capsys):
    assert main(["day", "soon"]) == 1
    assert main(["today", "25-26"]) == 1
    assert api.calls == []


@pytest.mark.parametrize("argv", [["window", "+1"], ["now", "x"], ["day"], ["forecast"]])
def test_wrong_arguments(places, argv):
    with pytest.raises(SystemExit) as exit_:
        main(argv)
    assert exit_.value.code == 2
