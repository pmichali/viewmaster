# Shared by db-backup and db-restore, which source it. Not run by itself.
# The database's name and account come from the PostgreSQL pod's own environment, and it trusts
# connections from within the pod, so no password is needed or shown.

: "${KUBECTL:?must be set (use the Makefile targets)}"
source scripts/local-postgres.sh  # for check_backup and need_backup_dir

# Run a shell command in the PostgreSQL pod: COMMAND [ARGUMENT...], with the arguments as $1, $2...
# KUBECTL is a command with arguments, so it is not quoted.
pod_sh() {
    $KUBECTL exec --namespace viewmaster deployment/postgres -- sh -c "$1" sh "${@:2}" </dev/null
}

# The same, with this function's standard input.
pod_sh_stdin() {
    $KUBECTL exec --stdin --namespace viewmaster deployment/postgres -- sh -c "$1" sh "${@:2}"
}

# Run the SQL on standard input in the app's database, or in the one with this suffix (such as _restore).
sql() {
    pod_sh_stdin 'exec psql -X -q -tA -v ON_ERROR_STOP=1 --username="$POSTGRES_USER" --dbname="$POSTGRES_DB$1"' "${1:-}"
}

# Run the SQL on standard input outside of those databases, to create, rename or drop them.
# In the SQL, :"live" is the app's database, and :"other" the one with this suffix.
admin_sql() {
    pod_sh_stdin 'exec psql -X -q -tA -v ON_ERROR_STOP=1 -v live="$POSTGRES_DB" -v other="$POSTGRES_DB$1" \
        --username="$POSTGRES_USER" --dbname=postgres' "$1"
}

drop_database() {
    admin_sql "$1" <<<'SET client_min_messages = warning; DROP DATABASE IF EXISTS :"other" WITH (FORCE);'
}

# Load a backup into a new database: SUFFIX FILE. Any earlier database with that suffix is dropped.
load_backup() {
    local last
    drop_database "$1" || return 1
    admin_sql "$1" <<<'CREATE DATABASE :"other" TEMPLATE template0;' || return 1
    # The last line shows that all of the file arrived, and not only that there was no error.
    last=$({ cat "$2" && printf '\n\\echo loaded\n'; } | sql "$1" | tail -n 1) || return 1
    [[ "$last" == loaded ]]
}
