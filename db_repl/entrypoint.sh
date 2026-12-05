#!/bin/bash
set -euo pipefail

install -d -o postgres -g postgres -m 0700 "$(dirname "$PGDATA")"

PASSFILE=/var/lib/postgresql/.pgpass

printf '%s:5432:replication:%s:%s\n' \
    "$PRIMARY_HOST" \
    "$REPLICATION_USER" \
    "$REPLICATION_PASSWORD" > "$PASSFILE"

chown postgres:postgres "$PASSFILE"
chmod 600 "$PASSFILE"

if [ ! -s "$PGDATA/PG_VERSION" ]; then

    echo "Waiting for primary database..."

    until gosu postgres pg_isready -h "$PRIMARY_HOST" -p 5432
    do
        sleep 3
    done

    TMPDATA="${PGDATA}.bootstrap"

    rm -rf "$TMPDATA"

    install -d -o postgres -g postgres -m 0700 "$TMPDATA"

    echo "Starting pg_basebackup..."

    gosu postgres pg_basebackup \
        -d "host=$PRIMARY_HOST port=5432 user=$REPLICATION_USER passfile=$PASSFILE application_name=worker2_replica" \
        -D "$TMPDATA" \
        -Fp -Xs -P -R -w

    if [ -d "$PGDATA" ]; then
        rmdir "$PGDATA"
    fi

    mv "$TMPDATA" "$PGDATA"

    echo "Base backup completed."
fi

echo "Starting PostgreSQL replica..."

exec gosu postgres postgres -D "$PGDATA"
