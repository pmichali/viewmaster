"""The app's settings, from the environment (the cluster's Secret, or dev.env)."""

import runpy
from pathlib import Path

from django.core.management import call_command

SETTINGS = (
    Path(__file__).parent.parent / "movie_library" / "movie_library" / "settings.py"
)
VARIABLES = (
    "SECRET_KEY",
    "DEBUG",
    "ALLOWED_HOSTS",
    "PUBLIC_DOMAIN",
    "HOSTNAME",
    "DB_HOST",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "TEST_LOG_ROOT",
    "DJANGO_LOG_LEVEL",
)


def load(monkeypatch, **env):
    """Read the settings file afresh with only these variables set."""
    for name in VARIABLES:
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return runpy.run_path(str(SETTINGS))


def test_defaults(monkeypatch):
    settings = load(monkeypatch)
    assert settings["DEBUG"] is False
    assert settings["ALLOWED_HOSTS"] == []
    assert settings["CSRF_TRUSTED_ORIGINS"] == ["https://missing-domain-name"]
    assert settings["STATIC_ROOT"].endswith("/public/static")
    assert settings["MEDIA_ROOT"].endswith("/public/media")
    assert (
        settings["LOGGING"]["handlers"]["file"]["filename"]
        == "/var/log//viewmaster.log"
    )
    assert settings["LOGGING"]["loggers"]["viewmaster"]["level"] == "INFO"


def test_values_from_the_environment(monkeypatch):
    settings = load(
        monkeypatch,
        SECRET_KEY="s",
        DEBUG="1",
        ALLOWED_HOSTS="a.example,b.example",
        PUBLIC_DOMAIN="movies.example",
        DB_HOST="db",
        POSTGRES_DB="viewmaster",
        POSTGRES_USER="user",
        POSTGRES_PASSWORD="pw",
        TEST_LOG_ROOT="/tmp/logs",
    )
    assert settings["SECRET_KEY"] == "s"
    assert settings["DEBUG"] is True
    assert settings["ALLOWED_HOSTS"] == ["a.example", "b.example"]
    assert settings["CSRF_TRUSTED_ORIGINS"] == ["https://movies.example"]
    db = settings["DATABASES"]["default"]
    assert (db["HOST"], db["NAME"], db["USER"], db["PASSWORD"]) == (
        "db",
        "viewmaster",
        "user",
        "pw",
    )
    assert (
        settings["LOGGING"]["handlers"]["file"]["filename"]
        == "/tmp/logs/viewmaster.log"
    )
    assert settings["LOGGING"]["loggers"]["viewmaster"]["level"] == "DEBUG"


def test_log_level_can_be_set(monkeypatch):
    settings = load(monkeypatch, DJANGO_LOG_LEVEL="warning")
    assert settings["LOGGING"]["loggers"]["viewmaster"]["level"] == "WARNING"


def test_folders_in_the_pod(monkeypatch):
    """The pod's host name has "viewmaster" in it."""
    settings = load(monkeypatch, HOSTNAME="viewmaster-6d9f-abcde")
    assert settings["STATIC_ROOT"] == "/vol/web/static"
    assert settings["MEDIA_ROOT"] == "/vol/web/media"


def test_static_files_are_compressed_by_whitenoise(monkeypatch):
    backend = load(monkeypatch)["STORAGES"]["staticfiles"]["BACKEND"]
    assert backend == "whitenoise.storage.CompressedManifestStaticFilesStorage"


def test_static_files_can_be_collected(monkeypatch, settings, tmp_path):
    """The pod does this as it starts; a file that names a missing one stops it."""
    settings.STORAGES = load(monkeypatch)["STORAGES"]
    settings.STATIC_ROOT = str(tmp_path)
    call_command("collectstatic", interactive=False, verbosity=0)
    assert list(tmp_path.glob("bootstrap/css/bootstrap.min.*.css"))
