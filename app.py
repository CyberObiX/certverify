"""Web UI for CertVerify (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8012
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. The
issuer and certificate registries are fictional DEMO data — this tool
does not query any real institution's records, and a "verified"
result here is a demo only. Real verification must come from the
issuing institution itself.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import INSTITUTIONS_BY_CODE, verify_certificate

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>CertVerify — certificate checker</title>
<style>
body {{ font-family: sans-serif; max-width: 720px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input[type=text] {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
.score {{ font-size: 1.4em; font-weight: bold; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
</style></head>
<body>
<h1>CertVerify</h1>
<p>Check a certificate number against its documented shape, a DEMO
issuer registry and a DEMO certificate registry, with consistency
checks on the holder, the institution and the year. Everything runs
on this computer — nothing you enter leaves it.</p>
<p class="demo"><b>DEMO DATA:</b> every institution and certificate in
the registries below is fictional, for demonstration only. This tool
does <b>not</b> query any real institution's records, and a
"verified" result here is a demo only. Real verification must come
from the issuing institution itself.</p>
<form method="post" action="/">
  <label>Certificate number (required)
    <input type="text" name="number" value="{number}"></label>
  <p><small>Shape: CC-YYYY-SSSSSS — 2-letter institution code,
  4-digit year, 6-digit serial, e.g. CI-2023-001234. Try the demo
  number CI-2023-001234, holder Adaeze Okafor, institution Central
  Institute of Technology, year 2023.</small></p>
  <label>Issuing institution
    <input type="text" name="institution" value="{institution}"></label>
  <label>Holder name
    <input type="text" name="holder" value="{holder}"></label>
  <label>Year issued
    <input type="text" name="year" value="{year}"></label>
  <button type="submit">Verify this certificate</button>
</form>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<p class="score">Trust score: {score}/100 — {verdict}</p>
{entry}
<ul>{findings}</ul>
<h2>What to do</h2>
<ul>{advice}</ul>
"""

ENTRY_HTML = """<p><b>DEMO registry match (fictional data):</b> certificate
{number} was issued to {holder} by {institution} in {year}, grade
{grade}.</p>
"""


def _render_result(report) -> str:
    entry = ""
    if report.registry_entry is not None:
        e = report.registry_entry
        entry = ENTRY_HTML.format(
            number=html.escape(e.number),
            holder=html.escape(e.holder),
            institution=html.escape(
                INSTITUTIONS_BY_CODE[e.institution_code].name),
            year=e.year,
            grade=html.escape(e.grade),
        )
    findings = "".join(
        f"<li><b>[{f.points:+d} pts] {html.escape(f.check)}</b> — "
        f"{html.escape(f.detail)}</li>"
        for f in report.findings
    )
    advice = "".join(f"<li>{html.escape(a)}</li>" for a in report.advice)
    return RESULT_HTML.format(
        score=report.score,
        verdict=html.escape(report.verdict),
        entry=entry,
        findings=findings,
        advice=advice,
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, number="", institution="", holder="", year="",
              result="") -> str:
        return FORM_HTML.format(
            number=html.escape(number),
            institution=html.escape(institution),
            holder=html.escape(holder),
            year=html.escape(year),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._send(self._page())

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        report = verify_certificate(
            number=get("number") or None,
            institution=get("institution") or None,
            holder=get("holder") or None,
            year=get("year") or None,
        )
        self._send(self._page(
            number=get("number"),
            institution=get("institution"),
            holder=get("holder"),
            year=get("year"),
            result=_render_result(report),
        ))


def main() -> None:
    parser = argparse.ArgumentParser(description="CertVerify web UI")
    parser.add_argument("--port", type=int, default=8012)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
