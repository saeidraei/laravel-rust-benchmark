Passes combined: raw.jsonl, raw_reverse.jsonl (values are the median of passes; with two passes, the mean)

## Throughput (req/s, median of rounds; higher is better)

| Framework | Plaintext | JSON | PG single row | PG 20-row page | SQLite single row | SQLite 20-row page |
|---|---:|---:|---:|---:|---:|---:|
| Laravel Rust | 210,687 | 209,178 | **85,715** | **51,814** | **118,891** | **13,198** |
| Axum | **216,277** | **215,356** | 51,011 | 40,041 | 110,678 | 11,790 |
| Actix Web | 203,725 | 206,190 | 48,979 | 36,247 | 89,280 | 11,442 |
| Rocket | 198,499 | 200,830 | 50,474 | 36,408 | 99,088 | 11,476 |
| Loco | 197,811 | 213,120 | 50,047 | 32,354 | 24,814 | 8,358 |
| Axum (tuned pool)* | 212,600 | 214,989 | 68,080 | 45,458 | 124,353 | 11,969 |

## p99 latency (ms, lower is better)

| Framework | Plaintext | JSON | PG single row | PG 20-row page | SQLite single row | SQLite 20-row page |
|---|---:|---:|---:|---:|---:|---:|
| Laravel Rust | 0.76 | 0.78 | 1.30 | 2.59 | 1.30 | 11.55 |
| Axum | 0.69 | 0.74 | 1.83 | 2.07 | 1.15 | 9.91 |
| Actix Web | 0.91 | 0.68 | 1.61 | 2.41 | 1.05 | 8.50 |
| Rocket | 0.71 | 0.65 | 1.50 | 2.31 | 1.39 | 8.92 |
| Loco | 1.17 | 0.88 | 1.56 | 4.92 | 5.07 | 11.51 |
| Axum (tuned pool)* | 0.92 | 0.79 | 1.17 | 2.02 | 1.11 | 11.56 |

## Peak memory under load (MB RSS) and CPU efficiency (req/s per core)

| Framework | idle RSS | peak RSS PG list | peak RSS SQLite list | req/s per core (PG single) | startup ms |
|---|---:|---:|---:|---:|---:|
| Laravel Rust | 21 | 62 | 104 | 18,005 | 76 |
| Axum | 8 | 14 | 54 | 15,883 | 52 |
| Actix Web | 14 | 18 | 56 | 11,923 | 51 |
| Rocket | 9 | 16 | 56 | 13,579 | 63 |
| Loco | 14 | 22 | 80 | 13,163 | 81 |
| Axum (tuned pool)* | 8 | 14 | 54 | 19,006 | 76 |

## Overall score (geometric mean of throughput vs. best, all 6 tests; tuned variant excluded from 'best')

| Rank | Framework | Overall score | DB-only score |
|---:|---|---:|---:|
| 1 | Laravel Rust | 99.1 | 100.0 |
| 2 | Axum (tuned pool)* | 93.0 | 90.2 |
| 3 | Axum | 85.2 | 78.6 |
| 4 | Rocket | 79.7 | 74.0 |
| 5 | Actix Web | 78.5 | 71.4 |
| 6 | Loco | 59.3 | 46.9 |

\* Axum (tuned pool) = the same Axum app with sqlx `test_before_acquire(false)`, the pool setting Laravel Rust uses by default. Shown for reference, not ranked against the defaults.

## Leader of each test, per pass

| Test | raw.jsonl | raw_reverse.jsonl |
|---|---|---|
| Plaintext | Axum (214,349, +1% over Laravel Rust) | Axum (218,206, +3% over Loco) |
| JSON | Loco (214,278, +1% over Axum) | Axum (217,550, +3% over Loco) |
| PG single row | Laravel Rust (92,075, +78% over Axum) | Laravel Rust (79,355, +57% over Rocket) |
| PG 20-row page | Laravel Rust (56,084, +38% over Axum) | Laravel Rust (47,544, +21% over Axum) |
| SQLite single row | Laravel Rust (122,237, +9% over Axum) | Laravel Rust (115,546, +6% over Axum) |
| SQLite 20-row page | Laravel Rust (13,066, +10% over Axum) | Laravel Rust (13,331, +13% over Axum) |

Max run-to-run spread across all cells: 16.5% (difference between passes relative to their median); total non-2xx responses: 0