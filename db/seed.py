#!/usr/bin/env python3
"""Deterministic seed: 10,000 posts (same data for Postgres and SQLite). Prints SQL to stdout."""
import random
random.seed(42)
words = "lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua".split()
print("BEGIN;")
for i in range(1, 10001):
    t = " ".join(random.choice(words) for _ in range(6)).title()
    b = " ".join(random.choice(words) for _ in range(40))
    print(f"INSERT INTO posts VALUES ({i},{random.randint(1,100)},'{t}','{b}',{random.randint(0,100000)},'2026-{random.randint(1,11):02d}-{random.randint(1,28):02d}T12:00:00Z');")
print("COMMIT;")
