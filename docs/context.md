# 텍스트 분석 경로와 검산 방법

## P53·P54 실험 — 같은 6문장을 어느 단계까지 검토했나

[6문장과 대조 2건 비교표](../experiments/P54_claude_gate/comparison.csv) · [P53 코드·입력·검산](../experiments/P53_integration/README.md) · [P54 코드·응답·검산](../experiments/P54_claude_gate/README.md)

공정위·소비자원 조사에서 시점과 비율의 연결을 바꾼 [동일한 6문장](../experiments/P53_integration/run/inputs.json)을 사용했다. **검증기 진입**과 **검토하라는 게이트 응답**을 따로 집계했다.

| 조건 | 동일 6문장 결과 | 실제 검색과 후속 처리 |
|---|---|---|
| [P53 기존 게이트 ON](../experiments/P53_integration/evidence/cases.csv) | 검증기 진입 **0/6** | 게이트가 검증 생략, 질의 0개 |
| [P53 경로 제어 OFF · 심층 분석](../experiments/P53_integration/run/) | 게이트의 경로 제어를 우회해 검증기 진입 **6/6** | 날짜·기간만 추출해 질의 0개, 검색 요청 0회 |
| [P54 Claude Haiku 단독](../experiments/P54_claude_gate/live/response.json) | **6/6** 검토 요청(VERIFY), 인사·감상 대조 **2/2** 제외 | [8개 입력 한 배치 1회](../experiments/P54_claude_gate/live/receipt.json). 후속 검증·검색·신호 생성 미실행 |

P53은 로컬 12건에서 외부 호출과 검출 신호 모두 0건이었다. P54는 검토 필요성만 확인했다. 전체 파이프라인의 정확도, 검색 성능이나 기만 검출 효과는 미입증이다. 과거 콘텐츠 유형 게이트의 **97.9%**는 당시 분류 평가의 보존 기록이며 이 비교에 적용하지 않는다.

이후 [웹 점검 3건](../docs/context.md#실제-확인-범위)은 C01·C02·C05의 입력과 JSON 출력을 확인했다. 웹에서는 외부 검색을 요청하지 않았다. [공개 사본의 고정 출처](https://github.com/mp-juns/ContextualDeception/tree/faee4ca4d5833095d1debc96f04efa3c6bc86303/experiments)

### 저장 결과 검산

저장소 루트에서 실행한다. 네트워크나 모델 호출 없이 입력 순서, 원시 출력, 비교표, 체크섬과 게이트 응답 처리 규칙을 검사한다.

```bash
python3 -B experiments/P53_integration/verify53.py
python3 -B experiments/P54_claude_gate/verify54.py
(cd experiments/P53_integration && sha256sum -c SHA256SUMS)
(cd experiments/P54_claude_gate && python3 -B -m unittest -q test_gate54 && python3 -B probe54.py --check && sha256sum -c SHA256SUMS)
```

## 무엇을 검증했나

논문 인쇄 1–4쪽의 연구 범위, 17–23쪽의 신호 정의와 여섯 요구사항, 24–29쪽의 다섯 논리 단계, 29–38쪽의 평가·한계를 기준으로 구성했다. 원래 논문의 LLM 보완 경로와 이번 텍스트 모드는 구별한다. 사용자 요청에 따라 새 모드에서 생성형 모델의 역할은 검증 필요성 게이트로 제한했다.

| 질문 | 현재 구현 | 남은 한계 |
|---|---|---|
| H1 문맥·결합 | 전체 텍스트와 문장·개체 원문 구간을 함께 보존 | 시점을 바꾼 C01의 오류를 자동 검출하지 못함 |
| H2 개별 요소·관계·주장 | 로컬 유형 분류와 규칙·GLiNER 추출, 문장별 범위 표시 | 문장 경계는 읽기 단위. 술어·대상·조건의 자동 연결 및 전체 명제의 진위는 미평가 |
| H3 검토 부담 | 선택 검색과 질의·결과·오류 기록 | 쿼리 수와 사람의 검증 시간은 다름. 사용자 실험 없음 |
| H4 개별 신호와 근거 | 유형 중복 제거, 검출 방식·원문 구간·근거·기준과 출처, JSON | 구조 검사로 근거의 의미적 적합성이나 사용자 효용을 입증할 수 없음 |

## 로컬 실행

저장소 루트에서 Python 환경에 `requirements.txt`를 설치한다. 체크포인트에 따라 PEFT 등 모델별 의존성이 필요하다. 로컬 활성 모델은 기존 `.scamguardian/active_models.json` 설정을 따른다. 기본 모델이 캐시에 없으면 라이브러리가 모델 파일을 내려받을 수 있다. 오프라인 검산에는 `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`을 설정한다. 가중치나 운영 데이터베이스를 공개하지 않는다.

1. FastAPI에 서비스용 DB를 연결한다. 로컬 SQLite는 `SCAMGUARDIAN_SQLITE_PATH`로 지정한다. API 인증은 유지한다. 해당 DB에 등록된 유효한 서비스 키를 웹 서버 전용 환경변수 `SCAMGUARDIAN_INTERNAL_API_KEY`로 제공한다. 공급자 키와 별개다.
2. 루트에서 `python -m uvicorn api_server:app --host 127.0.0.1 --port 8000`을 실행한다. 오프라인에서 선택적 SBERT 워밍업이 실패하면 화자 프로필 비교를 검증할 수 없다.
3. 별도 터미널의 `apps/web`에서 Node 22로 `npm ci` 후 `npm run build && npm start`를 실행한다. 서버에 `AUTH_SECRET`, 로컬 주소에 맞춘 `SCAMGUARDIAN_API_URL=http://127.0.0.1:8000`과 내부 키를 설정한다. 신뢰할 수 있는 로컬 호스트에서만 `AUTH_TRUST_HOST=true`를 사용한다. 브라우저에서 http://127.0.0.1:3000/ 으로 접속한다.
4. 비회원 또는 로그인 후 P53 편집문을 선택해 예시를 넣고 분석한다. 결과 JSON에 **입력 원문이 포함된다.** 개인정보를 제거하고 다운로드한 파일의 공유 범위를 확인한다.

## API와 CLI

`GET /api/context-capabilities`는 모드 및 공급자 사용 가능 여부 두 개만 공개한다. 웹은 전송 전에 이 응답을 확인한다. 기존 서버가 새 모드를 무시하면 기존의 LLM 경로가 작동할 수 있으므로 지원 여부를 확인할 수 없는 서버에는 본문을 보내지 않는다.

```bash
curl -fsS http://127.0.0.1:8000/api/context-capabilities
# mode=context 지원 확인 후 실행
curl -fsS http://127.0.0.1:8000/api/analyze \
  -H "X-API-Key: $SCAMGUARDIAN_INTERNAL_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"mode":"context","text":"할인행사 종료 7일 후, 지난 1월 시간제한 할인상품의 판매가가 행사 가격과 같은 경우는 총 535개 중 96개 (17.9%)이다.","skip_verification":true,"allow_claude":false,"allow_search":false}'
```

`text`는 원문 그대로 최대 4,000 Unicode 코드 포인트이며 기존 어뷰즈 가드도 적용된다. URL·경로 문자열을 미디어로 열지 않는다. `source`, 심층 모드와 RAG는 이 경로에서 받지 않는다. 기존 요청에서 `mode`를 생략하면 종전 처리와 응답이 유지된다. **기존 모드의 LLM·파일 전송 정책은 별도**다.

- Claude는 `allow_claude=true`, `SCAMGUARDIAN_CLAUDE_VERIFY_GATE=1`, LLM 활성 설정과 서버의 Anthropic 키가 모두 필요하다. 기존 Haiku 설정으로 본문만 1회 이내 전송한다. 응답은 검토 필요·비검증 대상·불확실 중 하나다. 호출 장애나 미확정이면 검토를 계속하고 동의하지 않은 검색은 수행하지 않는다.
- Serper는 `allow_search=true`, `skip_verification=false`, `SCAMGUARDIAN_CONTEXT_SEARCH=1`과 서버의 Serper 키가 필요하다. 전화번호·계좌 등 식별자가 질의에 포함될 수 있다. 각 서비스의 토큰 또는 검색 비용이 발생할 수 있다. 검증 후보 상한은 개체 수 기준이며 실제 호출 수와 다르다.
- CLI는 `python run_analysis.py --context --text '…'`로 같은 분석 함수를 실행한다. `--allow-claude`와 `--allow-search`로 전송을 각각 허용한다. stdout은 JSON, 모듈 로그는 stderr다. CLI는 로컬 전용으로 웹 인증·어뷰즈 가드를 거치지 않는다.

## 응답 해석

1. `gate`는 콘텐츠 분류의 실행 강도만 기본·표준·확장으로 표시한다. 내부 버킷과 점수를 판정으로 공개하지 않는다. 기존 프로필의 0/8/15 상한에서 검토가 요청되면 기본 경로도 최대 8개를 확인한다. 검증 대상이 없거나 검색 미요청이면 상한은 0이다. `claude_status=not_requested`인 경우 `UNCERTAIN`은 로컬 기본값이다.
2. `targets`는 문장부호와 줄바꿈 기준 검토 구간, `entities`는 추출 결과다. 위치는 Unicode 코드 포인트 기준 0부터 시작하는 반열림 구간이다. 일치하지 않는 중복 문구의 위치는 추정하지 않는다. `modules`에서 유형 분류 생략과 GLiNER 실패를 구분한다. `relations=[]`와 `relation_status=not_implemented`는 관계를 자동 복원하지 않았다는 뜻이다.
3. 기본 규칙은 매번 실행한다. `external.status`는 미요청(not_requested), 게이트 생략(skipped), 질의 미생성(no_query), 공급자 미설정(not_configured), 실패(failed), 일부 처리(partial), 빈 검색 결과(insufficient), 후보 확보(results)를 구분한다. 질의와 반환 문구·URL은 검토 후보로만 보존한다. 경로 오류는 빈 검색 결과로 바꾸지 않는다. 검색 도중 일부 실패하면 쿼리 기록은 유지하고 해당 검증기의 신호는 채택하지 않는다.
4. 기존 신호 통합기로 같은 유형을 합치고 근거와 관련 질의는 유지한다. `external.stance`는 미평가 또는 검색 근거 부족이다. 화면의 지지·반박 표기는 향후 판정용으로 예약돼 있다. 현재 검색기는 지지나 반박 판정을 생성하지 않는다.
5. `signals`의 출처는 판단 기준의 출처이며 검색 URL은 `external.queries[].results`에 따로 둔다. 위치는 확인된 일치 구간에만 부여한다. `limitations`와 각 단계 부분 완료 표시를 함께 확인한다.

## 실제 확인 범위

[공정위·소비자원 원자료](https://m.korea.kr/briefing/pressReleaseView.do?newsId=156762385&pWise=mSub&pWiseSub=C3)와 [P53 출처·편집 내역](https://github.com/mp-juns/ContextualDeception/blob/faee4ca4d5833095d1debc96f04efa3c6bc86303/experiments/P53_integration/README.md)은 참조용이다. 웹에서 원자료를 고정 근거로 재생하지 않는다. 준거 수치와 참조 라벨은 모델 입력에 포함하지 않았다.

- WSL Ubuntu 26.04, RTX 5070 Ti, 기존 로컬 콘텐츠 게이트와 GLiNER, Next.js 프로덕션 빌드와 실제 FastAPI를 연결했다. 브라우저에서 [C01](context/C01.json), [C02](context/C02.json), [C05](context/C05.json) 모두 HTTP 200과 내려받은 JSON의 응답 일치를 확인했다. 공통으로 시점 두 구간 [8,12), [14,19)을 추출했다. 비율에 대한 수치 귀속과 외부 근거 판정은 없었다. [CLI 대조](context/C01-cli.json)는 검색 키와 서버 스위치를 끈 상태로 `--allow-search`를 지정했다. 날짜만으로 질의를 생성하지 않아 전송 0회였다.
- [P54](https://github.com/mp-juns/ContextualDeception/blob/faee4ca4d5833095d1debc96f04efa3c6bc86303/experiments/P54_claude_gate/README.md)의 Haiku 1회 배치(검토 6/6, 대조 2/2)는 이전 단독 게이트 진단이다. 이번 서비스 점검에서 Claude·Serper 실호출은 0회다. 공급자 응답 및 오류 분기는 단위 테스트에서 대역으로 확인했다.
- `python -m pytest -q tests/test_context_analysis.py tests/test_gate.py tests/test_verification_gate.py tests/test_detection_report_schema.py tests/test_text_rules.py tests/test_verifier_rule_signals.py`로 주요 계약을 확인한다. 브라우저 검사는 로컬 웹과 API를 띄우고 별도 임시 폴더에 `scripts/context_smoke.mjs`를 복사한 후 그 폴더에서 `npm install playwright@1.56.1`, `npx playwright install chromium`, `node context_smoke.mjs`를 실행한다. 필요하면 `WEB_PORT`, `CHROMIUM_PATH`, 기존 빈 디렉터리 `SMOKE_OUTPUT`을 지정한다. 외부 전송을 선택하지 않는다.
