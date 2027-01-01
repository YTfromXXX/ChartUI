#!/usr/bin/env python3
"""Builds console_single.html: the whole console (HTML, CSS, script and data) in ONE file that opens by double-click or from file:// in any browser, with no server and no network.

  python gui/build_single.py

The page keeps a strict Content-Security-Policy: the one inline script and the one inline style are pinned by SHA-256 hashes, nothing is loaded from outside, and the page makes no requests.
Rebuild after editing index.html, style.css, console.js, console_model.js or demo_data.js."""
import base64
import hashlib
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent


def _strip_exports(src):
    return re.sub(r"^export ", "", src, flags=re.M)


def _strip_imports(src):
    return re.sub(r"^import .*?;\s*$", "", src, flags=re.M)


def _hash(text):
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode()


def build():
    html = (HERE / "index.html").read_text(encoding="utf-8")
    css = (HERE / "style.css").read_text(encoding="utf-8")
    data = _strip_exports((HERE / "demo_data.js").read_text(encoding="utf-8"))
    model = _strip_exports((HERE / "console_model.js").read_text(encoding="utf-8"))
    app = _strip_imports((HERE / "console.js").read_text(encoding="utf-8"))
    script = "(function () {\n" + data + "\n" + model + "\n" + app + "\n})();\n"
    if re.search(r"^\s*import\s|^\s*export\s", script, flags=re.M):
        raise ValueError("an import or export is left in the bundle")
    csp = "default-src 'none'; script-src '%s'; style-src '%s'; img-src data:; base-uri 'none'; form-action 'none'" % (_hash(script), _hash(css))
    html = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '<meta http-equiv="Content-Security-Policy" content="%s">' % csp, html, count=1)
    html = html.replace('<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>", 1)
    html = html.replace('<script type="module" src="console.js"></script>', "<script>" + script + "</script>", 1)
    if 'src="console.js"' in html or 'href="style.css"' in html:
        raise ValueError("an external reference is left in the single file")
    return html


if __name__ == "__main__":
    (HERE / "console_single.html").write_text(build(), encoding="utf-8")
    print("wrote console_single.html")
