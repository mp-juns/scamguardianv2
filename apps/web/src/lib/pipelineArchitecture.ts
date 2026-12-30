export type RuntimePhase = {
  num: number;
  title: string;
  desc: string;
  demoHref?: string;
  demoBadge?: string;
};

export type MlPart = {
  id: "gate" | "classifier" | "gliner";
  title: string;
  emoji: string;
  phase: string;
  desc: string;
  adminLinks: {
    data: string;
    augment: string;
    training: string;
  };
};

export const RUNTIME_PHASES: RuntimePhase[] = [
  { num: 0, title: "안전성 검사", desc: "VirusTotal URL/파일 시그니처 조회", demoHref: "/demo/apk", demoBadge: "APK·파일" },
  { num: 1, title: "글자로 바꾸기", desc: "음성·이미지·PDF → 텍스트", demoHref: "/demo/live", demoBadge: "Live v4" },
  { num: 2, title: "유형 가려내기", desc: "12종 사기 유형 분류", demoHref: "/demo/content", demoBadge: "시연" },
  { num: 3, title: "단어 뽑기", desc: "GLiNER 엔티티 추출 + RAG", demoHref: "/demo/content", demoBadge: "시연" },
  { num: 4, title: "사실 확인", desc: "Serper 교차검증", demoHref: "/demo/content", demoBadge: "시연" },
  { num: 5, title: "신호 정리", desc: "detected_signals 검출 보고", demoHref: "/evidence", demoBadge: "근거" },
];

export const ML_PARTS: MlPart[] = [
  {
    id: "gate",
    title: "Stage 1 · 콘텐츠 게이트",
    emoji: "🚪",
    phase: "Phase 1.5",
    desc: "normal / scam_attempt / scam_news_edu 라우팅 (내부 전용)",
    adminLinks: { data: "/admin/browse", augment: "/admin/augment", training: "/admin/training" },
  },
  {
    id: "classifier",
    title: "Stage 2 · 유형 분류기",
    emoji: "🎯",
    phase: "Phase 2",
    desc: "mDeBERTa multi-class — 12종 사기 유형",
    adminLinks: { data: "/admin", augment: "/admin/augment", training: "/admin/training" },
  },
  {
    id: "gliner",
    title: "Stage 3 · 엔티티 추출기",
    emoji: "🏷️",
    phase: "Phase 3",
    desc: "GLiNER NER — 스캠 관련 엔티티 추출",
    adminLinks: { data: "/admin/browse", augment: "/admin/augment", training: "/admin/models" },
  },
];

export type MlPartSnapshot = {
  data_count: number;
  data_label: string;
  augment_sessions: Array<{ id: string; status: string; started_at?: number; ended_at?: number }>;
  training_sessions: Array<{ id: string; status: string; started_at?: number; ended_at?: number }>;
  active_model_path: string | null;
  admin_links: { data: string; augment: string; training: string };
};

export type DemoSnapshot = {
  gate: MlPartSnapshot;
  classifier: MlPartSnapshot;
  gliner: MlPartSnapshot;
  label_queue: { pending: number; annotated: number; total: number };
  runtime_demos: Array<{ id: string; title: string; href: string; badge: string }>;
};
