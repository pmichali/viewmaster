# Backups - Progress

## Current State
- **Last completed checkpoint:** steps 7 and 9, 2026-12-14
- **Next:** discuss step 8; step 4, after the next runs: both volumes Sunday 2026-12-20 23:00 UTC, database monthly 2027-01-01 22:00 UTC

## Steps
| Step | What | Status |
|---|---|---|
| 1 | Add the labels to `deploy/pvc.yaml` and `deploy/postgres.yaml` | Done 2026-12-14; committed on `backups` |
| 2 | Apply them (`kubectl diff -f` first): `kubectl apply -f deploy/pvc.yaml -f deploy/postgres.yaml` | Done 2026-12-14 |
| 3 | Check that each volume has the job's label: `kubectl get volumes.longhorn.io -n longhorn-system --show-labels` | Done 2026-12-14 |
| 4 | After the job's next run, check that each volume has a new backup | To do |
| 5 | Document backup and restore, including recreating the app from nothing (and that the jobs must exist first): `RESTORE.md` | Done 2026-12-14; replacing a live claim and a new cluster are untried |
| 6 | Try a restore of a Longhorn backup into a temporary claim or namespace, leaving the live app alone. Plan: `RESTORE-TEST.md` | Done 2026-12-14; temporary resources removed |
| 7 | Decide whether the database should be backed up weekly rather than monthly | Both (D-004); applied 2026-12-14 |
| 8 | Check whether the committed `deploy/viewmaster-secrets.env` holds only dummy values, as `README.txt` says (the user checks) | User: remove from Git history, change the values |
| 9 | Decide whether the old `covers.tgz` on the app volume (April 2025) is still wanted | Removed 2026-12-14; copy in `~/workspace/backups/viewmaster/` |

## Checks Last Run
| Date | Check | Result |
|---|---|---|
| 2026-12-14 | Volumes have jobs `c-dif7jg` (database) and `c-2hmz3f` (app) | Pass |
| 2026-12-14 | `kubectl diff` before applying: only the new labels on the two claims | Pass |
| 2026-12-14 | After applying: claims have the labels, volumes have their job's label | Pass |
| 2026-12-14 | Last backups before step 4: app 2026-12-13 23:01 UTC, database 2026-12-01 22:00 UTC | Recorded |
| 2026-12-14 | Trial restore: database recovered cleanly from the 2026-12-01 backup | Pass |
| 2026-12-14 | Restored counts match live: 700 movies, 592 IMDB entries, 590 with a cover | Pass |
| 2026-12-14 | The weekly label added to the database claim reached its volume | Pass |
| 2026-12-14 | All 590 covers named in the database are non-empty files in the 2026-12-13 backup; one opened and viewed | Pass |

## Findings for steps 7 to 9 (2026-12-14)
- Step 7: the catalog's audit log shows changes on 1 or 2 days in each of 9 of the last 12 months; the last on 2026-10-01.
- Step 8: `deploy/viewmaster-secrets.env` is tracked. Its last commit, `92229f1` (2025-05-15), came after the rename to
  `.template` and is on `origin/master`. Whether it is on GitHub (`upstream`) could not be checked from here.
- Step 9: `covers.tgz` is 17.9 MB and holds 566 images, all present by name among the 591 current covers (contents not
  compared).
- Step 8: `movie_library/dev-setup.bash` is tracked too, since `9d02c39` (2026-03-06). As of the last fetch, GitHub has
  `30912cb` and `ff222ad`, which include the secrets file, but not `92229f1` or `9d02c39`. `gitleaks` found nothing in
  history, which does not show the files hold no secrets.

## Unverified
- The app has not been run against restored data, and no restore has been tried on a new cluster.
