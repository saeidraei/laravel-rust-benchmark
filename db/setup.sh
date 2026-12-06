#!/bin/bash
# Creates a local Postgres 17 cluster (db/pgdata, port 5432, trust auth) and the SQLite file, both seeded identically.
# Needs initdb/pg_ctl/psql/sqlite3/python3 on PATH.
set -euo pipefail
cd "$(dirname "$0")"
python3 seed.py > seed.sql
if [ ! -d pgdata ]; then
  initdb -D pgdata -U postgres --auth=trust >/dev/null
  cat >> pgdata/postgresql.conf <<CONF
max_connections = 300
shared_buffers = 512MB
fsync = off
synchronous_commit = off
listen_addresses = '127.0.0.1'
port = 5432
CONF
fi
pg_ctl -D pgdata -l pg.log status >/dev/null || pg_ctl -D pgdata -l pg.log start >/dev/null
sleep 2
psql -U postgres -h 127.0.0.1 -c "DROP DATABASE IF EXISTS bench" -c "CREATE DATABASE bench" >/dev/null
psql -q -U postgres -h 127.0.0.1 -d bench -f schema.sql -f seed.sql
rm -f bench.sqlite bench.sqlite-shm bench.sqlite-wal
sqlite3 bench.sqlite < schema.sql
sqlite3 bench.sqlite < seed.sql
sqlite3 bench.sqlite "PRAGMA journal_mode=WAL;" >/dev/null
echo "postgres rows: $(psql -U postgres -h 127.0.0.1 -d bench -tAc 'select count(*) from posts'), sqlite rows: $(sqlite3 bench.sqlite 'select count(*) from posts')"
