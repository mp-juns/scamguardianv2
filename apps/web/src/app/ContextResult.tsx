type Span = { text: string; start: number | null; end: number | null };
type Signal = {
  label_ko: string; flag: string; detection_source: string; description: string;
  evidence: string[]; rationale: string; source: string; spans: Span[]; queries: string[];
};
export type ContextReport = {
  mode: "context"; text: string;
  phases: { phase: number; name: string; status: string; detail: string }[];
  gate: { bucket: string; source: string; route: string; claude_status: string; model: string | null; limit: number };
  targets: Span[]; entities: (Span & { label: string; source: string })[];
  modules: { gliner: string; classifier: string; text_rules: string };
  relation_status: string; relations: unknown[];
  external: {
    status: string; stance: string;
    queries: { query: string; status: string; results: { title: string; snippet: string; url: string }[] }[];
  };
  signals: Signal[]; limitations: string[];
};

const labels: Record<string, string> = {
  basic: "기본", standard: "표준", expanded: "확장",
  VERIFY: "검토 진행", UNCERTAIN: "미확정 · 검토 유지", NO_VERIFIABLE_CLAIM: "검증할 주장 없음",
  completed: "완료", skipped: "생략", partial: "일부 완료", failed: "실패",
  not_requested: "요청하지 않음", not_configured: "서버 설정 없음", disabled: "비활성",
  uncertain: "불확실", no_query: "질의 미생성", results: "검색 결과 있음",
  not_assessed: "지지·반박 미평가", supported: "지지", refuted: "반박", insufficient: "근거 부족",
  finetuned: "로컬 분류 모델", heuristic: "규칙", fallback: "분류 미확정", unavailable: "사용 불가",
  extractor: "개체 추출기", "rule+search": "규칙 및 검색", rule: "규칙", search: "검색", regex: "정규표현식", success: "성공",
};
function label(value: string) {
  return Object.hasOwn(labels, value) ? labels[value] : value || "정보 없음";
}

function download(json: string) {
  const url = URL.createObjectURL(new Blob([json], { type: "application/json" }));
  const link = document.createElement("a");
  link.download = "context-analysis.json";
  link.href = url;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function Quote({ span, chars }: { span: Span; chars: string[] }) {
  const { start, end, text } = span;
  const valid = start !== null && end !== null && Number.isInteger(start) && Number.isInteger(end)
    && start >= 0 && start < end && end <= chars.length && chars.slice(start, end).join("") === text;
  return (
    <span className="whitespace-pre-wrap">
      <mark className="rounded bg-blue-50 px-1 text-[#145ebc]">{text}</mark>{" "}
      <small className="whitespace-nowrap font-mono text-[#596678]">{valid ? `[${start}, ${end})` : "위치 미확인"}</small>
    </span>
  );
}

function SearchResults({ external }: { external: ContextReport["external"] }) {
  return (
    <>
      <p className="mt-3 font-semibold">외부 검색 · {label(external.status)} / {label(external.stance)}</p>
      <p>기록된 질의 {external.queries.length}개 · 검색 문구와 링크만으로 전체 주장을 검증할 수 없습니다.</p>
      {external.queries.map((row, i) => (
        <details key={i} className="mt-2 rounded-xl bg-slate-50 p-3">
          <summary className="cursor-pointer font-medium">{row.query} · {label(row.status)}</summary>
          {row.results.map(({ url, title, snippet }, j) => (
            <div className="mt-3 border-t border-slate-200 pt-2" key={j}>
              {/^https?:\/\//i.test(url) ? (
                <a href={url} target="_blank" rel="noopener noreferrer" className="text-blue-700 underline">
                  {title || url}
                </a>
              ) : <span>{title || "링크 미확인"}</span>}
              <p>{snippet}</p>
            </div>
          ))}
        </details>
      ))}
    </>
  );
}

export default function ContextResult({ report }: { report: ContextReport }) {
  const { gate, targets, entities, signals, external } = report;
  const chars = Array.from(report.text);
  const json = JSON.stringify(report, null, 2);
  return (
    <section id="context-result" className="mt-7 rounded-3xl border border-[#e5e8eb] bg-white p-5 text-sm leading-6 text-[#4e5968] shadow-sm sm:p-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 role="status" className="text-2xl font-bold text-[#191f28]">
          {signals.length ? `위험 신호 ${signals.length}개 검출` : "검출된 위험 신호 없음"}
        </h2>
        <button type="button" className="rounded-xl border border-blue-200 px-3 py-2 font-bold text-blue-700 hover:bg-blue-50"
          onClick={() => download(json)}>JSON 다운로드</button>
      </div>
      <p className="mt-2">신호가 없어도 내용이 검증된 것은 아닙니다. 근거와 한계를 확인한 뒤 직접 판단하세요.</p>
      <p className="mt-2 font-semibold text-[#145ebc]">외부 검색 · {label(external.status)} / {label(external.stance)}</p>
      <ol className="mt-5 divide-y divide-slate-200 border-y border-slate-200">
        {report.phases.map(({ phase, name, detail, status }) => (
          <li className="py-5" key={phase}>
            <div className="flex items-baseline gap-3">
              <span className="font-mono font-bold text-[#1765c7]">{String(phase).padStart(2, "0")}</span>
              <h3 className="grow text-base font-bold text-[#191f28]">{name}</h3>
              <span className={status === "completed" ? "text-blue-700" : "text-amber-800"}>{label(status)}</span>
            </div>
            <p className="mt-1">{detail}</p>
            {phase === 1 && (
              <div className="mt-3 rounded-xl bg-[#f2f6fb] p-3">
                <p>{label(gate.bucket)} 경로 · {label(gate.source)} · 검색 후보 상한 {gate.limit}개</p>
                <p>검증 필요성 · {gate.claude_status === "not_requested" ? "기본 검토 진행" : label(gate.route)}</p>
                <p>Claude · {label(gate.claude_status)} {gate.model && `(설정 모델 ${gate.model})`}</p>
              </div>
            )}
            {phase === 2 && (
              <>
                <p className="mt-2">유형 분류 · {label(report.modules.classifier)} / GLiNER · {label(report.modules.gliner)}</p>
                <p className="mt-3 font-semibold">검토할 문장 {targets.length}개 · 원문을 문장 단위로 나눈 범위입니다.</p>
                <p>좌표는 원문 첫 글자를 0으로 세며 끝 위치는 포함하지 않습니다.</p>
                <ul className="mt-2 space-y-2">{targets.map((target, i) =>
                  <li key={i}><Quote span={target} chars={chars} /></li>)}</ul>
                <p className="mt-4 font-semibold">추출된 요소 {entities.length}개</p>
                <ul className="my-2 space-y-1">{entities.map((entity, i) =>
                  <li key={i}>{entity.label} · {label(entity.source)}　<Quote span={entity} chars={chars} /></li>)}</ul>
                <p className="rounded-xl bg-amber-50 px-3 py-2 text-amber-900">
                  관계 자동 추출 미구현 · 어느 시점에 어떤 수치가 해당하는지는 직접 확인해 주세요.
                </p>
              </>
            )}
            {phase === 3 && <SearchResults external={external} />}
            {phase === 4 && signals.length > 0 && <p>{signals.map((s) => s.label_ko).join(" · ")}</p>}
            {phase === 5 && signals.map((signal) => (
              <article key={signal.flag} className="mt-3 rounded-xl border border-slate-200 p-4">
                <h4 className="font-bold text-[#191f28]">{signal.label_ko} · {label(signal.detection_source)}</h4>
                <p>{signal.description}</p>
                <p className="mt-2 font-semibold">원문 위치</p>
                {signal.spans.length ? signal.spans.map((span, i) =>
                  <p key={i}><Quote span={span} chars={chars} /></p>) : <p>확인된 구간 없음</p>}
                <p className="mt-2 font-semibold">검출 근거</p>
                {signal.evidence.length ? signal.evidence.map((item, i) => <p key={i}>{item}</p>) : <p>별도 근거 없음</p>}
                {signal.queries?.map((query, i) => <p key={i}>관련 질의 · {query}</p>)}
                <p className="mt-2 font-semibold">판단 기준과 출처</p>
                <p>{signal.rationale || "기준 미제공"}</p>
                <p>{signal.source || "출처 미제공"}</p>
              </article>
            ))}
          </li>
        ))}
      </ol>
      <h3 className="mt-5 font-bold text-[#191f28]">확인 범위와 한계</h3>
      <ul className="list-disc pl-5">{report.limitations.map((limit, i) => <li key={i}>{limit}</li>)}</ul>
      <details className="mt-5">
        <summary className="cursor-pointer font-bold text-blue-700">응답 JSON 보기 · 입력 원문 포함</summary>
        <pre className="mt-3 max-h-96 overflow-auto rounded-xl bg-slate-900 p-4 text-xs leading-5 text-slate-100">{json}</pre>
      </details>
    </section>
  );
}
