#!/usr/bin/env python3
"""Aggregate raw.jsonl -> medians across rounds, CSV + markdown tables + scores."""
import json, os, statistics as st, csv, math
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
# Each results file is one pass (the forward pass and the reverse-order pass); a row's "round" is made unique per file.
FILES = [f for f in ("raw.jsonl", "raw_reverse.jsonl") if os.path.exists(os.path.join(ROOT, f))]
rows = []
for i, fn in enumerate(FILES):
    for l in open(os.path.join(ROOT, fn)):
        r = json.loads(l)
        r["round"] = f"{fn}:{r['round']}"
        rows.append(r)
APPS = ["laravel", "axum", "actix", "rocket", "loco", "axum-tuned"]
LABEL = {"laravel": "Laravel Rust", "axum": "Axum", "actix": "Actix Web", "rocket": "Rocket",
         "loco": "Loco", "axum-tuned": "Axum (tuned pool)*"}
TESTS = [("postgres", "plaintext"), ("postgres", "json"), ("postgres", "db_single"), ("postgres", "db_list"),
         ("sqlite", "db_single"), ("sqlite", "db_list")]
TNAME = {("postgres", "plaintext"): "Plaintext", ("postgres", "json"): "JSON",
         ("postgres", "db_single"): "PG single row", ("postgres", "db_list"): "PG 20-row page",
         ("sqlite", "db_single"): "SQLite single row", ("sqlite", "db_list"): "SQLite 20-row page"}

g = defaultdict(list)
for r in rows:
    g[(r["app"], r["db"], r["endpoint"])].append(r)

agg = {}
with open(os.path.join(ROOT, "summary.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["framework", "db", "endpoint", "rounds", "rps_median", "rps_min", "rps_max", "rps_spread_pct",
                "p50_ms", "p99_ms", "peak_rss_mb", "avg_cpu_pct", "rps_per_cpu_core", "non2xx", "idle_rss_mb", "startup_ms"])
    for app in APPS:
        for db, ep in TESTS:
            rs = g.get((app, db, ep))
            if not rs:
                continue
            rps = [x["rps"] for x in rs]
            m = st.median(rps)
            cpu = st.median(x["avg_cpu_pct"] for x in rs)
            a = dict(rps=m, spread=(max(rps) - min(rps)) / m * 100, p50=st.median(x["p50_ms"] for x in rs),
                     p99=st.median(x["p99_ms"] for x in rs), rss=st.median(x["peak_rss_mb"] for x in rs), cpu=cpu,
                     eff=m / (cpu / 100) if cpu else 0, non2xx=sum(x["non2xx"] for x in rs),
                     idle=st.median(x["idle_rss_mb"] for x in rs), startup=st.median(x["startup_s"] for x in rs) * 1000)
            agg[(app, db, ep)] = a
            w.writerow([LABEL[app], db, ep, len(rs), round(m), round(min(rps)), round(max(rps)), round(a["spread"], 1),
                        round(a["p50"], 3), round(a["p99"], 3), round(a["rss"], 1), round(cpu), round(a["eff"]),
                        a["non2xx"], round(a["idle"], 1), round(a["startup"])])

out = [f"Passes combined: {', '.join(FILES)} (values are the median of passes; with two passes, the mean)\n"]
out.append("## Throughput (req/s, median of rounds; higher is better)\n")
out.append("| Framework | " + " | ".join(TNAME[t] for t in TESTS) + " |")
out.append("|---|" + "---:|" * len(TESTS))
for app in APPS:
    cells = []
    for db, ep in TESTS:
        best = max(agg[(a, db, ep)]["rps"] for a in APPS if a != "axum-tuned" and (a, db, ep) in agg)
        v = agg.get((app, db, ep))
        cells.append(("**%s**" if v and v["rps"] == best else "%s") % (f"{v['rps']:,.0f}" if v else "n/a"))
    out.append(f"| {LABEL[app]} | " + " | ".join(cells) + " |")

out.append("\n## p99 latency (ms, lower is better)\n")
out.append("| Framework | " + " | ".join(TNAME[t] for t in TESTS) + " |")
out.append("|---|" + "---:|" * len(TESTS))
for app in APPS:
    out.append(f"| {LABEL[app]} | " + " | ".join(f"{agg[(app,d,e)]['p99']:.2f}" if (app, d, e) in agg else "n/a" for d, e in TESTS) + " |")

out.append("\n## Peak memory under load (MB RSS) and CPU efficiency (req/s per core)\n")
out.append("| Framework | idle RSS | peak RSS PG list | peak RSS SQLite list | req/s per core (PG single) | startup ms |")
out.append("|---|---:|---:|---:|---:|---:|")
for app in APPS:
    a1, a2, a3 = agg.get((app, "postgres", "db_list")), agg.get((app, "sqlite", "db_list")), agg.get((app, "postgres", "db_single"))
    out.append(f"| {LABEL[app]} | {a1['idle']:.0f} | {a1['rss']:.0f} | {a2['rss']:.0f} | {a3['eff']:,.0f} | {a1['startup']:.0f} |")

# score: geometric mean of throughput relative to best (excluding tuned variant)
out.append("\n## Overall score (geometric mean of throughput vs. best, all 6 tests; tuned variant excluded from 'best')\n")
scores = {}
for app in APPS:
    rel = []
    for db, ep in TESTS:
        best = max(agg[(a, db, ep)]["rps"] for a in APPS if a != "axum-tuned")
        rel.append(agg[(app, db, ep)]["rps"] / best)
    scores[app] = math.exp(sum(map(math.log, rel)) / len(rel)) * 100
    dbrel = [agg[(app, d, e)]["rps"] / max(agg[(a, d, e)]["rps"] for a in APPS if a != "axum-tuned") for d, e in TESTS[2:]]
    scores[app + "_db"] = math.exp(sum(map(math.log, dbrel)) / len(dbrel)) * 100
out.append("| Rank | Framework | Overall score | DB-only score |")
out.append("|---:|---|---:|---:|")
for i, app in enumerate(sorted(APPS, key=lambda a: -scores[a]), 1):
    out.append(f"| {i} | {LABEL[app]} | {scores[app]:.1f} | {scores[app+'_db']:.1f} |")
out.append("\n\\* Axum (tuned pool) = the same Axum app with sqlx `test_before_acquire(false)`, the pool setting Laravel Rust uses by default. Shown for reference, not ranked against the defaults.")
# per-pass leader for each test (five real frameworks)
out.append("\n## Leader of each test, per pass\n")
out.append("| Test | " + " | ".join(FILES) + " |")
out.append("|---|" + "---|" * len(FILES))
for db, ep in TESTS:
    cells = []
    for fn in FILES:
        cand = [(r["rps"], r["app"]) for r in rows if r["round"].startswith(fn) and r["db"] == db and r["endpoint"] == ep and r["app"] != "axum-tuned"]
        cand.sort(reverse=True)
        cells.append(f"{LABEL[cand[0][1]]} ({cand[0][0]:,.0f}, +{(cand[0][0]/cand[1][0]-1)*100:.0f}% over {LABEL[cand[1][1]]})")
    out.append(f"| {TNAME[(db, ep)]} | " + " | ".join(cells) + " |")
out.append(f"\nMax run-to-run spread across all cells: {max(a['spread'] for a in agg.values()):.1f}% (difference between passes relative to their median); total non-2xx responses: {sum(a['non2xx'] for a in agg.values())}")
md = "\n".join(out)
open(os.path.join(ROOT, "summary.md"), "w").write(md)
json.dump({f"{k[0]}|{k[1]}|{k[2]}": v for k, v in agg.items()}, open(os.path.join(ROOT, "agg.json"), "w"), indent=1)
print(md)
