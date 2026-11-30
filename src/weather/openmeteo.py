import datetime as dt
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .errors import WeatherError
from .places import Place

FORECAST = "https://api.open-meteo.com/v1/forecast"
# Past dates come from the archive (ERA5 reanalysis), not from the forecast's
# past_days: measured on 2026-08-13 they differ by about 1.4 C.
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
TZ_NAME = "Europe/Amsterdam"
FORECAST_DAYS = 16

FIELDS = {
    "temp": "temperature_2m",
    "feels": "apparent_temperature",
    "rh": "relative_humidity_2m",
    "rain": "precipitation",
    "prob": "precipitation_probability",
    "cloud": "cloud_cover",
    "wind": "wind_speed_10m",
    "gust": "wind_gusts_10m",
    "dir": "wind_direction_10m",
}


def _reason(error: HTTPError) -> str:
    try:
        return json.load(error)["reason"]
    except (ValueError, KeyError, TypeError, OSError):
        return str(error.reason)


def get_json(url: str, params: dict, *, retry_after: float = 2.0) -> dict:
    """One retry on a 5xx or a network error; Open-Meteo has the odd 503."""
    request = Request(f"{url}?{urlencode(params)}", headers={"User-Agent": "weather-cli"})
    for attempt in (1, 2):
        try:
            with urlopen(request, timeout=20) as response:
                return json.load(response)
        except HTTPError as e:
            if e.code < 500 or attempt == 2:
                raise WeatherError(f"Open-Meteo: HTTP {e.code}: {_reason(e)}") from None
        except (URLError, TimeoutError) as e:
            if attempt == 2:
                raise WeatherError(f"Open-Meteo unreachable: {getattr(e, 'reason', e)}") from None
        time.sleep(retry_after)
    raise AssertionError("unreachable")


def source(day: dt.date, today: dt.date) -> str:
    return "archive" if day < today else "forecast"


def hours(place: Place, day: dt.date, today: dt.date) -> list[dict]:
    """The day's hours as dicts keyed like FIELDS, plus `time` (HH:MM)."""
    params = {"latitude": place.lat, "longitude": place.lon, "timezone": TZ_NAME}
    if source(day, today) == "archive":
        fields = {k: v for k, v in FIELDS.items() if k != "prob"}
        data = get_json(
            ARCHIVE,
            params
            | {
                "hourly": ",".join(fields.values()),
                "start_date": day.isoformat(),
                "end_date": day.isoformat(),
            },
        )
    else:
        days = (day - today).days + 1
        if days > FORECAST_DAYS:
            raise WeatherError(f"{day} is beyond the {FORECAST_DAYS}-day forecast horizon")
        fields = FIELDS
        data = get_json(
            FORECAST, params | {"hourly": ",".join(fields.values()), "forecast_days": days}
        )
    hourly = data["hourly"]
    rows = []
    for i, stamp in enumerate(hourly["time"]):
        if not stamp.startswith(day.isoformat()):
            continue
        row = {"time": stamp[11:16]} | {k: hourly[v][i] for k, v in fields.items()}
        row.setdefault("prob", None)
        if row["temp"] is not None:
            rows.append(row)
    if not rows:
        raise WeatherError(f"Open-Meteo has no data for {day} yet; the archive lags a few days")
    return rows


def _label(result: dict) -> str:
    parts = [result["name"]]
    if result.get("admin1") != result["name"]:
        parts.append(result.get("admin1"))
    if result.get("country_code") != "NL":
        parts.append(result.get("country"))
    return ", ".join(p for p in parts if p)


def geocode(name: str) -> Place | None:
    """The best match in the Netherlands, else anywhere."""
    for scope in ({"countryCode": "NL"}, {}):
        data = get_json(GEOCODING, {"name": name, "count": 1, "language": "en"} | scope)
        if data.get("results"):
            best = data["results"][0]
            return Place(_label(best), best["latitude"], best["longitude"])
    return None
