#!/bin/bash
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    -v bot_password="$DB_PASSWORD" -v repl_password="$REPLICATION_PASSWORD" <<'SQL'
CREATE ROLE botuser WITH LOGIN PASSWORD :'bot_password';
CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD :'repl_password';
GRANT CONNECT ON DATABASE practice_db TO botuser;
GRANT USAGE ON SCHEMA public TO botuser;
GRANT SELECT, INSERT ON emails, phones TO botuser;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO botuser;
SQL
printf 'host replication replicator %s/32 scram-sha-256\n' "$REPLICA_HOST" >> "$PGDATA/pg_hba.conf"
