"""The catalog's models: Movie and ImdbInfo."""

import datetime

import pytest
import requests
from auditlog.models import LogEntry
from django.urls import NoReverseMatch

from tests.helpers import (
    ALIEN,
    FakeResponse,
    files_in,
    make_imdb,
    make_movie,
    with_cover,
)
from viewmaster.models import ImdbInfo, Movie, get_ext

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("url", "ext"),
    [
        ("https://img.example/a/alien.jpg", ".jpg"),
        ("https://img.example/alien.png?size=big", ".png"),
        ("https://img.example/alien", ""),
    ],
)
def test_get_ext(url, ext):
    assert get_ext(url) == ext


# ImdbInfo.get and from_lookup


def test_get_existing_info_does_not_look_it_up(web):
    info = make_imdb()
    assert ImdbInfo.get("tt0078748", lookup=True) == info
    assert web.calls == []


def test_get_missing_info_without_lookup():
    assert ImdbInfo.get("tt0078748") is None


def test_get_missing_info_looks_it_up_without_saving(web):
    web.omdb(ALIEN)
    info = ImdbInfo.get("tt0078748", lookup=True)
    assert info.pk is None
    assert ImdbInfo.objects.count() == 0
    assert (info.title_name, info.release_date, info.mpaa_rating) == (
        "Alien",
        1979,
        "R",
    )
    assert info.run_time == datetime.time(1, 57)
    assert info.genres == "HORROR, SCI-FI"
    assert (info.plot, info.actors, info.directors) == (
        ALIEN["Plot"],
        ALIEN["Actors"],
        ALIEN["Director"],
    )
    assert info.cover_url == ALIEN["Poster"]
    assert info.identifier == "tt0078748"


def test_lookup_with_missing_values(web):
    web.omdb({"Response": "True"})
    info = ImdbInfo.from_lookup("tt1")
    assert info.title_name == "MISSING TITLE!!!"
    assert (info.release_date, info.mpaa_rating, info.genres) == (0, "?", "")
    assert info.run_time == datetime.time(0, 0)
    assert (info.plot, info.cover_url) == ("", "")


def test_lookup_that_fails(web):
    web.add("omdbapi.com", raises=requests.exceptions.Timeout())
    assert ImdbInfo.from_lookup("tt1") is None


# Cover files


def test_create_cover_file(web, media_root):
    web.add("img.example", FakeResponse(content=b"jpeg data"))
    info = make_imdb()
    info.create_cover_file()
    info.refresh_from_db()
    assert info.cover_file.name == "covers/tt0078748.jpg"
    assert (media_root / "covers" / "tt0078748.jpg").read_bytes() == b"jpeg data"


def test_create_cover_file_replaces_an_old_one(web, media_root):
    info = make_imdb()
    with_cover(info, media_root, b"old")
    web.add("img.example", FakeResponse(content=b"new"))
    info.create_cover_file()
    assert files_in(media_root / "covers") == ["tt0078748.jpg"]
    assert (media_root / "covers" / "tt0078748.jpg").read_bytes() == b"new"


def test_create_cover_file_when_the_download_fails(web, media_root):
    web.add("img.example", FakeResponse(404))
    info = make_imdb()
    info.create_cover_file()
    assert not info.cover_file
    assert files_in(media_root / "covers") == []


def test_create_cover_file_without_a_url(web):
    info = make_imdb(cover_url="N/A")
    info.create_cover_file()
    assert not info.cover_file
    assert web.calls == []


# ImdbInfo.remove_unused


def test_remove_unused_info_and_its_cover(media_root):
    info = make_imdb()
    cover = with_cover(info, media_root)
    ImdbInfo.remove_unused(info.id)
    assert ImdbInfo.objects.count() == 0
    assert not cover.exists()


def test_remove_unused_keeps_info_in_use(media_root):
    info = make_imdb()
    cover = with_cover(info, media_root)
    make_movie(imdb_info=info)
    ImdbInfo.remove_unused(info.id)
    assert ImdbInfo.objects.count() == 1
    assert cover.exists()


def test_remove_unused_info_whose_cover_file_is_gone(media_root):
    info = make_imdb()
    with_cover(info, media_root).unlink()
    ImdbInfo.remove_unused(info.id)
    assert ImdbInfo.objects.count() == 0


@pytest.mark.xfail(
    raises=ValueError, reason="Future Work: info without a cover file is not removed"
)
def test_remove_unused_info_without_a_cover_file():
    info = make_imdb()
    ImdbInfo.remove_unused(info.id)
    assert ImdbInfo.objects.count() == 0


@pytest.mark.parametrize("imdb_id", [None, 0, ""])
def test_remove_unused_without_an_id(imdb_id):
    make_imdb()
    ImdbInfo.remove_unused(imdb_id)
    assert ImdbInfo.objects.count() == 1


def test_remove_unused_with_an_unknown_id():
    ImdbInfo.remove_unused(12345)


# Display


@pytest.mark.parametrize(
    ("run_time", "shown"),
    [(datetime.time(1, 57), "1h 57m"), (datetime.time(0, 5), "0h 5m"), (None, "?")],
)
def test_duration_str(run_time, shown):
    assert ImdbInfo(run_time=run_time).duration_str == shown
    assert Movie(duration=run_time).duration_str == shown


def test_midnight_duration_is_shown():
    """00:00, which extract_duration gives for "N/A", is shown as such, not as "?"."""
    assert Movie(duration=datetime.time(0, 0)).duration_str == "0h 0m"


def test_imdb_info_str(media_root):
    info = make_imdb()
    with_cover(info, media_root)
    text = str(info)
    assert text.startswith(f"identifier='tt0078748' ({info.id}) title_name='Alien'")
    assert "run_time=1h 57m" in text
    assert "cover_file='covers/tt0078748.jpg'" in text
    assert text.endswith("genres='HORROR, SCI-FI'")


def test_movie_str():
    info = make_imdb()
    movie = make_movie(imdb_info=info, paid=False, bad=True)
    text = str(movie)
    assert text.startswith(f"title='Alien' ({movie.id}) cat=HORROR release=1979")
    assert f"imdb_id={info.id} cost=$  9.99 paid=N bad=Y" in text


def test_movie_str_without_imdb_info():
    assert "imdb_id=None" in str(make_movie())


# Movie


@pytest.mark.parametrize(
    ("title", "order"), [("alien", "A"), ("2001", "#"), ("Zulu", "Z")]
)
def test_alpha_order(title, order):
    assert Movie(title=title).alpha_order == order


def test_other_orders():
    movie = Movie(category="Horror", release=1979, collection="Alien", format="br")
    assert movie.category_order == "HORROR"
    assert movie.release_order == 1979
    assert movie.collection_order == "Alien"
    assert movie.format_order == "BR"


@pytest.mark.xfail(
    raises=NoReverseMatch,
    reason="Future Work: it names the missing URL movie-update (admin's View on site)",
)
def test_get_absolute_url():
    movie = make_movie()
    assert movie.get_absolute_url() == f"/create_update/{movie.id}/"


def test_find():
    movie = make_movie()
    assert Movie.find(movie.id) == movie
    assert Movie.find(movie.id + 1) is None


def test_get_imdb_id():
    info = make_imdb()
    with_info = make_movie(imdb_info=info)
    without = make_movie("Heat")
    assert Movie.get_imdb_id(with_info.id) == info.id
    assert Movie.get_imdb_id(without.id) is None
    assert Movie.get_imdb_id(9999) is None


def test_uses_imdb_info():
    make_movie(imdb_info=make_imdb())
    assert Movie.uses_imdb_info("tt0078748")
    assert not Movie.uses_imdb_info("tt9")


def test_no_overrides_when_values_agree():
    movie = make_movie()
    assert movie.detect_overrides_from(make_imdb()) == {}


def test_unknown_imdb_rating_is_no_override():
    movie = make_movie()
    assert movie.detect_overrides_from(make_imdb(mpaa_rating="?")) == {}


def test_overrides():
    movie = make_movie(rating="PG", duration=datetime.time(2, 0), release=1980)
    assert movie.detect_overrides_from(make_imdb()) == {
        "rating": True,
        "rating_value": "R",
        "duration": True,
        "duration_value": "01:57",
        "release": True,
        "release_value": 1979,
    }


def test_audit_log_records_changes():
    movie = make_movie()
    movie.title = "Aliens"
    movie.save()
    actions = [e.action for e in LogEntry.objects.get_for_object(movie).order_by("id")]
    assert actions == [LogEntry.Action.CREATE, LogEntry.Action.UPDATE]
