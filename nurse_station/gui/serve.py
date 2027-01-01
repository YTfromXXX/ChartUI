#!/usr/bin/env python3
"""A tiny local preview server for the console: loopback only, no caching, so a browser refresh shows every edit to index.html, style.css or console.js.

  python gui/serve.py              http://127.0.0.1:8300/
  python gui/serve.py --port 9000

It refuses any address that is not loopback (it is a design aid, never a public server). Standard library only; it serves only the files in this folder."""
import functools
import http.server
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
LOOPBACK = ("127.0.0.1", "localhost", "::1")
ALLOWED = {".html", ".js", ".css", ".json", ".svg", ".md"}


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self):
        p = self.path.split("?", 1)[0]
        if p != "/" and pathlib.PurePosixPath(p).suffix not in ALLOWED:
            self.send_error(404)
            return
        super().do_GET()

    def do_POST(self):
        self.send_error(405)

    def log_message(self, fmt, *args):
        pass


def make_server(port=8300, host="127.0.0.1", directory=HERE):
    if host not in LOOPBACK:
        raise ValueError("loopback only: use 127.0.0.1")
    return http.server.ThreadingHTTPServer((host, port), functools.partial(Handler, directory=str(directory)))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    port = int(argv[argv.index("--port") + 1]) if "--port" in argv else 8300
    srv = make_server(port)
    print("Preview: http://127.0.0.1:%d/   (Ctrl+C to stop; refresh the browser to see your edits)" % port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
