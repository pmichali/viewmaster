# Viewmaster - Changing Secret Values

The values are in `~/workspace/secrets/viewmaster/prod.env`, outside of the repository. `make secrets` creates the Secret
`viewmaster-secrets` from that file. The names are listed in `deploy/prod.env.example`.

Run these in your own terminal, from the top directory, so that no value is shown to anyone else.

## 1. Check the names

```bash
kubectl describe secret viewmaster-secrets -n viewmaster    # shows names and sizes, not values
```

`make secrets` removes any name from the Secret that is not in `prod.env`.

## 2. Edit `prod.env`

Plain `NAME=value` lines: no `export`, and no quotes.

| Name | New value |
|---|---|
| `SECRET_KEY` | `openssl rand -hex 32` (signs out anyone signed in) |
| `POSTGRES_PASSWORD` | `openssl rand -hex 32`, and do step 4 |
| `OMDB_API_KEY` | Request one at https://www.omdbapi.com/apikey.aspx; it comes by email |

Leave `DB_HOST`, `POSTGRES_DB`, `POSTGRES_USER` and `PUBLIC_DOMAIN` as they are. They are not secrets, and changing the
database name or user needs changes in the database too.

## 3. Check the file

This checks the file without touching the cluster. Only the reminder to restart should be printed.

```bash
KUBECTL=true scripts/create-secrets ~/workspace/secrets/viewmaster/prod.env
```

## 4. Database password (only if it changed)

Changing the Secret does not change the password in an existing database. Do this first, then steps 5 and 6 straight away, as
the app cannot reach the database in between.

```bash
kubectl exec -it -n viewmaster deploy/postgres -- psql -U viewmasterer -d viewmasterdb
```

At the prompt, type `\password`, enter the new password twice, then `\q`. This connection needs no password, so a mistake
can be corrected the same way.

## 5. Update the Secret

```bash
make secrets
```

## 6. Restart the app

```bash
kubectl rollout restart deployment viewmaster -n viewmaster
kubectl rollout status deployment viewmaster -n viewmaster
```

The database does not need a restart. There is a short outage while the app restarts.

## 7. Check

Open the app and check that your movies are listed. After a new OMDb key, also try looking up a movie.

## Afterwards

If you run the app locally, create `dev.env` again:
`python3 make-dev-setup-script.py <viewmaster-postgres-dev service IP>`.

A database restored from a backup taken before a password change has the old password. Do step 4 after such a restore.
