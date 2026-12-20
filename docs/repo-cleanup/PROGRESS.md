# Repository Cleanup - Progress

## Current State
- **Last completed checkpoint:** step 8, 2026-12-20
- **Group 1 bug fixes (D-021):** made and committed 2026-12-20, not released; the user checked the buttons
  with `make dev-copy`. To do: v0.4.2 with group 2
- **Group 2 security fixes (D-022):** made and committed 2026-12-20; the user checked a search over
  `https`
- **Released:** v0.4.2 (groups 1 and 2), deployed 2026-12-20; tagged `V0.4.2`
- **Group 3 deployment fixes (D-023):** committed 2026-12-20; released as v0.4.3 on 2026-12-20, tagged `V0.4.3`
- **Group 4 performance fixes (D-024):** committed 2026-12-20. The user tried them; then
  asked for an "X" that clears the search box, and for the measuring notes in `DEVELOPMENT.md`. The user checked the "X"
- **Released:** v0.4.4 (group 4), deployed 2026-12-20, tagged `V0.4.4`
- **Next:** group 5 (security for exposure) when wanted; later, remove the old `db-files` (its own approval)
- **Commit status:** steps 1 to 7 are on `master` and pushed to GitHub (`209e9d5`); step 8 is committed on
  `repo-cleanup`, not pushed

## Done by the user (2026-12-19)
- `VIEWMASTER_SECRETS_DIR` and `VIEWMASTER_BACKUP_DIR` added to `~/.profile`.
- The exposed database service `viewmaster-postgres-dev` deleted from the cluster.
- `temp/` deleted.

## Notes on step 3 (unit tests)
- `pytest`, `pytest-django` and `pytest-cov` in the `dev` group; `make test`, `make test-postgres` and `make coverage`.
- `tests/settings.py` imports the app's settings, then uses SQLite in memory (or the container of `make test-postgres`),
  temporary media and log folders, and a made-up OMDb key. The tests remove the profile variables.
- OMDb and cover downloads are answered by a stand-in for `requests.get`; any other request fails the test.
- Script tests run with stand-ins for `kubectl` and `docker` first in `PATH`, so they cannot reach the cluster.
  `make test-postgres` also runs `db-backup` and `db-restore` against its container (the test marked `postgres`).
- Python coverage 98% (migrations not counted). Not covered: `forms.py` lines 128-138 (the IMDB form's
  `clean_release`, which never runs) and 211-212 (unreachable, as the field checks the number first).
- 14 expected failures (`xfail`, strict), each a Future Work item in `PROPOSAL.md`. Five are new (marked "found by the
  tests").

## Notes on step 4
- Release notes read; findings in `PROPOSAL.md`, section 2.
- Updated: Django 6.1.4, django-auditlog 3.4.3, gunicorn 27.0.1, Pillow 13.0.0, django-debug-toolbar 9.0.0,
  WhiteNoise 6.12.0, psycopg2-binary 2.9.13, requests 2.34.2 (written as minimum versions; `uv.lock` fixes them).
- Removed: `psycopg` (D-005) and `simplejson`; the Dockerfile no longer installs `libpq5`. `pylint` and `black` stay
  until step 5 (D-014). The static files storage stays as it is (D-015).
- Logout (D-013): the LOGOUT link is now a form that posts to the admin's logout, and returns to the list. Its test is
  no longer an expected failure; a second test checks that a GET does not sign out.
- The auditlog migrations `0013` to `0017` change the live database when the new pod starts (`runserver.bash` runs
  `migrate`). Tried on a copy of `viewmaster-20261219-195547.sql`: all applied; 1088 log entries converted to JSON, all
  read back; 700 movies; the list page works.
- After deploying: look in nginx's log for new 400 responses (gunicorn's stricter request parsing).

## Notes on step 5
- Ruff replaces pylint and black (`make check`, `fix`, `format`); pre-commit runs it, and a test checks that the hook
  and `uv.lock` have the same version. gitleaks hook updated to v8.30.1. Not committed.
- `ty` 1.4.0 passes (`make type-check`), with `django-stubs` (D-016); pre-commit runs it. Real fixes: `api.py` imports
  `urllib.parse`; optional types on two view methods. Suppressed: `help_text = None` in `forms.py` (two lines), and the
  override rule for `views.py` (in `pyproject.toml`).

## Notes on step 7
- 67 open Dependabot alerts (1 critical), all in `uv.lock`, in six indirect packages that step 4 did not move:
  `certifi`, `idna`, `sqlparse` and `urllib3` (in the image), `filelock` and `virtualenv` (`pre-commit` only).
- All six updated, with `distlib`, `packaging` and `python-discovery`. Every alert's fixed version is met; GitHub
  confirms only after the change is on `master` there.

- 2026-12-20: the 67 alerts were still open. GitHub's last "Graph Update" run was on `00ccca3`, before the fix, so its
  dependency list has the old versions. To start a new run, `asgiref` and `charset-normalizer` were updated (no
  release). GitHub then scanned `209e9d5`, and all the alerts closed.

## Steps
| Step | What | Status |
|---|---|---|
| 0 | Proposal | Done 2026-12-19 |
| 1 | uv, one `Makefile`, Dockerfile, `set-version`, Django 6.0.11 | Done 2026-12-19; released as v0.3.5, tagged `V0.3.5` |
| 2 | Scripts, environment variables, backup and local database | Done 2026-12-19; no release |
| 3 | Unit tests | Done 2026-12-19; no release |
| 4 | Package updates and removals, and the logout fix | Done 2026-12-19; released as v0.4.0, tagged `V0.4.0` |
| 5 | Ruff (and `ty`) | Done 2026-12-19; no release |
| 6 | `OVERVIEW.md`, `DEVELOPMENT.md` and the other documents | Done 2026-12-19; no release |
| 7 | GitHub's vulnerability warnings | Done 2026-12-20; 0 open alerts |
| 8 | PostgreSQL upgrade | 16.16 on the cluster 2026-12-20; 18.7 on the cluster 2026-12-20 |

## Checks Last Run
| Date | Check | Result |
|---|---|---|
| 2026-12-19 | Latest package versions on PyPI | See `PROPOSAL.md`, section 2 |
| 2026-12-19 | Ruff 0.17.7 with the proposed rules, `--no-fix` | 68 findings (section 3) |
| 2026-12-19 | `uv.lock` compared with `poetry.lock` | Only Django changed (6.0 to 6.0.11) |
| 2026-12-19 | `scripts/set-version`: set, check and set back | Pass |
| 2026-12-19 | `make check` | Fails on existing code in `views.py`: pylint too-many-branches, and black would reformat it |
| 2026-12-19 | `make build-local` | Pass |
| 2026-12-19 | The image with a temporary PostgreSQL 16.3: migrations, list and login pages, driver | Pass: Django 6.0.11, `psycopg` |
| 2026-12-19 | Deployed v0.3.5 checked by the user | OK, except logout, which is broken (see Future Work) |
| 2026-12-19 | Database backup before deploying (by the user) | `viewmasterdb-2026-12-19.1943.tar`, 1.5 MB; not restored or tried |
| 2026-12-19 | `make build`, `make diff` (only the image tag), `make deploy` | Pass: no migrations to apply; pod ready |
| 2026-12-19 | Deployed app: list page (shows v0.3.5), login page, a static file | Pass |
| 2026-12-19 | Step 2: missing `VIEWMASTER_SECRETS_DIR` and `VIEWMASTER_BACKUP_DIR` | The command stops and says so |
| 2026-12-19 | `make db-backup` on the cluster | `viewmaster-20261219-195547.sql`, 1.5 MB |
| 2026-12-19 | `make dev` and `make dev-copy` with a made-up `dev.env`: list page, a static file, Ctrl-C | Pass; no container left |
| 2026-12-19 | `db-restore` of that backup, on a local container with a stand-in `kubectl`: cancel, bad files, good file | Pass: 700 movies; previous database kept |
| 2026-12-19 | `make build-local` after moving `runserver.bash` | Pass |
| 2026-12-19 | Step 3: `make test` | 251 passed, 1 skipped (PostgreSQL only), 14 xfailed |
| 2026-12-19 | Step 3: `make test-postgres` (PostgreSQL 16.3 container) | 252 passed, 14 xfailed; no container left |
| 2026-12-19 | Step 3: `make coverage` | 98% of the Python code |
| 2026-12-19 | Step 3: `make check` | Fails as before, only on `views.py` (too-many-branches); black passes |
| 2026-12-19 | Step 4: `make test`, `make test-postgres` | 253 passed, 1 skipped, 13 xfailed; 254 passed, 13 xfailed |
| 2026-12-19 | Step 4: `make check` | Fails as before, only on `views.py` (too-many-branches) |
| 2026-12-19 | Step 4: `make build-local`, then the image on a temporary PostgreSQL 16.3 | Pass: all migrations; Django 6.1.4, `psycopg2`; list, static file, sign-in, find page, logout by POST (returns to the list) |
| 2026-12-19 | Step 4: migrations on a copy of the 19:55 backup (`scripts/dev-copy`, made-up `dev.env`) | Pass: auditlog `0013`-`0017`; 1088 entries now JSON; 700 movies; list page 200 |
| 2026-12-19 | Step 4: `make set-version VERSION=0.4.0`, `scripts/set-version --check` | 0.4.0 |
| 2026-12-19 | `make build` (v0.4.0), `make diff` (only the image tag) | Pass |
| 2026-12-19 | `make deploy`, with its backup | `viewmaster-20261219-210339.sql`, 1.46 MB; rolled out; auditlog `0013`-`0017` applied |
| 2026-12-19 | Deployed app, through a port-forward: list (v0.4.0, 606 shown), logout form, static file, login page, find page redirects when signed out | Pass; no errors in the app log; nginx only 200 and 302 |
| 2026-12-19 | Deployed v0.4.0 checked by the user, including logout | OK |
| 2026-12-19 | Step 5: `make check`, `pre-commit run --all-files` | Pass |
| 2026-12-19 | Step 5: `make test`, `make test-postgres` | 254 passed, 1 skipped, 13 xfailed (before the last comment wraps); 255 passed, 13 xfailed |
| 2026-12-19 | Step 5: `make build-local` | Pass |
| 2026-12-19 | Step 5, with `django-stubs`: `make type-check`, `make check`, `make test-postgres` | Pass; 255 passed, 13 xfailed |
| 2026-12-19 | Step 6: `make check`, `make type-check`, `make test-postgres`, `make build-local` | Pass; 255 passed, 13 xfailed |
| 2026-12-19 | Step 7: `make check`, `make type-check`, `pre-commit` with new hook environments, `make test-postgres`, `make build-local` (v0.4.1) | Pass; 255 passed, 13 xfailed |
| 2026-12-19 | `make deploy` (v0.4.1), with its backup `viewmaster-20261219-220256.sql` | Rolled out; 502 for a few seconds, then list (v0.4.1) and login 200 |
| 2026-12-19 | `make audit` | No known vulnerabilities |
| 2026-12-20 | After updating `asgiref` and `charset-normalizer`: `make check`, `make type-check`, `make audit`, `make test-postgres`, `make build-local` | Pass; 256 passed, 13 xfailed; no known vulnerabilities |
| 2026-12-20 | Step 8: `make test-postgres` on 16.16 | 256 passed, 13 xfailed |
| 2026-12-20 | Step 8: `viewmaster-20261220-074704.sql` loaded with `make dev-copy` on 16.16, then `REINDEX DATABASE` | 700 movies, as in the cluster; list page 200, 606 shown |
| 2026-12-20 | Step 8: `kubectl diff` (only the image), backup `viewmaster-20261220-074846.sql`, apply, `REINDEX DATABASE` | 16.16; 700 movies; no invalid indexes; login and list 200, 606 shown; no errors in the logs |
| 2026-12-20 | Step 8, 18.7: `make check`, `make test-postgres` | 257 passed, 13 xfailed |
| 2026-12-20 | Step 8: a Docker volume laid out as the cluster's, 16.16 to 18.7 to 16.16, with `viewmaster-20261220-074846.sql` | Same counts (700 movies) and title order; `db-files` kept; 16 still reads it |
| 2026-12-20 | Step 8: `make dev-copy` on 18.7 | List page 200, 606 shown |
| 2026-12-20 | Step 8: cluster to 18.7 (app stopped, backup `viewmaster-20261220-075902.sql`, apply, `db-restore START=0`, start) | Counts and title order as on 16; login and list 200, 606 shown; no errors in the logs |
| 2026-12-20 | Group 1 fixes: `make check`, `make type-check`, `make test` | Pass; 276 passed, 1 skipped, 2 xfailed |
| 2026-12-20 | Group 1 fixes: `make test-postgres` | First not run (Docker errors); after Docker was updated (29.10.2): 277 passed, 2 xfailed |
| 2026-12-20 | Group 1 buttons in a browser, with `make dev-copy` (by the user) | OK |
| 2026-12-20 | Group 2: `make check`, `make type-check`, `make test-postgres` | Pass; 282 passed, 1 xfailed |
| 2026-12-20 | v0.4.2: `make check`, `make type-check`, `make audit`, `make test-postgres` | Pass; 282 passed, 1 xfailed; no known vulnerabilities |
| 2026-12-20 | `make build` (v0.4.2), `make diff` (only the image tag) | Pass; not deployed |
| 2026-12-20 | `make deploy` (v0.4.2), with its backup `viewmaster-20261220-102019.sql` | Rolled out; no migrations; 502 for a few seconds, then list (v0.4.2) and login 200 |
| 2026-12-20 | Group 3: `make check`, `make type-check`, `make test-postgres`, `make build-local` | Pass; 286 passed, no expected failures |
| 2026-12-20 | Group 3: that image with nginx 1.31.11, the new nginx config and a temporary PostgreSQL | List and login 200; the list page's six static files 200, with hashed names |
| 2026-12-20 | v0.4.3: checks, `make audit`, `make build`; `kubectl diff` of the four files | Pass; 286 passed; only the changes of section 13 |
| 2026-12-20 | v0.4.3 applied, with backups `viewmaster-20261220-104952.sql` and `-105114.sql` | Pods ready, no restarts; list, login, static files and a cover 200; postgres logs `role "root" does not exist` for each readiness check |
| 2026-12-20 | Database check fix: `make check`, `make test`, dry run | Pass; 286 passed, 1 skipped; not tried against a database |
| 2026-12-20 | Database check fix applied, with backup `viewmaster-20261220-105743.sql` | Pod ready; no errors in the postgres log; list and login 200 |
| 2026-12-20 | Group 4: `make check`, `make type-check`, `make test-postgres`, `make build-local` | Pass; 296 passed |
| 2026-12-20 | Group 4: queries with 700 made-up movies and details shown, mode change and search | 8 (were 708); 0.11 to 0.14 s (were 0.28) |
| 2026-12-20 | v0.4.4: checks, `make audit`, `make build`, `make diff` (only the image tag) | Pass; 298 passed; not deployed |
| 2026-12-20 | `make deploy` (v0.4.4), with its backup `viewmaster-20261220-112352.sql` | Rolled out; list (v0.4.4), login and static files 200; no errors in the logs |

## Unverified
- The new pod scripts (`exec-into-pod`, `show-pod-log`, `monitor-log`, `delete-pod`) have not been run.
- Sign-in and editing under `make dev` with your own `dev.env`.

## Notes on step 1
- `poetry.lock` (it was not in Git) is kept as `~/workspace/backups/viewmaster/poetry.lock-v0.3.4`.
- The new image has no `postgresql-client`, so `manage.py dbshell` does not work in the app pod. Backups use the database pod.

## Unverified from earlier steps
- The release notes for the major package updates have not been read.
- The items under Future Work come from reading the code; the app has not been run.
