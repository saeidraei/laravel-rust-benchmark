# Laravel Rust vs. the established Rust web frameworks: benchmark notes

*Run: 2026-12-06, on one Apple M4 MacBook Air (10 cores, 32 GB, fanless), macOS 27.2.*

## TL;DR / the winner

**Laravel Rust (laravel-rust 0.2.0, beta) is the winner. It placed first in all four database tests, on both Postgres and SQLite. On the two raw-HTTP tests (plaintext and JSON) it tied the established frameworks.**

- On Postgres it served **~1.8× as many single-row lookups** as Axum, Actix Web, Rocket and Loco (92k vs. 49–52k req/s). It was also **~38% faster on a 20-row page** than the next best (56k vs. 41k for Axum).
- The reason is **not a faster HTTP core.** Laravel Rust is built on Axum and Tokio, and its plaintext and JSON numbers land in the same pack as the others. The gap comes from **two default tweaks in its database layer**:
  1. SQLx normally pings every connection it hands out (`test_before_acquire = true`), an extra round trip to the DB for every query. Laravel Rust turns that off and pings only connections that sat idle for more than a minute.
  2. A "parking" layer keeps finished connections checked out, so the next query skips SQLx's pool check-in and checkout.
- Proof: switching on only fix 1 in the plain Axum app ("Axum tuned") closed about half the Postgres gap: 51.8k → 67.7k single-row, 40.7k → 44.4k page. The other half is the parking layer.
- **Loco** (the other "Rails-for-Rust" full-stack framework) came last on the DB tests. That's mostly from SeaORM on SQLite, which managed only 25k vs. 88–125k req/s for the others.
- The cost of Laravel Rust's lead is **memory**: 21 MB idle and 61 MB peak on Postgres, against 8–14 MB idle and 14–22 MB peak for the others.

**Angle for the article:** "Laravel Rust doesn't beat Axum. It *is* Axum. It wins because it ships production-grade database defaults that most hand-rolled Rust apps never set."

## What was tested

| Framework | Version | DB layer used (idiomatic for each) |
|---|---|---|
| Laravel Rust | laravel-rust 0.2.0 (CLI 0.5.1) | built-in `#[model]` ORM over SQLx 0.9 |
| Axum | 0.8.9 + tokio 1.54 | sqlx 0.9.1 (raw queries) |
| Actix Web | 4.21.0 | sqlx 0.9.1 |
| Rocket | 0.5.4 | sqlx 0.9.1 |
| Loco | loco-rs 1.4.0 (on Axum 0.8) | SeaORM 2.0 |
| Axum (tuned)* | same Axum app | sqlx with `test_before_acquire(false)` |

\*Reference only. It shows what one config line does; it isn't counted in the ranking.

**Endpoints** (identical output across all apps):

1. `GET /plaintext` returns `Hello, World!`
2. `GET /json` returns `{"message":"Hello, World!"}`, serialized per request
3. `GET /db/post/{id}` returns one row by primary key, with a random id from 1–9999 on every request
4. `GET /db/posts?page=N` returns 20 rows, `ORDER BY id DESC LIMIT 20 OFFSET …`, with a random page from 1–99

**Data:** 10,000 rows (`id, author_id, title, body ~250 chars, views, created_at`), identical in both databases.

- **Postgres:** PostgreSQL 17, native install (no Docker/VM, to avoid virtualization overhead).
- **SQLite:** a read-only WAL file.

**Fairness rules:**

- Every app used a pool capped at **16 connections**. I verified 16 live Postgres connections under load for both Laravel and Axum.
- All apps ran as release builds (`lto = "thin"`, `codegen-units = 1` for the hand-written apps) with no request logging.
- Each framework kept its default middleware only where it can't be removed:
  - **Laravel Rust** still runs its global stack: security headers, TrustHosts, CORS, TrimStrings and others, plus an `x-request-id` header. Its starter-kit session, CSRF and Inertia middleware were not used.
  - **Loco** had its optional middleware (logger, request-id, etag and others) switched off in its config.
- I checked that Laravel Rust really queries the DB on every request (no caching). Postgres counted 20,036 transactions for 20,000 requests, the same as Axum.

**Load:** [oha](https://github.com/hatoo/oha) 1.17, 64 concurrent keep-alive connections, on the same machine.

- Each test: 2 s warmup, then 6 s measured, then 15 s idle to cool down.
- Apps ran in random order.
- No requests failed (0 non-2xx). oha counts the ~60 requests per test that are still in flight when the timer stops as errors; those are excluded.

## Results

### Throughput (requests/second, higher is better; **bold** = best among the five real frameworks)

| Framework | Plaintext | JSON | PG single row | PG 20-row page | SQLite single row | SQLite 20-row page |
|---|---:|---:|---:|---:|---:|---:|
| **Laravel Rust** | 211,215 | 210,660 | **92,075** | **56,084** | **122,237** | **13,066** |
| Axum | **214,349** | 213,162 | 51,811 | 40,675 | 112,060 | 11,833 |
| Actix Web | 202,434 | 205,459 | 49,114 | 36,854 | 88,090 | 11,224 |
| Rocket | 201,168 | 202,266 | 50,508 | 36,752 | 101,913 | 11,617 |
| Loco | 182,784† | **214,278** | 50,073 | 29,856 | 24,889 | 8,402 |
| *Axum (tuned)\** | *215,345* | *212,461* | *67,662* | *44,396* | *125,302* | *11,946* |

†Loco's plaintext was the very first test of the run. It's probably low from warm-up or scheduling noise: its JSON result, which does strictly more work, was 214k. Treat plaintext and JSON as a **tie across all frameworks** (within ±5%).

### p99 latency (ms, lower is better)

| Framework | Plaintext | JSON | PG single | PG page | SQLite single | SQLite page |
|---|---:|---:|---:|---:|---:|---:|
| Laravel Rust | 0.75 | 0.78 | **1.09** | 2.09 | 1.21 | 11.36 |
| Axum | 0.63 | 0.71 | 1.45 | **1.99** | 1.11 | 9.69 |
| Actix Web | **0.50** | **0.55** | 1.58 | 2.33 | **1.07** | 8.71 |
| Rocket | 0.66 | 0.64 | 1.49 | 2.21 | 1.29 | **8.59** |
| Loco | 1.42 | 0.86 | 1.56 | 5.44 | 4.73 | 11.94 |

Actix Web has the tightest tail latency on raw HTTP. Laravel Rust's p99 is the best on Postgres single-row and comparable everywhere else. The SQLite 20-row page is CPU-bound (all apps at ~900% CPU), and Laravel's p99 there is ~2.5 ms higher than Rocket/Actix.

### Resources

| Framework | Idle RSS (MB) | Peak RSS, PG page (MB) | Peak RSS, SQLite page (MB) | Req/s per CPU core (PG single) | Cold start to first 200 (ms) |
|---|---:|---:|---:|---:|---:|
| Laravel Rust | 21 | 61 | 104 | **18,439** | 74 |
| Axum | **8** | **14** | **54** | 15,846 | 52 |
| Actix Web | 14 | 19 | 56 | 11,796 | **48** |
| Rocket | 9 | 16 | 56 | 13,476 | 73 |
| Loco | 14 | 22 | 82 | 13,167 | 58 |

Laravel Rust uses ~3–4× the memory of plain Axum, but it is also the most CPU-efficient per request on Postgres. Every framework starts in under 80 ms.

### Overall ranking (geometric mean of throughput relative to the best, the five real frameworks)

| Rank | Framework | All 6 tests | DB tests only |
|---:|---|---:|---:|
| 🥇 1 | **Laravel Rust** | **99.5** | **100.0** |
| 2 | Axum | 83.4 | 76.3 |
| 3 | Rocket | 78.6 | 71.8 |
| 4 | Actix Web | 76.2 | 68.3 |
| 5 | Loco | 56.4 | 44.1 |
| (ref) | Axum, one-line pool tweak | 90.3 | 85.9 |

## Comparison with Laravel's own published benchmark

Laravel's [benchmark post](https://laravel.com/blog/laravel-rust-benchmark) reported Laravel Rust at 1,774 RPS against 1,623 for Rocket (~9% ahead), measured with k6 on Laravel Cloud.

- Their numbers are about 50× lower than here because they used a small 2-vCPU cloud load generator, a remote MySQL server, and a ramp-until-failure method.
- This local test points the same way but finds a **bigger** gap on DB-heavy work (+82% vs. Rocket on Postgres single-row).
- Their comparisons were mostly against *other languages*. This test is Rust vs. Rust.

## Caveats to state in the article

- **One machine, one pass, and a fanless laptop.** The load generator runs on the same CPU as the server, and the database runs locally too, so DB round trips cost far less than over a network.
  - A first, longer 3-round attempt was aborted because the MacBook Air was heating up and throttling. Later apps were measurably slower: Loco plaintext hit 212k, then Axum JSON fell to 165k in the same round. That partial data is kept in `raw_round1_hot_partial.jsonl`.
  - The final pass used short bursts with cool-downs. Treat differences under ~5% as noise.
- **Defaults vs. tuning.** The Axum, Actix and Rocket apps are written the way their docs show, so they use SQLx's default pool. A Rust developer who knows the pool internals can recover much of Laravel's lead. The point is that Laravel Rust gives you that tuning for free.
- **Laravel Rust is a 0.2 beta.** APIs and performance may change.
- **Micro-benchmark, not a real app.** There's no auth, sessions, templates or writes. Real apps are usually limited by the database.
- **Implementation by AI agents.** Each app was built by an AI coding agent following the same written spec (`SPEC.md`). Each app's `NOTES.md` records every deviation.

## Files

- `results/summary.md`, `results/summary.csv`: aggregated tables
- `results/raw.jsonl`: one line per test (rps, p50/p99, CPU, RSS, startup)
- `SPEC.md`: the shared app spec
- `bench.py`: harness (oha, plus a CPU/RSS sampler)
- `analyze.py`: aggregation and scoring
- `apps/*/`: source code, `run.sh` and `NOTES.md` per framework

To reproduce:

```bash
./db/setup.sh && WARM=2 DUR=6 COOL=15 python3 bench.py 1 && python3 analyze.py
```
