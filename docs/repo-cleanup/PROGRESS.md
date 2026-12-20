# Repository Cleanup - Progress

## Current State
- **Last completed checkpoint:** step 2, 2026-12-19
- **Next:** step 3, on your approval
- **Commit status:** steps 1 and 2 committed on `repo-cleanup`; `V0.3.5` tagged locally; nothing pushed to Git

## Notes for step 3 (unit tests)
- Plan: `PROPOSAL.md`, section 8. Suggested model: Opus 5.5.
- There are no tests or test packages yet. Add `pytest`, `pytest-django` and `pytest-cov`, and the `make test`,
  `test-postgres` and `coverage` targets.
- `settings.py` takes the database from the environment and writes its log to `TEST_LOG_ROOT` (default `/var/log/`).
- `scripts/local-postgres.sh` starts the temporary PostgreSQL (`start_postgres NAME`, with `POSTGRES_IMAGE` set).
- The scripts can be tested with a stand-in `kubectl` that runs `exec` in a local container, as was done by hand for
  `db-restore`.
- Do not change the app's code: record a bug as `xfail`, and add it to Future Work.

## Steps
| Step | What | Status |
|---|---|---|
| 0 | Proposal | Done 2026-12-19 |
| 1 | uv, one `Makefile`, Dockerfile, `set-version`, Django 6.0.11 | Done 2026-12-19; released as v0.3.5, tagged `V0.3.5` |
| 2 | Scripts, environment variables, backup and local database | Done 2026-12-19; no release |
| 3 | Unit tests | To do |
| 4 | Package updates and removals, and the logout fix | To do |
| 5 | Ruff (and `ty`) | To do |
| 6 | `OVERVIEW.md`, `DEVELOPMENT.md` and the other documents | To do |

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

## Unverified
- `make db-restore` and `make deploy` (with its backup) have not been run against the cluster.
- The new pod scripts (`exec-into-pod`, `show-pod-log`, `monitor-log`, `delete-pod`) have not been run.
- Sign-in and editing under `make dev` with your own `dev.env`.

## Notes on step 1
- `poetry.lock` (it was not in Git) is kept as `~/workspace/backups/viewmaster/poetry.lock-v0.3.4`.
- The new image has no `postgresql-client`, so `manage.py dbshell` does not work in the app pod. Backups use the database pod.

## Unverified from earlier steps
- The release notes for the major package updates have not been read.
- The items under Future Work come from reading the code; the app has not been run.
