"""Shows the site on this computer as Cloudflare does: with its headers and its "not found" page.

uv run tools/serve.py        then open http://127.0.0.1:8080
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent.parent / "public"


def headers(public: Path = PUBLIC) -> dict[str, str]:
    """The headers `_headers` gives every page."""
    first, *lines = (public / "_headers").read_text().splitlines()
    assert first == "/*", "one block, for every page"
    return dict(line.strip().split(": ", 1) for line in lines)


class Handler(SimpleHTTPRequestHandler):
    extensions_map = SimpleHTTPRequestHandler.extensions_map | {
        ".webp": "image/webp",
        ".woff2": "font/woff2",
    }

    def end_headers(self) -> None:
        for name, value in headers(Path(self.directory)).items():
            self.send_header(name, value)
        super().end_headers()

    def send_error(self, code, message=None, explain=None) -> None:
        if code != 404:
            return super().send_error(code, message, explain)
        page = (Path(self.directory) / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(page)

    def log_message(self, *_) -> None:
        pass


def server(port: int = 0) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(PUBLIC)))


if __name__ == "__main__":
    print("http://127.0.0.1:8080")
    server(8080).serve_forever()
