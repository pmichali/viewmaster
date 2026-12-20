# Viewmaster - Backup and Restore

## What is backed up

| Data | Claim (namespace `viewmaster`) | Longhorn job | When (UTC) | Kept |
|---|---|---|---|---|
| Database (the catalog) | `viewmaster-postgres-pvc` | `c-2hmz3f` and `c-dif7jg` | Sundays, 23:00, and 1st of the month, 22:00 | 5 weekly, 3 monthly |
| Cover images (`/vol/web/media`) | `viewmaster-app-pvc` | `c-2hmz3f` | Sundays, 23:00 | 5 |

Backups go to the Longhorn backup target, `nfs://10.11.12.160:/longhorn/backup/`. If that server is lost, so are they.

**Not in these backups**, so keep them yourself:
- The secret values, in `prod.env` in the folder named by `VIEWMASTER_SECRETS_DIR`. Without a copy you must make new ones (see "Database
  password" below).
- This repository, and the job definitions in `picluster/longhorn-backup-schedule.yaml`.
- The app image (`pmichali/viewmaster-app`, arm64, on Docker Hub; the tag is in `deploy/deployment.yaml`).

## Database dumps

`make db-backup` writes the database to `VIEWMASTER_BACKUP_DIR` as `viewmaster-<date>-<time>.sql`, and `make deploy` does
so first. `make db-restore BACKUP=file` replaces the database with one; the one replaced is kept in the database server, with
the suffix `_previous`. Cover images are not in a dump. `make dev-copy` shows what a dump holds without touching the cluster.
The older `viewmasterdb-*.tar` files are not read by these commands; restore one with `pg_restore`.

## What has been tried

| Procedure | Tried? |
|---|---|
| Restore both backups into a temporary namespace and check the data | Yes, 2026-12-14 (`RESTORE-TEST.md`) |
| Replace a live claim with a restored one | **No** |
| Rebuild on a new cluster | **No** |

## Find the backup

```bash
# Which old volume belonged to which claim
kubectl get backupvolumes.longhorn.io -n longhorn-system -o json | jq -r '.items[] |
  [.metadata.name, ((.status.labels.KubernetesStatus // "{}") | fromjson | "\(.namespace)/\(.pvcName)")] | @tsv' | grep viewmaster

# The backups, with the URL needed to restore each
kubectl get backups.longhorn.io -n longhorn-system -o json | jq -r '.items[] |
  [.status.volumeName, .status.snapshotCreatedAt, .status.state, .status.url] | @tsv' | sort
```

Use a `Completed` backup. After a restore, the new volume has a new name, so one claim can have several old volumes listed.

## Only getting a few files back

Do not replace anything. Restore into the temporary namespace as in `RESTORE-TEST.md` (with the URL you chose), copy the
files out with `kubectl cp`, then remove the namespace.

## Create a claim from a backup

Both restores below use this. Set the three values for the claim you are restoring, then run the command.

```bash
CLAIM=viewmaster-postgres-pvc   # or viewmaster-app-pvc
MONTHLY='recurring-job.longhorn.io/c-dif7jg: enabled'   # database only; MONTHLY='' for viewmaster-app-pvc
URL='<backup URL from above>'

kubectl create -f - <<EOF
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: restored-$CLAIM
provisioner: driver.longhorn.io
allowVolumeExpansion: true
reclaimPolicy: Retain
parameters:
  numberOfReplicas: "3"
  fsType: ext4
  fromBackup: "$URL"
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: $CLAIM
  namespace: viewmaster
  labels:
    app: viewmaster
    recurring-job.longhorn.io/source: enabled
    recurring-job.longhorn.io/c-2hmz3f: enabled
    $MONTHLY
spec:
  storageClassName: restored-$CLAIM
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 10Gi
EOF
```

- Use `kubectl create`, not `apply`. A later `kubectl apply` of `deploy/pvc.yaml` or `deploy/postgres.yaml` then leaves
  `storageClassName` alone. That command will warn about a missing annotation.
- Keep the StorageClass. It is needed to expand the volume later. If one of that name is left from an earlier restore, delete it
  first, since its backup URL cannot be changed.

## Backups from before PostgreSQL 18

A database volume backed up before the move to 18 holds only version 16 files, in `db-files`. With today's
`deploy/postgres.yaml`, PostgreSQL 18 would ignore them and **start an empty database**. Restore such a backup with
`deploy/postgres.yaml` and `deploy/viewmaster-configmap.yaml` as of commit `ca26889`, or load a database dump into 18
with `make db-restore` instead.

## Restore onto the running cluster

For lost or damaged data. Anything entered since the backup is lost. Restore only the claim that needs it.

1. Choose the backup (above). Check that it is from before the damage.
2. Stop the app, and the database too if restoring it:
   `kubectl scale -n viewmaster deployment viewmaster postgres --replicas=0`
3. Note the current volume, to fall back on: `kubectl get pvc -n viewmaster`. Check that its reclaim policy is `Retain`
   (`kubectl get pv <volume>`). **Do not continue if it is not**, as the next step would destroy the data.
4. Delete the claim: `kubectl delete pvc <claim> -n viewmaster`. The old volume stays, shown as `Released`.
5. Create the claim from the backup (above).
6. Start again: `kubectl scale -n viewmaster deployment postgres viewmaster --replicas=1`
7. Do the checks below.

Delete the old `Released` volume only after you are satisfied, and delete its old backups by hand (the job no longer prunes
them).

**To go back** to the old volume: stop the app, delete the new claim, run
`kubectl patch pv <old volume> -p '{"spec":{"claimRef":null}}'`, then create the claim again with `volumeName: <old volume>` and
`storageClassName: longhorn`.

## Rebuild on a new cluster

The order matters: the claims must be restored **before** applying the files that would create empty ones.

1. The cluster needs:
   - arm64 worker nodes
   - Longhorn (these backups were made with 1.7.1), with its default StorageClass set to `Retain`
   - MetalLB, or another way to serve a `LoadBalancer` Service
2. In Longhorn, set the backup target to `nfs://10.11.12.160:/longhorn/backup/` and wait for the backups to be listed.
3. **Create the backup jobs** `c-dif7jg` and `c-2hmz3f` from `picluster/longhorn-backup-schedule.yaml`, first removing `uid`,
   `resourceVersion`, `creationTimestamp`, `generation` and `status`. Without the jobs, the claim labels do nothing.
4. Put your copy of `prod.env` in the folder named by `VIEWMASTER_SECRETS_DIR`, then run `make secrets`, which creates the namespace and
   the Secret. The names are listed in `deploy/prod.env.example`. (`make secrets` uses the context
   `kubernetes-admin@cluster.local`; set `KUBE_CONTEXT` if the new cluster's differs.)
5. Apply `deploy/viewmaster-configmap.yaml` and `deploy/nginx-config.yaml`.
6. Create **both** claims from their backups (above).
7. Apply `deploy/postgres.yaml`, `deploy/deployment.yaml` and `deploy/service.yaml`. Run `kubectl diff -f` on each first.
8. Do the checks below.

**With no backups** (an empty catalog): skip steps 2 and 6, and apply `deploy/pvc.yaml` with the files in step 7. The app
creates its database tables when it starts.

### Database password
See also `../SECRETS.md`.

A restored database keeps the user, password and database name it had when backed up. Changing the Secret does not change
them. Use the same values, or set the new password inside the database pod:
`kubectl exec -it -n viewmaster deploy/postgres -- psql -U viewmasterer -d viewmasterdb`, then `\password`.

### If the image is gone from Docker Hub
Build it again from the version's tag with `make build` (see `../../DEVELOPMENT.md`). `uv.lock` fixes the package versions. Tags
before `V0.3.5` used Poetry without a committed lock, so they may get newer versions than the image had.

## Checks after a restore

```bash
kubectl get pods,pvc -n viewmaster
kubectl exec -n viewmaster deploy/postgres -- psql -U viewmasterer -d viewmasterdb -c 'select count(*) from viewmaster_movie'
kubectl get volumes.longhorn.io -n longhorn-system --show-labels
```

- The pods are `Running` and the claims `Bound`.
- The movie count is about what you expect (700 on 2026-12-14).
- The new volume has its jobs' labels. If not, it will not be backed up.
- In a browser, the movies are listed and their covers show. `kubectl get svc viewmaster-service -n viewmaster` gives the
  address.
- After the job's next run, the volume has a new backup.
