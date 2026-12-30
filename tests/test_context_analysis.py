"""Local contract fixtures. External services are stubbed. No performance claims."""
import pytest
from pydantic import ValidationError

from api_server_pkg.common import run_pipeline
from api_server_pkg.models import AnalyzeRequest
from pipeline import context_analysis as ca, gate, verifier, extractor, verification_gate


@pytest.fixture(autouse=True)
def local(monkeypatch):
    monkeypatch.setattr(gate, "_classify_finetuned", lambda _: None)
    monkeypatch.setattr(gate, "_get_client", lambda: pytest.fail("unexpected Claude call"))
    monkeypatch.setattr(ca.classifier, "_get_finetuned", lambda: None)
    monkeypatch.setattr(extractor, "_get_model", lambda: None)
    monkeypatch.setattr(verifier, "_serper_search", lambda *a: pytest.fail("unexpected search"))
    monkeypatch.setenv("SCAMGUARDIAN_CONTEXT_SEARCH", "1")
    monkeypatch.setenv("SERPER_API_KEY", "fixture")
    monkeypatch.setenv("SCAMGUARDIAN_CLAUDE_VERIFY_GATE", "1")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture")


def analyze(text, **kw):
    return run_pipeline(AnalyzeRequest(mode="context", text=text, **kw))


def test_literal_and_defaults():
    text = "  🗒️ 확인하세요.\nhttps://example.org/\n금액은 17.9%입니다.  "
    data = analyze(text)
    assert data["text"] == text
    assert [x["phase"] for x in data["phases"]] == [1, 2, 3, 4, 5]
    assert [x["text"] for x in data["targets"]] == ["🗒️ 확인하세요.", "https://example.org/", "금액은 17.9%입니다."]
    for span in data["targets"]:
        assert text[span["start"]:span["end"]] == span["text"]
    assert data["external"]["status"] == data["gate"]["claude_status"] == "not_requested"
    assert data["relation_status"] == "not_implemented" and not data["relations"]
    assert not ({"is_scam", "risk_level", "total_score", "verdict", "scam_type"} & data.keys())


@pytest.mark.parametrize("payload", [
    {"source": "/a.pdf"}, {"text": "   "}, {"text": "x" * 4001},
    {"text": "abc", "source": "abc"}, {"text": "abc", "allow_search": "true"},
    {"text": "abc", "allow_claude": 1}, {"text": "abc", "deep": True},
])
def test_contract(payload):
    with pytest.raises(ValidationError):
        AnalyzeRequest(mode="context", **payload)


def test_no_claim_keeps_rules(monkeypatch):
    monkeypatch.setattr(verification_gate, "decision", lambda _: ("NO_VERIFIABLE_CLAIM", "completed"))
    text = "CJ대한통운 배송 보류 주소를 재확인하세요. https://example.top"
    data = analyze(text, allow_search=True, skip_verification=False, allow_claude=True)
    assert data["external"]["status"] == "skipped"
    assert data["signals"]
    for s in data["signals"]:
        assert s["source"] and s["rationale"] and s["spans"]
        for span in s["spans"]:
            assert text[span["start"]:span["end"]] == span["text"]


def test_fail_open_date(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setattr(extractor, "extract", lambda *a, **kw: [
        extractor.Entity("7일 후", "날짜 또는 기간", .9, 0, 4)])
    data = analyze("7일 후의 비율", allow_claude=True, allow_search=True, skip_verification=False)
    assert data["gate"]["route"] == "UNCERTAIN"
    assert data["gate"]["claude_status"] == "not_configured"
    assert data["external"]["status"] == "no_query"
    assert data["external"]["queries"] == []
    assert data["external"]["stance"] == "not_assessed"


@pytest.mark.parametrize("status", ["failed", "insufficient", "results", "not_configured"])
def test_search_trace(monkeypatch, status):
    def lookup(*a):
        if status == "failed":
            raise TimeoutError("do not disclose")
        return {"organic": [] if status == "insufficient" else [
            {"title": "예시", "link": "https://example.org/", "snippet": "피싱 신고"}]}
    if status == "not_configured":
        monkeypatch.delenv("SERPER_API_KEY")
    else:
        monkeypatch.setattr(verifier, "_serper_search", lookup)
    monkeypatch.setattr(extractor, "extract", lambda *a, **kw: [
        extractor.Entity("example.org", "웹사이트 주소", .9, 0, 11)])
    result = analyze("example.org를 확인하세요.", allow_search=True, skip_verification=False)
    ext = result["external"]
    assert ext["status"] == status
    assert len(ext["queries"]) == 1 and "example.org" in ext["queries"][0]["query"]
    assert ext["stance"] not in {"supported", "refuted"}
    if status == "results":
        assert ext["queries"][0]["results"][0]["url"] == "https://example.org/"
        assert result["signals"][0]["queries"] == [ext["queries"][0]["query"]]
    assert "do not disclose" not in str(result)


def test_ambiguous_match_has_no_invented_offset():
    assert ca.locate("중복 중복", extractor.Entity("중복", "예", 1, 0, 0)) is None
    assert ca.locate("중복 중복", extractor.Entity("중복", "예", 1, 3, 5))["start"] == 3

def test_http_auth_capability_and_nonclaim(sqlite_init, monkeypatch):
    from fastapi.testclient import TestClient
    from api_server import app
    from platform_layer import api_keys
    from platform_layer.abuse_guard import reset_state

    reset_state()
    client = TestClient(app)
    body = {"mode": "context", "text": "안녕하세요. 반갑습니다!", "allow_claude": True}
    assert client.post("/api/analyze", json=body).status_code == 401
    monkeypatch.setenv("SCAMGUARDIAN_LLM_ENABLED", "1")
    monkeypatch.setenv("SCAMGUARDIAN_CONTEXT_SEARCH", "0")
    assert client.get("/api/context-capabilities").json() == {
        "mode": "context", "claude_enabled": True, "search_enabled": False}
    client.headers["X-API-Key"] = api_keys.issue(label="context-only")["plaintext"]
    monkeypatch.setattr(verification_gate, "decision", lambda _: ("NO_VERIFIABLE_CLAIM", "completed"))
    response = client.post("/api/analyze", json=body)
    assert response.status_code == 200
    assert response.json()["gate"]["route"] == "NO_VERIFIABLE_CLAIM"
    assert client.post("/api/analyze", json={**body, "allow_search": "false"}).status_code == 422
    assert AnalyzeRequest(text="기존 요청").mode == "legacy"


def test_partial_queries_preserved_without_false_support(monkeypatch):
    def lookup(query, *args):
        if "bad.example" in query:
            raise ConnectionError()
        return {"organic": [{"link": "https://example.org/", "snippet": "검색 후보"}]}
    monkeypatch.setattr(verifier, "_serper_search", lookup)
    entities = [extractor.Entity(domain, "웹사이트 주소", 1, 0, len(domain))
                for domain in ("bad.example", "ok.example")]
    external, checks = ca._external("test", entities, "", True, "VERIFY")
    assert external["status"] == "partial"
    assert sorted(q["status"] for q in external["queries"]) == ["failed", "results"]
    assert not checks and external["stance"] == "not_assessed"


def test_fail_open_classification_exception(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("fixture")
    monkeypatch.setattr(gate, "classify_gate", broken)
    monkeypatch.setattr(extractor, "extract", broken)
    result = analyze("CJ대한통운 주소 불일치 배송 보류")
    assert result["gate"]["source"] == "fallback"
    assert result["modules"]["gliner"] == "failed"
    assert any(s["flag"] == "courier_impersonation_pattern" for s in result["signals"])


def test_cli_json_is_machine_readable(monkeypatch, capsys):
    import json
    import sys
    import run_analysis
    monkeypatch.setattr(sys, "argv", ["run_analysis.py", "--context", "--text", "안녕하세요."])
    run_analysis.main()
    data = json.loads(capsys.readouterr().out)
    assert data["mode"] == "context" and data["external"]["status"] == "not_requested"
