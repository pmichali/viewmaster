"""set-version, the pod scripts, create-secrets and the Makefile's checks."""

import shutil
import subprocess

import pytest

from tests.scripts import ROOT, SCRIPTS, Bin, run

VERSION_FILES = (
    "scripts/set-version",
    "pyproject.toml",
    "uv.lock",
    "deploy/deployment.yaml",
    "movie_library/viewmaster/templates/viewmaster/movie_list.html",
)


@pytest.fixture
def bin_(tmp_path):
    return Bin(tmp_path / "bin")


@pytest.fixture
def project(tmp_path):
    """A copy of the files that hold the version, as set-version finds them."""
    copy = tmp_path / "project"
    for name in VERSION_FILES:
        (copy / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, copy / name)
    return copy


def current_version():
    for line in (ROOT / "pyproject.toml").read_text().splitlines():
        if line.startswith("version = "):
            return line.split('"')[1]
    raise AssertionError("no version")


# set-version


def test_versions_in_the_project_agree(bin_):
    result = run([SCRIPTS / "set-version", "--check"], bin_)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == current_version()


def test_set_version(bin_, project):
    result = run([project / "scripts/set-version", "1.2.3"], bin_)
    assert result.returncode == 0, result.stderr
    assert "Version is now 1.2.3" in result.stdout
    assert (
        run([project / "scripts/set-version", "--check"], bin_).stdout.strip()
        == "1.2.3"
    )
    assert 'version = "1.2.3"' in (project / "pyproject.toml").read_text()
    assert (
        "image: pmichali/viewmaster-app:v1.2.3"
        in (project / "deploy/deployment.yaml").read_text()
    )
    page = (project / VERSION_FILES[4]).read_text()
    assert '<span id="vers">v1.2.3</span>' in page
    lock = (project / "uv.lock").read_text()
    assert 'name = "movie-library"\nversion = "1.2.3"' in lock


@pytest.mark.parametrize("version", ["", "v1.2.3", "1.2", "1.2.3.4", "1.2.x"])
def test_set_version_refuses_a_bad_version(bin_, project, version):
    before = (project / "pyproject.toml").read_text()
    result = run([project / "scripts/set-version", version], bin_)
    assert result.returncode == 1
    assert "Usage: make set-version VERSION=X.Y.Z" in result.stderr
    assert (project / "pyproject.toml").read_text() == before


def test_check_names_the_place_that_differs(bin_, project):
    page = project / VERSION_FILES[4]
    page.write_text(page.read_text().replace(f"v{current_version()}<", "v9.9.9<"))
    result = run([project / "scripts/set-version", "--check"], bin_)
    assert result.returncode == 1
    assert "but page has '9.9.9'" in result.stderr


# The pod scripts

CONTEXT = "--context kubernetes-admin@cluster.local"


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["delete-pod"], "delete pod -n viewmaster -l app=viewmaster,tier=app"),
        (
            ["delete-pod", "db"],
            "delete pod -n viewmaster -l app=viewmaster,tier=postgres",
        ),
        (
            ["exec-into-pod"],
            "exec -it -n viewmaster deployment/viewmaster -c app -- /bin/bash",
        ),
        (
            ["exec-into-pod", "db"],
            "exec -it -n viewmaster deployment/postgres -c postgres -- /bin/bash",
        ),
        (
            ["exec-into-pod", "nginx"],
            "exec -it -n viewmaster deployment/viewmaster -c nginx -- /bin/bash",
        ),
        (["show-pod-log"], "logs -n viewmaster deployment/viewmaster -c app"),
        (["show-pod-log", "db"], "logs -n viewmaster deployment/postgres -c postgres"),
        (["monitor-log"], "logs -f -n viewmaster deployment/viewmaster -c app"),
        (
            ["monitor-log", "nginx"],
            "logs -f -n viewmaster deployment/viewmaster -c nginx",
        ),
    ],
)
def test_pod_scripts(bin_, args, expected):
    bin_.add("kubectl", "")
    result = run([SCRIPTS / args[0], *args[1:]], bin_)
    assert result.returncode == 0, result.stderr
    assert bin_.calls() == [f"kubectl {CONTEXT} {expected}"]


def test_pod_scripts_use_the_given_context(bin_):
    bin_.add("kubectl", "")
    run(SCRIPTS / "show-pod-log", bin_, env={"KUBE_CONTEXT": "other"})
    assert bin_.calls()[0].startswith("kubectl --context other logs")


# create-secrets

GOOD_ENV = """# Made-up values for the test
SECRET_KEY=not-a-real-key
DB_HOST=db.example
POSTGRES_DB=viewmaster
POSTGRES_USER=someone
POSTGRES_PASSWORD=made-up-password
PUBLIC_DOMAIN=movies.example
OMDB_API_KEY=made-up-omdb-key

"""


@pytest.fixture
def kubectl(bin_):
    """Has the namespace; has the Secret only if the file "secret" exists."""
    return bin_.add(
        "kubectl",
        """case "$*" in
    *"get secret"*) [[ -e secret ]] ;;
    *"create secret"*) echo "kind: Secret" ;;
    *" -f -"*) cat >applied ;;
esac""",
    )


def create_secrets(bin_, kubectl, text):
    env_file = bin_.dir / "prod.env"
    env_file.write_text(text)
    return run(
        [SCRIPTS / "create-secrets", env_file], bin_, env={"KUBECTL": str(kubectl)}
    )


def test_create_secrets(bin_, kubectl):
    result = create_secrets(bin_, kubectl, GOOD_ENV)
    assert result.returncode == 0, result.stderr
    calls = bin_.calls()
    assert calls[:2] == [
        "kubectl get namespace viewmaster -o name",
        "kubectl get secret viewmaster-secrets --namespace viewmaster -o name",
    ]
    # The last two run at once, in a pipe, so they may be recorded in either order.
    [generate] = [
        c for c in calls[2:] if "create secret generic viewmaster-secrets" in c
    ]
    assert "--namespace viewmaster" in generate
    assert "--dry-run=client -o yaml" in generate
    assert "kubectl create -f -" in calls[2:]
    assert (bin_.dir / "applied").read_text() == "kind: Secret\n"


def test_create_secrets_replaces_an_existing_secret(bin_, kubectl):
    bin_.file("secret")
    assert create_secrets(bin_, kubectl, GOOD_ENV).returncode == 0
    assert "kubectl replace -f -" in bin_.calls()[2:]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            ("OMDB_API_KEY=made-up-omdb-key\n", ""),
            "OMDB_API_KEY must be in the file once, with a value.",
        ),
        (
            ("SECRET_KEY=not-a-real-key", "SECRET_KEY="),
            "SECRET_KEY must be in the file once",
        ),
        (
            ("DB_HOST=db.example", "DB_HOST=db.example\nDB_HOST=other"),
            "DB_HOST must be in the file once",
        ),
        (
            (
                "POSTGRES_PASSWORD=made-up-password",
                'POSTGRES_PASSWORD="made-up-password"',
            ),
            "on line: 6",
        ),
        (("POSTGRES_USER=someone", "export POSTGRES_USER=someone"), "on line: 5"),
        (
            ("PUBLIC_DOMAIN=movies.example", "PUBLIC_DOMAIN=movies example"),
            "on line: 7",
        ),
    ],
)
def test_create_secrets_checks_the_file_without_showing_values(
    bin_, kubectl, change, message
):
    result = create_secrets(bin_, kubectl, GOOD_ENV.replace(*change))
    assert result.returncode == 1
    assert message in result.stderr
    for value in (
        "not-a-real-key",
        "made-up-password",
        "someone",
        "made-up-omdb-key",
        "movies",
    ):
        assert value not in result.stdout + result.stderr
    assert bin_.calls() == []


def test_create_secrets_without_the_file(bin_, kubectl):
    result = run(
        [SCRIPTS / "create-secrets", bin_.dir / "none.env"],
        bin_,
        env={"KUBECTL": str(kubectl)},
    )
    assert result.returncode == 1
    assert "Missing" in result.stderr
    assert bin_.calls() == []


# The Makefile


def make(bin_, *targets, env=None):
    return run(["make", *targets], bin_, env=env)


def test_make_help_lists_the_targets(bin_):
    result = make(bin_, "help")
    for target in (
        "test",
        "test-postgres",
        "coverage",
        "check",
        "dev",
        "db-backup",
        "deploy",
    ):
        assert f"  {target} " in result.stdout


@pytest.mark.parametrize("target", ["dev", "dev-copy", "secrets"])
def test_make_needs_the_secrets_folder(bin_, target):
    result = make(bin_, target)
    assert result.returncode != 0
    assert "VIEWMASTER_SECRETS_DIR is not set" in result.stderr
    assert bin_.calls() == []


@pytest.mark.parametrize("target", ["db-backup", "db-restore"])
def test_make_needs_the_backup_folder(bin_, target):
    result = make(bin_, target)
    assert result.returncode != 0
    assert "VIEWMASTER_BACKUP_DIR is not set" in result.stderr
    assert bin_.calls() == []


def test_make_uses_the_profile_variables(bin_, tmp_path):
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    result = make(bin_, "dev", env={"VIEWMASTER_SECRETS_DIR": str(secrets)})
    assert f"Missing {secrets}/dev.env" in result.stderr


def test_scripts_are_executable():
    for script in SCRIPTS.iterdir():
        if not script.name.endswith(".sh"):
            assert subprocess.run(["test", "-x", str(script)]).returncode == 0, (
                script.name
            )
