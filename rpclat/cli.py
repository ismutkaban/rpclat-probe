"""Command line entry point for the JSON-RPC latency probe."""

import argparse
import json
import sys
from pathlib import Path

from . import client, store


def read_endpoints(path):
    """Read one endpoint URL per line, skipping blanks and # comments."""
    text = Path(path).read_text(encoding="utf-8")
    endpoints = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        endpoints.append(line)
    return endpoints


def probe(endpoints, samples, timeout):
    """Sample every endpoint and return an in-memory database handle."""
    conn = store.connect(":memory:")
    for endpoint in endpoints:
        for _ in range(samples):
            latency, result = client.measure(endpoint, timeout=timeout)
            store.record_sample(conn, endpoint, client.block_number(result), latency)
    return conn


def format_table(rows):
    """Render the summary rows as a fixed-width table."""
    header = f"{'endpoint':<34}{'n':>4}{'best':>11}{'mean':>11}{'head':>12}"
    lines = [header, "-" * len(header)]
    for row in rows:
        lines.append(
            f"{row['endpoint']:<34}{row['samples']:>4}"
            f"{row['best_ms']:>9.2f}ms{row['mean_ms']:>9.2f}ms{row['head']:>12}"
        )
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="rpclat",
        description="Measure JSON-RPC latency and block freshness across endpoints.",
    )
    parser.add_argument("endpoints", help="file with one JSON-RPC URL per line")
    parser.add_argument("--samples", type=int, default=5, help="calls per endpoint (default: 5)")
    parser.add_argument("--timeout", type=float, default=5.0, help="per-call timeout in seconds")
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="print the summary as JSON instead of a table",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.samples < 1:
        print("samples must be at least 1", file=sys.stderr)
        return 2
    endpoints = read_endpoints(args.endpoints)
    if not endpoints:
        print(f"no endpoints found in {args.endpoints}", file=sys.stderr)
        return 2
    try:
        conn = probe(endpoints, args.samples, args.timeout)
    except (client.RpcError, OSError) as exc:
        print(f"probe failed: {exc}", file=sys.stderr)
        return 1
    try:
        rows = store.summary(conn)
    finally:
        conn.close()
    if args.as_json:
        print(json.dumps(rows, indent=2, sort_keys=True))
    else:
        print(format_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
