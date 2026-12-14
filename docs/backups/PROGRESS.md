# Backups - Progress

## Current State
- **Last completed checkpoint:** step 5, 2026-12-14
- **Next:** step 4, after the next runs: app Sunday 2026-12-20 23:00 UTC, database 2027-01-01 22:00 UTC

## Steps
| Step | What | Status |
|---|---|---|
| 1 | Add the labels to `deploy/pvc.yaml` and `deploy/postgres.yaml` | Done 2026-12-14; committed on `backups` |
| 2 | Apply them (`kubectl diff -f` first): `kubectl apply -f deploy/pvc.yaml -f deploy/postgres.yaml` | Done 2026-12-14 |
| 3 | Check that each volume has the job's label: `kubectl get volumes.longhorn.io -n longhorn-system --show-labels` | Done 2026-12-14 |
| 4 | After the job's next run, check that each volume has a new backup | To do |
| 5 | Document backup and restore, including recreating the app from nothing (and that the jobs must exist first): `RESTORE.md` | Done 2026-12-14; replacing a live claim and a new cluster are untried |
| 6 | Try a restore of a Longhorn backup into a temporary claim or namespace, leaving the live app alone. Plan: `RESTORE-TEST.md` | Done 2026-12-14; temporary resources removed |
| 7 | Decide whether the database should be backed up weekly rather than monthly | To do |
| 8 | Check whether the committed `deploy/viewmaster-secrets.env` holds only dummy values, as `README.txt` says (the user checks) | To do |
| 9 | Decide whether the old `covers.tgz` on the app volume (April 2025) is still wanted | To do |

## Checks Last Run
| Date | Check | Result |
|---|---|---|
| 2026-12-14 | Volumes have jobs `c-dif7jg` (database) and `c-2hmz3f` (app) | Pass |
| 2026-12-14 | `kubectl diff` before applying: only the new labels on the two claims | Pass |
| 2026-12-14 | After applying: claims have the labels, volumes have their job's label | Pass |
| 2026-12-14 | Last backups before step 4: app 2026-12-13 23:01 UTC, database 2026-12-01 22:00 UTC | Recorded |
| 2026-12-14 | Trial restore: database recovered cleanly from the 2026-12-01 backup | Pass |
| 2026-12-14 | Restored counts match live: 700 movies, 592 IMDB entries, 590 with a cover | Pass |
| 2026-12-14 | All 590 covers named in the database are non-empty files in the 2026-12-13 backup; one opened and viewed | Pass |

## Unverified
- The database volume still has the `default` job group label (no job is in that group); the app volume's is gone. The job
  labels were on both volumes before step 2, so it is not yet shown that Longhorn synced the database volume from its claim.
- The app has not been run against restored data, and no restore has been tried on a new cluster.
