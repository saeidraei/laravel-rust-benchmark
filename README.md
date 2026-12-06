# Laravel Rust vs. Axum, Actix Web, Rocket and Loco

A reproducible benchmark comparing **Laravel Rust** (`laravel-rust` 0.2.0 beta, Dec 2026) with the most popular Rust web frameworks. It covers raw HTTP plus database reads on **PostgreSQL 17** and **SQLite**.

**Full write-up and caveats:** [`results/REPORT.md`](results/REPORT.md)

## Result in one table (requests/second, mean of two passes in opposite orders; higher is better)

| | Plaintext | JSON | PG 1 row | PG 20 rows | SQLite 1 row | SQLite 20 rows |
|---|---:|---:|---:|---:|---:|---:|
| **Laravel Rust** | 211k | 209k | **86k** | **52k** | **119k** | **13.2k** |
| Axum 0.8 | 216k | 215k | 51k | 40k | 111k | 11.8k |
| Rocket 0.5 | 198k | 201k | 50k | 36k | 99k | 11.5k |
| Actix Web 4 | 204k | 206k | 49k | 36k | 89k | 11.4k |
| Loco 1.4 | 198k | 213k | 50k | 32k | 25k | 8.4k |

**Winner: Laravel Rust.** It places first in every database test in both run orders, and ties the others on raw HTTP. It's built on Axum, so the lead comes from its database-layer defaults:

- no SQLx ping on every connection checkout
- a "parking" layer that skips the pool round trip

Setting just the first of these on plain Axum closes about half the Postgres gap (49% single-row, 46% page; see `apps/axum-tuned`). Laravel Rust got no build or middleware advantage: it used its starter's default release profile (no LTO) and kept its global middleware.

Run on one Apple M4 MacBook Air (fanless) with the load generator on the same machine: two passes in opposite app orders, short bursts with cool-downs. Treat differences under ~10% as noise. All caveats are in the report.

## Layout

```
SPEC.md          the spec every app implements (endpoints, pool size, release settings)
apps/<name>/     one app per framework, each with run.sh and NOTES.md (versions, DB layer, deviations)
apps/axum-tuned  same Axum binary with TEST_BEFORE_ACQUIRE=0 (reference only)
db/              schema, deterministic seed and setup script (Postgres + SQLite)
bench.py         harness: starts each app per DB, runs oha, samples server CPU/RSS
analyze.py       aggregates results/raw.jsonl into summary tables and scores
results/         raw data, summary.csv/md, REPORT.md
```

## Reproduce

Requirements:

- Rust 1.99+
- PostgreSQL 17 binaries (`initdb`, `pg_ctl`, `psql`), `sqlite3`, Python 3
- [`oha`](https://github.com/hatoo/oha): `cargo install oha`

```bash
./db/setup.sh                      # local Postgres on :5432 + db/bench.sqlite, same 10k rows
for a in laravel axum actix rocket loco; do (cd apps/$a && cargo build --release); done
WARM=2 DUR=6 COOL=15 python3 bench.py 1   # pass 1, ~12 min; laptop-friendly settings used for the published numbers
FIXED_ORDER=1 OUT=results/raw_reverse.jsonl WARM=2 DUR=6 COOL=15 python3 bench.py 1 actix axum rocket axum-tuned laravel loco   # pass 2, reverse order
python3 analyze.py                 # combines both passes into results/summary.{md,csv}
```

`bench.py` appends to `results/raw.jsonl` (or `$OUT`). Move the existing files away first if you want a clean run. On a machine with active cooling, the defaults (`python3 bench.py 3`: 3 rounds, 5 s warmup + 15 s per test) give more stable numbers.

Each app was built by an AI coding agent (Claude) from `SPEC.md`, then reviewed. Corrections and PRs from framework authors are welcome.
