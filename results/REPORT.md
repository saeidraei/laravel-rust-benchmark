# Laravel Rust vs. the established Rust web frameworks: benchmark notes

*Run: 2026-12-06, on one Apple M4 MacBook Air (10 cores, 32 GB, fanless), macOS 27.2.*

## TL;DR / the winner

**Laravel Rust (laravel-rust 0.2.0, beta) is the winner. It placed first in all four database tests, on Postgres and SQLite, in both run orders. On raw HTTP (plaintext and JSON) it is in the same pack as the others. Axum led those tests by ~3%, which is within noise.**

Laravel Rust's lead over the next-best framework (mean of the two passes, with the range across passes in brackets):

| Test | Laravel Rust | Next best | Lead |
|---|---:|---:|---:|
| Postgres, single row | 85.7k req/s | Axum 51.0k | **+68%** (+57 to +78%) |
| Postgres, 20-row page | 51.8k | Axum 40.0k | **+29%** (+21 to +38%) |
| SQLite, single row | 118.9k | Axum 110.7k | **+7%** (+6 to +9%) |
| SQLite, 20-row page | 13.2k | Axum 11.8k | **+12%** (+10 to +13%) |

### Why it wins

The reason is **not a faster HTTP core.** Laravel Rust is built on Axum and Tokio. The gap comes from **two defaults in its database layer** (`laravel-rust-database` 0.2.0, `src/db/pools.rs`):

1. **No ping on every checkout.** SQLx normally pings every connection it hands out (`test_before_acquire = true`), an extra round trip to the DB for every query. Laravel Rust turns that off and pings only connections that sat idle for more than a minute.
2. **Parking.** A "parking" layer keeps finished connections checked out, so the next query skips SQLx's pool check-in and checkout.

Turning on only fix 1 in the plain Axum app ("Axum tuned") closed **about half** of the Postgres gap: 49% for single-row (51.0k → 68.1k) and 46% for the page (40.0k → 45.5k). The rest of the gap is consistent with the parking layer, but I did not isolate it separately.

### Laravel Rust was not given an advantage

If anything it was handicapped:

- **Build:** it was built with its starter project's default release profile (no LTO, 16 codegen units). The hand-written apps got `lto = "thin"`, `codegen-units = 1`.
- **Middleware:** it still runs its global middleware stack, while the Axum/Actix/Rocket apps run none.

### The other frameworks

- **Loco**, the other "Rails-for-Rust" full-stack framework, came last on the DB tests. That's mainly because of SQLite: 25k single-row req/s vs. 89–119k for the others. A CPU profile of Loco under that load showed most samples waiting on locks, and SQLite recompiling SQL statements (`sqlite3Select`, `sqlite3Reprepare`) instead of reusing prepared ones. That points to how SeaORM/Loco use SQLite in this setup, not to Loco's HTTP layer. On Postgres, Loco ties the others on single-row reads.
- **The cost of Laravel Rust's lead is memory:** 21 MB idle and 62 MB peak on Postgres, against 8–14 MB idle and 14–22 MB peak for the others.

**Angle for the article:** "Laravel Rust doesn't beat Axum. It *is* Axum. It wins because it ships production-grade database defaults that most hand-rolled Rust apps never set."

## What was tested

| Framework | Version | DB layer used (idiomatic for each) | Release profile |
|---|---|---|---|
| Laravel Rust | laravel-rust 0.2.0 (CLI 0.5.1) | built-in `#[model]` ORM over SQLx 0.9 | starter default (no LTO) |
| Axum | 0.8.9 + tokio 1.54 | sqlx 0.9.1 (raw queries) | thin LTO, 1 CGU |
| Actix Web | 4.21.0 | sqlx 0.9.1 | thin LTO, 1 CGU |
| Rocket | 0.5.4 | sqlx 0.9.1 | thin LTO, 1 CGU |
| Loco | loco-rs 1.4.0 (on Axum 0.8) | SeaORM 2.0 | thin LTO, 1 CGU |
| Axum (tuned)* | same Axum binary | sqlx with `test_before_acquire(false)` | thin LTO, 1 CGU |

\*Reference only. It shows what one config line does; it isn't counted in the ranking.

**Endpoints** (identical output across all apps):

1. `GET /plaintext` returns `Hello, World!`
2. `GET /json` returns `{"message":"Hello, World!"}`, serialized per request
3. `GET /db/post/{id}` returns one row by primary key. The ids come from oha's random-URL generator using the pattern `[1-9][0-9]{0,3}`. It picks the digit count uniformly, so about 25% of requests hit ids 1–9, 25% hit 10–99, and so on. The same distribution was used for every app.
4. `GET /db/posts?page=N` returns 20 rows, `ORDER BY id DESC LIMIT 20 OFFSET (N-1)*20`. The page comes from `[1-9][0-9]?`: about half are pages 1–9 and half are 10–99.

**Data:** 10,000 rows (`id, author_id, title, body ~250 chars, views, created_at`), identical in both databases. They come from a deterministic seed (`db/seed.py`).

- **Postgres:** PostgreSQL 17, native install (no Docker/VM). `fsync` is off, but the test is read-only so that doesn't matter.
- **SQLite:** a read-only WAL file.

**Fairness rules:**

- Every app used a pool capped at **16 connections**. I verified 16 live Postgres connections under load for both Laravel and Axum.
- All apps ran as release builds with no request logging.
- I checked that Laravel Rust really queries the DB on every request (no caching). Postgres counted 20,036 transactions for 20,000 requests, the same as Axum (20,017).
- Middleware still running:
  - **Laravel Rust** still runs its global stack: security headers, TrustHosts, CORS, TrimStrings and others, plus an `x-request-id` header. Its starter-kit session, CSRF and Inertia middleware were not used.
  - **Loco** had its optional middleware (logger, request-id, etag and others) switched off in its config.

**Load:** [oha](https://github.com/hatoo/oha) 1.17, 64 concurrent keep-alive connections, on the same machine.

- Each test: 2 s warmup, then 6 s measured, then 15 s idle to cool down.
- **Two complete passes in opposite app orders:**
  - pass 1: Loco → Laravel → Axum tuned → Rocket → Axum → Actix
  - pass 2: the exact reverse
- Tables show the mean of the two passes.
- No requests failed (0 non-2xx). oha counts the ~60 requests per test that are still in flight when the timer stops as errors; those are excluded.

## Results

### Throughput (requests/second, mean of 2 passes, higher is better; **bold** = best among the five real frameworks)

| Framework | Plaintext | JSON | PG single row | PG 20-row page | SQLite single row | SQLite 20-row page |
|---|---:|---:|---:|---:|---:|---:|
| **Laravel Rust** | 210,687 | 209,178 | **85,715** | **51,814** | **118,891** | **13,198** |
| Axum | **216,277** | **215,356** | 51,011 | 40,041 | 110,678 | 11,790 |
| Actix Web | 203,725 | 206,190 | 48,979 | 36,247 | 89,280 | 11,442 |
| Rocket | 198,499 | 200,830 | 50,474 | 36,408 | 99,088 | 11,476 |
| Loco | 197,811 | 213,120 | 50,047 | 32,354 | 24,814 | 8,358 |
| *Axum (tuned)\** | *212,600* | *214,989* | *68,080* | *45,458* | *124,353* | *11,969* |

**Plaintext and JSON are effectively a tie** (within ~9% top to bottom, and within the pass-to-pass noise below).

### Does the run order change the winner? No.

| Test | Pass 1 (Laravel ran 2nd) | Pass 2 (Laravel ran 5th) |
|---|---|---|
| Plaintext | Axum, +1% over Laravel Rust | Axum, +3% over Loco |
| JSON | Loco, +1% over Axum | Axum, +3% over Loco |
| PG single row | **Laravel Rust, +78%** over Axum | **Laravel Rust, +57%** over Rocket |
| PG 20-row page | **Laravel Rust, +38%** over Axum | **Laravel Rust, +21%** over Axum |
| SQLite single row | **Laravel Rust, +9%** over Axum | **Laravel Rust, +6%** over Axum |
| SQLite 20-row page | **Laravel Rust, +10%** over Axum | **Laravel Rust, +13%** over Axum |

Order did matter for the *size* of some results, which is why both passes are reported:

- Laravel's Postgres numbers were ~14% lower when it ran late on a warmer chip.
- Loco's plaintext and Postgres-page results were ~16% higher when it didn't run first.
- Most other cells moved by 0–6%.

### p99 latency (ms, mean of 2 passes, lower is better)

| Framework | Plaintext | JSON | PG single | PG page | SQLite single | SQLite page |
|---|---:|---:|---:|---:|---:|---:|
| Laravel Rust | 0.76 | 0.78 | **1.30** | 2.59 | 1.30 | 11.55 |
| Axum | **0.69** | 0.74 | 1.83 | **2.07** | 1.15 | 9.91 |
| Actix Web | 0.91 | 0.68 | 1.61 | 2.41 | **1.05** | **8.50** |
| Rocket | 0.71 | **0.65** | 1.50 | 2.31 | 1.39 | 8.92 |
| Loco | 1.17 | 0.88 | 1.56 | 4.92 | 5.07 | 11.51 |

Tail latencies are close across the board on raw HTTP. Laravel Rust has the best p99 on Postgres single-row. On the 20-row pages its p99 is higher than Axum, Actix and Rocket, even though its throughput there is higher. The SQLite 20-row page is CPU-bound for everyone (~900% CPU).

### Resources

| Framework | Idle RSS (MB) | Peak RSS, PG page (MB) | Peak RSS, SQLite page (MB) | Req/s per CPU core (PG single)† | Start to first 200 (ms) |
|---|---:|---:|---:|---:|---:|
| Laravel Rust | 21 | 62 | 104 | **18,005** | 76 |
| Axum | **8** | **14** | **54** | 15,883 | 52 |
| Actix Web | 14 | 18 | 56 | 11,923 | **51** |
| Rocket | 9 | 16 | 56 | 13,579 | 63 |
| Loco | 14 | 22 | 80 | 13,163 | 81 |

†CPU comes from sampling `ps` every 0.5 s, which is approximate. Use it for rough comparison only.

Laravel Rust uses ~3–4× the memory of plain Axum, but it is also the most CPU-efficient per request on Postgres. Every framework starts in under 100 ms.

### Overall ranking (geometric mean of throughput relative to the best, the five real frameworks)

| Rank | Framework | All 6 tests | DB tests only |
|---:|---|---:|---:|
| 🥇 1 | **Laravel Rust** | **99.1** | **100.0** |
| 2 | Axum | 85.2 | 78.6 |
| 3 | Rocket | 79.7 | 74.0 |
| 4 | Actix Web | 78.5 | 71.4 |
| 5 | Loco | 59.3 | 46.9 |
| (ref) | Axum, one-line pool tweak | 93.0 | 90.2 |

## Comparison with Laravel's own published benchmark

Laravel's [benchmark post](https://laravel.com/blog/laravel-rust-benchmark) reported Laravel Rust at 1,774 RPS against 1,623 for Rocket (~9% ahead), using k6 on Laravel Cloud.

- That setup is very different: a 2-vCPU cloud load generator, MySQL over the network, and a "ramp until the first failure" method. The absolute numbers are not comparable.
- This local Rust-vs-Rust test points the same way but finds a **bigger** gap on DB-heavy work: +70% vs. Rocket on Postgres single-row (85.7k vs. 50.5k).

## Caveats to state in the article

- **One machine, two short passes, and a fanless laptop.** The load generator and the database share the CPU with the server, so DB round trips cost far less than over a real network.
  - A first, longer 3-round attempt was aborted because the MacBook Air was heating up and throttling. That partial data is kept in `raw_round1_hot_partial.jsonl` for transparency.
  - The final passes used short bursts with cool-downs and were run in both orders. Differences under ~10% between frameworks should be treated as noise.
- **Defaults vs. tuning.** The Axum, Actix and Rocket apps are written the way their docs show, so they use SQLx's default pool. A Rust developer who knows the pool internals can recover a lot of Laravel's lead (see "Axum tuned"). The point is that Laravel Rust gives you that tuning for free.
- **Laravel Rust is a 0.2 beta.** APIs and performance may change.
- **Micro-benchmark, not a real app.** There's no auth, sessions, templates or writes. Real apps are usually limited by the database.
- **Implementation by AI agents.** Each app was built by an AI coding agent following the same written spec (`SPEC.md`), then reviewed. Each app's `NOTES.md` records every deviation. Corrections from framework maintainers are welcome, especially on Loco's SQLite path.

## Files

- `results/summary.md`, `results/summary.csv`: aggregated tables (both passes)
- `results/raw.jsonl` (pass 1) and `results/raw_reverse.jsonl` (pass 2): one line per test (rps, p50/p99, CPU, RSS, startup)
- `SPEC.md`: the shared app spec
- `bench.py`: harness (oha, plus a CPU/RSS sampler)
- `analyze.py`: aggregation, per-pass leaders, scoring
- `apps/*/`: source code, `run.sh` and `NOTES.md` per framework

To reproduce:

```bash
./db/setup.sh
WARM=2 DUR=6 COOL=15 python3 bench.py 1
FIXED_ORDER=1 OUT=results/raw_reverse.jsonl WARM=2 DUR=6 COOL=15 python3 bench.py 1 actix axum rocket axum-tuned laravel loco
python3 analyze.py
```
