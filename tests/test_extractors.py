"""Conversion of OMDb values to what the catalog stores."""

import datetime

import pytest

from viewmaster.extractors import (
    CATEGORY_CHOICES,
    extract_duration,
    extract_rating,
    extract_time,
    extract_year,
    filter_genres,
    order_genre_choices,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("117 min", "01:57"),
        ("45 min", "00:45"),
        ("0 min", "00:00"),
        ("N/A", "00:00"),
        ("", "00:00"),
    ],
)
def test_extract_time(text, expected):
    assert extract_time(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("117 min", datetime.time(1, 57)),
        ("60 min", datetime.time(1, 0)),
        ("N/A", datetime.time(0, 0)),
        ("?", datetime.time(0, 0)),
    ],
)
def test_extract_duration(text, expected):
    assert extract_duration(text) == expected


def test_extract_duration_over_a_day_fails():
    """1440 minutes or more cannot be a time of day."""
    with pytest.raises(ValueError, match="hour"):
        extract_duration("1440 min")


@pytest.mark.parametrize(
    ("rated", "expected"),
    [
        ("PG-13", "PG-13"),
        ("R", "R"),
        ("?", "?"),
        ("Not Rated", "NR"),
        ("TV-MA", "NR"),
        ("", "NR"),
    ],
)
def test_extract_rating(rated, expected):
    assert extract_rating(rated) == expected


@pytest.mark.parametrize(
    ("year", "expected"),
    [("1979", 1979), ("2005\u20132009", 2005), ("N/A", 0), ("?", 0), ("", 0)],
)
def test_extract_year(year, expected):
    assert extract_year(year) == expected


def test_filter_genres_translates_and_sorts():
    genres, msgs = filter_genres(
        "Sci-Fi, Animation, Science Fiction, Music, War, Sport, N/A"
    )
    assert genres == "ANIMATED, MILITARY, MISC, MUSICAL, SCI-FI, SCI-FI, SPORTS"
    assert msgs[0].startswith("Provided genres:")
    assert msgs[-1].startswith("Used genres:")


def test_filter_genres_drops_unknown_genres():
    genres, msgs = filter_genres("Drama, Film-Noir")
    assert genres == "DRAMA"
    assert "Genre FILM-NOIR is not in set of known genres - ignoring" in msgs


def test_filter_genres_of_nothing():
    assert filter_genres("")[0] == ""


def test_order_genre_choices_without_suggestions():
    choices = order_genre_choices("")
    assert choices[0] == ("", "--------")
    assert choices[1:] == CATEGORY_CHOICES


def test_order_genre_choices_puts_suggestions_first():
    choices = order_genre_choices("HORROR, SCI-FI")
    assert choices[:3] == [("HORROR", "horror"), ("SCI-FI", "sci-fi"), ("", "--------")]
    others = choices[3:]
    assert others == sorted(others)
    assert set(others) == set(CATEGORY_CHOICES) - {
        ("HORROR", "horror"),
        ("SCI-FI", "sci-fi"),
    }
