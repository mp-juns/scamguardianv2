"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { bumpGuestDaily, guestOverDailyLimit } from "./guestLimit";
import { blockForInjection, injectionBlockRemainingMs, looksLikeInjection } from "./injectionGuard";
import { InjectionBlockedModal, LimitBlockModal, LoginPromptModal } from "./homeSimpleModals";
import ContextResult, { type ContextReport } from "./ContextResult";

const samples = [
  { id: "C01", day: "7일 후", text: "할인행사 종료 7일 후, 지난 1월 시간제한 할인상품의 판매가가 행사 가격과 같은 경우는 총 535개 중 96개 (17.9%)이다." },
  { id: "C02", day: "1일 후", text: "할인행사 종료 1일 후, 지난 1월 시간제한 할인상품의 판매가가 행사 가격과 같은 경우는 총 535개 중 96개 (17.9%)이다." },
  { id: "C05", day: "3일 후", text: "할인행사 종료 3일 후, 지난 1월 시간제한 할인상품의 판매가가 행사 가격과 같은 경우는 총 535개 중 96개 (17.9%)이다." },
];
const study = "https://github.com/mp-juns/ContextualDeception/blob/faee4ca4d5833095d1debc96f04efa3c6bc86303/experiments/P53_integration/README.md";
const steps = ["검토 경로", "문맥과 요소", "규칙과 검색", "신호 통합", "근거 정리"];

type Props = { isGuest: boolean; capabilities: { claude: boolean; search: boolean } | null };

export default function ContextHome({ isGuest, capabilities }: Props) {
  const [sample, setSample] = useState(0);
  const [text, setText] = useState("");
  const [claude, setClaude] = useState(false);
  const [search, setSearch] = useState(false);
  const [result, setResult] = useState<ContextReport | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [modal, setModal] = useState<"limit" | "login" | "blocked" | null>(null);
  const length = Array.from(text).length;
  const invalid = !text.trim() || length > 4000;

  function changeText(value: string) {
    setText(value);
    setError("");
    setResult(null);
    setClaude(false);
    setSearch(false);
  }

  async function analyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || invalid || !capabilities) return;
    if (injectionBlockRemainingMs() > 0) return setModal("blocked");
    if (looksLikeInjection(text)) {
      blockForInjection();
      return setModal("blocked");
    }
    if (isGuest && guestOverDailyLimit()) return setModal("limit");
    setResult(null);
    setError("");
    setPending(true);
    try {
      const allowSearch = capabilities.search && search;
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text, mode: "context", allow_claude: capabilities.claude && claude,
          allow_search: allowSearch, skip_verification: !allowSearch,
          use_llm: false, use_rag: false,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        if (data?.detail?.code === "INJECTION") {
          blockForInjection();
          return setModal("blocked");
        }
        setError(data?.detail?.message || `분석을 완료하지 못했습니다 (HTTP ${response.status}). 서버 연결과 입력을 확인해 주세요.`);
        return;
      }
      if (data?.mode !== "context" || data.text !== text || data.phases?.length !== 5
        || !data.gate || !data.modules || !Array.isArray(data.external?.queries)
        || ![data.entities, data.targets, data.signals, data.limitations].every(Array.isArray)) {
        setError("응답 형식 또는 원문이 일치하지 않아 결과를 표시하지 않았습니다.");
        return;
      }
      setResult(data);
      if (isGuest) {
        bumpGuestDaily();
        try {
          const key = "sg_guest_analysis_count";
          const count = (Number(localStorage.getItem(key)) || 0) + 1;
          localStorage.setItem(key, String(count));
          if (count >= 3) setModal("login");
        } catch { /* Browser storage can be disabled. */ }
      }
    } catch {
      setError("서버에서 분석 결과를 받지 못했습니다. 자동 재시도하지 않습니다.");
    } finally {
      setPending(false);
      setClaude(false);
      setSearch(false);
    }
  }

  return (
    <main id="context-home" className="min-h-screen bg-[#f2f4f6] px-4 pb-20 text-[#191f28] [overflow-wrap:anywhere]">
      <div className="mx-auto max-w-4xl">
        <header className="flex min-h-16 items-center font-bold tracking-tight text-[#1765c7]">
          <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="mr-2 size-6">
            <path d="M3 7V3h4M17 3h4v4M3 17v4h4M17 21h4v-4M6 10h12M6 14h8" />
          </svg>
          ScamGuardian
        </header>
        <h1 className="mt-6 text-3xl font-bold tracking-tight sm:text-4xl">문맥 속 위험 신호 탐색</h1>
        <p className="mt-3 leading-7 text-[#4e5968]">시점과 대상이 바뀌면 같은 수치도 의미가 달라집니다. 원문과 검출 근거를 나란히 확인하세요.</p>
        <form onSubmit={analyze} className="mt-6 rounded-3xl border border-[#e5e8eb] bg-white p-5 shadow-sm sm:p-8">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <label htmlFor="context-text" className="text-lg font-bold">분석할 텍스트</label>
            <div className="flex items-center gap-2">
              <select aria-label="P53 편집문 선택" className="rounded-lg border border-slate-200 p-2 text-sm"
                value={sample} disabled={pending} onChange={(e) => setSample(Number(e.target.value))}>
                {samples.map((item, i) => <option key={item.id} value={i}>{item.id} · {item.day}</option>)}
              </select>
              <button type="button" disabled={pending} onClick={() => changeText(samples[sample].text)}
              className="rounded-xl bg-[#e8f3ff] px-3 py-2 text-sm font-semibold text-[#145ebc] hover:bg-blue-100">예시 넣기</button>
            </div>
          </div>
          <textarea id="context-text" value={text} onChange={(e) => changeText(e.target.value)}
            placeholder="앞뒤 맥락을 포함해 한국어 문장을 붙여 넣어 주세요." disabled={pending}
            rows={5} aria-describedby="context-hint" aria-invalid={length > 4000}
            className="block w-full resize-y rounded-2xl border border-[#c8d0dc] bg-[#fafbfc] p-4 leading-7 outline-blue-600 focus:bg-white" />
          <div id="context-hint" className="mt-2 flex flex-wrap justify-between gap-2 text-xs leading-5 text-[#596678]">
            <span>개인정보는 지워 주세요. 예시는 <a className="underline" href={study} target="_blank" rel="noreferrer">공정위 조사 기반 P53 편집문</a>입니다. 원자료나 참조 판정은 전송하지 않습니다.</span>
            <span className={length > 4000 ? "text-red-700" : ""}>{length.toLocaleString("ko-KR")} / 4,000자</span>
          </div>
          <fieldset className="mt-6 text-sm leading-6">
            <legend className="font-semibold">외부 전송 동의 · 이번 요청만 선택</legend>
            <p className="mt-1 text-[#4e5968]">기본 분석은 서비스 서버에서 처리합니다. 선택한 외부 서비스에는 호출 비용이 발생할 수 있습니다.</p>
            {!capabilities && <p role="alert" className="mt-2 text-red-700">서버가 문맥 분석을 지원하는지 확인할 수 없습니다. 새로고침해 주세요.</p>}
            <label className="mt-3 flex items-start gap-2">
              <input className="mt-1 size-4 shrink-0" type="checkbox" checked={claude} disabled={!capabilities?.claude || pending}
                onChange={(e) => { setClaude(e.target.checked); setResult(null); }} />
              <span>Claude Haiku에 본문 전체를 보내 검증 필요성만 확인{!capabilities?.claude && " · 서버 사용 불가"}</span>
            </label>
            <label className="mt-2 flex items-start gap-2">
              <input className="mt-1 size-4 shrink-0" type="checkbox" checked={search} disabled={!capabilities?.search || pending}
                onChange={(e) => { setSearch(e.target.checked); setResult(null); }} />
              <span>Serper에 추출한 정보가 포함된 검색어 전송{!capabilities?.search && " · 서버 사용 불가"}</span>
            </label>
          </fieldset>
          <button type="submit" disabled={pending || invalid || !capabilities}
            className="mt-6 w-full rounded-2xl bg-[#1765d4] px-5 py-4 font-bold text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-500">
            {pending ? "분석 응답 기다리는 중…" : "위험 신호 탐색"}
          </button>
          {error && <p role="alert" className="mt-4 text-sm text-red-700">{error}</p>}
        </form>
        <div aria-live="polite">
          {pending && <p role="status" className="mt-4 text-center">서버에서 처리 중입니다. 각 단계의 수행 여부는 응답 후 표시됩니다.</p>}
          {!result && <ol aria-label="분석 순서" className="mt-5 flex flex-wrap justify-center gap-x-5 gap-y-2 text-sm text-[#4e5968]">
            {steps.map((step, index) => <li key={step}><span className="mr-1 font-bold text-[#1765c7]">0{index + 1}</span> {step}</li>)}
          </ol>}
        </div>
        {result && <ContextResult report={result} />}
        <footer className="mt-9 flex flex-wrap gap-5 border-t border-slate-300 pt-5 text-sm text-[#4e5968]">
          <Link href="/evidence" className="underline">신호별 판단 기준</Link>
          <Link href="/?view=legacy" className="underline">기존 분석 도구 · 영상, 통화, 앱 등</Link>
        </footer>
      </div>
      <InjectionBlockedModal open={modal === "blocked"} onClose={() => setModal(null)} />
      <LimitBlockModal open={modal === "limit"} onClose={() => setModal(null)} />
      <LoginPromptModal open={modal === "login"} onClose={() => setModal(null)} onContinueAsGuest={() => setModal(null)} />
    </main>
  );
}
