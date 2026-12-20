"""The movie list, the find pages, and signing in and out."""

import logging
import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from tests.helpers import make_imdb, make_movie

pytestmark = pytest.mark.django_db


@pytest.fixture
def catalog():
    """Four movies, and one on laserdisc, which the list hides unless asked."""
    scott = make_imdb(
        directors="Ridley Scott", actors="Sigourney Weaver", plot="A crew in space."
    )
    make_movie(
        "alien",
        category="HORROR",
        release=1979,
        format="DVD",
        collection="Alien",
        imdb_info=scott,
    )
    make_movie(
        "Blade Runner",
        category="SCI-FI",
        release=1982,
        format="BR",
        imdb_info=make_imdb(
            identifier="tt0083658",
            directors="Ridley Scott",
            actors="Harrison Ford",
            plot="A detective hunts replicants.",
        ),
    )
    make_movie("2001", category="SCI-FI", release=1968, format="4K", paid=False)
    make_movie(
        "Aliens", category="HORROR", release=1986, format="BR", collection="Alien"
    )
    make_movie("Laserdisc Movie", category="ACTION", release=1990, format="LD")


def titles(response):
    return [movie.title for movie in response.context["movies"]]


def set_session(client, **values):
    session = client.session
    session.update(values)
    session.save()


def test_empty_catalog(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.context["total"] == 0
    assert "No matching movies." in response.content.decode()


def test_list_needs_no_sign_in(client, catalog):
    """As now; Future Work asks whether it should."""
    assert client.get("/").status_code == 200


def test_first_view_is_alphabetical_without_laserdiscs(client, catalog):
    response = client.get("/")
    assert titles(response) == ["2001", "alien", "Aliens", "Blade Runner"]
    assert client.session["mode"] == "alpha"
    page = response.content.decode()
    assert 'href="#go-#"' in page
    assert 'href="#go-A"' in page
    assert "Laserdisc Movie" not in page


def test_totals_and_stats_of_paid_movies(client, catalog):
    response = client.get("/")
    assert response.context["total"] == 5
    assert response.context["total_paid"] == 4
    stats = {s["format"]: s["count"] for s in response.context["stats"]}
    assert stats == {"BR": 2, "DVD": 1, "LD": 1}


ORDERS = {
    "alpha": ["2001", "alien", "Aliens", "Blade Runner"],
    "cat_alpha": ["alien", "Aliens", "2001", "Blade Runner"],
    "cat_date_alpha": ["Aliens", "alien", "Blade Runner", "2001"],
    "date": ["Aliens", "Blade Runner", "alien", "2001"],
    "collection": ["alien", "Aliens"],
    "disk": ["2001", "Aliens", "Blade Runner", "alien"],
}
GROUPS = {
    "alpha": "go-#",
    "cat_alpha": "go-HORROR",
    "cat_date_alpha": "go-SCI-FI",
    "date": "go-1986",
    "collection": "go-Alien",
    "disk": "go-4K",
}


@pytest.mark.parametrize("mode", ORDERS)
def test_modes_by_post(client, catalog, mode):
    response = client.post("/", {"mode": mode})
    assert titles(response) == ORDERS[mode]
    assert f'id="{GROUPS[mode]}"' in response.content.decode()
    assert client.session["mode"] == mode


@pytest.mark.parametrize("mode", ORDERS)
def test_modes_from_the_session(client, catalog, mode):
    set_session(client, mode=mode)
    response = client.get("/")
    assert titles(response) == ORDERS[mode]
    assert response.context["form"]["mode"].value() == mode


def test_post_without_a_mode_keeps_the_sessions(client, catalog):
    set_session(client, mode="date")
    assert titles(client.post("/", {})) == ORDERS["date"]


def test_show_laserdiscs(client, catalog):
    response = client.post("/", {"mode": "alpha", "show_ld": "on"})
    assert titles(response)[-1] == "Laserdisc Movie"
    assert client.session["show_ld"] == "on"
    assert "Laserdisc Movie" in titles(client.get("/"))


def test_show_details(client, catalog, media_root):
    response = client.post("/", {"mode": "alpha", "show_details": "on"})
    page = response.content.decode()
    assert "PLOT: A crew in space." in page
    assert "STARS: Sigourney Weaver" in page
    assert "DIRS: Ridley Scott" in page
    assert 'src="/static/viewmaster/no-image.png"' in page  # 2001 has no IMDB info
    assert 'class="missing" src="https://img.example/alien.jpg"' in page
    assert "PLOT: ?" in page
    set_session(client, show_details="")
    assert "PLOT:" not in client.get("/").content.decode()


@pytest.mark.parametrize(
    ("how", "phrase", "found"),
    [
        ("title", "ALIEN", ["alien", "Aliens"]),
        ("actors", "harrison", ["Blade Runner"]),
        ("directors", "scott", ["alien", "Blade Runner"]),
        ("plot", "replicant", ["Blade Runner"]),
        ("title", "nothing like it", []),
    ],
)
def test_search(client, catalog, how, phrase, found):
    response = client.post("/", {"mode": "alpha", "phrase": phrase, "search_by": how})
    assert titles(response) == found


def test_search_by_title_is_the_default(client, catalog):
    assert titles(client.post("/", {"mode": "alpha", "phrase": "runner"})) == [
        "Blade Runner"
    ]


def test_search_with_the_search_button_and_no_phrase_finds_all(client, catalog):
    response = client.post(
        "/", {"mode": "alpha", "phrase": "", "search.x": "3", "search.y": "4"}
    )
    assert titles(response) == ORDERS["alpha"]


def test_search_hides_laserdiscs(client, catalog):
    assert titles(client.post("/", {"mode": "alpha", "phrase": "laserdisc"})) == []
    response = client.post(
        "/", {"mode": "alpha", "phrase": "laserdisc", "show_ld": "on"}
    )
    assert titles(response) == ["Laserdisc Movie"]


def test_each_movie_links_to_its_lookup(client, catalog):
    page = client.get("/").content.decode()
    assert len(re.findall(r'href="/\d+/lookup/"', page)) == 4


# Signing in and out


def test_sign_in(client, django_user_model):
    django_user_model.objects.create_user("editor", password="pw", is_staff=True)
    response = client.post(
        "/admin/login/", {"username": "editor", "password": "pw", "next": "/find/"}
    )
    assert response.status_code == 302
    assert response.url == "/find/"
    assert client.get("/find/").status_code == 200


def test_sign_in_with_a_wrong_password(client, django_user_model):
    django_user_model.objects.create_user("editor", password="pw", is_staff=True)
    response = client.post("/admin/login/", {"username": "editor", "password": "bad"})
    assert response.status_code == 200
    assert "_auth_user_id" not in client.session


def test_list_shows_the_user(user_client):
    assert "User: editor" in user_client.get("/").content.decode()


def logout_form(page):
    """The action and hidden fields of the list page's LOGOUT form."""
    form = re.search(
        r'<form method="post" action="([^"]+)" id="logout_form">(.*?)</form>',
        page,
        re.S,
    )
    assert form is not None
    fields = dict(
        re.findall(
            r'<input type="hidden" name="([^"]+)" value="([^"]*)"', form.group(2)
        )
    )
    return form.group(1), fields


def test_logout_signs_out_and_returns_to_the_list(user_client):
    page = user_client.get("/").content.decode()
    assert "LOGOUT</button>" in page
    action, fields = logout_form(page)
    assert action == "/admin/logout/"
    response = user_client.post(action, fields)
    assert response.status_code == 302
    assert response.url == "/"
    assert "_auth_user_id" not in user_client.session


def test_logout_needs_post(user_client):
    """Django 5.0 and later refuse a GET, so a link cannot sign out."""
    assert user_client.get("/admin/logout/").status_code == 405
    assert "_auth_user_id" in user_client.session


# Finding a movie in OMDb


@pytest.mark.parametrize("url", ["/find/", "/find_results/", "/create_update/0/"])
def test_editing_pages_need_sign_in(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response.url == f"/admin/login/?next={url}"


def test_find_page(user_client):
    response = user_client.get("/find/")
    assert response.status_code == 200
    assert 'name="partial_title"' in response.content.decode()


SEARCH = {
    "Search": [
        {
            "Title": "Alien",
            "Year": "1979",
            "imdbID": "tt0078748",
            "Poster": "https://img.example/a.jpg",
        },
        {
            "Title": "Alien Nation",
            "Year": "1988",
            "imdbID": "tt0094631",
            "Poster": "N/A",
        },
    ],
    "totalResults": "2",
    "Response": "True",
}


def test_find_results_for_a_new_movie(user_client, web):
    web.omdb(SEARCH)
    response = user_client.post("/find_results/", {"partial_title": "Alien*"})
    assert response.context["count"] == 2
    assert response.context["identifier"] == 0
    assert web.calls[0].endswith("&s=Alien%2A")
    page = response.content.decode()
    assert 'href="/create_update/0/?title=Alien%2A&movie_id=tt0078748"' in page
    assert '<img src="https://img.example/a.jpg"' in page
    assert "N/A" in page


def test_find_results_for_an_existing_movie(user_client, web):
    web.omdb(SEARCH)
    response = user_client.get("/find_results/", {"title": "Alien", "identifier": "7"})
    assert (
        'href="/create_update/7/?title=Alien&movie_id=tt0094631"'
        in response.content.decode()
    )


def test_find_results_without_a_title(user_client, web):
    web.omdb({"Response": "False", "Error": "Movie not found!"})
    user_client.get("/find_results/")
    assert web.calls[0].endswith("&s=missing%20title")


def test_find_results_with_no_match(user_client, web):
    web.omdb({"Response": "False", "Error": "Movie not found!"})
    response = user_client.post("/find_results/", {"partial_title": "zzzz"})
    assert response.context["count"] == 0
    assert "No matches found in IMDB." in response.content.decode()


def test_find_results_with_an_empty_title(user_client, web):
    response = user_client.post("/find_results/", {"partial_title": ""})
    assert response.status_code == 200
    assert web.calls == []


def test_find_results_when_omdb_fails(user_client, web, caplog, monkeypatch):
    web.omdb({"Error": "Request limit reached!"}, status_code=401)
    # The app's logger does not pass records to the root logger, which caplog reads.
    monkeypatch.setattr(logging.getLogger("viewmaster"), "propagate", True)
    response = user_client.post("/find_results/", {"partial_title": "Alien"})
    assert response.status_code == 200
    page = response.content.decode()
    assert "The IMDB search failed." in page
    assert "No matches found" not in page
    assert 'name="movie_id"' in page
    assert "apikey" not in page
    assert "OMDb search for 'Alien' failed" in caplog.text
    assert "apikey" not in caplog.text


def test_find_results_escape_titles(user_client, web):
    web.omdb(
        {
            "Search": [
                {"Title": "<b>Alien</b>", "Year": "1979", "imdbID": "tt1", "Poster": ""}
            ]
        }
    )
    page = user_client.post(
        "/find_results/", {"partial_title": "Alien"}
    ).content.decode()
    assert "&lt;b&gt;Alien&lt;/b&gt;" in page


@pytest.mark.parametrize("details", ["", "on"])
@pytest.mark.parametrize("method", ["get", "post"])
def test_queries_do_not_grow_with_the_movies(client, method, details):
    data = {"mode": "alpha", "show_details": details}

    def count():
        client.post("/", data)  # sets the session, which opening the list reads
        with CaptureQueriesContext(connection) as queries:
            getattr(client, method)("/", data if method == "post" else {})
        return len(queries)

    make_movie("One", imdb_info=make_imdb(identifier="tt1"))
    with_one = count()
    for number in (2, 3, 4):
        make_movie(str(number), imdb_info=make_imdb(identifier=f"tt{number}"))
    assert count() == with_one


def test_search_stays_in_the_box(client, catalog):
    data = {"mode": "date", "phrase": "Scott", "search_by": "directors"}
    page = client.post("/", data).content.decode()
    assert 'value="Scott"' in page
    assert '<option value="directors" selected>' in page


def test_opening_the_list_again_drops_the_search(client, catalog):
    client.post("/", {"mode": "alpha", "phrase": "runner"})
    response = client.get("/")
    assert response.context["phrase"] == ""


def test_empty_search_keeps_movies_without_imdb_info(client):
    make_movie("Home video")
    response = client.post("/", {"phrase": "", "search_by": "actors"})
    assert titles(response) == ["Home video"]


def test_list_controls_submit_at_once(client, catalog):
    page = client.get("/").content.decode()
    assert '["id_mode", "id_show_details", "id_show_ld"]' in page
    assert "No phrase entered" not in page


@pytest.mark.parametrize(("phrase", "hidden"), [("", True), ("runner", False)])
def test_clear_button_of_the_search_box(client, catalog, phrase, hidden):
    page = client.post("/", {"phrase": phrase}).content.decode()
    button = re.search(r'<button[^>]*id="clearSearch"[^>]*>', page)
    assert button is not None
    assert 'type="button"' in button.group()  # or Enter would press it
    assert (" hidden" in button.group()) is hidden
