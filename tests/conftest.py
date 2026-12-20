"""Fixtures for all of the tests."""

import os

import pytest
import requests

from tests.helpers import FakeWeb

# Set in the user's shell profile; no test may use them.
PROFILE_VARIABLES = (
    "VIEWMASTER_SECRETS_DIR",
    "VIEWMASTER_BACKUP_DIR",
    "SECRETS_DIR",
    "BACKUP_DIR",
    "KUBECTL",
    "KUBE_CONTEXT",
    "DEV_ENV",
)


def pytest_collection_modifyitems(config, items):
    """The tests marked postgres run only under make test-postgres."""
    if os.environ.get("TEST_POSTGRES_CONTAINER"):
        return
    skip = pytest.mark.skip(reason="needs make test-postgres")
    for item in items:
        if "postgres" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def _no_profile_variables(monkeypatch):
    for name in PROFILE_VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    """Cover images go to a folder of the test's own."""
    settings.MEDIA_ROOT = str(tmp_path / "media")
    return tmp_path / "media"


@pytest.fixture(autouse=True)
def web(monkeypatch):
    """No test reaches the internet: OMDb and cover images are answered by FakeWeb."""
    fake = FakeWeb()
    monkeypatch.setattr(requests, "get", fake.get)
    return fake


@pytest.fixture
def user_client(client, django_user_model):
    """A client signed in as a user that may edit (as in the cluster, a staff user)."""
    user = django_user_model.objects.create_user("editor", password="pw", is_staff=True)
    client.force_login(user)
    return client
