import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .errors import WeatherError

_COORDS = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lon: float


def coords(text: str) -> tuple[float, float] | None:
    m = _COORDS.match(text)
    return (float(m[1]), float(m[2])) if m else None


def read_places(path: Path | None) -> list[tuple[str, str]]:
    """The named places, in file order: one `name lat,lon` per line."""
    if path is None or not path.is_file():
        return []
    places = []
    for line in path.read_text().splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and not parts[0].startswith("#"):
            places.append((parts[0], parts[1].strip()))
    return places


def names(home: Path | None, places: Path | None) -> list[str]:
    return (["home"] if home else []) + [name for name, _ in read_places(places)]


def _home(path: Path | None) -> Place:
    if path is None:
        raise WeatherError("no home: set $WEATHER_HOME_FILE, or pass -l")
    try:
        text = path.read_text()
    except OSError as e:
        raise WeatherError(f"can't read home coordinates from {path}: {e.strerror}") from None
    point = coords(text)
    if point is None:
        raise WeatherError(f"{path} doesn't hold lat,lon")
    return Place("home", *point)


def resolve(text: str, *, home: Path | None, places: Path | None,
            geocode: Callable[[str], Place | None]) -> Place:
    """Coordinates, then home, then the named places, then geocoding."""
    text = text.strip()
    point = coords(text)
    if point:
        return Place(text, *point)
    if text.lower() == "home":
        return _home(home)
    for name, value in read_places(places):
        if name.lower() == text.lower():
            point = coords(value)
            if point is None:
                raise WeatherError(f"{places}: '{name}' doesn't have lat,lon")
            return Place(name, *point)
    place = geocode(text)
    if place is None:
        known = ", ".join(names(home, places))
        raise WeatherError(f"no place called '{text}' (try {known + ', ' if known else ''}lat,lon)")
    return place
