"""Loopback-only test using synthetic cards."""

import subprocess
import tempfile
import threading
from pathlib import Path

from review_server import server

with tempfile.TemporaryDirectory() as d:
    cards = [
        dict(item="aa", word="specimen", valid_pos="N"),
        dict(item="bb", word="testare", valid_pos="N"),
    ]
    with server(cards, Path(d) / "answers.json", 0) as http:
        threading.Thread(target=http.serve_forever, daemon=True).start()
        subprocess.run(
            [
                "node",
                str(Path(__file__).with_name("browser.cjs")),
                f"http://127.0.0.1:{http.server_port}/",
            ],
            check=True,
        )
        http.shutdown()
