# Repository Cleanup - Progress

## Current State
- **Last completed checkpoint:** v0.3.5 (step 1) deployed 2026-12-19
- **Next:** step 2, on your approval
- **Commit status:** committed on `repo-cleanup` and tagged `V0.3.5` locally; not pushed to Git

## Steps
| Step | What | Status |
|---|---|---|
| 0 | Proposal | Done 2026-12-19 |
| 1 | uv, one `Makefile`, Dockerfile, `set-version`, Django 6.0.11 | Done 2026-12-19; released as v0.3.5, tagged `V0.3.5` |
| 2 | Scripts, environment variables, backup and local database | To do |
| 3 | Unit tests | To do |
| 4 | Package updates and removals | To do |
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

## Notes on step 1
- `poetry.lock` (it was not in Git) is kept as `~/workspace/backups/viewmaster/poetry.lock-v0.3.4`.
- The new image has no `postgresql-client`, so `manage.py dbshell` does not work in the app pod. Backups use the database pod.

## Unverified
- The release notes for the major package updates have not been read.
- `move-backup` is broken (unmatched backtick); step 2 replaces it.
- The items under Future Work come from reading the code; the app has not been run.
