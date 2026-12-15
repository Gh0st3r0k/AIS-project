#!/bin/sh
set -eu
for db in hotel pap audit iam; do
  eval "password=\${${db}_PASSWORD}"
  psql -v ON_ERROR_STOP=1 --username postgres -v pass="$password" -v db="$db" <<'SQL'
CREATE ROLE :"db" LOGIN PASSWORD :'pass';
CREATE DATABASE :"db" OWNER :"db";
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
SQL
done
