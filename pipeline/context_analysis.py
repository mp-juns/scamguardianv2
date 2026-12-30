"""Literal text entry point. Keep model routing, retrieval, and evidence distinct."""
import os
import re
from collections import Counter
from contextvars import copy_context

from pipeline import classifier, extractor, gate, signal_detector, text_rules, verification_gate, verifier
from pipeline.config import GATE_UNDETERMINED
from pipeline.runner import _all_label_union, _extraction_label_set


def capabilities():
    return {
        "mode": "context",
        "claude_enabled": verification_gate.enabled()
        and os.getenv("SCAMGUARDIAN_LLM_ENABLED", "1") == "1"
        and bool(os.getenv("ANTHROPIC_API_KEY", "").strip()),
        "search_enabled": os.getenv("SCAMGUARDIAN_CONTEXT_SEARCH") == "1"
        and bool(os.getenv("SERPER_API_KEY", "").strip()),
    }


def _targets(text):
    # Preserve decimals, URLs and original offsets. These are reading units only.
    start = 0
    for sep in re.finditer(r"(?<=[.!?。！？])\s+|[\r\n]+|\Z", text):
        piece = text[start:sep.start()]
        if piece.strip():
            yield {"text": piece.strip(), "start": start + len(piece) - len(piece.lstrip()),
                   "end": start + len(piece.rstrip())}
        start = sep.end()


def locate(text, entity):
    value, a, b = entity.text, entity.start, entity.end
    if not value:
        return None
    if not (isinstance(a, int) and isinstance(b, int) and 0 <= a < b <= len(text) and text[a:b] == value):
        # Legacy text rules sometimes supply a snippet without offsets.
        a = text.find(value)
        if a < 0 or text.find(value, a + 1) >= 0:
            return None
        b = a + len(value)
    return {"text": value, "start": a, "end": b}


def _selection(entities, limit):
    counts = Counter()
    selected = []
    for e in sorted(entities, key=lambda x: -x.score):
        if len(selected) == limit:
            break
        if counts[e.label] < 2:
            selected.append(e)
            counts[e.label] += 1
    return selected


def _external(text, candidates, category, requested, route):
    queries = []
    info = {"status": "not_requested", "queries": queries, "stance": "not_assessed"}
    if not requested:
        return info, []
    if route == "NO_VERIFIABLE_CLAIM":
        info["status"] = "skipped"
        return info, []

    # Existing verifier creates nested worker pools. Carry cost context per request.
    ctx = copy_context()
    ready = capabilities()["search_enabled"]

    def search(query, num_results=5):
        item = {"query": query, "status": "failed", "results": []}
        queries.append(item)
        if not ready:
            item["status"] = "not_configured"
            raise EnvironmentError("search disabled")
        response = ctx.copy().run(verifier._serper_search, query, num_results)
        hits = response.get("organic")
        if not isinstance(hits, list) or any(not isinstance(hit, dict) for hit in hits):
            raise ValueError("invalid search response")
        item["results"] = [
            {"url": hit.get("link") or "", "title": hit.get("title") or "",
             "snippet": hit.get("snippet") or ""} for hit in hits
        ]
        item["status"] = "results" if hits else "insufficient"
        return response

    try:
        checks = verifier.verify(candidates, category, text, search=search)
    except Exception:
        # Do not interpret a transport failure as an empty evidence set.
        states = {q["status"] for q in queries}
        if states == {"not_configured"}:
            info["status"] = "not_configured"
        else:
            info["status"] = "partial" if states & {"results", "insufficient"} else "failed"
        return info, []
    if not queries:
        info["status"] = "no_query"
    elif any(q["results"] for q in queries):
        info["status"] = "results"
    else:
        info.update(status="insufficient", stance="insufficient")
    return info, checks


def _signals(text, classification, entities, rules, web):
    report = signal_detector.detect(rules + web, classification, entities, transcript=text)
    for detected in report.detected_signals:
        signal = detected.to_dict()
        # Retain all observations behind a deduplicated flag.
        matches = [r for r in rules + web if r.triggered and r.flag == detected.flag]
        spans = []
        for r in matches:
            span = locate(text, r.entity)
            if span and span not in spans:
                spans.append(span)
        methods = [name for rows, name in [(rules, "rule"), (web, "search")]
                   if any(r.triggered and r.flag == detected.flag for r in rows)]
        signal.update(
            spans=spans, detection_source="+".join(methods),
            queries=list(dict.fromkeys(r.query for r in matches if r in web and r.query)),
            evidence=list(dict.fromkeys(s for r in matches for s in r.evidence_snippets)),
        )
        yield signal


def analyze_text(text, *, allow_claude=False, allow_search=False):
    """No media resolution, generative assessment, or implicit external lookup."""
    limits = [
        "문장 구간은 읽기 단위입니다. 개별 명제와 수치·시점의 의미 관계는 자동 복원하지 않습니다.",
        "검색 결과는 확인 후보입니다. 주장에 대한 지지·반박을 자동 판정하지 않습니다.",
        "미검출은 안전이나 사실성을 보증하지 않습니다. 근거를 직접 확인하세요.",
    ]
    try:
        content = gate.classify_gate(text, local_only=True)
    except Exception:
        content = gate.GateResult(bucket=GATE_UNDETERMINED, source="fallback")
    if content.source == "fallback":
        limits.append("콘텐츠 유형 미확정으로 기본 검토를 계속했습니다.")
    profile = content.execution_profile()
    route, status = verification_gate.decision(text) if allow_claude else ("UNCERTAIN", "not_requested")
    cap = profile["serper_max_entities"]
    level = {0: "basic", 8: "standard", 15: "expanded"}.get(cap, "standard")
    if allow_search and route != "NO_VERIFIABLE_CLAIM":
        cap = cap or gate.execution_profile(GATE_UNDETERMINED)["serper_max_entities"]
    else:
        cap = 0
    routing = {"bucket": level, "source": content.source, "route": route, "limit": cap,
               "claude_status": status, "model": gate._model_name() if allow_claude else None}

    classification = classifier.ClassificationResult("", 0.0, is_uncertain=True)
    labels = _all_label_union()
    classifier_status = "skipped"
    if profile["run_scam_type"]:
        classifier_status = "unavailable"
        try:
            if classifier._get_finetuned() is not None:
                classification = classifier.classify(text)
                choices = classifier.candidate_scam_types(classification.all_scores)
                labels = _extraction_label_set(choices) if choices else labels
                classifier_status = "completed"
        except Exception:
            classifier_status = "failed"
        if classifier_status != "completed":
            limits.append("유형 분류를 완료하지 못해 전체 후보 라벨을 사용했습니다.")

    try:
        entities = extractor.extract(text, "", labels=labels)
        ner = "completed" if extractor._get_model() is not None else "unavailable"
    except Exception:
        ner = "failed"
        entities = extractor._extract_by_rules(text, set(labels) & extractor.RULE_BASED_LABELS)
    if ner != "completed":
        limits.append("GLiNER를 사용할 수 없어 규칙으로만 요소를 추출했습니다.")
    elements = []
    for entity in entities:
        span = locate(text, entity)
        elements.append({"text": entity.text, "label": entity.label, "source": entity.source,
                         "start": span and span["start"], "end": span and span["end"]})
    rules = text_rules.detect_text_risk_signals(text) + verifier.detect_rule_signals(entities)
    external, web = _external(text, _selection(entities, cap), classification.scam_type, allow_search, route)
    signals = list(_signals(text, classification, entities, rules, web))
    partial = status in {"failed", "uncertain", "disabled", "not_configured"} or content.source == "fallback"
    search_state = external["status"]
    phases = [
        ("콘텐츠와 검증 경로", partial, f"검증 후보 상한 {cap}개 · 기본 규칙 상시 적용"),
        ("문맥과 검토 대상", True, f"요소 {len(elements)}개 · 의미 관계 추출 미구현"),
        ("규칙과 외부 근거", search_state != "results",
         f"기본 규칙 실행 · 생성 질의 {len(external['queries'])}개"),
        ("신호 통합", False, f"중복 제거 후 {len(signals)}개"),
        ("근거 구조화", False, "원문 위치와 판단 기준을 구분해 표시"),
    ]
    return {
        "mode": "context", "text": text, "gate": routing,
        "phases": [{"phase": i, "name": name, "status": "partial" if incomplete else "completed",
                    "detail": detail} for i, (name, incomplete, detail) in enumerate(phases, 1)],
        "targets": list(_targets(text)), "entities": elements,
        "modules": {"classifier": classifier_status, "gliner": ner, "text_rules": "completed"},
        "relations": [], "relation_status": "not_implemented",
        "external": external, "signals": signals, "limitations": limits,
    }
