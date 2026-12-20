# Project Instructions

## Project Overview

A Django app that keeps a catalog of the movies I own. It runs only on the local Kubernetes cluster (namespace `viewmaster`).

- Code: `movie_library/`. Kubernetes files: `deploy/`. Notes: `README.txt`.
- Dependencies: uv (`pyproject.toml`, `uv.lock`). Do not use `pip`.
- PostgreSQL holds the catalog; cover images are files on `viewmaster-app-pvc` (`/vol/web/media`).

## Secrets

Never read, print, copy or commit these, or quote their contents:

- everything in `~/workspace/secrets/viewmaster/`
- `deploy/viewmaster-secrets.env` and `movie_library/dev-setup.bash` (the old places)
- `viewmasterdb-*.tar` and `temp/` (database dumps)

Also never display a Kubernetes Secret or the environment of a pod. If a task needs a secret, ask me to do that part.

## Kubernetes

- The image tag is in `deploy/deployment.yaml`. See `README.txt` for building and deploying.
- `movie_library/Makefile` is replaced by the top `Makefile` and is to be deleted. Its `clean` runs `git clean`: do not run it.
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
- `make check` runs pylint and black; `make format` reformats files. There are no tests yet.
- Report which files changed, which checks ran, and what remains to be verified.

## Current Work

Backups: see `docs/backups/PROGRESS.md` (state and next steps) and `docs/backups/DECISIONS.md`. Keep both up to date, and stop
at each step for my approval.
