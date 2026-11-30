import datetime as dt
import io
from urllib.error import HTTPError, URLError

import pytest
from conftest import hourly

from weather import openmeteo
from weather.errors import WeatherError
from weather.places import Place

AMS = Place("ams", 52.37, 4.89)
TODAY = dt.date(2026, 11, 28)
FORECAST = "api.open-meteo.com"
ARCHIVE = "archive-api.open-meteo.com"
GEO = "geocoding-api.open-meteo.com"


def http(code, body=b'{"error": true, "reason": "Parameter is bad"}'):
    return HTTPError("https://x", code, "msg", None, io.BytesIO(body))


def test_retries_once_on_503(api):
    api.answer(FORECAST, http(503, b"<html>"), hourly("2026-11-28"))
    assert len(openmeteo.hours(AMS, TODAY, TODAY)) == 24
    assert len(api.calls) == 2


def test_retries_once_on_network_error(api):
    api.answer(FORECAST, URLError("down"), hourly("2026-11-28"))
    assert len(openmeteo.hours(AMS, TODAY, TODAY)) == 24


def test_gives_up_after_the_retry(api):
    api.answer(FORECAST, http(503, b"<html>"), http(503, b"<html>"))
    with pytest.raises(WeatherError, match=r"HTTP 503"):
        openmeteo.hours(AMS, TODAY, TODAY)


def test_client_error_shows_the_reason_without_retrying(api):
    api.answer(FORECAST, http(400))
    with pytest.raises(WeatherError, match=r"HTTP 400: Parameter is bad"):
        openmeteo.hours(AMS, TODAY, TODAY)
    assert len(api.calls) == 1


def test_forecast_asks_for_enough_days_and_keeps_one(api):
    api.answer(FORECAST, hourly("2026-11-28", days=3))
    rows = openmeteo.hours(AMS, TODAY + dt.timedelta(days=2), TODAY)
    _, query = api.calls[0]
    assert query["forecast_days"] == "3" and query["timezone"] == "Europe/Amsterdam"
    assert "precipitation_probability" in query["hourly"]
    assert len(rows) == 24 and rows[13] == {
        "time": "13:00",
        "temp": 13.0,
        "feels": 11.0,
        "rh": 80,
        "rain": 0.0,
        "prob": 10,
        "cloud": 50,
        "wind": 10.0,
        "gust": 20.0,
        "dir": 90,
    }


def test_beyond_the_horizon(api):
    with pytest.raises(WeatherError, match=r"16-day forecast horizon"):
        openmeteo.hours(AMS, TODAY + dt.timedelta(days=16), TODAY)
    assert api.calls == []


def test_past_dates_come_from_the_archive(api):
    api.answer(ARCHIVE, hourly("2026-11-20", prob=False))
    rows = openmeteo.hours(AMS, dt.date(2026, 11, 20), TODAY)
    host, query = api.calls[0]
    assert host == ARCHIVE
    assert query["start_date"] == query["end_date"] == "2026-11-20"
    assert "precipitation_probability" not in query["hourly"]
    assert rows[0]["prob"] is None


def test_archive_not_there_yet(api):
    api.answer(ARCHIVE, hourly("2026-11-27", prob=False, temperature_2m=[None] * 24))
    with pytest.raises(WeatherError, match=r"no data for 2026-11-27 yet"):
        openmeteo.hours(AMS, dt.date(2026, 11, 27), TODAY)


def test_source():
    assert openmeteo.source(TODAY - dt.timedelta(days=1), TODAY) == "archive"
    assert openmeteo.source(TODAY, TODAY) == "forecast"


def test_geocode_prefers_the_netherlands(api):
    api.answer(
        GEO,
        {
            "results": [
                {
                    "name": "Bergen",
                    "admin1": "North Holland",
                    "country_code": "NL",
                    "country": "The Netherlands",
                    "latitude": 52.67,
                    "longitude": 4.70,
                }
            ]
        },
    )
    assert openmeteo.geocode("Bergen") == Place("Bergen, North Holland", 52.67, 4.70)
    assert api.calls[0][1]["countryCode"] == "NL"


def test_geocode_falls_back_to_anywhere(api):
    api.answer(
        GEO,
        {"generationtime_ms": 0.1},
        {
            "results": [
                {
                    "name": "Girona",
                    "admin1": "Catalonia",
                    "country_code": "ES",
                    "country": "Spain",
                    "latitude": 41.98,
                    "longitude": 2.82,
                }
            ]
        },
    )
    assert openmeteo.geocode("Girona") == Place("Girona, Catalonia, Spain", 41.98, 2.82)
    assert "countryCode" not in api.calls[1][1]


def test_geocode_drops_a_province_named_like_the_town(api):
    api.answer(
        GEO,
        {
            "results": [
                {
                    "name": "Groningen",
                    "admin1": "Groningen",
                    "country_code": "NL",
                    "latitude": 53.22,
                    "longitude": 6.57,
                }
            ]
        },
    )
    assert openmeteo.geocode("Groningen").name == "Groningen"


def test_geocode_finds_nothing(api):
    api.answer(GEO, {}, {})
    assert openmeteo.geocode("Qwxz") is None
