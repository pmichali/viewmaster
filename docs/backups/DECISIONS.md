# Backups - Decisions

## D-001 What is backed up
- **Decision:** Both claims: the database `viewmaster-postgres-pvc` monthly (`c-dif7jg`), and the app's `viewmaster-app-pvc` weekly
  (`c-2hmz3f`).
- **Why:** The app volume holds the cover images (1,726 files with the folder's size at 40 MB). The app downloads a cover only when the
  database records none, so lost files would not come back by themselves.
- **Approval:** User, 2026-12-14.

## D-002 The backup job is set by labels on the volume claim
- **Decision:** Each claim to be backed up has `recurring-job.longhorn.io/source: enabled` and
  `recurring-job.longhorn.io/<job>: enabled`, with the job its volume already had. Longhorn (1.7.1) copies them to the volume.
- **Why:** The job was set by hand on the volume, so a volume made again from the files would not have been backed up.
  Squatter and Timelord do the same.
- **Approval:** User, 2026-12-14.

## D-003 How a restore is tried
- **Decision:** Restore into new volumes in a temporary namespace, using a temporary StorageClass with `fromBackup` for each
  backup. The app is not started and no Secret is copied.
- **Why:** It is in a file, so it can be repeated, and the live claims are left alone.
- **Approval:** User, 2026-12-14.

## D-004 The database is backed up weekly and monthly
- **Decision:** `viewmaster-postgres-pvc` has the weekly job `c-2hmz3f` as well as the monthly `c-dif7jg`. This adds to D-001.
- **Why:** The catalog changes rarely, but a month is a long time to lose. Weekly alone would keep only about five weeks.
- **Approval:** User, 2026-12-14.

## D-005 Secret values are kept outside the repository
- **Decision:** The values are in `~/workspace/secrets/viewmaster/prod.env`, and `make secrets` creates the Secret from it. The
  old files were removed from the local and `origin` history.
- **Why:** They were committed, and GitHub is public. Squatter and Timelord keep secrets this way.
- **Approval:** User, 2026-12-14.

## Longhorn backup jobs on the cluster (read 2026-12-14)
The jobs are not part of this project. A new cluster needs them before the labels do anything.

| Job | Schedule (UTC) | Task | Keeps | Concurrency |
|---|---|---|---|---|
| `c-2hmz3f` | `0 23 ? * SUN` (Sundays 23:00) | `backup-force-create` | 5 | 1 |
| `c-dif7jg` | `0 22 1 * ?` (1st of the month 22:00) | `backup-force-create` | 3 | 1 |
| `c-f1d0h7` | `0 21 ? * SUN` (Sundays 21:00) | `backup-force-create` | 5 | 1 |

A copy is in `picluster/longhorn-backup-schedule.yaml`. It is an export: remove `uid`, `resourceVersion`,
`creationTimestamp`, `generation` and `status` before using it to create the jobs.

A job discards old backups only of volumes it still backs up. After deleting a volume, delete its backups by hand.
