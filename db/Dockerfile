FROM postgres:18

RUN install -d -o postgres -g postgres -m 0750 /pglogs

COPY init.sql /docker-entrypoint-initdb.d/01-init.sql
COPY replication.sh /docker-entrypoint-initdb.d/02-replication.sh

RUN chmod +x /docker-entrypoint-initdb.d/02-replication.sh
