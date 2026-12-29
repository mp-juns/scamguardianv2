# 선행연구와 겹치는 부분

[연표](PILOTS.md) · [최종 판정](FINAL.md)

기존 선행연구 심사 v1의 핵심 5편과 추가 19행(한 행에 FEVER와 FEVEROUS 두 편)을 정리했다. 마지막 브리핑의 ImplicatureX도 별도로 표시한다. 아래 위치는 기존 검토 기록의 장·절·표·그림 기준이다. 새 문헌 검색이나 체계적 전수조사는 수행하지 않았다.

**판정은 높은 부분 유사성이다.** 여러 위험 신호와 외부 확인 결과를 보여 주는 보조 도구, 참인 정보를 선택해 오도하는 문제, 주장 분해, 근거 불충분, 수치 귀속 모두 선례가 있다. 이 기록의 가치는 통제별로 어떤 단계에서 실패했는지를 구분해 남긴 데 있다. 선취권·독창성이나 표절 여부를 판정하지 않는다.

## 가장 가까운 다섯 연구

- Milner 외 (2026), [A Browser-based Open Source Assistant for Multimodal Content Verification](https://aclanthology.org/2026.eacl-demo.12v2.pdf) §§2–3, 그림 1–3·5
  브라우저에서 여러 검증 결과와 출처를 함께 제시한다. 사용자에게 복수의 단서를 제공하는 기능은 이미 제안됐다.

- Wang 외 (2025), [Can You Walk Me Through It? Explainable SMS Phishing Detection using LLM-based Agents](https://www.usenix.org/system/files/soups2025-wang.pdf) §§3–5, 그림 1, 표 1–3
  SMS 피싱 판단 과정을 설명한다. 생성형 에이전트 사용과 본 후속 실험의 동결 비생성형 판정은 구현이 다르다.

- Tang 외 (2025), [The Missing Parts: Augmenting Fact Verification with Half Truth Detection](https://aclanthology.org/2025.emnlp-main.1724.pdf) §§3–6, 표 3·5–8
  TRACER는 드러난 사실과 누락된 정보를 바탕으로 반쪽 진실을 다룬다. P50의 범위 비교만으로 누락 의도까지 알 수 없다.

- Chan 외 (2023), [Interpretable Automatic Fine-grained Inconsistency Detection in Text Summarization](https://aclanthology.org/2023.findings-acl.402.pdf) §§2–4, 그림 1, 표 2–3
  FineGrainFact는 문서와 요약의 술어·논항 및 오류 유형을 대조한다. P43c는 후보를 미리 주었고 반전 판정에 실패했다.

- Deußer 외 (2022), [KPI-EDGAR: A Novel Dataset and Accompanying Metric for Relation Extraction from Financial Documents](https://arxiv.org/pdf/2210.09163) §§III–V, 표 I·II·IV
  KPI-EDGAR는 지표와 연도별 값의 관계를 주석하고 연결을 학습한다. P46c의 두 상대일 연결은 범위가 좁고 실제 원문 전이도 미확인이다.

## 구성별 비교 문헌

|대상|논문과 대조 위치|
|---|---|
|선택적 검증|Zhao 외 (2024), [PACAR: Automated Fact-Checking with Planning and Customized Action Reasoning Using Large Language Models](https://aclanthology.org/2024.lrec-main.1099.pdf) §3.2, 그림 2, 표 2–3|
|신호 추출|Leite 외 (2025), [Weakly supervised veracity classification with LLM-predicted credibility signals](https://doi.org/10.1140/epjds/s13688-025-00534-0) §§3–4, 표 1–4|
|선택에 따른 오도|Jaradat 외 (2026), [Filling the Blanks: Context-Driven Detection and Correction of Cherry-Picking in News Reporting](https://doi.org/10.1609/icwsm.v20i1.42684) Methodology 식 1, Experimentation and Results 첫 실험|
|근거 검색과 보류 라벨|Thorne 외 (2018), [FEVER: a Large-scale Dataset for Fact Extraction and VERification](https://aclanthology.org/N18-1074.pdf) §§3–4. Aly 외 (2021), [The Fact Extraction and VERification Over Unstructured and Structured information (FEVEROUS) Shared Task](https://aclanthology.org/2021.fever-1.1.pdf) §2, 그림 2|
|한국어 증거 연결|송선영 외 (2023), [자동화 팩트체킹을 위한 대조학습 방법](https://doi.org/10.5626/JOK.2023.50.8.680) §§3.2·4.2·6, 표 2–4|
|한국어 스미싱|Lee·Han (2024), [KorSmishing Explainer: A Korean-centric LLM-based Framework for Smishing Detection and Explanation Generation](https://aclanthology.org/2024.emnlp-industry.47.pdf) §§3–4, 그림 2, 표 1|
|주장 분해와 부분 근거|Kamoi 외 (2023), [WiCE: Real-World Entailment for Claims in Wikipedia](https://aclanthology.org/2023.emnlp-main.470.pdf) §2.1–2.3, 표 4–6|
|중의성 보류|Metropolitansky·Larson (2025), [Towards Effective Extraction and Evaluation of Factual Claims](https://aclanthology.org/2025.acl-long.348.pdf) §§3–5, 표 1–4|
|양쪽 위치|Kryściński 외 (2020), [Evaluating the Factual Consistency of Abstractive Text Summarization](https://aclanthology.org/2020.emnlp-main.750.pdf) §3.3, 표 3·6|
|선전 기법별 위치|Da San Martino 외 (2020), [SemEval-2020 Task 11: Detection of Propaganda Techniques in News Articles](https://aclanthology.org/2020.semeval-1.186.pdf) 그림 1, 표 1, §3|
|관계를 고른 뒤 수치 대조|Thorne·Vlachos (2017), [An Extensible Framework for Verification of Numerical Claims](https://aclanthology.org/E17-3010.pdf) §§3.1·4, 그림 2|
|수치 검증|Venktesh 외 (2024), [QuanTemp: A real-world open-domain benchmark for fact-checking numerical claims](https://doi.org/10.1145/3626772.3657874) §§3–4, 표 5–9|
|시간 기준|Allein 외 (2023), [Implicit Temporal Reasoning for Evidence-Based Fact-Checking](https://aclanthology.org/2023.findings-eacl.13.pdf) §4, 그림 2, 표 2|
|시계열 검증|Strong·Vlachos (2025), [TSVer: A Benchmark for Fact Verification Against Time-Series Evidence](https://aclanthology.org/2025.emnlp-main.1519.pdf) §§3–5, 표 2|
|근거 합산|Zhou 외 (2019), [GEAR: Graph-based Evidence Aggregating and Reasoning for Fact Verification](https://aclanthology.org/P19-1085.pdf) §3.2, 표 5–7|
|웹 출처와 충돌|Schlichtkrull 외 (2024), [The Automated Verification of Textual Claims (AVeriTeC) Shared Task](https://aclanthology.org/2024.fever-1.1.pdf) §§2.1–2.4, 표 2|
|선택적 응답|Valer 외 (2023), [When You Doubt, Abstain: A Study of Automated Fact-checking in Italian Under Domain Shift](https://ceur-ws.org/Vol-3596/paper50.pdf) §4, 그림 2|
|불충분의 난도|Qiu 외 (2026), [Evidence Absence Is Not Evidence Insufficiency: Diagnosing NEI Construction Artifacts in Fact Verification](https://aclanthology.org/2026.findings-emnlp.796.pdf) §3, 표 1–3|
|근거 관련성과 충분성|Park 외 (2026), [Relevant Is Not Enough: Expert-Audited Decision-Grade Web Evidence for Financial Fact Verification](https://aclanthology.org/2026.finnlp-1.32.pdf) §§3–4, 표 1–2|

## 추가 경계

[ImplicatureX](https://aclanthology.org/2026.emnlp-main.139.pdf)는 문맥에 따른 함축의 성립과 취소를 다룬다. P50–51은 명시한 범위에 한정했다. 서로 다른 독자가 숨은 관계를 어떻게 추론하는지 측정하지 않았다.

제출본 인쇄 16–20, 25–28쪽의 특징은 한국어 입력의 경로 분기와 신호별 검출 방식·근거·판단 기준을 함께 유지한 시스템 구성이다. 당시 [분기와 실행](../../pipeline/runner.py#L319-L404)과 [검색 결과 처리](../../pipeline/verifier.py#L338-L351)는 서비스 코드로 남아 있다. 검색 건수 0 자체로 위험 신호가 켜지는 경우와 외부 자료가 주장을 반박한 경우를 구분해야 한다.

제출본 28–35쪽 표 2-9·11–14에서 사기 유형 R3 macro F1 0.9572는 300건 분류 결과다. R1과 평가 자료·규모가 다르다. 세 종류 게이트 437건의 0.960과 난례 104건의 0.513을 함께 읽어야 한다. 어느 값도 후속 연구의 관계 검출 점수나 사람의 검증 시간 절감률로 이전하지 않았다.
