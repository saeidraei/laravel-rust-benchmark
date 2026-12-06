# Rust web framework benchmark: app spec (every app must follow this exactly)

Environment
- Rust: `source ~/.cargo/env` (rustc 1.100.1). Node/npm/psql: `export PATH=<postgres+node bin dir>:$PATH`
- No Homebrew, no Docker, no sudo. Do not try to install them.
- Postgres 17 is already running: `postgres://postgres@127.0.0.1:5432/bench` (trust auth, no password)
- SQLite file (WAL mode): `<repo>/db/bench.sqlite`. Open it READ-ONLY / never write to it.
- Both DBs hold the same table, 10,000 rows (ids 1..10000):
  `posts(id INTEGER PK, author_id INTEGER, title TEXT, body TEXT, views INTEGER, created_at TEXT)`
  (in Postgres all integer columns are INT4 and created_at is TEXT, not a timestamp)

Each app lives in `<repo>/apps/<name>/` and is ONE binary.
Database is chosen at startup by env var `DATABASE_URL`:
- `postgres://postgres@127.0.0.1:5432/bench`
- `sqlite://<repo>/db/bench.sqlite?mode=ro` (adapt the URL syntax to the framework, but keep it read-only)
Port from env `PORT`. Bind 127.0.0.1.
DB connection pool: max 16 connections, min 16 if the framework allows (both DBs).
Production/release settings: build with `cargo build --release`. Disable per-request logging/tracing and any debug mode. Do NOT add extra middleware (no CORS, sessions, CSRF, compression) unless the framework forces it; if it forces it, say so in NOTES.md.
Use each framework's idiomatic/default stack (e.g. its own ORM if it ships one); note in NOTES.md what DB layer was used.

Endpoints (exact paths, exact output):
1. `GET /plaintext` -> `Hello, World!`, Content-Type `text/plain`
2. `GET /json` -> `{"message":"Hello, World!"}`, Content-Type `application/json` (serialize a struct/object per request, do not return a pre-baked string)
3. `GET /db/post/{id}` -> one row as JSON object with all 6 fields: `{"id":1,"author_id":..,"title":"..","body":"..","views":..,"created_at":".."}`. 404 if missing.
4. `GET /db/posts?page={n}` -> JSON array of 20 rows, `ORDER BY id DESC LIMIT 20 OFFSET (n-1)*20` (page defaults to 1), same 6 fields per row.

Deliverables per app
- builds with `cargo build --release` with zero errors
- `apps/<name>/run.sh` : runs the release binary (cd into the app dir first if it needs config files), honoring `PORT` and `DATABASE_URL` env vars passed by the caller. It must `exec` the binary so it can be killed by PID.
- verify ALL 4 endpoints with curl against BOTH databases and paste the curl outputs (truncated) in `apps/<name>/NOTES.md`, together with: framework + version, DB layer, any deviations from this spec and why.
- Kill any server you started before finishing. Do NOT run load tests.
