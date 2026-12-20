"""The forms' checks and set-up."""

import datetime
from collections.abc import Iterable

import pytest
from django.forms import ChoiceField

from tests.helpers import FakeResponse
from viewmaster.extractors import CATEGORY_CHOICES
from viewmaster.forms import (
    MovieCreateEditForm,
    MovieFindForm,
    MovieImdbCreateEditForm,
    MovieListForm,
)

pytestmark = pytest.mark.django_db

THIS_YEAR = datetime.date.today().year


def movie_data(**changes):
    data = {
        "title": "Alien",
        "release": "1979",
        "rating": "R",
        "category": "HORROR",
        "format": "DVD",
        "duration": "1:57",
        "aspect": "2.39:1",
        "audio": "DD5.1",
        "collection": "",
        "cost": "9.99",
        "paid": "on",
    }
    data.update(changes)
    return data


def imdb_data(**changes):
    data = {
        "title_name": "Alien",
        "release_date": "1979",
        "mpaa_rating": "R",
        "run_time": "01:57",
        "plot": "A crew meets a deadly creature.",
        "actors": "Sigourney Weaver",
        "directors": "Ridley Scott",
        "genres": "HORROR, SCI-FI",
        "identifier": "tt0078748",
        "cover_url": "",
    }
    data.update(changes)
    return data


def test_movie_form_is_valid():
    form = MovieCreateEditForm(movie_data())
    assert form.is_valid(), form.errors
    movie = form.save()
    assert movie.duration == datetime.time(1, 57)
    assert movie.paid
    assert not movie.bad


@pytest.mark.parametrize("release", ["1900", str(THIS_YEAR)])
def test_movie_release_limits_are_allowed(release):
    assert MovieCreateEditForm(movie_data(release=release)).is_valid()


@pytest.mark.parametrize(
    ("release", "error"),
    [
        ("1899", "date must be greater than 1900"),
        (str(THIS_YEAR + 1), f"release date {THIS_YEAR + 1} is in future"),
        ("soon", "Enter a whole number."),
    ],
)
def test_movie_release_is_checked(release, error):
    form = MovieCreateEditForm(movie_data(release=release))
    assert not form.is_valid()
    assert form.errors["release"] == [error]


def test_movie_cost_must_not_be_negative():
    form = MovieCreateEditForm(movie_data(cost="-1"))
    assert form.errors["cost"] == ["Cost must be a positive amount"]


def test_movie_cost_of_zero_is_allowed():
    assert MovieCreateEditForm(movie_data(cost="0")).is_valid()


@pytest.mark.parametrize(
    "field", ["title", "release", "category", "format", "duration", "cost"]
)
def test_movie_required_fields(field):
    form = MovieCreateEditForm(movie_data(**{field: ""}))
    assert form.errors[field] == ["This field is required."]


def test_movie_form_help_texts_become_tool_tips():
    form = MovieCreateEditForm()
    title = form.fields["title"]
    assert title.help_text is None
    assert title.widget.attrs["title"] == "Up to 60 characters for title."
    assert title.widget.attrs["data-bs-toggle"] == "tooltip"
    assert (
        form.fields["paid"]
        .widget.attrs["title"]
        .startswith("Indicates movie was purchased")
    )


def test_movie_form_category_choices_from_initial():
    choices = [("SCI-FI", "sci-fi"), ("", "--------"), ("ACTION", "action")]
    form = MovieCreateEditForm(initial={"category_choices": choices})
    category = form.fields["category"]
    assert isinstance(category, ChoiceField)
    assert category.choices == choices
    assert form.fields["category"].widget.attrs["title"] == "Select a genre"


def test_movie_form_default_category_choices():
    form = MovieCreateEditForm()
    category = form.fields["category"]
    assert isinstance(category, ChoiceField)
    choices = category.choices
    assert isinstance(choices, Iterable)
    assert list(choices)[1:] == CATEGORY_CHOICES


def test_imdb_form_is_valid_and_saves_without_a_cover():
    form = MovieImdbCreateEditForm(imdb_data())
    assert form.is_valid(), form.errors
    info = form.save()
    assert info.pk is not None
    assert not info.cover_file


def test_imdb_form_save_downloads_the_cover(web, media_root):
    web.add("img.example", FakeResponse(content=b"jpeg"))
    form = MovieImdbCreateEditForm(imdb_data(cover_url="https://img.example/alien.jpg"))
    assert form.is_valid(), form.errors
    info = form.save()
    assert info.cover_file.name == "covers/tt0078748.jpg"
    assert (media_root / "covers" / "tt0078748.jpg").read_bytes() == b"jpeg"


def test_imdb_form_save_without_commit(web):
    web.add("img.example", FakeResponse(404))
    form = MovieImdbCreateEditForm(imdb_data(cover_url="https://img.example/alien.jpg"))
    assert form.is_valid()
    info = form.save(commit=False)
    assert info.pk is None


@pytest.mark.parametrize(
    "field", ["title_name", "release_date", "run_time", "genres", "identifier"]
)
def test_imdb_required_fields(field):
    form = MovieImdbCreateEditForm(imdb_data(**{field: ""}))
    assert form.errors[field] == ["This field is required."]


@pytest.mark.xfail(
    reason="Future Work: MovieImdbCreateEditForm.clean_release is for a missing field"
)
def test_imdb_release_is_checked():
    assert not MovieImdbCreateEditForm(imdb_data(release_date="1800")).is_valid()


def test_imdb_form_help_texts_become_tool_tips():
    form = MovieImdbCreateEditForm()
    assert form.fields["identifier"].widget.attrs["title"] == "IMDB movie ID."
    assert form.fields["identifier"].help_text is None


def test_list_form():
    form = MovieListForm(initial={"mode": "date"})
    assert (
        form.fields["search_by"].widget.attrs["class"] == "form-select form-select-md"
    )
    assert form["mode"].value() == "date"


def test_find_form():
    form = MovieFindForm({"partial_title": "Alien*"})
    assert form.is_valid()
    assert (
        form.fields["partial_title"].widget.attrs["placeholder"] == "Title to find..."
    )
    assert not MovieFindForm({"partial_title": "x" * 61}).is_valid()
