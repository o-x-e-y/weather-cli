import datetime as dt
import re

from .errors import WeatherError


def resolve_date(text: str, today: dt.date) -> dt.date:
    """YYYY-MM-DD, today, tomorrow, yesterday, or +N / -N days."""
    named = {"today": 0, "tomorrow": 1, "yesterday": -1}
    if text in named:
        return today + dt.timedelta(days=named[text])
    if re.fullmatch(r"[+-]\d+", text):
        return today + dt.timedelta(days=int(text))
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return dt.date.fromisoformat(text)
        except ValueError:
            pass
    raise WeatherError(f"cannot read date '{text}' (want YYYY-MM-DD, +N, -N, today, tomorrow)")


def parse_window(text: str) -> tuple[int, int]:
    """`08-10` keeps 08:00 through 10:00."""
    m = re.fullmatch(r"(\d{1,2})-(\d{1,2})", text)
    if not m or int(m[1]) > 23 or int(m[2]) > 23 or int(m[1]) > int(m[2]):
        raise WeatherError(f"cannot read window '{text}' (want HH-HH, e.g. 12-15)")
    return int(m[1]), int(m[2])


def in_window(rows: list[dict], window: tuple[int, int] | None) -> list[dict]:
    if window is None:
        return rows
    return [r for r in rows if window[0] <= int(r["time"][:2]) <= window[1]]
