"""Serve exactly the public directory and optionally use an installed Chromium."""
import os
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
EVIDENCE = DOCS / "evidence"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, _msg, *_args):
        pass

@contextmanager
def serve():
    handler = partial(Quiet, directory=DOCS)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()

def launch(playwright, name="chromium"):
    executable = os.getenv("SITEUX_CHROMIUM_PATH")
    options = {"executable_path": executable} if executable and name == "chromium" else {}
    return getattr(playwright, name).launch(**options)

def open_store(page, root, variant):
    response = page.goto(root + "/store.html?v=" + variant, wait_until="load")
    assert response.status == 200
    page.locator("article.product").first.wait_for()
