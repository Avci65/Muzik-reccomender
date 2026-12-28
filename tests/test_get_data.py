"""The whole download path of scripts/get_data.py against a small local server; no real data is downloaded."""

import hashlib
import io
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from scripts import get_data as g


@pytest.fixture()
def server(monkeypatch):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for name in g.LFM_PARTS:
            z.writestr(name, name * 50)
        z.writestr("LFM-BeyMS/creation/events.tsv", "not needed")
    content = {"/zip": archive.getvalue(), "/tsv": bytes(range(256)) * 40}
    asked = []

    class Handler(BaseHTTPRequestHandler):
        def answer(self, body: bool) -> None:
            data, start = content[self.path], int((self.headers.get("Range") or "bytes=0-")[6:-1])
            asked.append((self.command, self.path, start))
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(data) - start))
            self.end_headers()
            if body:
                self.wfile.write(data[start:])

        def do_GET(self) -> None:
            self.answer(True)

        def do_HEAD(self) -> None:
            self.answer(False)

        def log_message(self, *_) -> None:
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_port}"

    def row(path: str, key: str):
        return path, base + key, len(content[key]), "md5:" + hashlib.md5(content[key]).hexdigest()

    monkeypatch.setattr(g, "FILES", {"lfm_beyms": [row("downloads/LFM-BeyMS.zip", "/zip")], "music4all_onion": [row("music4all_onion/a.tsv.bz2", "/tsv")]})
    yield content, asked
    httpd.shutdown()
    httpd.server_close()


def test_download_unpack_and_skip(server, tmp_path: Path) -> None:
    content, asked = server
    assert g.main(["--out", str(tmp_path)]) == 0
    assert (tmp_path / "music4all_onion/a.tsv.bz2").read_bytes() == content["/tsv"]
    for name, places in g.LFM_PARTS.items():
        for place in places:
            assert (tmp_path / place).read_text() == name * 50
    assert not list(tmp_path.rglob("events.tsv")) and not list(tmp_path.rglob("*.part"))
    asked.clear()
    assert g.main(["--out", str(tmp_path)]) == 0
    assert asked == []


def test_a_stopped_download_continues(server, tmp_path: Path) -> None:
    content, asked = server
    part = tmp_path / "music4all_onion/a.tsv.bz2.part"
    part.parent.mkdir()
    part.write_bytes(content["/tsv"][:1000])
    g.main(["--out", str(tmp_path), "--only", "music4all_onion"])
    assert asked == [("GET", "/tsv", 1000)]
    assert (tmp_path / "music4all_onion/a.tsv.bz2").read_bytes() == content["/tsv"]


def test_a_wrong_file_is_not_kept(server, tmp_path: Path) -> None:
    content, _ = server
    content["/tsv"] = b"x" * len(content["/tsv"])
    with pytest.raises(SystemExit, match="checksum"):
        g.main(["--out", str(tmp_path), "--only", "music4all_onion"])
    assert not [p for p in tmp_path.rglob("*") if p.is_file()]


def test_check_downloads_nothing(server, tmp_path: Path) -> None:
    _, asked = server
    assert g.main(["--out", str(tmp_path), "--check"]) == 0
    assert {a[0] for a in asked} == {"HEAD"} and not list(tmp_path.iterdir())
