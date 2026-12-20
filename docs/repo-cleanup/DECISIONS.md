# Repository Cleanup - Decisions

Decisions are recorded here once you approve them.

## D-001 This work is tracked in docs/repo-cleanup
- **Decision:** `PROPOSAL.md`, `DECISIONS.md` and `PROGRESS.md` in `docs/repo-cleanup/`.
- **Approval:** User, 2026-12-19.

## D-002 Secrets and backup folders are named by environment variables
- **Decision:** Instead of fixed paths, the project uses variables that the user sets in their shell profile. Local database
  backups are in `~/workspace/backups/viewmaster/`.
- **Why:** As in `squatter` and `timelord`.
- **Approval:** User, 2026-12-19. The variable names are proposed in `PROPOSAL.md`, section 6.

## D-003 Code changes are limited to what this work needs
- **Decision:** No other changes to the code. A review of performance and operation is a later task.
- **Approval:** User, 2026-12-19.

## D-004 Database backups are made like the other projects'
- **Decision:** A `make db-backup` mechanism replaces `move-backup` and the manual steps, and saves to the backup folder outside the
  repository.
- **Approval:** User, 2026-12-19.

## D-005 The database driver is psycopg2-binary only
- **Decision:** `psycopg` is removed.
- **Approval:** User, 2026-12-19.

## D-006 Ty is added, and Ruff runs the other projects' checks
- **Decision:** Actual `ty` errors are corrected. Ruff uses the same rules as the other repositories.
- **Approval:** User, 2026-12-19.

## D-007 Versions
- **Decision:** The app uses `vX.Y.Z`; Git tags use `VX.Y.Z` from now on. Existing tags stay.
- **Approval:** User, 2026-12-19.

## D-008 README.md replaces README.txt
- **Decision:** A short page pointing to `OVERVIEW.md` and `DEVELOPMENT.md`.
- **Approval:** User, 2026-12-19.

## D-009 Unused files are removed
- **Decision:** `load.py`, `viewmaster.yaml`, `DBase/importVM.sql`, `#delete-pod#`, `.gitleaksignore~`. The user deletes `temp/`.
- **Approval:** User, 2026-12-19.

## D-010 The work is on the repo-cleanup branch
- **Decision:** Made from `master`, after the user merged `backups` into it.
- **Approval:** User, 2026-12-19.

## D-011 imdb_import.py is removed
- **Decision:** It was used once, to add cover and movie information to the existing movies.
- **Approval:** User, 2026-12-19.

## D-012 Local development uses a temporary local database
- **Decision:** `make dev` (empty) and `make dev-copy` (from a backup), instead of connecting to the live database.
- **Why:** As in the other projects.
- **Approval:** User, 2026-12-19.

## D-013 The logout fix is part of v0.4.0
- **Decision:** Fix logout with the package updates (step 4), as an exception to D-003.
- **Approval:** User, 2026-12-19.

## D-014 pylint and black are removed in step 5
- **Decision:** They stay until Ruff replaces them in step 5, instead of being removed with the other packages in step 4.
- **Why:** So that `make check` keeps working in between.
- **Approval:** User, 2026-12-19.

## D-015 The static files storage stays as it is in v0.4.0
- **Decision:** The ignored `STATICFILES_STORAGE` setting is not replaced by `STORAGES` in this work; it stays in Future
  Work (D-003).
- **Approval:** User, 2026-12-19.

## D-016 django-stubs is added for ty
- **Decision:** `django-stubs` in the `dev` group (not in the image), so that `ty` knows Django's attributes.
- **Why:** It reduced the findings from 71 to 27, so far less has to be suppressed.
- **Approval:** User, 2026-12-19.

## D-017 GitHub's vulnerability warnings are a task of this work
- **Decision:** Step 7 (`PROPOSAL.md`, section 10).
- **Approval:** User, 2026-12-19.

## D-018 The PostgreSQL upgrade is a task of this work
- **Decision:** Step 8 (`PROPOSAL.md`, section 11). Whether to move to 18 is not yet decided.
- **Approval:** User, 2026-12-19.

## D-019 make audit checks for vulnerable packages
- **Decision:** `make audit` runs `uv audit` with the uv version of the Dockerfile.
- **Why:** GitHub warns only about what is pushed there, and the installed uv (0.10.9) does not audit.
- **Approval:** User, 2026-12-19.

## D-020 PostgreSQL moves to 18
- **Decision:** Viewmaster uses the same major version as the other projects (`squatter`, `timelord`: 18.7).
- **Approval:** User, 2026-12-20.

## D-021 The group 1 bugs are fixed
- **Decision:** All of `PROPOSAL.md`, section 12, as an exception to D-003: items 1 to 8, option A (the confirmation page
  does the clearing), the optional fix, and the three test changes.
- **Approval:** User, 2026-12-20.

## D-022 The group 2 security fixes are made
- **Decision:** OMDb titles are escaped (`|safe` removed), OMDb is called over `https`, and the API key is left out of
  error messages. An exception to D-003.
- **Approval:** User, 2026-12-20.

## D-023 The group 3 deployment fixes are made
- **Decision:** `PROPOSAL.md`, section 13, A to F, the test change, and reading the containers' memory use. An exception
  to D-003.
- **Approval:** User, 2026-12-20.

## D-024 The group 4 performance fixes are made
- **Decision:** `PROPOSAL.md`, section 14, A to D, with option 1 for C (the search stays in the box). No paging. An
  exception to D-003.
- **Approval:** User, 2026-12-20.
