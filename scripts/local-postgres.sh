# Temporary PostgreSQL containers on this machine, and the check of a backup file.
# Sourced by dev-copy and db-common.sh. Not run by itself.

# Stop with a message unless Docker can be used.
require_docker() {
    if ! command -v docker >/dev/null || ! docker info >/dev/null 2>&1; then
        echo "Docker is needed, and is not running. Start Docker Desktop, and try again." >&2
        exit 1
    fi
}

# Start a container with an empty database: NAME. Sets container and postgres_port, and returns when the
# server answers. Call remove_postgres when done (set the trap first). Available only from this machine,
# on a free port, with no password. The data is kept in memory, so it is gone with the container.
container=
start_postgres() {
    : "${POSTGRES_IMAGE:?must be set (use the Makefile targets)}"
    container=$(docker run --detach --rm --name "$1" \
        --publish 127.0.0.1::5432 \
        --tmpfs /var/lib/postgresql \
        --env POSTGRES_DB=viewmaster \
        --env POSTGRES_USER=viewmaster \
        --env POSTGRES_HOST_AUTH_METHOD=trust \
        --env POSTGRES_INITDB_ARGS="--locale-provider=builtin --locale=C.UTF-8" \
        "$POSTGRES_IMAGE") || return 1

    # Use TCP: during its setup, the image runs a server that only has a Unix socket.
    local ready=
    for _ in $(seq 60); do
        if docker exec "$container" pg_isready --quiet --host=127.0.0.1 --username=viewmaster --dbname=viewmaster; then
            ready=1
            break
        fi
        sleep 0.5
    done
    if [[ -z "$ready" ]]; then
        echo "PostgreSQL did not start:" >&2
        docker logs "$container" >&2 || true
        return 1
    fi
    postgres_port=$(docker port "$container" 5432/tcp | head -n 1 | sed 's/.*://')
}

remove_postgres() {
    if [[ -n "$container" ]]; then
        docker rm --force --volumes "$container" >/dev/null 2>&1 || true
        container=
    fi
}

# Check that a file is a whole pg_dump: it starts as one, and its last lines say that it is complete.
check_backup() {
    if [[ ! -f "$1" ]]; then
        echo "There is no file $1." >&2
        return 1
    fi
    if [[ "$(head -n 5 "$1")" != *"-- PostgreSQL database dump"* ||
        "$(tail -n 10 "$1")" != *"-- PostgreSQL database dump complete"* ]]; then
        echo "$1 is not a complete SQL backup." >&2
        return 1
    fi
}

# Stop unless BACKUP_DIR, the folder for database dumps, is set. It has no default.
need_backup_dir() {
    if [[ -z "${BACKUP_DIR:-}" ]]; then
        echo "VIEWMASTER_BACKUP_DIR is not set: the folder for database dumps (see DEVELOPMENT.md)." >&2
        exit 1
    fi
}

# Print the newest backup in BACKUP_DIR, or nothing.
newest_backups() {
    ls -t "$BACKUP_DIR"/viewmaster-*.sql 2>/dev/null | head -n "${1:-1}" || true
}
