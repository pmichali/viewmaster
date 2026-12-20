# Viewmaster - Development

See [OVERVIEW.md](OVERVIEW.md) for what the app is. `make help` lists the targets.

## Setup

You need [uv](https://docs.astral.sh/uv/) (Python 3.13), and Docker Desktop for the local database and image builds.
`kubectl` is needed only for the cluster.

```bash
make sync                    # install the packages
uv run pre-commit install    # run the checks on each commit
```

Use uv, not pip. `uv.lock` is committed, and releases newer than 3 days are not used. Run-time packages are in
`dependencies` in `pyproject.toml`; tools are in the `dev` group, which is not in the image.

### Folders for secrets and backups

Both are outside the repository. Name them in your shell profile (such as `~/.profile`). There is no default: a command
that needs one stops if it is not set.

```bash
export VIEWMASTER_SECRETS_DIR="$HOME/workspace/secrets/viewmaster"   # prod.env and dev.env
export VIEWMASTER_BACKUP_DIR="$HOME/workspace/backups/viewmaster"    # database dumps
```

## Secrets

Never put secret values in the repository. Files hold plain `NAME=value` lines: no `export`, and no quotes.

- `prod.env` has the names in `deploy/prod.env.example`. `make secrets` makes the cluster's Secret from it, holding
  exactly what is in the file. To change a value in a running app, follow [docs/SECRETS.md](docs/SECRETS.md).
- `dev.env` is for local runs. `OMDB_API_KEY` is needed to look up movies, and `SECRET_KEY` is optional. Database
  settings in it are ignored.

To get an OMDb key, request one at https://www.omdbapi.com/apikey.aspx; it comes by email. A free key allows 1,000
requests a day.

## Running the app locally

The app runs on your machine against a temporary PostgreSQL container. It never uses the cluster's database.

```bash
make dev                     # an empty catalog; sign in as dev, password dev
make dev-copy                # a copy of the newest backup (or BACKUP=file); sign in as in the cluster
```

Open http://127.0.0.1:8000/ (another port: `DEV_PORT=8001`). Ctrl-C stops the app and removes the database, with any
changes made. Cover images are not in a database backup; `make dev-copy` prints the command that copies them into
`public/media`.

## Tests and checks

```bash
make test                    # SQLite in memory; no cluster or Docker needed [ARGS=...]
make test-postgres           # the same on a temporary PostgreSQL container, plus the backup and restore scripts
make coverage                # coverage report, also in htmlcov/
make check                   # Ruff: lint and formatting
make fix                     # fix what Ruff can
make format                  # reformat
make type-check              # ty
make audit                   # known vulnerabilities in the locked packages (needs the network)
```

- The tests never call OMDb, and their stand-ins for `kubectl` and `docker` keep them away from the cluster. They
  ignore your folder variables.
- A test marked `xfail` records a known fault, listed under Future Work in
  [PROPOSAL.md](docs/repo-cleanup/PROPOSAL.md). It is strict: when you fix the fault, remove the mark.
- The Ruff rules are in `pyproject.toml`. The Ruff version in `.pre-commit-config.yaml` must match `uv.lock`; a test
  checks it.
- `ty` uses `django-stubs` to know Django's attributes. Suppress a false report as narrowly as possible, with its
  reason.
- Run `make audit` now and then, and before a release: new advisories appear for versions already locked. It sends
  package names and versions to [OSV](https://osv.dev/).
- Pre-commit runs Ruff (and fixes what it can), gitleaks and `ty`.

## Releasing

With Docker Desktop running:

```bash
make set-version VERSION=X.Y.Z    # the number only; then run the checks, and commit
make build                        # build the arm64 image and push it to Docker Hub
make diff                         # what deploying would change
make deploy                       # back up the database, apply deploy/deployment.yaml, and wait
make tag MSG="..."                # Git tag VX.Y.Z (needs a clean tree; does not push)
```

- `set-version` sets `pyproject.toml`, `uv.lock`, the image tag in `deploy/deployment.yaml` and the version on the list
  page. `scripts/set-version --check` verifies that they agree.
- `make build-local` builds the image without pushing it.
- The new pod runs database migrations when it starts.
- `make deploy` applies only `deploy/deployment.yaml`. For another file in `deploy/`, run `kubectl diff -f` and then
  `kubectl apply -f` on it.
- Cluster commands use the context `kubernetes-admin@cluster.local`; set `KUBE_CONTEXT` for another.

## Backing up and restoring the database

```bash
make db-backup               # writes viewmaster-<date>-<time>.sql to VIEWMASTER_BACKUP_DIR
make db-restore BACKUP=file  # replaces the cluster's database with that file (asks first) [START=0]
```

`db-backup` deletes its own dumps that are older than 35 days. `db-restore` keeps the replaced database in the server
with the suffix `_previous`, until the next restore. For cover images and the Longhorn backups, see
[docs/backups/RESTORE.md](docs/backups/RESTORE.md).

## Looking at the cluster

Each script takes `db` for the database pod; all but `delete-pod` also take `nginx`.

```bash
scripts/show-pod-log         # the log
scripts/monitor-log          # follow the log
scripts/exec-into-pod        # a shell
scripts/delete-pod           # delete the pod, so that a new one is made
```
