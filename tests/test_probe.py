"""Tests for the RPC client, endpoint parsing, and SQLite summary."""

import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rpclat import client, store
from rpclat.cli import read_endpoints


class Handler(BaseHTTPRequestHandler):
    """Answers every POST with a fixed JSON-RPC result."""

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": "0x12d687"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        host, port = cls.server.server_address
        cls.url = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_build_request_shape(self):
        payload = client.build_request("eth_blockNumber", [])
        self.assertEqual(payload["jsonrpc"], "2.0")
        self.assertEqual(payload["method"], "eth_blockNumber")
        self.assertEqual(payload["params"], [])

    def test_measure_returns_latency_and_block(self):
        latency, result = client.measure(self.url)
        self.assertGreaterEqual(latency, 0.0)
        self.assertEqual(client.block_number(result), 1234567)

    def test_block_number_accepts_int(self):
        self.assertEqual(client.block_number(42), 42)


class EndpointFileTest(unittest.TestCase):
    def test_skips_comments_and_blanks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "endpoints.txt"
            path.write_text(
                "# primary\n\nhttp://a:8545\n   \nhttp://b:8545\n",
                encoding="utf-8",
            )
            self.assertEqual(read_endpoints(path), ["http://a:8545", "http://b:8545"])

    def test_comment_only_file_yields_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "endpoints.txt"
            path.write_text("# nothing here\n\n   \n", encoding="utf-8")
            self.assertEqual(read_endpoints(path), [])


class StoreTest(unittest.TestCase):
    def test_summary_aggregates_per_endpoint(self):
        conn = store.connect(":memory:")
        store.record_sample(conn, "http://a", 10, 4.0)
        store.record_sample(conn, "http://a", 12, 2.0)
        store.record_sample(conn, "http://b", 9, 7.5)
        rows = store.summary(conn)
        conn.close()
        self.assertEqual([row["endpoint"] for row in rows], ["http://a", "http://b"])
        self.assertEqual(rows[0]["samples"], 2)
        self.assertEqual(rows[0]["best_ms"], 2.0)
        self.assertEqual(rows[0]["head"], 12)
        self.assertAlmostEqual(rows[0]["mean_ms"], 3.0)

    def test_schema_survives_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.db"
            first = store.connect(path)
            store.record_sample(first, "http://a", 1, 1.5)
            first.close()
            second = store.connect(path)
            rows = store.summary(second)
            second.close()
            self.assertEqual(rows[0]["samples"], 1)
