"""Driver simulator: moves one order forward to DELIVERED over HTTP (TRK-21 to TRK-24).

Usage (with the app running):
    python -m scripts.simulate_driver ORDER_ID [--delay SECONDS] [--base-url URL]

It only talks to the API, never to the database, so it goes through the same rules as any
other status tool.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable

from src.models import OrderStatus
from src.tracking.status_flow import next_status

# (method, path, JSON body or None) -> (HTTP status code, parsed JSON response)
Send = Callable[[str, str, dict | None], tuple[int, dict]]
Sleep = Callable[[float], None]


def http_sender(base_url: str) -> Send:
    """A Send that calls the API at base_url with urllib (standard library only)."""

    def send(method: str, path: str, body: dict | None) -> tuple[int, dict]:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            base_url + path, data=data, method=method, headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:  # 4xx / 5xx: the body still holds our error JSON
            return error.code, json.load(error)

    return send


def run(order_id: int, delay: float, send: Send, sleep: Sleep) -> int:
    """Advance the order one step at a time until DELIVERED. Returns the exit code."""
    code, body = send("GET", f"/orders/{order_id}/tracking", None)
    if code != 200:
        return report_error(body)
    status = OrderStatus(body["status"])
    if next_status(status) is None:
        print(f"Order {order_id} is already {status}: nothing to advance.")
        return 0
    print(f"Order {order_id}: {status}, ETA {body['estimated_arrival_at']}")

    # next_status() only ever steps forward, so CANCELLED is never sent (TRK-24).
    while (target := next_status(status)) is not None:
        sleep(delay)
        code, body = send("PATCH", f"/orders/{order_id}/status", {"status": target.value})
        if code != 200:
            return report_error(body)
        status = OrderStatus(body["status"])
        print(f"Order {order_id}: {status}, ETA {body['estimated_arrival_at'] or 'none'}")
    return 0


def report_error(body: dict) -> int:
    error = body["error"]
    print(f"Error {error['code']}: {error['message']}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Move one order forward to DELIVERED.")
    parser.add_argument("order_id", type=int)
    parser.add_argument(
        "--delay", type=float, default=2.0, help="seconds to wait before each step (default 2)"
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args(argv)
    if args.delay < 0:
        parser.error("--delay must be 0 or more")

    try:
        return run(args.order_id, args.delay, http_sender(args.base_url.rstrip("/")), time.sleep)
    except urllib.error.URLError as error:  # API not reachable (tasks.md A5)
        print(f"Error: cannot reach the API at {args.base_url}: {error.reason}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
