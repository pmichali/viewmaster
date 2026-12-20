"""Test data and stand-ins, shared by the tests."""

import datetime
import os
from decimal import Decimal

import requests

from viewmaster.models import ImdbInfo, Movie

# What OMDb returns for one movie (an "i=" lookup).
ALIEN = {
    "Title": "Alien",
    "Year": "1979",
    "Rated": "R",
    "Runtime": "117 min",
    "Genre": "Horror, Sci-Fi",
    "Director": "Ridley Scott",
    "Actors": "Sigourney Weaver, Tom Skerritt",
    "Plot": "A crew meets a deadly creature.",
    "Poster": "https://img.example/alien.jpg",
    "imdbID": "tt0078748",
    "Response": "True",
}


class FakeResponse:
    """The parts of requests' Response that the app uses."""

    def __init__(self, status_code=200, json_data=None, content=b"", reason="OK"):
        self.status_code = status_code
        self._json = json_data
        self.content = content
        self.reason = reason

    def json(self):
        if self._json is None:
            raise requests.exceptions.JSONDecodeError("Expecting value", "", 0)
        return self._json


class FakeWeb:
    """Stands in for requests.get.

    Answers URLs that contain a given text; others fail the test.
    """

    def __init__(self):
        self.calls = []
        self._routes = []

    def add(self, contains, response=None, raises=None):
        """Answer a URL containing this text (the last one added wins)."""
        self._routes.insert(0, (contains, response, raises))

    def omdb(self, json_data, status_code=200):
        self.add("omdbapi.com", FakeResponse(status_code, json_data))

    def get(self, url, timeout=None):
        self.calls.append(url)
        for contains, response, raises in self._routes:
            if contains in url:
                if raises:
                    raise raises
                return response
        raise AssertionError(f"Unexpected request to {url}")


def make_imdb(**fields):
    values = {
        "title_name": "Alien",
        "release_date": 1979,
        "genres": "HORROR, SCI-FI",
        "mpaa_rating": "R",
        "run_time": datetime.time(1, 57),
        "identifier": "tt0078748",
        "plot": "A crew meets a deadly creature.",
        "actors": "Sigourney Weaver",
        "directors": "Ridley Scott",
        "cover_url": "https://img.example/alien.jpg",
    }
    values.update(fields)
    return ImdbInfo.objects.create(**values)


def make_movie(title="Alien", **fields):
    values = {
        "title": title,
        "release": 1979,
        "category": "HORROR",
        "rating": "R",
        "duration": datetime.time(1, 57),
        "format": "DVD",
        "aspect": "2.39:1",
        "audio": "DD5.1",
        "collection": "",
        "cost": Decimal("9.99"),
    }
    values.update(fields)
    return Movie.objects.create(**values)


def with_cover(info, media_root, content=b"image"):
    """Give the IMDB info a cover file, as a successful download would."""
    covers = media_root / "covers"
    covers.mkdir(parents=True, exist_ok=True)
    (covers / f"{info.identifier}.jpg").write_bytes(content)
    info.cover_file = f"covers/{info.identifier}.jpg"
    info.save()
    return covers / f"{info.identifier}.jpg"


def files_in(folder):
    return sorted(p.name for p in folder.iterdir()) if os.path.isdir(folder) else []
