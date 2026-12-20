"""Settings for the tests: the app's, with a test database and temporary folders.

SQLite in memory, unless TEST_POSTGRES_PORT names the port of the PostgreSQL
container that scripts/test-postgres starts.
"""

import atexit
import os
import shutil
import tempfile
from pathlib import Path

_TEMP = Path(tempfile.mkdtemp(prefix="viewmaster-tests-"))
atexit.register(shutil.rmtree, _TEMP, ignore_errors=True)

# Read when the app's modules are imported, so they are set first. The host name decides
# the folders: a pod's name has "viewmaster" in it.
os.environ["TEST_LOG_ROOT"] = str(_TEMP)
os.environ["HOSTNAME"] = "localhost"
os.environ["OMDB_API_KEY"] = "test-key"

from movie_library.settings import *  # noqa: E402, F403

if os.environ.get("TEST_POSTGRES_PORT"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "HOST": "127.0.0.1",
            "PORT": os.environ["TEST_POSTGRES_PORT"],
            "NAME": "viewmaster",
            "USER": "viewmaster",
            "PASSWORD": "",
        }
    }
else:
    DATABASES = {
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}
    }

SECRET_KEY = "test-only"
# Plain names, so that pages do not need collectstatic first
STORAGES = {
    **STORAGES,  # noqa: F405
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_ROOT = str(_TEMP / "media")
STATIC_ROOT = str(_TEMP / "static")
Path(STATIC_ROOT).mkdir()  # WhiteNoise warns on each request if it is missing
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
