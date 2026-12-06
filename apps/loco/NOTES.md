# loco

- Framework: Loco (loco-rs) 1.4.0 (axum 0.8), scaffolded with `loco new --db postgres --bg blocking --assets none`, then stripped (no auth/mailer/workers/users model/migrations).
- DB layer: SeaORM 2.0 (sqlx postgres + sqlite) entity `posts` (src/models/posts.rs). Pool min=max=16. `auto_migrate/truncate/recreate` all false; Migrator has zero migrations.
- Run: `run.sh` (LOCO_ENV=production, `loco-cli start`, config/production.yaml; PORT and DATABASE_URL read via `get_env`). Binds 127.0.0.1.
- Release profile: opt-level=3, lto=thin, codegen-units=1.

## Deviations / middleware
- Disabled in config: logger, request_id, etag, catch_panic, limit_payload, fallback, forgery_protection, X-Powered-By (ident ""). Logger disabled entirely (logger.enable=false).
- Not disabled (cannot/no off switch): none known beyond Loco's router setup; the startup banner prints once to stdout. CORS/compression/timeout/secure_headers/static/spa/remote_ip are off by default.
- `/plaintext` Content-Type is `text/plain; charset=utf-8` (format::text adds charset).
- 404 body is Loco's JSON `{"error":"not_found",...}`.
- Default `AppRoutes::with_default_routes()` (_ping/_health) NOT used; `AppRoutes::empty()`.

## Verification (both DBs identical)
```
GET /plaintext -> 200 text/plain; charset=utf-8  Hello, World!
GET /json -> 200 application/json  {"message":"Hello, World!"}
GET /db/post/1 -> 200 {"id":1,"author_id":11,"title":"Sit Lorem Sed Elit Elit Amet","body":"sit magna dolor ...","views":72357,"created_at":"2026-05-27T12:00:00Z"}
GET /db/post/99999 -> 404
GET /db/posts?page=2 -> 200 [{"id":9980,...},...]  (20 rows; page=3 first id 9960; default page first id 10000)
```
Postgres: postgres://postgres@127.0.0.1:5432/bench
SQLite: sqlite://<repo>/db/bench.sqlite?mode=ro
