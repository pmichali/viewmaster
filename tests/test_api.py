"""Requests to OMDb (answered by the stand-in for requests.get)."""

import traceback

import pytest
import requests

from tests.helpers import ALIEN, FakeResponse
from viewmaster.api import RequestFailed, get_movie, lookup_movie, search_movies

BASE = "https://www.omdbapi.com/?apikey=test-key"


def test_search_movies_quotes_the_title(web):
    web.omdb({"Search": [], "Response": "True"})
    assert search_movies("Die Hard*") == {"Search": [], "Response": "True"}
    assert web.calls == [f"{BASE}&s=Die%20Hard%2A"]


def test_lookup_movie(web):
    web.omdb(ALIEN)
    assert lookup_movie("The Thing", 1982)["Title"] == "Alien"
    assert web.calls == [f"{BASE}&t=The%20Thing&y=1982"]


def test_get_movie(web):
    web.omdb(ALIEN)
    assert get_movie("tt0078748") == ALIEN
    assert web.calls == [f"{BASE}&i=tt0078748"]


def test_error_with_json_details(web):
    web.omdb({"Error": "Invalid API key!"}, status_code=401)
    with pytest.raises(RequestFailed, match=r"Invalid API key!.*\(401\)"):
        get_movie("tt1")


def test_error_without_json(web):
    web.add("omdbapi.com", FakeResponse(503, reason="Service Unavailable"))
    with pytest.raises(
        RequestFailed, match=r"'reason': 'Service Unavailable'.*\(503\)"
    ):
        search_movies("x")


def test_time_out(web):
    web.add("omdbapi.com", raises=requests.exceptions.Timeout())
    with pytest.raises(RequestFailed, match="time-out on GET request"):
        get_movie("tt1")


def test_connection_error(web):
    web.add("omdbapi.com", raises=requests.exceptions.ConnectionError("refused"))
    with pytest.raises(RequestFailed, match=r"connection error .*: refused"):
        get_movie("tt1")


@pytest.mark.parametrize(
    "error",
    [
        requests.exceptions.Timeout,
        requests.exceptions.ConnectionError,
        requests.exceptions.TooManyRedirects,
    ],
)
def test_errors_do_not_hold_the_api_key(web, error):
    web.add("omdbapi.com", raises=error(f"url: {BASE}&i=tt1 (refused)"))
    with pytest.raises(RequestFailed) as failure:
        get_movie("tt1")
    shown = "".join(traceback.format_exception(failure.value))
    assert "test-key" not in shown
    assert "www.omdbapi.com/?i=tt1" in str(failure.value)


def test_refusal_does_not_hold_the_api_key(web):
    web.omdb({"Error": "Request limit reached!"}, status_code=401)
    with pytest.raises(RequestFailed) as failure:
        get_movie("tt1")
    assert "test-key" not in str(failure.value)
