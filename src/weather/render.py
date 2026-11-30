import datetime as dt
import math

from .errors import WeatherError
from .places import Place

COMPASS = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()
COLUMNS = ["time", "temp", "feels", "rain", "prob", "cloud", "wind", "gust", "dir"]
# A bike head unit reads about 0.3-1.6 C above 2 m air temperature.
HEAD_UNIT_OFFSET = 1


def compass(degrees: float) -> str:
    return COMPASS[int((degrees + 11.25) // 22.5) % 16]


def mean_direction(degrees: list[float]) -> float:
    """The vector mean, so 350 and 10 average to north, not south."""
    x = sum(math.cos(math.radians(d)) for d in degrees)
    y = sum(math.sin(math.radians(d)) for d in degrees)
    return math.degrees(math.atan2(y, x)) % 360


def round1(x: float) -> float:
    return math.floor(x * 10 + 0.5) / 10


def header(place: Place, day: dt.date, label: str, source: str) -> str:
    return f"{place.name} · {day:%a} {day.day} {day:%b %Y}{label} · {source}\n"


def window_label(window: tuple[int, int] | None) -> str:
    return f" · {window[0]:02}:00–{window[1]:02}:00" if window else ""


def table(rows: list[dict]) -> str:
    cells = [COLUMNS] + [
        [
            r["time"],
            f"{r['temp']} C",
            f"{r['feels']} C",
            f"{r['rain']} mm" if r["rain"] else "-",
            "-" if r["prob"] is None else f"{r['prob']}%",
            f"{r['cloud']}%",
            str(r["wind"]),
            str(r["gust"]),
            compass(r["dir"]),
        ]
        for r in rows
    ]
    widths = [max(len(row[i]) for row in cells) for i in range(len(COLUMNS))]
    return "\n".join(
        "  ".join(c.ljust(w) for c, w in zip(row, widths, strict=True)).rstrip() for row in cells
    )


def summary(rows: list[dict]) -> str:
    if not rows:
        raise WeatherError("no hours in that window")
    temps = [r["temp"] for r in rows]
    feels = [r["feels"] for r in rows]
    winds = [r["wind"] for r in rows]
    t_mean = round1(sum(temps) / len(temps))
    rain = round1(sum(r["rain"] or 0 for r in rows))
    probs = [r["prob"] for r in rows if r["prob"] is not None]
    rain_note = " (measured)" if not probs else f" total, peak probability {max(probs)}%"
    cloud = round(sum(r["cloud"] for r in rows) / len(rows))
    rh = round(sum(r["rh"] for r in rows) / len(rows))
    direction = compass(mean_direction([r["dir"] for r in rows]))
    return "\n".join(
        [
            f"  temp     {min(temps)}-{max(temps)} C   mean {t_mean}",
            f"  feels    {min(feels)}-{max(feels)} C",
            f"  rain     {rain} mm{rain_note}",
            f"  wind     {min(winds)}-{max(winds)} km/h from {direction}, "
            f"gusting {max(r['gust'] for r in rows)}",
            f"  cloud    {cloud}%   humidity {rh}%",
            "",
            f"  head unit will read roughly {round1(t_mean + HEAD_UNIT_OFFSET)} C"
            " over this window.",
        ]
    )
