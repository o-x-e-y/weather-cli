import datetime as dt
import io
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from weather import openmeteo


def hourly(day: str, *, days: int = 1, prob: bool = True, **override) -> dict:
    """A forecast-shaped response: `days` days of hours from `day`, with
    simple values that make the hour easy to read back."""
    start = dt.date.fromisoformat(day)
    times = [f"{start + dt.timedelta(days=d)}T{h:02}:00" for d in range(days) for h in range(24)]
    n = len(times)
    data = {
        "time": times,
        "temperature_2m": [float(i % 24) for i in range(n)],
        "apparent_temperature": [float(i % 24) - 2 for i in range(n)],
        "relative_humidity_2m": [80] * n,
        "precipitation": [0.0] * n,
        "cloud_cover": [50] * n,
        "wind_speed_10m": [10.0] * n,
        "wind_gusts_10m": [20.0] * n,
        "wind_direction_10m": [90] * n,
    }
    if prob:
        data["precipitation_probability"] = [10] * n
    data.update(override)
    return {"hourly": data}


class FakeOpenMeteo:
    """Stands in for urlopen: answers by host, and records each query."""

    def __init__(self):
        self.answers: dict[str, list] = {}
        self.calls: list[tuple[str, dict]] = []

    def answer(self, host: str, *responses):
        self.answers.setdefault(host, []).extend(responses)

    def __call__(self, request, timeout=None):
        url = urlparse(request.full_url)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        self.calls.append((url.netloc, query))
        queue = self.answers.get(url.netloc)
        if not queue:
            raise AssertionError(f"unexpected request to {url.netloc}: {query}")
        response = queue.pop(0)
        if isinstance(response, Exception):
            raise response
        if callable(response):
            response = response(query)
        return io.BytesIO(json.dumps(response).encode())


@pytest.fixture(autouse=True)
def api(monkeypatch):
    fake = FakeOpenMeteo()
    monkeypatch.setattr(openmeteo, "urlopen", fake)
    monkeypatch.setattr(openmeteo.time, "sleep", lambda _: None)
    monkeypatch.delenv("WEATHER_HOME_FILE", raising=False)
    monkeypatch.delenv("WEATHER_PLACES_FILE", raising=False)
    return fake
