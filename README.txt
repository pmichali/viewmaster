DJango based app for viewing movie collection in a variety of ways...

PORTED TO KUBERNETES
====================

See https://blog.michali.net/2024/07/10/django-app-on-kubernetes/ for instructions on how to
port app to Kubernetes.

When completed you can access locally using IP of the viewmaster service and port 8000, or
remotely with your provided domain name.


SECRETS
=======

The secret values are not kept in this repository. Put them in ~/workspace/secrets/viewmaster/prod.env,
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
~/workspace/secrets/viewmaster/prod.env (see SECRETS). For local use of the app and import tool,
create dev.env from it, as described in the next section.


LOCAL DEVELOPMENT
=================

To access the database from local Mac, do the following under Kubernetes:

kubectl expose service viewmaster-postgres -n viewmaster --port=5432 --target-port=5432 --name=viewmaster-postgres-dev --type=LoadBalancer
service/viewmaster-postgres-dev exposed

Then, note the IP address of the viewmaster-postgres-dev service.

Then, from the top directory, create ~/workspace/secrets/viewmaster/dev.env from prod.env, giving that IP:

python3 make-dev-setup-script.py <viewmaster-postgres-dev service IP>

After "source ~/workspace/secrets/viewmaster/dev.env", you can run "python3 manage.py CMD" from the
viewmaster/movie_library area. First, do a 'collectstatic', and then 'runserver' command and access the
service at 127.0.0.1:8000/


IMPORTING IMDB INFO
===================

Source dev.env, as in LOCAL DEVELOPMENT (it also sets the python path).

From viewmaster/movie_library, you can run:

python3 viewmaster/imdb_import.py

Follow the prompts to process each movie that does not have IMDB information. You can select one of the
entries from the list of candidates, and then save that information. If the selection does not seem to
match, rather than confirming, you can go back and select another candidate, skip the movie or quit.

Each time you run the script, it will process the remaining files.


BACKING UP DATABASE
===================

./exec-into-db-pod
pg_dump -U viewmasterer -W -F t viewmasterdb > viewmasterdb.tar
[enter password]
exit

./move-backup


BUILDING/DEPLOYING FOR KUBERNETES
=================================

Packages are managed with uv ("make sync" installs them). "make help" lists the commands.

From the top directory, with Docker Desktop running:

make set-version VERSION=X.Y.Z    (then commit)
make build                        (builds the image and pushes it)
make diff                         (shows what deploying would change)
                                  (back up the database: see BACKING UP DATABASE)
make deploy
make tag MSG="..."                (creates the Git tag VX.Y.Z)


