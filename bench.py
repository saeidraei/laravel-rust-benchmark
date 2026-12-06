#!/usr/bin/env python3
"""Benchmark harness: starts each app per DB, runs oha per endpoint, samples server CPU/RSS.
Usage: python3 bench.py [rounds] [apps...]"""
import json, os, random, signal, subprocess, sys, threading, time, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OHA = os.environ.get("OHA", "oha")
PORTS = {"laravel": 8001, "axum": 8002, "actix": 8003, "rocket": 8004, "loco": 8005, "axum-tuned": 8006}
DBS = {
    "postgres": "postgres://postgres@127.0.0.1:5432/bench",
    "sqlite": f"sqlite://{ROOT}/db/bench.sqlite?mode=ro",
}
CONC = int(os.environ.get("CONC", 64))
WARM, DUR = int(os.environ.get("WARM", 5)), int(os.environ.get("DUR", 15))
COOL = int(os.environ.get("COOL", 2))  # idle seconds after each measured test (thermal recovery)
# (name, url path or regex, regex?)  plaintext/json are DB independent -> only run in postgres pass
ENDPOINTS = [
    ("plaintext", "/plaintext", False, False),
    ("json", "/json", False, False),
    ("db_single", r"/db/post/[1-9][0-9]{0,3}", True, True),
    ("db_list", r"/db/posts[?]page=[1-9][0-9]?", True, True),
]
OUT = os.environ.get("OUT", os.path.join(ROOT, "results", "raw.jsonl"))


def descendants(pid):
    out = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split()
    res = [pid]
    for c in out:
        res += descendants(int(c))
    return res


def sample(pid):
    """return (rss_mb, cpu_pct) summed over process tree"""
    pids = descendants(pid)
    out = subprocess.run(["ps", "-o", "rss=,%cpu=", "-p", ",".join(map(str, pids))], capture_output=True, text=True).stdout
    rss = cpu = 0.0
    for line in out.strip().splitlines():
        r, c = line.split()
        rss += float(r) / 1024
        cpu += float(c)
    return rss, cpu


def wait_ready(port, timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/plaintext", timeout=1) as r:
                if r.status == 200:
                    return time.time() - t0
        except Exception:
            time.sleep(0.02)
    raise RuntimeError(f"port {port} not ready")


def oha(url, regex, dur):
    cmd = [OHA, "-z", f"{dur}s", "-c", str(CONC), "--no-tui", "--output-format", "json"]
    if regex:
        cmd.append("--rand-regex-url")
    cmd.append(url)
    p = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(p.stdout)


def run_app(app, db, rnd):
    port = PORTS[app]
    env = dict(os.environ, PORT=str(port), DATABASE_URL=DBS[db])
    log = open(os.path.join(ROOT, "results", f"{app}-{db}.log"), "a")
    proc = subprocess.Popen(["bash", os.path.join(ROOT, "apps", app, "run.sh")], env=env,
                            stdout=log, stderr=log, start_new_session=True)
    try:
        startup = wait_ready(port)
        time.sleep(1)
        idle_rss, _ = sample(proc.pid)
        for name, path, regex, needs_db in ENDPOINTS:
            if not needs_db and db != "postgres":
                continue
            host = rf"http://127[.]0[.]0[.]1:{port}" if regex else f"http://127.0.0.1:{port}"
            url = host + path
            oha(url, regex, WARM)  # warmup
            samples, stop = [], threading.Event()

            def sampler():
                while not stop.is_set():
                    samples.append(sample(proc.pid))
                    time.sleep(0.5)

            th = threading.Thread(target=sampler); th.start()
            d = oha(url, regex, DUR)
            stop.set(); th.join()
            codes = d.get("statusCodeDistribution", {})
            total = sum(codes.values())
            ok = sum(v for k, v in codes.items() if k.startswith("2"))
            lp = d["latencyPercentiles"]
            cpus = [c for _, c in samples[1:-1]] or [0]
            row = dict(app=app, db=db, endpoint=name, round=rnd, conc=CONC,
                       rps=d["summary"]["requestsPerSec"] * (ok / total if total else 0),
                       p50_ms=(lp["p50"] or 0) * 1000, p99_ms=(lp["p99"] or 0) * 1000,
                       non2xx=total - ok, errors=sum(d.get("errorDistribution", {}).values()),
                       peak_rss_mb=max(r for r, _ in samples), avg_cpu_pct=sum(cpus) / len(cpus),
                       idle_rss_mb=idle_rss, startup_s=startup)
            print(json.dumps(row), flush=True)
            with open(OUT, "a") as f:
                f.write(json.dumps(row) + "\n")
            time.sleep(COOL)
    finally:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
        time.sleep(2)


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    apps = sys.argv[2:] or list(PORTS)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    random.seed(7)
    for rnd in range(1, rounds + 1):
        order = apps[:]
        if not os.environ.get("FIXED_ORDER"):  # FIXED_ORDER=1 runs apps exactly in the order given on the command line
            random.shuffle(order)
        for app in order:
            for db in ("postgres", "sqlite"):
                run_app(app, db, rnd)


if __name__ == "__main__":
    main()
