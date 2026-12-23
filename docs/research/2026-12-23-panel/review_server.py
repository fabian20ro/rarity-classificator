"""Loopback review. No static file directory, no model responses."""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from panel_runner import POS, ROOT, _write_json, digest

from classificator.lock_manager import acquire_output_lock


def server(cards, path, port):
    ids = {r["item"] for r in cards}
    if not 0 < len(ids) == len(cards) <= 100 or any(
        set(c) != {"item", "word", "valid_pos"} for c in cards
    ):
        raise ValueError("Expected blind cards")
    visible = [
        dict(c, valid_pos=", ".join(POS[k] for k in c["valid_pos"].split("|")))
        for c in cards
    ]

    def state():
        saved = (
            json.loads(path.read_text())
            if path.exists()
            else dict(pack=digest(cards), answers={})
        )
        if saved["pack"] != digest(cards) or not saved["answers"].keys() <= ids:
            raise ValueError("Different review")
        return saved

    state()

    class Handler(BaseHTTPRequestHandler):
        def send(self, data, kind="application/json"):
            self.send_response(200)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(data.encode())

        def trusted(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if not self.trusted():
                return self.send_error(403)
            if self.path == "/":
                return self.send((ROOT / "review.html").read_text(), "text/html")
            if self.path == "/state":
                return self.send(json.dumps(dict(**state(), cards=visible)))
            self.send_error(404)

        def do_POST(self):
            if (
                not self.trusted()
                or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or self.path != "/answer"
                or self.headers.get("Content-Type") != "application/json"
            ):
                return self.send_error(403)
            try:
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 512:
                    raise ValueError
                r = json.loads(self.rfile.read(size))
                key, value = r["item"], r["value"]
                if key not in ids or not (
                    value == "?" or type(value) is int and 1 <= value <= 5
                ):
                    raise ValueError
            except (TypeError, KeyError, ValueError):
                return self.send_error(400)
            with acquire_output_lock(path):
                saved = state()
                if saved["pack"] != r.get("pack") or saved["answers"].get(key) != r.get(
                    "previous"
                ):
                    return self.send_error(409)
                saved["answers"][key] = value
                _write_json(path, saved)
            self.send("{}")

    return HTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    with server(
        json.loads((folder / "cards.json").read_text()), folder / "answers.json", 8765
    ) as http:
        print("http://127.0.0.1:8765/", flush=True)
        http.serve_forever()
