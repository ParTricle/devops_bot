SELECT 'CREATE ROLE botuser LOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='botuser') \gexec
SELECT 'CREATE ROLE replicator REPLICATION LOGIN' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='replicator') \gexec
ALTER ROLE botuser WITH LOGIN PASSWORD :'bot_password';
ALTER ROLE replicator WITH REPLICATION LOGIN PASSWORD :'repl_password';
SELECT 'CREATE DATABASE practice_db' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='practice_db') \gexec
