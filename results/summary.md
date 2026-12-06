## Throughput (req/s, median of rounds; higher is better)

| Framework | Plaintext | JSON | PG single row | PG 20-row page | SQLite single row | SQLite 20-row page |
|---|---:|---:|---:|---:|---:|---:|
| Laravel Rust | 211,215 | 210,660 | **92,075** | **56,084** | **122,237** | **13,066** |
| Axum | **214,349** | 213,162 | 51,811 | 40,675 | 112,060 | 11,833 |
| Actix Web | 202,434 | 205,459 | 49,114 | 36,854 | 88,090 | 11,224 |
| Rocket | 201,168 | 202,266 | 50,508 | 36,752 | 101,913 | 11,617 |
| Loco | 182,784 | **214,278** | 50,073 | 29,856 | 24,889 | 8,402 |
| Axum (tuned pool)* | 215,345 | 212,461 | 67,662 | 44,396 | 125,302 | 11,946 |

## p99 latency (ms, lower is better)

| Framework | Plaintext | JSON | PG single row | PG 20-row page | SQLite single row | SQLite 20-row page |
|---|---:|---:|---:|---:|---:|---:|
| Laravel Rust | 0.75 | 0.78 | 1.09 | 2.09 | 1.21 | 11.36 |
| Axum | 0.63 | 0.71 | 1.45 | 1.99 | 1.11 | 9.69 |
| Actix Web | 0.50 | 0.55 | 1.58 | 2.33 | 1.07 | 8.71 |
| Rocket | 0.66 | 0.64 | 1.49 | 2.21 | 1.29 | 8.59 |
| Loco | 1.42 | 0.86 | 1.56 | 5.44 | 4.73 | 11.94 |
| Axum (tuned pool)* | 0.78 | 0.75 | 1.21 | 2.12 | 1.09 | 11.53 |

## Peak memory under load (MB RSS) and CPU efficiency (req/s per core)

| Framework | idle RSS | peak RSS PG list | peak RSS SQLite list | req/s per core (PG single) | startup ms |
|---|---:|---:|---:|---:|---:|
| Laravel Rust | 21 | 61 | 104 | 18,439 | 74 |
| Axum | 8 | 14 | 54 | 15,846 | 52 |
| Actix Web | 14 | 19 | 56 | 11,796 | 48 |
| Rocket | 9 | 16 | 56 | 13,476 | 73 |
| Loco | 14 | 22 | 82 | 13,167 | 58 |
| Axum (tuned pool)* | 8 | 14 | 54 | 18,801 | 75 |

## Overall score (geometric mean of throughput vs. best, all 6 tests; tuned variant excluded from 'best')

| Rank | Framework | Overall score | DB-only score |
|---:|---|---:|---:|
| 1 | Laravel Rust | 99.5 | 100.0 |
| 2 | Axum (tuned pool)* | 90.3 | 85.9 |
| 3 | Axum | 83.4 | 76.3 |
| 4 | Rocket | 78.6 | 71.8 |
| 5 | Actix Web | 76.2 | 68.3 |
| 6 | Loco | 56.4 | 44.1 |

\* Axum (tuned pool) = the same Axum app with sqlx `test_before_acquire(false)`, the pool setting Laravel Rust uses by default. Shown for reference, not ranked against the defaults.

Max run-to-run spread across all cells: 0.0%; total non-2xx responses: 0