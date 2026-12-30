import type { DemoMode } from "./demoArchitectureDetails";

export type NodeTone = "blue" | "green" | "amber" | "purple" | "rose" | "slate" | "teal";

export type FlowNode = {
  id: string;
  label: string;
  sub?: string;
  icon: string;
  tone: NodeTone;
  files?: string[];
};

export type FlowRow =
  | { kind: "chain"; nodes: string[] }
  | { kind: "parallel"; nodes: string[]; mergeTo?: string };

export type FlowGraph = {
  title: string;
  subtitle: string;
  nodes: Record<string, FlowNode>;
  rows: FlowRow[];
};

const TONE_CLASS: Record<NodeTone, string> = {
  blue: "border-[#3182f6] bg-[#e8f3ff] text-[#1b64da]",
  green: "border-[#16a34a] bg-[#dcfce7] text-[#15803d]",
  amber: "border-[#d97706] bg-[#fef3c7] text-[#b45309]",
  purple: "border-[#9333ea] bg-[#f3e8ff] text-[#7e22ce]",
  rose: "border-[#e11d48] bg-[#ffe4e6] text-[#be123c]",
  slate: "border-[#64748b] bg-[#f1f5f9] text-[#475569]",
  teal: "border-[#0d9488] bg-[#ccfbf1] text-[#0f766e]",
};

export function nodeToneClass(tone: NodeTone): string {
  return TONE_CLASS[tone];
}

export const DEMO_FLOW_GRAPHS: Record<DemoMode, FlowGraph> = {
  live: {
    title: "Live v4 · 실시간 스트림",
    subtitle: "본인 발화만 · 5초 chunk · tier 경보",
    nodes: {
      mic: { id: "mic", label: "마이크", sub: "getUserMedia", icon: "🎙", tone: "green", files: ["live-pcm-processor.js"] },
      worklet: { id: "worklet", label: "AudioWorklet", sub: "16kHz PCM", icon: "⚡", tone: "teal", files: ["useLiveWebSocket.ts"] },
      ws: { id: "ws", label: "WebSocket", sub: "/ws/live-transcribe", icon: "↔", tone: "blue", files: ["live_ws.py"] },
      whisper: { id: "whisper", label: "Whisper", sub: "5s chunk STT", icon: "📝", tone: "purple", files: ["live_stt.py"] },
      scan: { id: "scan", label: "신호 스캔", sub: "_scan_text", icon: "🔍", tone: "amber", files: ["live_ws.py"] },
      alert: { id: "alert", label: "tier 경보", sub: "L1→L2→L3 push", icon: "🚨", tone: "rose", files: ["LiveVoiceUpload.tsx"] },
    },
    rows: [{ kind: "chain", nodes: ["mic", "worklet", "ws", "whisper", "scan", "alert"] }],
  },
  content: {
    title: "콘텐츠 · 7-Phase 파이프라인",
    subtitle: "detected_signals[] 검출만 · 판정 없음",
    nodes: {
      input: { id: "input", label: "입력", sub: "text·URL·file", icon: "📥", tone: "slate" },
      p0: { id: "p0", label: "Phase 0", sub: "VirusTotal", icon: "🛡", tone: "rose", files: ["safety.py"] },
      p05: { id: "p05", label: "Phase 0.5", sub: "Sandbox URL", icon: "📦", tone: "amber", files: ["sandbox.py"] },
      p1: { id: "p1", label: "Phase 1", sub: "STT·Vision", icon: "👁", tone: "teal", files: ["stt.py", "vision.py"] },
      gate: { id: "gate", label: "Gate", sub: "1.5 라우팅", icon: "🚪", tone: "blue", files: ["gate.py"] },
      cls: { id: "cls", label: "Classifier", sub: "12종 유형", icon: "🎯", tone: "blue", files: ["classifier.py"] },
      llm: { id: "llm", label: "LLM", sub: "analyze_unified", icon: "🤖", tone: "purple", files: ["llm_assessor.py"] },
      gliner: { id: "gliner", label: "GLiNER", sub: "엔티티", icon: "🏷", tone: "purple", files: ["extractor.py"] },
      rag: { id: "rag", label: "RAG", sub: "SBERT", icon: "📚", tone: "purple", files: ["rag.py"] },
      serper: { id: "serper", label: "Phase 4", sub: "Serper×15", icon: "🔎", tone: "amber", files: ["verifier.py"] },
      out: { id: "out", label: "Phase 5", sub: "signals[]", icon: "✓", tone: "green", files: ["scorer.py"] },
    },
    rows: [
      { kind: "chain", nodes: ["input", "p0", "p05", "p1"] },
      { kind: "chain", nodes: ["gate", "cls"] },
      { kind: "parallel", nodes: ["llm", "gliner", "rag"], mergeTo: "serper" },
      { kind: "chain", nodes: ["serper", "out"] },
    ],
  },
  apk: {
    title: "APK · 3-tier + 동적",
    subtitle: "VT → 정적 Lv1·Lv2 → remote Lv3",
    nodes: {
      upload: { id: "upload", label: "APK 업로드", sub: ".apk file", icon: "📱", tone: "slate" },
      t1: { id: "t1", label: "Tier 1", sub: "VT SHA256", icon: "🛡", tone: "rose", files: ["safety.py"] },
      t2: { id: "t2", label: "Lv1 정적", sub: "manifest", icon: "📋", tone: "amber", files: ["analyze_apk_static"] },
      t3: { id: "t3", label: "Lv2 bytecode", sub: "dex xref", icon: "🔬", tone: "purple", files: ["analyze_apk_bytecode"] },
      t4: { id: "t4", label: "Lv3 동적", sub: "remote VM", icon: "🧪", tone: "teal", files: ["analyze_apk_dynamic"] },
      cards: { id: "cards", label: "tier cards", sub: "detected_signals", icon: "✓", tone: "green", files: ["ApkClient.tsx"] },
    },
    rows: [{ kind: "chain", nodes: ["upload", "t1", "t2", "t3", "t4", "cards"] }],
  },
};

export const LIVE_TIER_LEVELS = [
  { tier: "L1", label: "약", color: "#fbbf24", triggers: ["민감 키워드 1개"] },
  { tier: "L2", label: "중", color: "#f97316", triggers: ["메타인식 + 누적"] },
  { tier: "L3", label: "강", color: "#e11d48", triggers: ["송금 동의", "풀스크린·TTS·SMS"] },
];

export const APK_TIER_LAYERS = [
  { key: "vt", label: "VirusTotal", height: 18, color: "#e11d48" },
  { key: "lv1", label: "Manifest Lv1", height: 22, color: "#d97706" },
  { key: "lv2", label: "Bytecode Lv2", height: 28, color: "#9333ea" },
  { key: "lv3", label: "Runtime Lv3", height: 32, color: "#0d9488", dashed: true },
];
