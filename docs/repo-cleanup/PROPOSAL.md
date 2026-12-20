# Repository Cleanup - Proposal

Status: questions answered 2026-12-19 (see `DECISIONS.md`). See `PROGRESS.md` for what is done.

## Goal
Bring Viewmaster in line with `squatter` and `timelord`: uv, current packages, Ruff, one place to set the version, scripts in
`scripts/`, secrets and backups in folders named by environment variables, unit tests, and current documents.

No application code changes beyond what this work needs.

## What is there now
- Poetry. `poetry.lock` is listed in `.gitignore`, so the image is built from a lock that is not committed.
- `django (==6.0)` is pinned exactly, so it has none of the 6.0.1 to 6.0.11 fix releases, which include security fixes.
- No tests. No Ruff (pylint and black in `movie_library/Makefile`).
- Scripts are in the top folder. `movie_library/Makefile` has `make clean`, which runs `git clean -Xdf`.
- Local development connects to the **live** database through a temporary LoadBalancer.
- The version is typed by hand in `pyproject.toml`, `deploy/deployment.yaml` and `movie_list.html`.

## 1. uv
- `uv.lock` committed; `poetry.lock`, the `poetry` dependency and `poetry-core` removed.
- `[tool.uv] exclude-newer = "P3D"`, as in the other projects. No build backend (`package = false`): there is no package to
  build, and no command to install.
- Dependency groups: run-time packages in `dependencies`, tools in `dev`, so that tools are not in the image.
- Dockerfile: `python:3.13-slim-trixie` with `uv sync --frozen`, as `timelord`. Add a `.dockerignore` that allows only what
  the image needs.
- One `Makefile` at the top (`make help`, `sync`, `check`, `fix`, `format`, `type-check`, `test`, `coverage`, ...), replacing
  the two there now. `make clean` no longer runs `git clean`.
- In this step only Django moves (6.0 to 6.0.11), so that the security fixes can be released early.

## 2. Packages
Latest versions on PyPI, 2026-12-19. "Now" is what `pyproject.toml` asks for.

| Package | Now | Target | Note |
|---|---|---|---|
| `django` | 6.0 | 6.0.11 in step 1, then 6.1.4 | |
| `django-auditlog` | 2.3.0 | 3.4.3 | Major version; **adds database migrations** |
| `gunicorn` | 22.0.0 | 27.0.1 | Major versions |
| `pillow` | <12 | 13.0 | Major versions |
| `django-debug-toolbar` | <6 | 9.0 | Major versions; may need settings changes |
| `whitenoise` | 6.7.0 | 6.12 | |
| `psycopg2-binary` | 2.9.10+ | 2.9.13 | As `squatter` and `timelord` (D-005) |
| `requests` | 2.32.3+ | 2.34.2 | |
| `pytest`, `pytest-django`, `pytest-cov` (dev) | none | 9.2, 4.14, 7.1 | |
| `ruff`, `ty`, `pre-commit` (dev) | -, -, 4.2 | 0.17.7, 1.4 or later, 4.7 | As the other projects |

Remove: `poetry`, `pylint`, `black`, `simplejson` (its only import is commented out) and `psycopg`. `pylint` and `black`
are removed in step 5, when Ruff replaces them (D-014).

- Release notes read 2026-12-19 (step 4). What matters here:
  - `django` 6.1: Python 3.12+, PostgreSQL 15+ (we have 16.3). Nothing listed for the views, forms or `ImageField` the
    app uses. The blank choice in select lists gets a new label (`BLANK_CHOICE_LABEL`), and the admin's form layout
    changes. 6.1.2 to 6.1.4 have security fixes, one of them high (SQL injection in `range` and `in` lookups).
  - `django-auditlog` 3.x: migrations `0013` to `0017`. `0015` changes `LogEntry.changes` from text to JSON in place
    (unless `AUDITLOG_TWO_STEP_MIGRATION` is set); this fails if a stored value is not valid JSON, so it is tried on a
    copy of the backup first. The others add columns (`cid`, `remote_port`, `actor_email`) and change an index. No
    settings are required. Django 6.1 is supported from 3.4.2.
  - `django-debug-toolbar` 6 to 9: no settings, URL or middleware changes for the way it is used; no migrations with
    the default store.
  - `gunicorn` 23 to 27: no change of default workers or timeouts; stricter request parsing (requests with bad framing
    get 400). Watch nginx's log for new 400s after deploying.
  - `pillow` 12 and 13: nothing that affects `ImageField`; many security fixes for decoding images.
  - `whitenoise` 6.8 to 6.12: no breaking changes; Django 6.1 is not yet listed as supported (only in its unreleased
    notes), so the tests and the built image are the check.
- `ty` is added, as in the other projects (step 5). Real errors are fixed. False reports, which are likely as `ty` knows little
  about Django, are silenced as narrowly as possible, each with its reason.
- `runserver.bash` runs `migrate` when the pod starts, so the `auditlog` migrations change the live database on deploy. Before
  that release: take a backup, and try the migrations on a copy of it (`make dev-copy`).

## 3. Ruff
The same settings as the other projects: `py313`, line length 88, double quotes, rules
`F, E, I, W, B, UP, SIM, C4, RUF, PT`, with migrations excluded.

Trial with those rules (2026-12-19, Ruff 0.17.7, `--no-fix`): 68 findings, 21 fixable automatically.

| Findings | Count | Plan |
|---|---|---|
| `W191` tabs | 30 | Removed by `ruff format` |
| `I001` import order, `F401` unused import | 15 | Automatic fix |
| `E501` line too long | 8 | Wrap by hand |
| `RUF012` mutable class default | 6 | Fix, as the other projects run this rule (`ClassVar` or a tuple) |
| `SIM`, `W29x`, `UP015`, `RUF005`, `RUF010` | 9 | Fix |

pylint and black are replaced, and their `# pylint:` comments removed. A Ruff pre-commit hook is added beside gitleaks
(updated to v8.30.1), with a test that the hook and the lock use the same Ruff version.

## 4. Setting the version
`make set-version VERSION=X.Y.Z` (`scripts/set-version`, as `timelord`) sets `pyproject.toml`, `uv.lock`, the image tag in
`deploy/deployment.yaml` and the version shown in `movie_list.html`. `scripts/set-version --check` verifies they agree.
The app and image show `vX.Y.Z`; from now on
`make tag MSG="..."` creates the annotated Git tag `VX.Y.Z`, as in the other projects. Existing tags are not renamed. Also `make build-local`,
`build`, `diff` and `deploy`; `build` and `deploy` check the version first, and `deploy` backs up the database first.

## 5. Scripts
| Now | Becomes |
|---|---|
| `delete-pod`, `exec-into-pod`, `exec-into-db-pod`, `show-pod-log`, `monitor-log` | `scripts/`, sharing `scripts/kube.sh` (context and names); `exec-into-pod db` replaces `exec-into-db-pod` |
| `move-backup` and the manual `pg_dump` steps | `scripts/db-backup` (`make db-backup`), section 7 |
| `runserver.bash` | `scripts/runserver.bash` (Dockerfile changes) |
| `scripts/create-secrets` | Stays |
| `make-dev-setup-script.py` | Removed; `dev.env` is no longer generated |

## 6. Secrets and backup folders
No default location. You set these in `~/.profile`; a command that needs one stops and says so.

| Variable | Folder for | Your value |
|---|---|---|
| `VIEWMASTER_SECRETS_DIR` | `prod.env` and `dev.env` | `~/workspace/secrets/viewmaster` |
| `VIEWMASTER_BACKUP_DIR` | Database dumps | `~/workspace/backups/viewmaster` |

Tests must not see the variables from your profile.

## 7. Local database
As in `squatter` and `timelord`: nothing local touches the live database. Needs Docker.

- `make db-backup`, as `squatter`: one command writes a plain SQL dump of the cluster's database to
  `VIEWMASTER_BACKUP_DIR/viewmaster-<date>-<time>.sql` (folder mode 700, files 600), checks it, and deletes dumps of that name
  older than 35 days. The older `viewmasterdb-*.tar` files are never deleted by it.
- `make dev`: run the app on a temporary, empty PostgreSQL container (same major version as the cluster, 16.3).
- `make dev-copy [BACKUP=file]`: the same, loaded from a backup, by default the newest. Cover images are not in a database
  dump; they are shown only if copied to `public/media` (the script will say how).
- `make db-restore BACKUP=file`: replace the cluster's database with a backup.

The existing dumps are already in the backup folder. `temp/` in the repository holds an unpacked dump; you delete or move it. `docs/backups/RESTORE.md` is updated to match.

## Files removed (step 2)
`load.py`, `viewmaster.yaml`, `DBase/importVM.sql`, `#delete-pod#`, `.gitleaksignore~` and
`movie_library/viewmaster/imdb_import.py` (with its part of `README.txt`).

## 8. Unit tests
There are none, so they are written against the current behavior **before** the packages change.

- `pytest` with `pytest-django`, in `tests/` at the top.
- A test settings module imports the app's settings and uses SQLite, temporary media and log folders. No app code changes.
- `make test-postgres` runs the same tests on a temporary PostgreSQL container, because ordering and `icontains` can differ.
- OMDb is never called: `requests` is replaced in the tests.
- Cover: models, extractors, forms, views (every mode, search, login, add, edit, delete, clear), template tags, API errors,
  and the scripts that can be tested without a cluster. Aim: over 95%, not counting migrations.
- Where the code is wrong today, the test records it as an expected failure (`xfail`) and it goes to Future Work. The code is
  not changed.

## 9. Documents
| Document | Change |
|---|---|
| `OVERVIEW.md` (new) | What the app does, its parts, how to run it |
| `DEVELOPMENT.md` (new) | Setup, the variables, make targets, tests, Ruff, releasing, backups, secrets |
| `README.md` (new), `README.txt` (removed) | A short page pointing to the two above |
| `CLAUDE.md` | uv, make targets, tests, variable names |
| `docs/SECRETS.md`, `docs/backups/RESTORE.md` | New script names and variables |

Each step updates what it changes; the last step writes the two new documents in full. Earlier entries in `docs/backups/`
decisions and progress are history and are not changed.

## Order of work and suggested models
Each step is its own commit, ends with its checks, and stops for your approval. Releases (tag, build, deploy) are each
approved separately.

| Step | Work | Items | Model | Release |
|---|---|---|---|---|
| 1 | uv, one `Makefile`, Dockerfile, `set-version`, Django 6.0.11 | 1, 4 | Sonnet 5.5 | v0.3.5 (security) |
| 2 | Scripts, environment variables, backup and local database | 5, 6, 7 | Sonnet 5.5; Opus 5.5 to review `db-restore` | None |
| 3 | Unit tests | 8 | Opus 5.5 | None |
| 4 | Package updates and removals, and the logout fix (D-013) | 2 | Opus 5.5 | v0.4.0 |
| 5 | Ruff (and `ty`) | 3 | Sonnet 5.5 | With the next release |
| 6 | Documents | 9 | Sonnet 5.5 | None |

Step 1 comes first so that the security fix is not held up. It is released without tests, as a patch release of Django; check
the app by hand, and take a backup first using the steps in `README.txt`.

The work is on the `repo-cleanup` branch, made from `master`. Step 4 of the
backups work (check the Longhorn backups after Sunday 2026-12-20 23:00 UTC) is separate and still open.

## 10. GitHub's vulnerability warnings (added 2026-12-19, step 7)
GitHub (`upstream`) warns about vulnerable packages. The alerts have not been read. A likely cause is that `master` there
still has the old `pyproject.toml`; `repo-cleanup` has newer packages and `uv.lock`.

1. Read the alerts (the repository's Security tab).
2. Merge `repo-cleanup` into `master` and push, then see which alerts remain.
3. Update or dismiss the rest, each with its reason.

## 11. PostgreSQL upgrade (added 2026-12-19, step 8)
Part 1 done 2026-12-20: everything is on 16.16. Part 2 done 2026-12-20: the cluster is on 18.7 (D-020).

The cluster, `make dev` and `make test-postgres` use 16.3. The latest 16.x found on 2026-12-19 was 16.16 (check again
when doing this). `squatter` and `timelord` use 18.7.

1. Update to the latest 16.x: the data stays in place. Read the release notes from 16.4 on for steps needed afterwards,
   take a backup, and try it with `make test-postgres` and `make dev-copy`. Then change `deploy/postgres.yaml`,
   `POSTGRES_IMAGE` in the `Makefile`, and the versions in the documents.
2. Decide whether to move to 18, to match the other projects. That is a major upgrade (dump and restore), with its own
   plan and approval.

Plan for 18 (done 2026-12-20, except the last item):
- Image `postgres:18.7-trixie`, with `--locale-provider=builtin --locale=C.UTF-8`, as `squatter`.
- The same claim, with the new data beside the old: mounted at `/var/lib/postgresql`, `PGDATA` set in
  `deploy/postgres.yaml` to `/var/lib/postgresql/18/docker` (and removed from the configmaps). The 16 files stay in
  `db-files`, so going back is restoring the old `postgres.yaml` and configmap.
- `scripts/local-postgres.sh`, the `Makefile` and the documents move to 18 as well.
- Trial first: the tests; and a Docker volume laid out as the cluster's, taken from 16 to 18 with a backup, comparing
  the counts and the order of the titles.
- Cluster: stop the app, `make db-backup`, apply, `make db-restore BACKUP=file START=0`, check, start the app.
- Later, after some time on 18: remove `db-files`, with its own approval.

## 12. Group 1 bug fixes (added and approved 2026-12-20, D-021)
An exception to D-003. Paths are under `movie_library/viewmaster/`.

| # | Problem | Change |
|---|---|---|
| 1 | Delete or edit gives a server error when the IMDB info has no cover file | `models.py`, `remove_unused`: ask for the path only if there is a cover file |
| 2 | An unknown movie number gives a server error (edit, delete, clear, clear and find) | `views.py`: `get_object_or_404` |
| 3 | Find results with an empty title give a server error | `views.py`: start with no matches, so the page says none were found |
| 4 | An OMDb failure on a search gives a server error | `views.py`: catch `RequestFailed`; `find_results.html`: say the search failed, keeping manual ID, Skip, Back and Cancel. The error text is neither shown nor logged, as it contains the API key |
| 5 | "Clear IMDB Info" clears before the confirmation page | See below |
| 6 | "Back" and "Cancel" buttons without a type also submit their form (clear, edit and find pages) | Add `type="button"`. On the edit page, "Back" may save the changes now (not tried in a browser) |
| 7 | Admin "View on site" names a missing URL | `get_absolute_url` returns `movie-lookup`. Not the edit URL: opened without `movie_id`, saving there would drop the IMDB info |
| 8 | `MovieImdbCreateEditForm.clean_release` never runs | Remove it. Making it run could reject hidden OMDb values, with no field to correct |

### "Clear IMDB Info" (item 5)
- **A (recommended):** the edit page saves the other changes and keeps the IMDB info. The clear page does the clearing:
  "Clear" returns to the list, "Clear and find" goes on to the search. "Back" and "Cancel" keep the info.
- **B:** no clear page; the button asks "are you sure?" in the browser, then clears. "Clear and find" goes away.
- **C:** clear at once, as now, and remove the confirmation.

With A, `MovieClearView` sets `imdb_info` to none and calls `remove_unused`.

### Optional
Saving an edit of a movie that has since been deleted (a stale tab) adds it again as a new movie. With the change, it
gives "not found".

### Tests
- Expected failures that become ordinary tests: items 1 (three tests), 2, 3, 4, 5 and 7.
- Changed tests, which need your approval:
  - `test_get_absolute_url`: expect `/<id>/lookup/`.
  - `test_imdb_release_is_checked`: removed with the method.
  - `test_clear_goes_to_the_list` (option A): expect the info to be cleared.
- New tests: "clear and find" clears; unknown movie on "clear and find"; the buttons have `type="button"`; the OMDb key is
  not on the failure page or in the log; the optional item, if chosen.

### Checks and release
`make check`, `make type-check`, `make test-postgres`; then try the buttons with `make dev-copy`. Release as v0.4.2 with
group 2, approved separately.

### Seen, not included
A cover download that fails to connect or times out still gives a server error when saving.

## 13. Group 3 deployment fixes (added and approved 2026-12-20, D-023)
An exception to D-003.

### A. Static files setting
`STATICFILES_STORAGE` is ignored, so CSS and JavaScript keep their names, while nginx tells browsers to keep them for a
year. After a change, a browser may go on using the old file.
- `settings.py`: replace it with `STORAGES`, using WhiteNoise's `CompressedManifestStaticFilesStorage` (file names then
  change with the content).
- **This alone would stop the pod from starting.** The two Bootstrap files name source maps that are not in the repo, and
  `collectstatic` fails on that (tried 2026-12-20). Remove the `sourceMappingURL` line from both; on a copy,
  `collectstatic` then succeeds. The other choice is to add the two `.map` files.
- `tests/settings.py` uses plain storage, as pages would otherwise need `collectstatic` first.

### B. Log level name
- Rename `LOGLEVEL` to `DJANGO_LOG_LEVEL` in both configmaps. No change in what is logged now; the debug configmap's
  "debug" already follows from `DEBUG`.

### C. nginx version
- `nginx:1.31.11`, the version running now, instead of `nginx:latest`. Updates then become a deliberate change.

### D. Health checks
TCP checks, which need no code, do not load the database, and are not refused if `ALLOWED_HOSTS` is narrowed later.

| Container | Checks |
|---|---|
| `app` | Startup (up to 5 minutes, for migrations), readiness and liveness on port 8080 |
| `nginx` | Readiness and liveness on port 80 |
| `postgres` | Readiness only, with `pg_isready`, so that a slow recovery is never cut off |

The pod is then ready only when the app answers, so a deploy no longer gives 502s. It is still down for that time.

### E. Resource limits
Memory requests and limits, CPU requests only. The cluster has no metrics API, so these were checked against a reading
of each container on 2026-12-20 (peaks: `app` 89 MiB, `nginx` 13 MiB, `postgres` 184 MiB):

| Container | Memory request / limit | CPU request |
|---|---|---|
| `app` | 256Mi / 512Mi | 100m |
| `nginx` | 32Mi / 128Mi | 20m |
| `postgres` | 256Mi / 1Gi | 100m |

### F. Optional: nginx page cache
`nginx-config.yaml` caches pages for 10 minutes. From the configuration, the find results reached from a movie can be
cached, including "search failed", so a retry would show the old page (not reproduced). Recommended: remove the four
`proxy_cache` lines. Static and cover files are served as before.

### Not included
Kustomize and a maintenance page: more work, with little gain for one app at home.

### Tests
- The expected failure for the static files storage becomes an ordinary test. It must read the app's settings instead of
  the test settings, **a change that needs your approval**.
- New: `collectstatic` succeeds with the app's storage; the configmaps use the name the app reads; no image is `latest`.

### Checks and release
`make check`, `make type-check`, `make test-postgres`, `make build-local`, then the image on a temporary database. Release
as v0.4.3. `make diff` and `make deploy` cover only `deployment.yaml`, so the configmaps, `nginx-config.yaml` and
`postgres.yaml` are each compared, shown to you and applied separately. `postgres.yaml` restarts the database, after a
backup.

## 14. Group 4 performance fixes (added and approved 2026-12-20, D-024)
An exception to D-003.

### Measured 2026-12-20
Live app, plain list (606 movies shown): 0.5 to 1.0 s, 260 KB (19 KB compressed). Database queries with 700 made-up
movies, each with IMDB info, on SQLite:

| Request | Plain list | With details shown |
|---|---|---|
| Opening the page | 8 queries | 5 queries, 0.10 s |
| Mode change or search | 8 queries | **708 queries, 0.28 s** |

A mode change or search makes one query per movie when details are shown, as `post` does not use `select_related`.

### A. One code path for the list
`views.py`: `get` and `post` share the filtering, ordering and totals, with `select_related`. No change in what is
shown. The number of queries no longer grows with the number of movies.

### B. "Show Details" and "Show LDs" apply at once
Now they do nothing until the mode changes or a search is made. `movie_list.html`: they submit the form when changed,
as the mode does.

### C. A search stays when the view changes
Now the search box comes back empty, so changing the mode or a checkbox drops the search.
- **1 (recommended):** the box keeps the words and what was searched (title, plot, ...). They apply until you empty the
  box and press Enter. Opening the list again, as after an edit, shows everything.
- **2:** also remember them in the session, so they are still there after an edit. This needs a "Clear" button.

An empty search then filters nothing. Now an empty phrase, searching actors, hides movies without IMDB info.

### D. The app can serve more than one request at a time
`runserver.bash` starts gunicorn with one worker, so a slow OMDb search (up to 30 s) holds up every other page. Add
`--threads 4`: threads rather than more processes, so that the log file still has one writer.

### Not included
**Paging.** The page is small compressed, covers already load only when scrolled to, and pages would break the letter
index and the browser's "Find". Look again if it is still slow after A.

### Tests
The existing list tests stay as they are. New: the number of queries does not grow with the movies (plain and details,
opening and changing); the search is kept; an empty search shows all; the checkboxes submit; gunicorn has threads.

### Checks and release
`make check`, `make type-check`, `make test-postgres`, `make build-local`; try B and C with `make dev-copy`. Release as
v0.4.4 (only `deployment.yaml` changes), approved separately.

## Future Work
Seen while reading the code. Not part of this work; the code has not been run to confirm them.

**Your planned review: performance and operation**
- `MovieListView.get` and `post` repeat the same grouping and filtering code, and only `get` uses `select_related`, so a
  search or a mode change probably makes one query per movie.
- Changing the mode or filters behaves differently from a search.
- The list has no paging; all movies and covers are on one page.

**Likely bugs** (each has an expected-failure test since step 3)
- **Fixed in v0.4.0 (D-013):** logout. The link was a GET request, which Django 5.0 and later refuses; it is now a form
  that posts, and returns to the list.
- Find results fail if the title is empty (`matches` is not set).
- `MovieImdbCreateEditForm.clean_release` is for a field the form does not have, so it never runs.
- `STATICFILES_STORAGE` was removed in Django 5.1, so the WhiteNoise storage setting is ignored (`STORAGES` replaces it).
- Found by the tests: deleting a movie, or removing its IMDB info, fails with a server error when that IMDB info has no
  cover file (`ImdbInfo.remove_unused` asks for the path of a missing file). The movie is already deleted or changed;
  the IMDB info is kept.
- Found by the tests: "Clear IMDB Info" on the edit page clears it at once; the clear page that follows changes nothing.
- Found by the tests: `Movie.get_absolute_url` names the URL `movie-update`, which does not exist (the admin's "View on
  site").
- Found by the tests: an unknown movie number gives a server error, not "not found" (edit, delete and clear pages).
- Found by the tests: if OMDb fails or refuses a search, the find results page gives a server error.

**Security**
- The movie list needs no login, and it can be reached from the internet through the ingress.
- `find_results.html` shows OMDb titles with `|safe`.
- OMDb is called over `http`, with the API key in the URL, and the key can appear in error messages and logs.
- `ALLOWED_HOSTS` is `*`, and `SECRET_KEY` has a default value.
- The debug toolbar is installed in the image.

**Deployment**
- The configmaps set `LOGLEVEL`, but the app reads `DJANGO_LOG_LEVEL` (found while writing the documents).
- `nginx:latest` is not a fixed version. (The PostgreSQL version is step 8.)
- The pods have no health checks or resource limits.
- The deploy files could become kustomize overlays, with a maintenance page, as in the other projects.
