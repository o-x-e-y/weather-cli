import pytest

from weather.errors import WeatherError
from weather.places import Place, coords, names, read_places, resolve


@pytest.fixture
def files(tmp_path):
    home = tmp_path / "home"
    home.write_text("52.3731,4.8932\n")
    places = tmp_path / "places"
    places.write_text(
        "# trips\ngroningen 53.2194,6.5665\n\ngron 53.2194,6.5665\nUtrecht 52.0907, 5.1214\n"
    )
    return home, places


def no_geocode(name):
    raise AssertionError(f"geocoded {name}")


@pytest.mark.parametrize("text", ["52.37,4.89", " 52.37 , 4.89 ", "52.37, 4.89", "-1.5,-70"])
def test_coords(text):
    assert coords(text) is not None


@pytest.mark.parametrize("text", ["52.37", "Utrecht", "52.37,4.89,1", "52.37;4.89"])
def test_not_coords(text):
    assert coords(text) is None


def test_places_skip_comments_and_blank_lines(files):
    _, places = files
    assert [n for n, _ in read_places(places)] == ["groningen", "gron", "Utrecht"]


def test_names_lead_with_home(files):
    assert names(*files) == ["home", "groningen", "gron", "Utrecht"]
    assert names(None, None) == []


def test_coordinates_first(files):
    home, places = files
    assert resolve("51.0, 4.0", home=home, places=places, geocode=no_geocode) == Place(
        "51.0, 4.0", 51.0, 4.0
    )


def test_home(files):
    home, places = files
    assert resolve("HOME", home=home, places=places, geocode=no_geocode) == Place(
        "home", 52.3731, 4.8932
    )


def test_alias_is_case_insensitive_and_skips_geocoding(files):
    home, places = files
    assert resolve("utrecht", home=home, places=places, geocode=no_geocode) == Place(
        "Utrecht", 52.0907, 5.1214
    )
    assert resolve("Gron", home=home, places=places, geocode=no_geocode).lat == 53.2194


def test_geocoding_last(files):
    home, places = files
    asked = []
    place = resolve(
        "Zwolle",
        home=home,
        places=places,
        geocode=lambda n: asked.append(n) or Place("Zwolle, Overijssel", 52.5, 6.1),
    )
    assert asked == ["Zwolle"] and place.name == "Zwolle, Overijssel"


def test_unknown_lists_the_names(files):
    home, places = files
    with pytest.raises(WeatherError, match=r"try home, groningen, gron, Utrecht, lat,lon"):
        resolve("Nowhere", home=home, places=places, geocode=lambda _: None)


def test_home_unset():
    with pytest.raises(WeatherError, match=r"WEATHER_HOME_FILE"):
        resolve("home", home=None, places=None, geocode=no_geocode)


def test_home_file_missing(tmp_path):
    with pytest.raises(WeatherError, match=r"can't read home coordinates from .*absent"):
        resolve("home", home=tmp_path / "absent", places=None, geocode=no_geocode)


def test_home_file_garbled(tmp_path):
    (tmp_path / "home").write_text("somewhere\n")
    with pytest.raises(WeatherError, match=r"doesn't hold lat,lon"):
        resolve("home", home=tmp_path / "home", places=None, geocode=no_geocode)


def test_alias_without_coordinates(tmp_path):
    (tmp_path / "places").write_text("zwolle soon\n")
    with pytest.raises(WeatherError, match=r"'zwolle' doesn't have lat,lon"):
        resolve("zwolle", home=None, places=tmp_path / "places", geocode=no_geocode)
