"""The custom template tags."""

import pytest

from viewmaster.models import ImdbInfo
from viewmaster.templatetags.custom_template_tags import (
    actors,
    directors,
    identifier,
    movie_cover,
    plot,
)


def test_cover_without_imdb_info():
    assert movie_cover(None, "Alien") == ' src="/static/viewmaster/no-image.png"'


def test_cover_from_the_file():
    info = ImdbInfo(
        identifier="tt1", cover_file="covers/tt1.jpg", cover_url="https://x/a.jpg"
    )
    assert movie_cover(info, "Alien") == ' src="/media/covers/tt1.jpg"'


def test_cover_from_the_url_when_there_is_no_file():
    info = ImdbInfo(identifier="tt1", cover_url="https://img.example/a.jpg")
    assert (
        movie_cover(info, "Alien") == 'class="missing" src="https://img.example/a.jpg"'
    )


@pytest.mark.parametrize("url", ["", "N/A"])
def test_cover_without_any(url):
    info = ImdbInfo(identifier="tt1", cover_url=url)
    assert movie_cover(info, "Alien") == ' src="/static/viewmaster/no-imdb.png"'


@pytest.mark.parametrize(
    ("tag", "field", "missing"),
    [
        (plot, "plot", "?"),
        (directors, "directors", "?"),
        (actors, "actors", "?"),
        (identifier, "identifier", "UNKNOWN"),
    ],
)
def test_text_tags(tag, field, missing):
    assert tag(None) == missing
    assert tag(ImdbInfo(**{field: ""})) == missing
    assert tag(ImdbInfo(**{field: "value"})) == "value"
