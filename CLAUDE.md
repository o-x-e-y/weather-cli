# weather-cli

Hourly weather from Open-Meteo. `README.md` is the user documentation.

## Layout

| file | |
|---|---|
| `cli.py` | argparse surface; `main()` ties the steps together |
| `places.py` | `-l`: coordinates, home, the places file, then geocoding |
| `openmeteo.py` | forecast, archive and geocoding requests, the retry |
| `days.py` | dates and HH-HH windows |
| `render.py` | the table, the window summary, the header |

## Working on it

`nix develop`, then `pytest` and `ruff check`. The tests never reach
the network: `tests/conftest.py` replaces `urlopen` with a fake that
answers per host and records each query.

The repo is public. Examples and fixtures use public places far from the
user (Amsterdam, Groningen), never their home or the places file's contents.
