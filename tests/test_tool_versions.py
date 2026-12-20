"""Test that tools that are named in two places have the same version."""

import re
import tomllib
from pathlib import Path

PROJECT = Path(__file__).parent.parent


def test_pre_commit_runs_the_locked_ruff():
    """Otherwise a commit and `make check` can disagree."""
    lock = tomllib.loads((PROJECT / "uv.lock").read_text(encoding="utf-8"))
    (locked,) = [p["version"] for p in lock["package"] if p["name"] == "ruff"]
    hooks = (PROJECT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    match = re.search(r"ruff-pre-commit\n +rev: v(\S+)", hooks)
    assert match is not None
    assert match.group(1) == locked


def test_make_audit_uses_the_uv_of_the_image():
    makefile = (PROJECT / "Makefile").read_text(encoding="utf-8")
    dockerfile = (PROJECT / "Dockerfile").read_text(encoding="utf-8")
    audit = re.search(r"^AUDIT_UV_VERSION := (\S+)$", makefile, re.M)
    image = re.search(r"astral-sh/uv:(\S+) ", dockerfile)
    assert audit is not None
    assert image is not None
    assert audit.group(1) == image.group(1)


def test_local_postgres_is_like_the_cluster():
    """Same image and locale, or the tests and make dev can differ from the cluster."""
    makefile = (PROJECT / "Makefile").read_text(encoding="utf-8")
    deploy = (PROJECT / "deploy/postgres.yaml").read_text(encoding="utf-8")
    local = (PROJECT / "scripts/local-postgres.sh").read_text(encoding="utf-8")
    image = re.search(r"^POSTGRES_IMAGE \?= (\S+)$", makefile, re.M)
    assert image is not None
    assert f"image: {image.group(1)}\n" in deploy
    locale = "--locale-provider=builtin --locale=C.UTF-8"
    assert locale in deploy
    assert locale in local


def test_images_are_fixed_versions():
    for name in ["deployment.yaml", "postgres.yaml"]:
        text = (PROJECT / "deploy" / name).read_text(encoding="utf-8")
        for image in re.findall(r"image: (\S+)", text):
            tag = image.partition(":")[2]
            assert tag, image
            assert tag != "latest", image


def test_configmaps_set_the_log_level_that_the_app_reads():
    settings = PROJECT / "movie_library/movie_library/settings.py"
    assert '"DJANGO_LOG_LEVEL"' in settings.read_text(encoding="utf-8")
    for name in ["viewmaster-configmap.yaml", "viewmaster-configmap-debug.yaml"]:
        text = (PROJECT / "deploy" / name).read_text(encoding="utf-8")
        assert "  DJANGO_LOG_LEVEL:" in text


def test_database_check_names_the_user_and_database():
    """Without them, postgres logs a FATAL error for each check."""
    deploy = (PROJECT / "deploy/postgres.yaml").read_text(encoding="utf-8")
    assert '-U "$POSTGRES_USER" -d "$POSTGRES_DB"' in deploy


def test_the_server_answers_more_than_one_request_at_a_time():
    """A slow OMDb search would otherwise hold up every other page."""
    script = (PROJECT / "scripts/runserver.bash").read_text(encoding="utf-8")
    assert "--threads 4 " in script
