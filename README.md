# weather

**Hour-by-hour weather for anywhere, in plain text.** `weather` asks
[Open-Meteo](https://open-meteo.com) for the hours you care about. It prints a
table, or a summary of a window, such as "will it rain between 8 and 10?"
There's no key and no account, and each answer is one request (two when it
looks up a place name), so it's easy to script and cheap for an AI assistant
to call. Past dates come from the ERA5 archive, so it can also tell you what
the weather actually was.

```sh
weather                               # today, hourly, at home
weather now -l Groningen
weather day +1 12-15                  # tomorrow, 12:00 through 15:00
weather window 2026-08-13 08-10 -l 52.37,4.89
```

## Commands

| command | |
|---|---|
| `now` | the current hour |
| `today [HH-HH]` | hourly table for today, optionally a window. The default |
| `day DATE [HH-HH]` | hourly table for a date |
| `window DATE HH-HH` | summary over the window: temperature range and mean, rain, wind, cloud, humidity |
| `help` | the help, with the names `-l` knows |

DATE is `YYYY-MM-DD`, `today`, `tomorrow`, `yesterday` or `+N` / `-N`
days. A window `08-10` keeps 08:00 through 10:00. Times are Europe/Amsterdam.

Dates before today come from the ERA5 archive, today and later from the
forecast, up to 16 days ahead. They aren't interchangeable: the archive is
what happened, and the forecast's past days differ from it by about 1.4 C.
The archive lags a few days behind, so yesterday may have no data yet.

## Locations

`-l LOCATION` (anywhere on the line) is tried in this order:

1. `lat,lon`, e.g. `52.37,4.89`
2. `home`: the `lat,lon` in `$WEATHER_HOME_FILE`. The default when that's set
3. a name in `$WEATHER_PLACES_FILE`, case-insensitive
4. anything else: Open-Meteo's geocoding, in the Netherlands first and then
   anywhere. The header shows what it matched (`Bergen, North Holland`);
   for another place of that name, pass `lat,lon` or add a name

The places file holds one `name lat,lon` per line. Blank lines and lines
starting with `#` are skipped. Two lines with the same coordinates give one
place two names:

```
groningen 53.2194,6.5665
gron 53.2194,6.5665
```

Both files are read when `weather` runs, so they can be secrets that never
enter the Nix store. `weather --help` lists the names in them.

## Output

```
Groningen · Sat 28 Nov 2026 · 12:00–13:00 · forecast

time   temp    feels   rain  prob  cloud  wind  gust  dir
12:00  1.2 C   -3.4 C  -     0%    100%   14.8  26.6  ESE
13:00  1.6 C   -3.3 C  -     0%    98%    17.3  30.6  ESE
```

Temperatures are 2 m air in C; wind and gusts in km/h, from `dir`. `prob`
is the chance of rain; the archive has none (`-`), only what fell. The
`window` summary ends with what a bike head unit will read: it runs about
0.3-1.6 C above air temperature.

Errors go to stderr as `weather: ...` with exit code 1; bad arguments exit
with 2. A 5xx or network error is retried once.

## Setup

| variable | |
|---|---|
| `WEATHER_HOME_FILE` | file holding `lat,lon` for `home` |
| `WEATHER_PLACES_FILE` | file with one `name lat,lon` per line |

Packaged as a Nix flake: `packages.default`, `overlays.default`
(`pkgs.weather-cli`) and `homeManagerModules.default`, which wraps the
binary with those variables:

```nix
programs.weather = {
  enable = true;
  homeFile = "/run/secrets/home-weather";
  placesFile = "/run/secrets/weather-places";
};
```
