"""dev-copy (make dev and make dev-copy), with stand-ins for docker and uv."""

import os
import time

import pytest

from tests.scripts import DUMP, ROOT, SCRIPTS, Bin, run

# A made-up dev.env that tries to point the app at another database.
DEV_ENV = """SECRET_KEY=made-up
OMDB_API_KEY=made-up-omdb
DB_HOST=live-db.example
PGPORT=5432
POSTGRES_DB=live
POSTGRES_USER=live-user
POSTGRES_PASSWORD=live-password
PGHOSTADDR=10.0.0.1
DJANGO_SETTINGS_MODULE=other.settings
"""

# A container that is ready at once, on port 55432. "docker_down" makes Docker
# unavailable, and "start_fails" makes docker run fail. What psql is sent goes to the
# file "loaded".
DOCKER = r"""
case "$1" in
    info) [[ ! -e docker_down ]] ;;
    run) [[ ! -e start_fails ]] && echo c0ffee ;;
    exec)
        case "$*" in
            *pg_isready*) ;;
            *psql*) cat >loaded; [[ ! -e load_fails ]] ;;
        esac ;;
    port) echo 127.0.0.1:55432 ;;
    rm|logs) ;;
    *) exit 99 ;;
esac
"""

# Records what the app was started with.
UV = r"""
{
    echo "ARGS $*"
    for name in DB_HOST PGPORT POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD PGHOSTADDR \
        DJANGO_SETTINGS_MODULE DEBUG ALLOWED_HOSTS HOSTNAME TEST_LOG_ROOT SECRET_KEY \
        DJANGO_SUPERUSER_PASSWORD; do
        echo "$name=${!name-<unset>}"
    done
    echo "PWD=$PWD"
} >>"$(dirname "$0")/app"
"""


@pytest.fixture
def bin_(tmp_path):
    stubs = Bin(tmp_path / "bin")
    stubs.add("docker", DOCKER)
    # Not in the folder's calls: uv runs in movie_library/, and records there by its
    # own path.
    (stubs.dir / "uv").write_text("#!/usr/bin/env bash\n" + UV)
    (stubs.dir / "uv").chmod(0o755)
    return stubs


@pytest.fixture
def dev_env(tmp_path):
    path = tmp_path / "dev.env"
    path.write_text(DEV_ENV)
    return path


@pytest.fixture
def backups(tmp_path):
    folder = tmp_path / "backups"
    folder.mkdir()
    return folder


def dev_copy(bin_, dev_env, *args, backups=None):
    env = {
        "POSTGRES_IMAGE": "postgres:16.3-alpine",
        "DEV_ENV": str(dev_env),
        "DEV_PORT": "8123",
    }
    if backups:
        env["BACKUP_DIR"] = str(backups)
    return run([SCRIPTS / "dev-copy", *args], bin_, env=env)


def app_runs(bin_):
    """Each run of the app: its arguments and environment."""
    runs = []
    for line in (bin_.dir / "app").read_text().splitlines():
        if line.startswith("ARGS "):
            runs.append({"ARGS": line[5:]})
        else:
            name, _, value = line.partition("=")
            runs[-1][name] = value
    return runs


def test_dev_on_an_empty_database(bin_, dev_env):
    result = dev_copy(bin_, dev_env, "--empty")
    assert result.returncode == 0, result.stderr
    runs = app_runs(bin_)
    assert [r["ARGS"] for r in runs] == [
        "run python manage.py migrate",
        "run python manage.py createsuperuser --noinput "
        "--username dev --email dev@localhost",
        "run python manage.py runserver 127.0.0.1:8123",
    ]
    assert runs[1]["DJANGO_SUPERUSER_PASSWORD"] == "dev"
    assert "Sign in as dev, password dev." in result.stdout
    assert not (bin_.dir / "loaded").exists()
    assert "docker rm --force --volumes c0ffee" in bin_.calls()


def test_dev_points_the_app_only_at_the_container(bin_, dev_env):
    dev_copy(bin_, dev_env, "--empty")
    for app in app_runs(bin_):
        assert app["DB_HOST"] == "127.0.0.1"
        assert app["PGPORT"] == "55432"
        assert (app["POSTGRES_DB"], app["POSTGRES_USER"]) == (
            "viewmaster",
            "viewmaster",
        )
        assert app["POSTGRES_PASSWORD"] == "unused"
        assert app["PGHOSTADDR"] == "<unset>"
        assert app["DJANGO_SETTINGS_MODULE"] == "<unset>"
        assert (app["DEBUG"], app["HOSTNAME"]) == ("1", "localhost")
        assert app["ALLOWED_HOSTS"] == "127.0.0.1,localhost"
        assert app["TEST_LOG_ROOT"] == str(ROOT / "public")
        assert app["SECRET_KEY"] == "made-up"
        assert app["PWD"] == str(ROOT / "movie_library")


def test_container_is_local_and_temporary(bin_, dev_env):
    dev_copy(bin_, dev_env, "--empty")
    [start] = [c for c in bin_.calls() if c.startswith("docker run")]
    assert "--rm --name viewmaster-dev" in start
    assert "--publish 127.0.0.1::5432" in start
    assert "--tmpfs /var/lib/postgresql/data" in start
    assert start.endswith("postgres:16.3-alpine")


def test_dev_copy_loads_the_newest_backup(bin_, dev_env, backups):
    for day, age in ((1, 3), (2, 1), (3, 2)):
        path = backups / f"viewmaster-2026120{day}-000000.sql"
        path.write_text(DUMP.replace("viewmaster_movie", f"movie_{day}"))
        then = time.time() - age * 3600
        os.utime(path, (then, then))
    result = dev_copy(bin_, dev_env, backups=backups)
    assert result.returncode == 0, result.stderr
    assert "movie_2" in (bin_.dir / "loaded").read_text()
    assert "Cover images are not in a database backup" in result.stdout
    assert "createsuperuser" not in (bin_.dir / "app").read_text()


def test_dev_copy_of_a_given_backup(bin_, dev_env, tmp_path):
    chosen = tmp_path / "chosen.sql"
    chosen.write_text(DUMP)
    result = dev_copy(bin_, dev_env, str(chosen))
    assert result.returncode == 0, result.stderr
    assert (bin_.dir / "loaded").read_text() == DUMP


def test_dev_copy_without_a_backup(bin_, dev_env, backups):
    result = dev_copy(bin_, dev_env, backups=backups)
    assert result.returncode == 1
    assert "There is no backup. Run: make db-backup" in result.stderr
    assert bin_.calls() == []


def test_dev_copy_needs_the_backup_folder(bin_, dev_env):
    result = dev_copy(bin_, dev_env)
    assert "VIEWMASTER_BACKUP_DIR is not set" in result.stderr


def test_dev_copy_of_an_incomplete_backup(bin_, dev_env, tmp_path):
    bad = tmp_path / "bad.sql"
    bad.write_text(DUMP.replace("dump complete", ""))
    result = dev_copy(bin_, dev_env, str(bad))
    assert result.returncode == 1
    assert "is not a complete SQL backup" in result.stderr
    assert bin_.calls() == []


def test_dev_copy_when_loading_fails(bin_, dev_env, tmp_path):
    good = tmp_path / "good.sql"
    good.write_text(DUMP)
    bin_.file("load_fails")
    result = dev_copy(bin_, dev_env, str(good))
    assert result.returncode == 1
    assert "Could not load the backup." in result.stderr
    assert not (bin_.dir / "app").exists()
    assert "docker rm --force --volumes c0ffee" in bin_.calls()


def test_dev_without_dev_env(bin_, tmp_path):
    result = dev_copy(bin_, tmp_path / "none.env", "--empty")
    assert result.returncode == 1
    assert "Missing" in result.stderr


def test_dev_without_docker(bin_, dev_env):
    bin_.file("docker_down")
    result = dev_copy(bin_, dev_env, "--empty")
    assert result.returncode == 1
    assert "Docker is needed, and is not running." in result.stderr


def test_dev_when_the_container_does_not_start(bin_, dev_env):
    bin_.file("start_fails")
    result = dev_copy(bin_, dev_env, "--empty")
    assert result.returncode == 1
    assert "docker rm -f viewmaster-dev" in result.stderr
    assert not (bin_.dir / "app").exists()
