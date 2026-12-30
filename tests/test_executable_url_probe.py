from __future__ import annotations

import pytest

from api_server_pkg import common


class _FakeResp:
    def __init__(self, headers: dict, status_code: int = 200):
        self.headers = headers
        self.status_code = status_code

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch_head(monkeypatch, headers, status_code=200, fail=False):
    def fake_head(url, **kw):
        if fail:
            raise RuntimeError("HEAD 실패")
        return _FakeResp(headers, status_code)
    monkeypatch.setattr("requests.head", fake_head)
    monkeypatch.setattr("requests.get", lambda url, **kw: _FakeResp(headers, status_code))


def test_plain_html_page_not_executable(monkeypatch):
    _patch_head(monkeypatch, {"Content-Type": "text/html; charset=utf-8"})
    assert common.probe_executable_url("https://news.example/article/1") is False


def test_generic_octet_stream_alone_is_not_executable(monkeypatch):
    # octet-stream 단독은 오탐 위험 → False (실행파일 파일명/타입 없으면 URL 로 유지)
    _patch_head(monkeypatch, {"Content-Type": "application/octet-stream"})
    assert common.probe_executable_url("https://host.example/download/blob") is False


def test_extension_url_shortcircuits(monkeypatch):
    # 확장자가 이미 .exe 면 네트워크 probe 없이 True (head 호출 시 실패해도 무관)
    _patch_head(monkeypatch, {}, fail=True)
    assert common.probe_executable_url("https://evil.example/app.exe") is True


def test_non_url_is_false(monkeypatch):
    _patch_head(monkeypatch, {}, fail=True)
    assert common.probe_executable_url("그냥 텍스트 메시지") is False


def test_network_failure_is_false(monkeypatch):
    _patch_head(monkeypatch, {}, fail=True)
    assert common.probe_executable_url("https://unreachable.example/download/t") is False


@pytest.mark.parametrize("headers", [
    {"Content-Type": "application/vnd.android.package-archive; charset=binary"},
    {"Content-Disposition": "attachment; filename*=UTF-8''example%2EApK"},
])
def test_unsupported_response_rejected(monkeypatch, headers):
    _patch_head(monkeypatch, headers)
    with pytest.raises(common.UnsupportedPackage):
        common.probe_executable_url("https://example.org/download")


@pytest.fixture
def client(sqlite_init):
    from fastapi.testclient import TestClient
    from api_server import app
    from platform_layer import api_keys

    client = TestClient(app)
    client.headers["X-API-Key"] = api_keys.issue(label="format-check")["plaintext"]
    return client


def test_no_package_routes(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/analyze" in paths
    assert not any("apk" in path or "androzoo" in path for path in paths)
    assert client.post("/api/analyze-apk").status_code == 404


@pytest.mark.parametrize("url", [
    "https://example.org/download/FILE.APK?file=1",
    "https://example.org/download/app%2Eapk#file",
    "https://example.org/api/apk-dummy/unavailable",
])
def test_refuse_before_download(client, monkeypatch, url):
    _patch_head(monkeypatch, {}, fail=True)
    assert client.post("/api/analyze", json={"source": url}).status_code == 415


@pytest.mark.parametrize("endpoint", [
    "analyze-upload", "analyze-stream", "transcribe-upload", "live-analyze", "live-pcm-chunk",
])
def test_upload_rejection_before_processing(client, endpoint):
    from io import BytesIO
    from zipfile import ZipFile

    marker = BytesIO()
    with ZipFile(marker, "w") as z:
        z.writestr("AndroidManifest.xml", b"")
    for upload in [
        ("example.APK", b"", "application/octet-stream"),
        ("file.bin", b"", "application/vnd.android.package-archive"),
        ("renamed.mp4", marker.getvalue(), "video/mp4"),
    ]:
        response = client.post("/api/" + endpoint, files={"file": upload})
        assert response.status_code == 415, response.status_code


def test_stream_position_preserved():
    from io import BytesIO
    from pipeline.unsupported import reject_package_file

    media = BytesIO(b"RIFF")
    reject_package_file(media)
    assert media.read() == b"RIFF"


def test_text_mention_is_not_an_upload():
    from pipeline.unsupported import is_package_source

    assert not is_package_source("문자에 적힌 파일 이름은 example.apk")
    assert is_package_source("https://example.org/a%20b.apk")
    assert is_package_source("example.apk")
