# Project Instructions

## Project Overview

A Django app that keeps a catalog of the movies I own. It runs only on the local Kubernetes cluster (namespace `viewmaster`).

- Code: `movie_library/`. Kubernetes files: `deploy/`. Documents: `OVERVIEW.md` and
  `DEVELOPMENT.md`.
- Dependencies: uv (`pyproject.toml`, `uv.lock`). Do not use `pip`.
- PostgreSQL holds the catalog; cover images are files on `viewmaster-app-pvc` (`/vol/web/media`).

## Secrets

Never read, print, copy or commit these, or quote their contents:

- everything in the folder named by `VIEWMASTER_SECRETS_DIR` (`prod.env`, `dev.env`)
- `deploy/viewmaster-secrets.env` and `movie_library/dev-setup.bash` (the old places)
- database dumps: `viewmaster-*.sql` and `viewmasterdb-*.tar` in the folder named by `VIEWMASTER_BACKUP_DIR`, and `temp/`

Also never display a Kubernetes Secret or the environment of a pod. If a task needs a secret, ask me to do that part.

## Kubernetes

- The image tag is in `deploy/deployment.yaml`. See `DEVELOPMENT.md` for building and deploying.
- Scripts are in `scripts/`; `make help` lists the targets. `make dev` and `make dev-copy` use a temporary local database.
- The version is set with `make set-version VERSION=X.Y.Z`.
- Ask before any command that changes the cluster, the image registry, a database or a volume. `kubectl get`, `describe` and
  `diff` are fine.
- Run `kubectl diff -f <file>` before `kubectl apply`, and show me what would change.
- Never delete a PersistentVolumeClaim, PersistentVolume, Longhorn volume or backup without my explicit approval for that one.

## Version Control

- Do not commit, tag or push unless I ask. Keep changes focused, and do not overwrite or discard uncommitted changes.
- Check `git status` before adding files: stage files by name, never `git add .` or `git add -A`.

## Working With This Project

- Inspect the existing files first. Explain the approach before substantial changes, and keep them small.
- `make check` runs Ruff (lint and format check); `make fix` and `make format` change files; `make type-check` runs
  `ty`; `make audit` checks for vulnerable packages. `make test` runs the tests (no cluster or Docker
  needed), `make test-postgres` runs them on a temporary PostgreSQL container, and `make coverage` reports coverage.
- Report which files changed, which checks ran, and what remains to be verified.

## Current Work

Repository cleanup, on branch `repo-cleanup`: see `docs/repo-cleanup/PROGRESS.md` (state and next steps), `PROPOSAL.md` and
`DECISIONS.md` there. Keep them up to date, and stop at each step for my approval.

Backups: see `docs/backups/PROGRESS.md` (state and next steps) and `docs/backups/DECISIONS.md`. Keep both up to date, and stop
at each step for my approval.
