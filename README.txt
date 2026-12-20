DJango based app for viewing movie collection in a variety of ways...

PORTED TO KUBERNETES
====================

See https://blog.michali.net/2024/07/10/django-app-on-kubernetes/ for instructions on how to
port app to Kubernetes.

When completed you can access locally using IP of the viewmaster service and port 8000, or
remotely with your provided domain name.


FOLDERS FOR SECRETS AND BACKUPS
===============================

Both are outside of this repository. Name them in your shell profile (such as ~/.profile); there is no default:

export VIEWMASTER_SECRETS_DIR="$HOME/workspace/secrets/viewmaster"
export VIEWMASTER_BACKUP_DIR="$HOME/workspace/backups/viewmaster"


SECRETS
=======

The secret values are not kept in this repository. Put them in prod.env in VIEWMASTER_SECRETS_DIR,
using the names in deploy/prod.env.example, as plain NAME=value lines (no "export", and no quotes).

To change values in a running app, follow docs/SECRETS.md.

Then create or update the viewmaster-secrets Secret in the cluster with:

make secrets

The Secret then holds exactly what is in the file. A running app must be restarted to use changed values:

kubectl rollout restart deployment viewmaster -n viewmaster

Changing POSTGRES_PASSWORD does not change the password of an existing database. Change that first, with
\password in "kubectl exec -it -n viewmaster deploy/postgres -- psql -U <POSTGRES_USER> -d <POSTGRES_DB>".


USING OMDB FOR MOVIE INFO
=========================

There is a free movie library at http://www.omdbapi.com/ which can be used to provide the
title, plot, actor(s), director(s), poster, release date, rating, duration, among other data for
each movie.

Viewmaster has been enhanced in version 0.2.1 to allow you to lookup a movie my title, and then
have www.omdbapi.com fill out plot, actor(s), director(s), and poster, and to update release date,
rating, and duration. It will also display the possible genres from the database, so you can select
from one of them, when adding a movie, or alter the existing setting, when editing a movie.

When editing a movie, it the OMDB library updates the rating, release date, or duration, the values
will be displayed in red on the edit form, so that you know what was changed. It is comment for the
database to have a slightly different duration, that what may have been manually entered from the
back of the box for the movie.

If the movie cannot be found in the database, you can skip this step when adding or updating a movie.
Sometimes, when editing a movie, the title is not found. You can use the "add movie" command to
search using a part of the time, in an attempt to find out the correct name, and then can edit the
movie title so that a subsequent edit can find the movie in the database.

This new feature requires that you obtain an API key from http://www.omdbapi.com/ by going to the
web site, clicking on the API KEY tab, and then entering the email address you want to use. You are
limited to 1,000 requests per day, unless you become a patron (paid) member.

The key will be emailed to you and you must enter it as OMDB_API_KEY in the secrets file,
prod.env (see SECRETS). For local use of the app, also put it in dev.env (see LOCAL DEVELOPMENT).


LOCAL DEVELOPMENT
=================

The app runs on your machine against a temporary PostgreSQL container (Docker Desktop must be running). It
never uses the cluster's database.

Put dev.env in VIEWMASTER_SECRETS_DIR, with lines of NAME=value. OMDB_API_KEY is needed to look up movies;
SECRET_KEY is optional. Database settings in it are ignored.

make dev                    an empty catalog; sign in as dev, password dev
make dev-copy               a copy of the newest backup (or BACKUP=file); sign in as in the cluster

Then open http://127.0.0.1:8000/ (another port: DEV_PORT=8001). Ctrl-C stops the app and removes the database.


BACKING UP AND RESTORING THE DATABASE
=====================================

make db-backup              writes viewmaster-<date>-<time>.sql to VIEWMASTER_BACKUP_DIR, and deletes
                            such files older than 35 days
make db-restore BACKUP=file replaces the cluster's database with that file (asks first)

"make deploy" makes a backup first. Cover images are not in these files; see docs/backups/RESTORE.md.


BUILDING/DEPLOYING FOR KUBERNETES
=================================

Packages are managed with uv ("make sync" installs them). "make help" lists the commands.

From the top directory, with Docker Desktop running:

make set-version VERSION=X.Y.Z    (then commit)
make build                        (builds the image and pushes it)
make diff                         (shows what deploying would change)
make deploy                       (backs up the database first)
make tag MSG="..."                (creates the Git tag VX.Y.Z)


