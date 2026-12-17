-- Only on an empty, dedicated cluster during the official image's initdb.
\set ON_ERROR_STOP on
\getenv migrator MIGRATOR_PASSWORD
\getenv runtime RUNTIME_PASSWORD
BEGIN;
SET LOCAL log_statement = 'none';
SET LOCAL log_min_error_statement = 'panic';
CREATE ROLE finora_migrate LOGIN PASSWORD :'migrator';
CREATE ROLE finora_api LOGIN PASSWORD :'runtime';
REVOKE ALL ON DATABASE finora FROM PUBLIC;
GRANT CONNECT ON DATABASE finora TO finora_api, finora_migrate;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT CREATE, USAGE ON SCHEMA public TO finora_migrate;
GRANT USAGE ON SCHEMA public TO finora_api;
ALTER DEFAULT PRIVILEGES FOR ROLE finora_migrate IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO finora_api;
ALTER DEFAULT PRIVILEGES FOR ROLE finora_migrate IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO finora_api;
COMMIT;

