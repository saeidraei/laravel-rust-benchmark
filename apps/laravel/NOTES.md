# laravel (Laravel Rust)
- Framework: `laravel-rust` 0.2.0 (beta; Axum + Tokio), scaffolded with Laravel CLI 0.5.1 (`laravel new laravel --rust`). Features: `database-postgres`, `database-sqlite` (dropped `redis`, `sqs`).
- DB layer: framework's own `#[model(table = "posts")]` ORM (SQLx 0.9 underneath): `Post::find_or_fail(id)`, `Post::query().order_by(Post::id.desc()).limit(20).offset(..).get()`.
- Code: src/routes/web.rs, src/models/post.rs, src/app.rs. Run: `run.sh` (execs target/release/laravel).
- Env set by run.sh: APP_ENV=production, APP_DEBUG=false, LOG_LEVEL=error, OTEL_SDK_DISABLED=true (no OTEL endpoint configured anyway), SERVER_HOST=127.0.0.1, SERVER_PORT=$PORT (framework ignores PORT outside Laravel Cloud), DB_MAX_CONNECTIONS=16, APP_URL=http://127.0.0.1.
- Pool: max 16 via DB_MAX_CONNECTIONS (default 10). No min-connections setting found (pools open lazily); not set.

## Deviations
- Routes registered with `routing.routes(...)` (no middleware group: no sessions/cookies/CSRF/Inertia). Removed scaffold's web/api/channels/health routes and its web middleware additions from app.rs.
- Framework-forced global middleware still runs: SecurityHeaders (x-frame-options, x-content-type-options), TrustHosts, HandleCors (default), SpoofMethods, TrimStrings, ConvertEmptyStringsToNull, TrustProxies; plus x-request-id header. TrustHosts rejects Host not matching APP_URL with 400, hence APP_URL=http://127.0.0.1 in run.sh.
- `created_at` is TEXT but the framework auto-stamps fields named `created_at` as Timestamp, so the model field is `posted_at` with `#[column("created_at")]` and `#[serde(rename = "created_at")]`. Output has correct name.
- /plaintext content-type is `text/plain; charset=utf-8`.
- 404 for missing post returns the framework's HTML error page (find_or_fail), status 404 (not JSON).
- Release build: `cargo build --release` only (no frontend needed; `npm run build` not required for these routes).
- SQLite URL used as-is: `sqlite://<repo>/db/bench.sqlite?mode=ro`.

## Verified (both postgres:// and sqlite:// ?mode=ro; identical results)
```
GET /plaintext -> 200 text/plain; charset=utf-8   Hello, World!
GET /json -> 200 application/json   {"message":"Hello, World!"}
GET /db/post/1 -> 200 {"id":1,"author_id":11,"title":"Sit Lorem Sed Elit Elit Amet","body":"sit magna dolor ...","views":72357,"created_at":"2026-05-27T12:00:00Z"}
GET /db/post/99999 -> 404
GET /db/posts?page=2 -> 200 [{"id":9980,"author_id":3,"title":"Ipsum Dolore Eiusmod Sit Ut Tempor",...},{"id":9979,...}...]  (20 rows)
GET /db/posts -> 20 rows, ids 10000..9981, 6 fields each
```
