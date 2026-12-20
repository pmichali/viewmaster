"""db-backup and db-restore.

Most tests use a stand-in kubectl that answers as the database pod would; they check
what the scripts decide. The test marked "postgres" runs the SQL in the container of
make test-postgres.
"""

import os
import re
import stat
import subprocess
import time

import pytest

from tests.scripts import DUMP, SCRIPTS, Bin, run

DAY = 24 * 60 * 60

# Answers as the pod would. Files in its folder change that: "dump" is what pg_dump
# writes, and "load_fails" makes loading a backup fail. Input sent to psql is added to
# the file "sql".
FAKE_POD = r"""
[[ "$*" != *"exec --stdin"* ]] || { input=$(cat); printf '%s\n' "$input" >>sql; }
case "$*" in
    *"get deployment"*) echo 1 ;;
    *pg_dump*) cat dump ;;
    *psql*)
        case "$input" in
            *'\echo loaded'*) [[ -e load_fails ]] && exit 1; echo loaded ;;
            *viewmaster_movie*) echo 700 ;;
        esac ;;
    scale*|wait*|rollout*) ;;
    *) echo "unexpected: $*" >&2; exit 99 ;;
esac
"""


@pytest.fixture
def bin_(tmp_path):
    return Bin(tmp_path / "bin")


@pytest.fixture
def kubectl(bin_):
    bin_.file("dump", DUMP)
    return bin_.add("kubectl", FAKE_POD)


@pytest.fixture
def backups(tmp_path):
    return tmp_path / "backups"


def backup(bin_, kubectl, backups):
    return run(
        SCRIPTS / "db-backup",
        bin_,
        env={"KUBECTL": str(kubectl), "BACKUP_DIR": str(backups)},
    )


def restore(bin_, kubectl, backups, file, answer="yes\n", start=None):
    env = {"KUBECTL": str(kubectl), "BACKUP_DIR": str(backups)}
    if start is not None:
        env["START"] = start
    args = [SCRIPTS / "db-restore"] + ([file] if file else [])
    return run(args, bin_, env=env, input=answer)


def old_file(folder, name, days):
    path = folder / name
    path.write_text(DUMP)
    then = time.time() - days * DAY
    os.utime(path, (then, then))
    return path


def sql_files(folder):
    return sorted(p.name for p in folder.glob("viewmaster-*.sql"))


# db-backup


def test_backup(bin_, kubectl, backups):
    result = backup(bin_, kubectl, backups)
    assert result.returncode == 0, result.stderr
    [name] = sql_files(backups)
    assert re.fullmatch(r"viewmaster-\d{8}-\d{6}\.sql", name)
    assert (backups / name).read_text() == DUMP
    assert stat.S_IMODE(backups.stat().st_mode) == 0o700
    assert stat.S_IMODE((backups / name).stat().st_mode) == 0o600
    assert f"Backed up to {backups / name}" in result.stdout
    assert "deployment/postgres" in bin_.calls()[0]


def test_backup_deletes_only_its_own_old_backups(bin_, kubectl, backups):
    backups.mkdir()
    old = old_file(backups, "viewmaster-20250101-000000.sql", 40)
    old_partial = old_file(backups, "viewmaster-20250101-000001.sql.partial", 40)
    recent = old_file(backups, "viewmaster-20261201-000000.sql", 30)
    tar = old_file(backups, "viewmasterdb-2025-01-01.0000.tar", 400)
    result = backup(bin_, kubectl, backups)
    assert result.returncode == 0, result.stderr
    assert not old.exists()
    assert not old_partial.exists()
    assert recent.exists()
    assert tar.exists()
    assert f"Deleted old backup: {old}" in result.stdout


@pytest.mark.parametrize(
    "dump", ["", DUMP.replace("dump complete", "dump"), "not a dump\n"]
)
def test_incomplete_backup_is_not_kept(bin_, kubectl, backups, dump):
    bin_.file("dump", dump)
    backups.mkdir()
    old = old_file(backups, "viewmaster-20250101-000000.sql", 40)
    result = backup(bin_, kubectl, backups)
    assert result.returncode == 1
    assert "is not a complete SQL backup" in result.stderr
    assert list(backups.iterdir()) == [old]


def test_backup_needs_the_folder(bin_, kubectl):
    result = run(SCRIPTS / "db-backup", bin_, env={"KUBECTL": str(kubectl)})
    assert result.returncode == 1
    assert "VIEWMASTER_BACKUP_DIR is not set" in result.stderr
    assert bin_.calls() == []


def test_backup_needs_kubectl(bin_, backups):
    result = run(SCRIPTS / "db-backup", bin_, env={"BACKUP_DIR": str(backups)})
    assert result.returncode != 0
    assert "KUBECTL: must be set" in result.stderr


# db-restore


@pytest.fixture
def good_backup(tmp_path):
    path = tmp_path / "viewmaster-20261219-120000.sql"
    path.write_text(DUMP)
    return path


def test_restore(bin_, kubectl, backups, good_backup):
    result = restore(bin_, kubectl, backups, good_backup)
    assert result.returncode == 0, result.stderr
    assert "Restored: 700 movies." in result.stdout
    # Without the commands run in the database pod, which may take more than one line.
    calls = [
        c
        for c in bin_.calls()
        if c.startswith("kubectl ") and not c.startswith("kubectl exec")
    ]
    assert calls == [
        "kubectl get deployment viewmaster --namespace viewmaster "
        "-o jsonpath={.spec.replicas}",
        "kubectl scale deployment/viewmaster --namespace viewmaster --replicas=0",
        "kubectl wait pod --namespace viewmaster "
        "--selector app=viewmaster,tier=app --for=delete --timeout=120s",
        "kubectl scale deployment/viewmaster --namespace viewmaster --replicas=1",
        "kubectl rollout status deployment/viewmaster "
        "--namespace viewmaster --timeout=5m",
    ]
    sql = (bin_.dir / "sql").read_text()
    assert (
        sql.index("CREATE DATABASE")
        < sql.index("dump complete")
        < sql.index("ALTER DATABASE")
    )


def test_restore_with_a_relative_path(bin_, kubectl, backups, good_backup):
    result = run(
        [SCRIPTS / "db-restore", good_backup.name],
        bin_,
        env={"KUBECTL": str(kubectl), "BACKUP_DIR": str(backups)},
        input="yes\n",
        cwd=good_backup.parent,
    )
    assert result.returncode == 0, result.stderr


def test_restore_without_starting_the_app(bin_, kubectl, backups, good_backup):
    result = restore(bin_, kubectl, backups, good_backup, start="0")
    assert result.returncode == 0, result.stderr
    assert "The app is stopped. Start it with 'make deploy'." in result.stdout
    assert not any("--replicas=1" in c or "rollout" in c for c in bin_.calls())


@pytest.mark.parametrize("answer", ["no\n", "y\n", "YES\n", ""])
def test_restore_cancelled(bin_, kubectl, backups, good_backup, answer):
    result = restore(bin_, kubectl, backups, good_backup, answer=answer)
    assert result.returncode == 1
    assert "Cancelled; nothing changed." in result.stdout
    assert not any("exec" in c or "scale" in c for c in bin_.calls())


def test_restore_that_cannot_load_leaves_the_app(bin_, kubectl, backups, good_backup):
    bin_.file("load_fails")
    result = restore(bin_, kubectl, backups, good_backup)
    assert result.returncode == 1
    assert (
        "Could not load the backup. The database and the app were left as they were."
        in result.stderr
    )
    assert not any("scale" in c for c in bin_.calls())
    sql = (bin_.dir / "sql").read_text()
    assert sql.rstrip().endswith('DROP DATABASE IF EXISTS :"other" WITH (FORCE);')
    assert "ALTER DATABASE" not in sql


def test_restore_of_a_bad_file(bin_, kubectl, backups, tmp_path):
    bad = tmp_path / "bad.sql"
    bad.write_text("SELECT 1;\n")
    result = restore(bin_, kubectl, backups, bad)
    assert result.returncode == 1
    assert "is not a complete SQL backup" in result.stderr
    assert bin_.calls() == []


def test_restore_of_a_missing_file(bin_, kubectl, backups, tmp_path):
    result = restore(bin_, kubectl, backups, tmp_path / "none.sql")
    assert "There is no file" in result.stderr
    assert bin_.calls() == []


def test_restore_without_a_file_lists_the_newest(bin_, kubectl, backups):
    backups.mkdir()
    for day in range(1, 8):
        old_file(backups, f"viewmaster-202612{day:02d}-000000.sql", 10 - day)
    result = restore(bin_, kubectl, backups, None)
    assert result.returncode == 1
    assert "Usage: make db-restore BACKUP=file [START=0]" in result.stderr
    listed = [line for line in result.stderr.splitlines() if line.endswith(".sql")]
    assert [os.path.basename(p) for p in listed] == [
        f"viewmaster-202612{day:02d}-000000.sql" for day in (7, 6, 5, 4, 3)
    ]


def test_restore_checks_start(bin_, kubectl, backups, good_backup):
    result = restore(bin_, kubectl, backups, good_backup, start="yes")
    assert result.returncode == 1
    assert "START must be 0 or 1." in result.stderr


# The same, on PostgreSQL

# Passes kubectl exec on to the container; other commands do nothing, as if the app
# scaled.
POD_IN_CONTAINER = r"""
if [[ $1 == exec ]]; then
    flags=()
    shift
    [[ $1 != --stdin ]] || flags=(--interactive)
    while [[ $1 != -- ]]; do shift; done
    shift
    exec docker exec "${flags[@]}" "$TEST_POSTGRES_CONTAINER" "$@"
fi
[[ $1 != get ]] || echo 1
"""


def psql(sql, database="viewmaster"):
    result = subprocess.run(
        [
            "docker",
            "exec",
            "--interactive",
            os.environ["TEST_POSTGRES_CONTAINER"],
            "psql",
            "-X",
            "-q",
            "-tA",
            "-v",
            "ON_ERROR_STOP=1",
            "--username=viewmaster",
            f"--dbname={database}",
        ],
        input=sql,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


@pytest.mark.postgres
def test_backup_and_restore_on_postgres(tmp_path, backups):
    bin_ = Bin(tmp_path / "bin")
    (bin_.dir / "docker").unlink()  # the real one
    kubectl = bin_.add("kubectl", POD_IN_CONTAINER)
    env = {
        "KUBECTL": str(kubectl),
        "BACKUP_DIR": str(backups),
        "TEST_POSTGRES_CONTAINER": os.environ["TEST_POSTGRES_CONTAINER"],
    }
    psql(
        "DROP TABLE IF EXISTS viewmaster_movie;"
        "CREATE TABLE viewmaster_movie (id integer, title text);"
        "INSERT INTO viewmaster_movie VALUES (1, 'Alien'), (2, 'Heat');"
    )
    try:
        result = run(SCRIPTS / "db-backup", bin_, env=env)
        assert result.returncode == 0, result.stderr
        [dump] = backups.glob("viewmaster-*.sql")
        psql("INSERT INTO viewmaster_movie VALUES (3, 'Ran');")

        result = run([SCRIPTS / "db-restore", dump], bin_, env=env, input="yes\n")
        assert result.returncode == 0, result.stderr
        assert "Restored: 2 movies." in result.stdout
        assert (
            psql("SELECT string_agg(title, ',' ORDER BY id) FROM viewmaster_movie;")
            == "Alien,Heat"
        )
        assert (
            psql("SELECT count(*) FROM viewmaster_movie;", "viewmaster_previous") == "3"
        )

        # A backup that fails part way leaves the database as it was.
        broken = tmp_path / "broken.sql"
        broken.write_text(
            DUMP.replace(
                "CREATE TABLE public.viewmaster_movie (id integer);", "BAD SQL;"
            )
        )
        result = run([SCRIPTS / "db-restore", broken], bin_, env=env, input="yes\n")
        assert result.returncode == 1
        assert "Could not load the backup" in result.stderr
        assert psql("SELECT count(*) FROM viewmaster_movie;") == "2"
        databases = psql(
            "SELECT string_agg(datname, ',' ORDER BY datname) FROM pg_database;",
            "postgres",
        )
        assert "viewmaster_restore" not in databases
    finally:
        psql("DROP DATABASE IF EXISTS viewmaster_previous;", "postgres")
        psql("DROP TABLE IF EXISTS viewmaster_movie;")
