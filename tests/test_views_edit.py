"""Adding, editing, looking up, deleting and clearing movies."""

import datetime
import re
from decimal import Decimal

import pytest
import requests

from tests.helpers import (
    ALIEN,
    FakeResponse,
    files_in,
    make_imdb,
    make_movie,
    with_cover,
)
from viewmaster.models import ImdbInfo, Movie

pytestmark = pytest.mark.django_db

# The values that the edit page posts for the movie.
MOVIE = {
    "title": "Alien",
    "release": "1979",
    "rating": "R",
    "category": "HORROR",
    "format": "DVD",
    "duration": "01:57",
    "aspect": "2.39:1",
    "audio": "DD5.1",
    "collection": "",
    "cost": "9.99",
    "paid": "on",
}
# The IMDB values that the edit page posts when there is no IMDB info.
NO_IMDB = {
    "identifier": "unknown",
    "title_name": "?",
    "release_date": "0",
    "mpaa_rating": "?",
    "run_time": "0:00",
    "genres": "?",
    "plot": "",
    "actors": "",
    "directors": "",
    "cover_url": "",
    "cover_file": "",
}
# The IMDB values that it posts for Alien.
ALIEN_IMDB = {
    "identifier": "tt0078748",
    "title_name": "Alien",
    "release_date": "1979",
    "mpaa_rating": "R",
    "run_time": "01:57",
    "genres": "HORROR, SCI-FI",
    "plot": "A crew meets a deadly creature.",
    "actors": "Sigourney Weaver",
    "directors": "Ridley Scott",
    "cover_url": "https://img.example/alien.jpg",
    "cover_file": "",
}


def post(client, pk=0, imdb=NO_IMDB, **changes):
    return client.post(f"/create_update/{pk}/", {**MOVIE, **imdb, **changes})


# The add and edit page (GET)


def test_add_page_without_imdb_info(user_client, web):
    response = user_client.get(
        "/create_update/0/", {"title": "Alien", "movie_id": "unknown"}
    )
    assert response.status_code == 200
    assert response.context["movie"] is None
    assert response.context["info"] is None
    assert response.context["form"].initial["title"] == "Alien"
    assert response.context["imdb_form"].initial["identifier"] == "unknown"
    assert response.context["form"].fields["category"].choices[0] == ("", "--------")
    assert "<title>Add Movie</title>" in response.content.decode()
    assert web.calls == []


def test_add_page_without_any_values(user_client):
    response = user_client.get("/create_update/0/")
    assert response.context["form"].initial["title"] == "MISSING TITLE!"


def test_add_page_looks_up_imdb_info(user_client, web):
    web.omdb(ALIEN)
    response = user_client.get(
        "/create_update/0/", {"title": "alien", "movie_id": "tt0078748"}
    )
    initial = response.context["form"].initial
    assert (initial["title"], initial["release"], initial["rating"]) == (
        "Alien",
        1979,
        "R",
    )
    assert initial["duration"] == datetime.time(1, 57)
    choices = response.context["form"].fields["category"].choices
    assert choices[:3] == [("HORROR", "horror"), ("SCI-FI", "sci-fi"), ("", "--------")]
    assert ImdbInfo.objects.count() == 0  # saved only with the movie
    page = response.content.decode()
    assert "A crew meets a deadly creature." in page
    assert 'class="missing" src="https://img.example/alien.jpg"' in page


def test_add_page_uses_stored_imdb_info(user_client, web):
    make_imdb(title_name="Alien (stored)")
    response = user_client.get("/create_update/0/", {"movie_id": "tt0078748"})
    assert response.context["form"].initial["title"] == "Alien (stored)"
    assert web.calls == []


def test_add_page_when_the_lookup_fails(user_client, web):
    web.add("omdbapi.com", raises=requests.exceptions.ConnectionError("down"))
    response = user_client.get(
        "/create_update/0/", {"title": "Alien", "movie_id": "tt0078748"}
    )
    assert response.context["info"] is None
    assert response.context["form"].initial["title"] == "Alien"


def test_edit_page_shows_overridden_values(user_client):
    movie = make_movie(rating="PG", release=1980, imdb_info=make_imdb())
    response = user_client.get(f"/create_update/{movie.id}/", {"movie_id": "tt0078748"})
    assert response.context["movie"] == movie
    assert response.context["overridden"]["rating_value"] == "R"
    page = response.content.decode()
    assert "<title>Edit Movie</title>" in page
    assert "(was R)" in page
    assert "(was 1979)" in page
    assert 'value="Alien"' in page


def test_edit_page_without_imdb_info(user_client):
    movie = make_movie()
    response = user_client.get(f"/create_update/{movie.id}/", {"movie_id": "unknown"})
    assert response.context["overridden"] == {}
    assert response.context["form"].fields["category"].choices[0] == ("", "--------")


@pytest.mark.parametrize("url", ["/create_update/99/", "/99/delete/", "/99/clear/"])
def test_unknown_movie_is_not_found(user_client, url):
    assert user_client.get(url).status_code == 404


def test_lookup_of_an_unknown_movie_is_not_found(user_client):
    assert user_client.get("/99/lookup/").status_code == 404


# Saving (POST)


def test_add_a_movie_without_imdb_info(user_client, web):
    response = post(user_client)
    assert response.status_code == 302
    assert response.url == "/"
    movie = Movie.objects.get()
    assert (movie.title, movie.cost, movie.imdb_info) == (
        "Alien",
        Decimal("9.99"),
        None,
    )
    assert ImdbInfo.objects.count() == 0
    assert web.calls == []


def test_add_a_movie_with_new_imdb_info(user_client, web, media_root):
    web.add("img.example", FakeResponse(content=b"jpeg"))
    response = post(user_client, imdb=ALIEN_IMDB)
    assert response.status_code == 302
    movie = Movie.objects.get()
    info = movie.imdb_info
    assert info is not None
    assert (info.identifier, info.directors, info.genres) == (
        "tt0078748",
        "Ridley Scott",
        "HORROR, SCI-FI",
    )
    assert info.cover_file.name == "covers/tt0078748.jpg"
    assert (media_root / "covers" / "tt0078748.jpg").read_bytes() == b"jpeg"


def test_add_a_movie_whose_cover_cannot_be_read(user_client, web):
    web.add("img.example", FakeResponse(500))
    post(user_client, imdb=ALIEN_IMDB)
    info = Movie.objects.get().imdb_info
    assert info is not None
    assert info.cover_url == "https://img.example/alien.jpg"
    assert not info.cover_file


def test_cover_url_that_is_not_a_url_is_cleared(user_client, web):
    post(user_client, imdb={**ALIEN_IMDB, "cover_url": "N/A"})
    info = Movie.objects.get().imdb_info
    assert info is not None
    assert info.cover_url == ""
    assert web.calls == []


def test_add_a_movie_with_stored_imdb_info_fetches_a_missing_cover(
    user_client, web, media_root
):
    info = make_imdb()
    web.add("img.example", FakeResponse(content=b"jpeg"))
    post(user_client, imdb=ALIEN_IMDB, title="Alien (4K)", format="4K")
    assert Movie.objects.get().imdb_info == info
    assert ImdbInfo.objects.count() == 1
    assert files_in(media_root / "covers") == ["tt0078748.jpg"]


def test_add_a_movie_with_stored_imdb_info_and_cover(user_client, web, media_root):
    info = make_imdb()
    with_cover(info, media_root)
    post(user_client, imdb=ALIEN_IMDB)
    assert Movie.objects.get().imdb_info == info
    assert web.calls == []


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"release": "1800"}, "release"),
        ({"cost": "-5"}, "cost"),
        ({"title": ""}, "title"),
        ({"category": "NOIR"}, "category"),
    ],
)
def test_invalid_movie_is_not_saved(user_client, web, changes, field):
    response = post(user_client, imdb=ALIEN_IMDB, **changes)
    assert response.status_code == 200
    assert field in response.context["form"].errors
    assert Movie.objects.count() == 0
    assert ImdbInfo.objects.count() == 0
    assert web.calls == []


def test_invalid_new_imdb_info_is_not_saved(user_client):
    response = post(user_client, imdb={**ALIEN_IMDB, "title_name": ""})
    assert response.status_code == 200
    assert "title_name" in response.context["imdb_form"].errors
    assert Movie.objects.count() == 0


def test_edit_a_movie(user_client, media_root):
    info = make_imdb()
    with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    response = post(
        user_client, movie.id, imdb=ALIEN_IMDB, title="Alien (Director's Cut)", bad="on"
    )
    assert response.url == "/"
    movie.refresh_from_db()
    assert (movie.title, movie.bad, movie.imdb_info) == (
        "Alien (Director's Cut)",
        True,
        info,
    )
    assert Movie.objects.count() == 1


def test_edit_that_drops_imdb_info_removes_it(user_client, media_root):
    info = make_imdb()
    cover = with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    post(user_client, movie.id)
    movie.refresh_from_db()
    assert movie.imdb_info is None
    assert ImdbInfo.objects.count() == 0
    assert not cover.exists()


def test_edit_that_drops_shared_imdb_info_keeps_it(user_client, media_root):
    info = make_imdb()
    cover = with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    make_movie("Alien (BR)", format="BR", imdb_info=info)
    post(user_client, movie.id)
    assert ImdbInfo.objects.count() == 1
    assert cover.exists()


def test_save_and_clear_goes_to_the_clear_page(user_client, media_root):
    info = make_imdb()
    with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    response = post(
        user_client, movie.id, imdb=ALIEN_IMDB, title="Alien!", save_and_clear=""
    )
    assert response.url == f"/{movie.id}/clear/"
    movie.refresh_from_db()
    assert movie.title == "Alien!"


def test_save_and_clear_waits_for_the_clear_page(user_client, media_root):
    info = make_imdb()
    with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    post(user_client, movie.id, imdb=ALIEN_IMDB, save_and_clear="")
    movie.refresh_from_db()
    assert movie.imdb_info == info


def test_edit_that_drops_imdb_info_without_a_cover(user_client):
    movie = make_movie(imdb_info=make_imdb())
    post(user_client, movie.id)
    assert ImdbInfo.objects.count() == 0


# Lookup (the link of each movie in the list)


def test_lookup_of_a_movie_without_imdb_info_finds_it(user_client):
    movie = make_movie("Alien & Aliens")
    response = user_client.get(f"/{movie.id}/lookup/")
    assert (
        response.url == f"/find_results/?title=Alien+%26+Aliens&identifier={movie.id}"
    )


def test_lookup_of_a_movie_with_unknown_imdb_id_finds_it(user_client):
    movie = make_movie(imdb_info=make_imdb(identifier="unknown"))
    response = user_client.get(f"/{movie.id}/lookup/")
    assert response.url.startswith("/find_results/?title=Alien")


def test_lookup_of_a_movie_with_imdb_info_edits_it(user_client):
    movie = make_movie(imdb_info=make_imdb())
    response = user_client.get(f"/{movie.id}/lookup/")
    assert response.url == f"/create_update/{movie.id}/?title=Alien&movie_id=tt0078748"


def test_lookup_needs_sign_in(client):
    movie = make_movie()
    assert client.get(f"/{movie.id}/lookup/").url.startswith("/admin/login/")


# Delete


def test_delete_page(user_client):
    movie = make_movie()
    page = user_client.get(f"/{movie.id}/delete/").content.decode()
    assert "delete the movie 'Alien' in format DVD?" in page


def test_delete_a_movie_without_imdb_info(user_client):
    movie = make_movie()
    response = user_client.post(f"/{movie.id}/delete/")
    assert response.url == "/"
    assert Movie.objects.count() == 0


def test_delete_removes_unused_imdb_info_and_cover(user_client, media_root):
    info = make_imdb()
    cover = with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    user_client.post(f"/{movie.id}/delete/")
    assert Movie.objects.count() == 0
    assert ImdbInfo.objects.count() == 0
    assert not cover.exists()


def test_delete_keeps_shared_imdb_info(user_client, media_root):
    info = make_imdb()
    with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    make_movie("Alien (BR)", format="BR", imdb_info=info)
    user_client.post(f"/{movie.id}/delete/")
    assert Movie.objects.count() == 1
    assert ImdbInfo.objects.count() == 1


def test_delete_a_movie_whose_imdb_info_has_no_cover(user_client):
    movie = make_movie(imdb_info=make_imdb())
    assert user_client.post(f"/{movie.id}/delete/").status_code == 302


def test_delete_needs_sign_in(client):
    movie = make_movie()
    assert client.post(f"/{movie.id}/delete/").status_code == 302
    assert Movie.objects.count() == 1


# Clear (after "Clear IMDB Info" on the edit page)


def test_clear_page(user_client):
    movie = make_movie()
    page = user_client.get(f"/{movie.id}/clear/").content.decode()
    assert f"With movie 'Alien' (ID={movie.id}) released in 1979" in page


def test_clear_goes_to_the_list(user_client, media_root):
    info = make_imdb()
    cover = with_cover(info, media_root)
    movie = make_movie(imdb_info=info)
    response = user_client.post(f"/{movie.id}/clear/", {"clear": ""})
    assert response.url == "/"
    movie.refresh_from_db()
    assert movie.imdb_info is None
    assert ImdbInfo.objects.count() == 0
    assert not cover.exists()


def test_clear_keeps_shared_imdb_info(user_client):
    info = make_imdb()
    movie = make_movie(imdb_info=info)
    make_movie("Alien (BR)", format="BR", imdb_info=info)
    user_client.post(f"/{movie.id}/clear/", {"clear": ""})
    movie.refresh_from_db()
    assert movie.imdb_info is None
    assert ImdbInfo.objects.count() == 1


def test_clear_page_does_not_clear_until_posted(user_client):
    movie = make_movie(imdb_info=make_imdb())
    user_client.get(f"/{movie.id}/clear/")
    movie.refresh_from_db()
    assert movie.imdb_info is not None


def test_clear_and_find_clears(user_client):
    movie = make_movie(imdb_info=make_imdb())
    user_client.post(f"/{movie.id}/clear/", {"clear_and_find": ""})
    movie.refresh_from_db()
    assert movie.imdb_info is None
    assert ImdbInfo.objects.count() == 0


@pytest.mark.parametrize("button", ["clear", "clear_and_find"])
def test_clearing_an_unknown_movie_is_not_found(user_client, button):
    assert user_client.post("/99/clear/", {button: ""}).status_code == 404


def test_saving_a_deleted_movie_does_not_add_it_again(user_client):
    assert post(user_client, 99).status_code == 404
    assert Movie.objects.count() == 0


@pytest.mark.parametrize(
    ("url", "buttons"),
    [
        ("/create_update/{}/", ["Back", "Cancel", "Delete"]),
        ("/{}/clear/", ["Back", "Cancel"]),
        ("/{}/delete/", ["Cancel"]),
        ("/find/", ["Cancel"]),
    ],
)
def test_buttons_that_leave_the_page_do_not_submit(user_client, url, buttons):
    movie = make_movie()
    page = user_client.get(url.format(movie.id)).content.decode()
    found = re.findall(r"<button([^>]*)>\s*([^<]*?)\s*</button>", page)
    types = {text: 'type="button"' in attrs for attrs, text in found}
    assert {text: types.get(text) for text in buttons} == dict.fromkeys(buttons, True)


def test_clear_and_find(user_client):
    movie = make_movie()
    response = user_client.post(f"/{movie.id}/clear/", {"clear_and_find": ""})
    assert response.url == f"/find_results/?title=Alien&identifier={movie.id}"
