CREATE TABLE IF NOT EXISTS emails (id SERIAL PRIMARY KEY, email VARCHAR(255) NOT NULL);
CREATE TABLE IF NOT EXISTS phones (id SERIAL PRIMARY KEY, phone VARCHAR(50) NOT NULL);
INSERT INTO emails(email) SELECT v FROM (VALUES ('ivan@example.com'),('anna@example.com')) AS x(v) WHERE NOT EXISTS (SELECT FROM emails WHERE email=x.v);
INSERT INTO phones(phone) SELECT v FROM (VALUES ('+7 (900) 000-00-01'),('+7 (900) 000-00-02')) AS x(v) WHERE NOT EXISTS (SELECT FROM phones WHERE phone=x.v);
GRANT CONNECT ON DATABASE practice_db TO botuser;
GRANT USAGE ON SCHEMA public TO botuser;
GRANT SELECT, INSERT ON emails, phones TO botuser;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO botuser;
-- Fixed path and no arguments: do not grant general file-read privileges to botuser.
CREATE OR REPLACE FUNCTION public.get_replication_logs() RETURNS text
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
  SELECT coalesce(string_agg(line, E'\n' ORDER BY n), '') FROM (
    SELECT line,n FROM regexp_split_to_table(pg_read_file('/var/log/postgresql/postgresql-18-devops.log'), E'\n') WITH ORDINALITY AS t(line,n)
    WHERE line ~* '(replication|base_backup|identify_system|walsender)'
    ORDER BY n DESC LIMIT 10
  ) AS recent;
$$;
REVOKE ALL ON FUNCTION public.get_replication_logs() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_replication_logs() TO botuser;
