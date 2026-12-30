"""Input-facing phases for :mod:`pipeline.runner`.

These helpers keep the orchestration method focused on routing while preserving
the existing runtime behavior and console traces.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import TYPE_CHECKING

from pipeline import classifier, safety, sandbox, signal_detector, stt
from pipeline.signal_detector import DetectionReport
from pipeline.unsupported import reject_package_file

if TYPE_CHECKING:
    from pipeline.runner import ScamGuardianPipeline


def run_safety_phase(
    pipe: ScamGuardianPipeline,
    source: str,
    precomputed_transcript: stt.TranscriptResult | None,
    pipeline_start: float,
) -> tuple[safety.SafetyResult | None, DetectionReport | None]:
    """Run VirusTotal safety checks and return an optional fast-path report."""
    safety_result: safety.SafetyResult | None = None
    phase0_start = time.time()
    local_file = (
        bool(source) and len(source) < 1024 and "/" in source
        and not source.startswith(("http://", "https://"))
        and stt._is_file(source)
    )
    if local_file:
        # Format errors must propagate before optional network checks.
        reject_package_file(Path(source))
    try:
        if stt._is_youtube_url(source):
            print("[Phase 0] YouTube URL — VirusTotal skip (신뢰 플랫폼)")
        elif source.startswith(("http://", "https://")):
            print("[Phase 0] URL 안전성 검사 중 (VirusTotal)...")
            safety_result = safety.scan_url(source)
        elif local_file:
            print("[Phase 0] 파일 안전성 검사 중 (VirusTotal)...")
            safety_result = safety.scan_file(source)
    except Exception as exc:  # noqa: BLE001 — safety must not break analysis.
        print(f"[Phase 0] 검사 실패(무시): {exc}")
        safety_result = None

    if safety_result is not None:
        pipe.last_safety_result = safety_result
        pipe._log_step(
            "Safety",
            phase0_start,
            {
                "threat_level": safety_result.threat_level.value,
                "detections": safety_result.detections,
                "total_engines": safety_result.total_engines,
            },
        )
        level = safety_result.threat_level.value
        icon = "🚨" if level == "malicious" else ("⚠️" if level == "suspicious" else "✅")
        print(
            f"      ← {icon} {level} | 탐지 {safety_result.detections}/{safety_result.total_engines} | "
            f"카테고리: {', '.join(safety_result.threat_categories[:3]) or '없음'}"
        )

    if (
        safety_result is not None
        and safety_result.is_malicious
        and safety_result.target_kind == "file"
        and precomputed_transcript is None
    ):
        print("[fast-path] 악성 파일 확정 — STT/분류 skip, safety 결과만으로 보고")
        transcript = stt.TranscriptResult(text="", source_type="file")
        pipe.last_transcript_result = transcript
        empty_classification = classifier.ClassificationResult(
            scam_type="메신저 피싱",
            confidence=0.0,
            all_scores={},
            is_uncertain=True,
        )
        pipe.last_classification = empty_classification
        report = signal_detector.detect(
            verification_results=[],
            classification=empty_classification,
            entities=[],
            source=source,
            transcript="",
            safety_result=safety_result,
        )
        pipe.last_report = report
        pipe._log_step("전체", pipeline_start)
        return safety_result, report

    return safety_result, None


def run_sandbox_phase(pipe: ScamGuardianPipeline, source: str) -> sandbox.SandboxResult | None:
    """Run optional remote/local URL detonation."""
    sandbox_result: sandbox.SandboxResult | None = None
    sandbox_enabled = (
        os.getenv("SANDBOX_ENABLED", "0") == "1"
        and source.startswith(("http://", "https://"))
    )
    if not sandbox_enabled:
        return None

    phase05_start = time.time()
    try:
        print("[Phase 0.5] URL 디토네이션 (격리 Chromium)...")
        sandbox_result = sandbox.detonate_url(source)
    except Exception as exc:  # noqa: BLE001 — sandbox must not break analysis.
        print(f"[Phase 0.5] 디토네이션 실패(무시): {exc}")
        sandbox_result = None

    if sandbox_result is not None:
        pipe.last_sandbox_result = sandbox_result
        pipe._log_step(
            "Sandbox",
            phase05_start,
            {
                "status": sandbox_result.status.value,
                "redirect_count": len(sandbox_result.redirect_chain),
                "has_password_field": sandbox_result.has_password_field,
                "downloads": len(sandbox_result.download_attempts),
                "duration_ms": sandbox_result.duration_ms,
            },
        )
        icon = "🚨" if sandbox_result.is_dangerous else "✅"
        print(
            f"      ← {icon} status={sandbox_result.status.value} "
            f"final={sandbox_result.final_url[:60] if sandbox_result.final_url else '-'} "
            f"pwd_form={sandbox_result.has_password_field} "
            f"downloads={len(sandbox_result.download_attempts)} "
            f"cloaking={sandbox_result.cloaking_detected}"
        )
    return sandbox_result


def resolve_transcript_phase(
    pipe: ScamGuardianPipeline,
    source: str,
    precomputed_transcript: stt.TranscriptResult | None,
    pipeline_start: float,
) -> stt.TranscriptResult:
    """Resolve the supplied transcript or transcribe the source."""
    if precomputed_transcript is not None:
        print("[Phase 1] STT 스킵 (precomputed_transcript 사용)")
        transcript = precomputed_transcript
        pipe.last_transcript_result = transcript
        pipe._log_step(
            "STT",
            pipeline_start,
            {"source_type": transcript.source_type, "text_length": len(transcript.text), "precomputed": True},
        )
        return transcript

    print("[Phase 1] STT 처리 중...")
    print(f"      → 입력: {source[:80]}{'…' if len(source) > 80 else ''}")
    return pipe.transcribe(source)
