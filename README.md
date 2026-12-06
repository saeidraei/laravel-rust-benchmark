# Laravel Rust vs. Axum, Actix Web, Rocket and Loco

A reproducible benchmark comparing **Laravel Rust** (`laravel-rust` 0.2.0 beta, Dec 2026) with the most popular Rust web frameworks. It covers raw HTTP plus database reads on **PostgreSQL 17** and **SQLite**.

**Full write-up and caveats:** [`results/REPORT.md`](results/REPORT.md)

## Result in one table (requests/second, higher is better)

| | Plaintext | JSON | PG 1 row | PG 20 rows | SQLite 1 row | SQLite 20 rows |
|---|---:|---:|---:|---:|---:|---:|
| **Laravel Rust** | 211k | 211k | **92k** | **56k** | **122k** | **13.1k** |
| Axum 0.8 | 214k | 213k | 52k | 41k | 112k | 11.8k |
| Rocket 0.5 | 201k | 202k | 51k | 37k | 102k | 11.6k |
| Actix Web 4 | 202k | 205k | 49k | 37k | 88k | 11.2k |
| Loco 1.4 | 183k | 214k | 50k | 30k | 25k | 8.4k |

**Winner: Laravel Rust.** It places first in every database test and ties the others on raw HTTP. It's built on Axum, so the lead comes from its database-layer defaults:

- no SQLx ping on every connection checkout
- a "parking" layer that skips the pool round trip

Setting just the first of these on plain Axum closes about half the Postgres gap (see `apps/axum-tuned`).

Run on one Apple M4 MacBook Air (fanless) with the load generator on the same machine: one pass of short bursts with cool-downs. Treat differences under ~5% as noise. All caveats are in the report.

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
WARM=2 DUR=6 COOL=15 python3 bench.py 1   # ~12 min; laptop-friendly settings used for the published numbers
python3 analyze.py                 # writes results/summary.{md,csv}
```

`bench.py` appends to `results/raw.jsonl`. Move the existing file away first if you want a clean run. On a machine with active cooling, the defaults (`python3 bench.py 3`: 3 rounds, 5 s warmup + 15 s per test) give more stable numbers.

Each app was built by an AI coding agent (Claude) from `SPEC.md`. Corrections and PRs from framework authors are welcome.
