# Backups - Trial Restore Plan (step 6)

Status: 6a and 6b run and passed on 2026-12-14 (results in `PROGRESS.md`); 6c done the same day, so nothing from the test is left on the cluster. The manifest is in
`restore-test.yaml`. It has no node affinity, so both pods ran on `rabbit`, a control-plane node: add the affinity used in
`deploy/` before using it again.

## Goal
Show that the latest backup of each volume restores into data that can be used, without touching the live app.

| Restoring | Backup | Taken (UTC) |
|---|---|---|
| Database | `backup-e5d4a235fa9344d3` | 2026-12-01 22:00 |
| App (covers) | `backup-61e619d470ec42b5` | 2026-12-13 23:01 |

## Approach
A temporary namespace `viewmaster-restore`, with one temporary StorageClass per backup (`parameters.fromBackup`). A claim using
that class gets a new volume filled from the backup. This is all in one file, so it can go into the restore instructions
(step 5). The other way, restoring by hand in the Longhorn UI, is harder to repeat.

- The app is not started, no Service or Ingress is made, and no Secret is needed or copied.
- The temporary volumes have one replica and about 10 GiB each. The worker nodes have ample space.
- They get no backup job: Longhorn's `restore-volume-recurring-jobs` is `false`.

## 6a. Restore (changes the cluster)
Save as `docs/backups/restore-test.yaml`, run `kubectl diff -f` on it, then `kubectl apply -f`.

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: viewmaster-restore
---
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: viewmaster-restore-db
provisioner: driver.longhorn.io
reclaimPolicy: Delete
parameters:
  numberOfReplicas: "1"
  fsType: ext4
  fromBackup: "nfs://10.11.12.160:/longhorn/backup/?backup=backup-e5d4a235fa9344d3&volume=pvc-3798d16f-930c-407d-8a58-7fcee8fc751d"
---
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: viewmaster-restore-app
provisioner: driver.longhorn.io
reclaimPolicy: Delete
parameters:
  numberOfReplicas: "1"
  fsType: ext4
  fromBackup: "nfs://10.11.12.160:/longhorn/backup/?backup=backup-61e619d470ec42b5&volume=pvc-a0e5cf0e-660b-43b2-bc28-419da8a8411f"
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: restore-db
  namespace: viewmaster-restore
spec:
  storageClassName: viewmaster-restore-db
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 10Gi
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: restore-app
  namespace: viewmaster-restore
spec:
  storageClassName: viewmaster-restore-app
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 10Gi
---
apiVersion: v1
kind: Pod
metadata:
  name: restore-db
  namespace: viewmaster-restore
spec:
  containers:
    - name: postgres
      image: postgres:16.3-alpine
      env:
        - name: PGDATA
          value: /var/lib/postgresql/data/db-files/
      volumeMounts:
        - name: data
          mountPath: /var/lib/postgresql/data
  volumes:
    - name: data
      persistentVolumeClaim:
        claimName: restore-db
---
apiVersion: v1
kind: Pod
metadata:
  name: restore-app
  namespace: viewmaster-restore
spec:
  containers:
    - name: files
      image: postgres:16.3-alpine
      command: [sleep, "86400"]
      volumeMounts:
        - name: web
          mountPath: /vol/web
          readOnly: true
  volumes:
    - name: web
      persistentVolumeClaim:
        claimName: restore-app
```

## 6b. Checks
1. Both claims are `Bound` and both pods are `Running`.
2. The database starts cleanly: `kubectl logs restore-db -n viewmaster-restore` shows recovery finishing, with no errors.
3. It can be read (a local connection inside the pod needs no password):
   `kubectl exec -n viewmaster-restore restore-db -- psql -U viewmasterer -d viewmasterdb -c 'select count(*) from viewmaster_movie'`
4. Every cover named in `viewmaster_imdbinfo.cover_file` is a non-empty file under `/vol/web/media` on the restored app volume.
5. Compare the movie and cover counts with the live database (one read-only query through `kubectl exec` into the live pod).
   Differences should be explained by changes made since the backup dates.
6. Copy one cover to a temporary directory and open it.

The two backups are 12 days apart, so a cover for a movie removed between them may be missing without anything being wrong.

## 6c. Clean up (needs approval for each claim)
Deleting a claim also deletes its temporary volume. The backups and the live claims are not touched.

- Pods `restore-db` and `restore-app`
- Claim `viewmaster-restore/restore-db` and its volume
- Claim `viewmaster-restore/restore-app` and its volume
- StorageClasses `viewmaster-restore-db` and `viewmaster-restore-app`, and namespace `viewmaster-restore`

## What this does not show
- That the app runs against the restored data (that would need the Secret).
- That a restore works on a new cluster, with only the backup target to go on.
