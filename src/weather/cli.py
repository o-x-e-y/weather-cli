import argparse
import datetime as dt
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from . import openmeteo
from .days import in_window, parse_window, resolve_date
from .errors import WeatherError
from .places import names, resolve
from .render import header, summary, table, window_label

TZ = ZoneInfo(openmeteo.TZ_NAME)

COMMANDS = """\
commands:
  now                       current conditions
  today [HH-HH]             hourly table for today, optionally a window (default)
  day DATE [HH-HH]          hourly table for a date
  window DATE HH-HH         summary over a window
"""

NOTES = """\
DATE is YYYY-MM-DD, today, tomorrow, yesterday, or +N / -N days. Dates before
today come from the ERA5 archive, today and later from the forecast (16 days).
Temperatures are 2 m air; a head unit reads about 0.3-1.6 C higher.

examples:
  weather day +1 12-15
  weather window 2026-08-13 08-10 -l Groningen
"""

ARITY = {"now": (0, 0), "today": (0, 1), "day": (1, 2), "window": (2, 2), "help": (0, 0)}


def now() -> dt.datetime:
    return dt.datetime.now(TZ)


def _path(variable: str) -> Path | None:
    value = os.environ.get(variable)
    return Path(value) if value else None


def _locations(home: Path | None, places: Path | None) -> str:
    known = ", ".join(names(home, places)) or "none ($WEATHER_HOME_FILE, $WEATHER_PLACES_FILE)"
    return (f"locations (-l{', default home' if home else ''}):\n"
            f"  NAME                      {known}\n"
            "  LAT,LON                   any coordinate pair\n"
            "  anything else             a town, from Open-Meteo's geocoding (Netherlands first)\n")


def main(argv: list[str] | None = None) -> int:
    home, places = _path("WEATHER_HOME_FILE"), _path("WEATHER_PLACES_FILE")
    parser = argparse.ArgumentParser(
        prog="weather",
        usage="weather [COMMAND [ARGS ...]] [-l LOCATION]",
        description="Hourly weather from Open-Meteo.",
        epilog="\n".join([COMMANDS, _locations(home, places), NOTES]),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("command", nargs="?", default="today", choices=list(ARITY),
                        metavar="COMMAND")
    parser.add_argument("args", nargs="*", metavar="ARGS")
    parser.add_argument("-l", "--location", default="home" if home else None,
                        help="a name, LAT,LON or a town")
    args = parser.parse_intermixed_args(argv)

    lo, hi = ARITY[args.command]
    if not lo <= len(args.args) <= hi:
        parser.error(f"{args.command} takes {lo}{'' if lo == hi else f' to {hi}'} arguments")
    if args.command == "help":
        parser.print_help()
        return 0

    try:
        moment = now()
        today = moment.date()
        if args.command == "now":
            day, window, label = today, (moment.hour, moment.hour), f" · {moment:%H:%M}"
        else:
            rest = list(args.args)
            day = today if args.command == "today" else resolve_date(rest.pop(0), today)
            window = parse_window(rest[0]) if rest else None
            label = window_label(window)
        if args.location is None:
            raise WeatherError("no home: set $WEATHER_HOME_FILE, or pass -l")
        place = resolve(args.location, home=home, places=places, geocode=openmeteo.geocode)
        rows = in_window(openmeteo.hours(place, day, today), window)
        body = summary(rows) if args.command == "window" else table(rows)
    except WeatherError as e:
        print(f"weather: {e}", file=sys.stderr)
        return 1
    print(header(place, day, label, openmeteo.source(day, today)))
    print(body)
    return 0
