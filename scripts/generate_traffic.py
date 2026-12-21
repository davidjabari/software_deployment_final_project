"""Send a mix of normal and failing requests to the to-do API.

Usage:  python scripts/generate_traffic.py            (default 200 requests)
        python scripts/generate_traffic.py 500 http://localhost:8000

Only uses the Python standard library, so no install is needed.
"""
import json
import random
import sys
import time
import urllib.error
import urllib.request

COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 200
BASE = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


created = []
stats = {}
for i in range(COUNT):
    roll = random.random()
    if roll < 0.30:
        status, body = call("POST", "/todos", {"title": f"task {i}"})
        if status == 201:
            created.append(json.loads(body)["id"])
    elif roll < 0.60:
        status, _ = call("GET", "/todos")
    elif roll < 0.75 and created:
        status, _ = call("GET", f"/todos/{random.choice(created)}")
    elif roll < 0.82 and created:
        status, _ = call("DELETE", f"/todos/{created.pop()}")
    elif roll < 0.90:
        status, _ = call("GET", f"/todos/{random.randint(10000, 99999)}")   # 404 -> warning log
    elif roll < 0.94:
        status, _ = call("POST", "/todos", {"title": ""})                  # 422 -> warning log
    elif roll < 0.97:
        status, _ = call("GET", "/simulate-error")                         # 500 -> error log
    else:
        status, _ = call("GET", "/health")
    stats[status] = stats.get(status, 0) + 1
    time.sleep(random.uniform(0.02, 0.15))

print(f"sent {COUNT} requests to {BASE}")
for code in sorted(stats):
    print(f"  HTTP {code}: {stats[code]}")
