"""
Replay queued transactions through the API, as if they were happening live.

Run from the project root while the API is running:
    python scripts/replay.py --customer 1 --count 20
    python scripts/replay.py --customer 1 --count 20 --api https://your-api.onrender.com
"""

import argparse
import json
import time
import urllib.error
import urllib.request


def post(url):
    request = urllib.request.Request(url, method="POST")
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--customer", type=int, required=True)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--delay", type=float, default=0.3, help="seconds between transactions")
    parser.add_argument("--api", default="http://localhost:8000")
    args = parser.parse_args()

    print(f"{'time':<20} {'amount':>9}  {'category':<15} {'score':>6}  {'tier':<7} label  reasons")
    for _ in range(args.count):
        try:
            t = post(f"{args.api}/demo/customers/{args.customer}/next")
        except urllib.error.HTTPError as error:
            print(f"Stopped: {error.code} {error.read().decode()}")
            break

        label = "FRAUD" if t["dataset_label"] == 1 else "-"
        reasons = "; ".join(r["text"] for r in (t["reasons"] or []))
        print(
            f"{str(t['trans_time']):<20} {t['amt']:>9.2f}  {t['category']:<15} "
            f"{t['score']:>6.3f}  {t['tier']:<7} {label:<6} {reasons}"
        )
        time.sleep(args.delay)


if __name__ == "__main__":
    main()