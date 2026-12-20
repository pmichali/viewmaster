# Viewmaster - Overview

Viewmaster is a catalog of a movie collection on disc (LD, DVD, BR and 4K).

## What it does

**The list** needs no sign-in. It can be ordered by:

| Mode | Order |
|---|---|
| Alphabetical | Title |
| Genre/Alpha | Genre, then title |
| Genre/Date/Alpha | Genre, newest first, then title |
| Date/Alpha | Newest first, then title |
| Collection/Date | Only movies in a collection: by collection, then oldest first |
| Format/Alpha | Disc format, then title |

LaserDiscs are left out unless you ask to see them, and details can be shown or hidden. The list can be searched by
title, plot, actors or directors.

**Changing the catalog** needs a sign-in (Django's admin login):

- **Add:** enter part of a title, pick a match from OMDb (or skip), then check the fields and save. OMDb supplies the
  plot, actors, directors and cover, and the release year, rating and duration.
- **Edit:** select a movie in the list. Values from OMDb that differ from yours are shown in red.
- **Clear IMDB info** removes the OMDb details from a movie, and can then search again.
- **Delete** asks for confirmation.

If OMDb does not find a movie you are editing, use "add movie" with part of the title to find its exact name, correct
the title, and edit again.

Changes to movies are recorded by `django-auditlog`.

## Its parts

| Part | What it is |
|---|---|
| `app` container | Django, served by gunicorn on port 8080. At start it collects static files and runs migrations |
| `nginx` container | In the same pod, on port 80: serves `/static/` and `/media/`, and passes the rest to gunicorn |
| `postgres` | PostgreSQL 16.16, which holds the catalog, on `viewmaster-postgres-pvc` |
| `viewmaster-app-pvc` | Cover images (`/vol/web/media`) and static files |
| `viewmaster-cm`, `viewmaster-secrets` | Settings, and secret values |
| `viewmaster-service` | A `LoadBalancer` Service on port 80. An ingress (Traefik and cert-manager) gives it a domain name over HTTPS |

All of it is in the namespace `viewmaster`.

## The repository

| Path | Contents |
|---|---|
| `movie_library/` | The Django project (`movie_library/`) and app (`viewmaster/`) |
| `deploy/` | Kubernetes files |
| `scripts/` | Cluster, backup, local development and release scripts |
| `tests/` | Unit tests |
| `docs/` | [Changing secrets](docs/SECRETS.md), [backup and restore](docs/backups/RESTORE.md), and work records |

## Running it

- **On your machine**, with a temporary database: `make dev` or `make dev-copy`. See
  [DEVELOPMENT.md](DEVELOPMENT.md#running-the-app-locally).
- **On the cluster:** open the address of `viewmaster-service`
  (`kubectl get svc viewmaster-service -n viewmaster`), or your domain name. To release a new version, see
  [DEVELOPMENT.md](DEVELOPMENT.md#releasing).
- **On a new cluster:** follow "Rebuild on a new cluster" in [RESTORE.md](docs/backups/RESTORE.md).

The first move of the app to Kubernetes is described in
[this blog post](https://blog.michali.net/2024/07/10/django-app-on-kubernetes/); the files here have changed since.
