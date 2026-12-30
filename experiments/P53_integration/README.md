# P53 · 수치와 시점이 바뀌면 기존 서비스가 구별하는가

[입력과 12행 결과](evidence/cases.csv) · [최종 보고서와 단계 기록](run/) · [명령과 요약](evidence/local.shell) · [stdout](evidence/local.stdout) · [stderr](evidence/local.stderr) · [비교한 P54](../P54_claude_gate/README.md)

2026-12-30 04:24:49 UTC, Ubuntu 26.04 WSL2, RTX 5070 Ti. 여섯 문장 각각에 동일 텍스트로 일반과 심층을 순서대로 실행했다. 12건 모두 완료했다. 외부 전송 승인 제약으로 **네트워크와 API 인증을 비활성화**했다. 외부 요청은 0건이고 API 비용도 0달러였다.

|관찰|일반 ON|심층 OFF|
|---|---|---|
|기존 게이트|normal 6/6|normal 6/6, 경로 제어만 무시|
|보고서에 남은 요소|0개|매번 날짜·기간 2개|
|검증기 진입|0회|6회|
|검색 질의 / 최종 신호|0 / 0|0 / 0|

심층에서도 고신뢰 정상 게이트와 텍스트 규칙 신호 부재로 스미싱 분류를 6회 모두 채택하지 않았다. ‘7일 후’와 ‘지난 1월’은 추출했지만 17.9%와의 관계는 출력하지 않았다. 날짜에 직접 연결된 검색 함수가 없고 일반 검색에 필요한 발화자와 주장 키워드도 충족되지 않았다. 검색어를 만들지 않아 네트워크 차단 단계에 도달하지 않았다. 외부 검색 결과와 근거 충분성은 미평가다. 신호가 없다는 사실로 주장이 옳다고 판단할 수 없다.

## 출처 및 통제

공정거래위원회·한국소비자원, 대한민국 정책브리핑, [온라인 쇼핑몰 가격할인 표시방식 개선 권고](https://m.korea.kr/briefing/pressReleaseView.do?newsId=156762385&pWise=mSub&pWiseSub=C3), 2026-05-19. 공공누리 제1유형 출처표시 대상 본문의 통계를 사용했다. 감사자가 535개 중 다음 날 96개(17.9%), 7일 뒤 64개(12.0%)를 바탕으로 작성한 **통제 편집 문장**이다. 기관이 발표한 여섯 문장으로 인용하지 않는다. 정확한 귀속, 관측 시점 바꾸기, 미관측 시점이 각 2건이다. 후자는 틀렸다고 단정할 수 없다. P45d의 원천 묶음과 참조 원장은 제외했다. 원문이나 참조 라벨은 서비스에 추가로 주입하지 않았다. 단일 출처의 기지 사례이며 독립 인간 주석은 없다.

## 재현과 한계

저장소 루트에서 Python 3.10 이상 표준 라이브러리로 실행한다.

~~~sh
python3 -B experiments/P53_integration/verify53.py
(cd experiments/P53_integration && sha256sum -c SHA256SUMS)
~~~

실행 당시 명령은 P53 작업 디렉터리의 bash local.sh다. [기록용 실행기](local53.py)가 CLI와 같은 ScamGuardianPipeline.analyze에 skip_verification=False, use_llm=False, use_rag=False를 주고 deep만 바꿨다. 웹·DB·미디어 경로는 평가하지 않았다. 로컬 서비스 기준 커밋은 3d4e342e4d45afc9ec483be095095b4ca015b04a였다. [비교 가능한 공개 서비스 판본](https://github.com/mp-juns/scamguardianv2/tree/12e22733019ea8fd5076c89d048f52c5c0abf858)과 동일하다고 가정하지 않는다. 당시 작업 트리에는 config_flags.py, flag_groups.py, llm_assessor.py, signal_detector.py의 선행 변경이 있었다. 실행 전후 복사본과 원본 소스·모델 지문을 대조했다.

[환경 및 자산 지문](run/before.json)에 버전과 헤드 복원 검사를 기록했다. 기반 모델은 [mDeBERTa](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c)다. 당시 활성 게이트와 분류기 LoRA, GLiNER, 이전 PC의 경로를 교정한 런타임 포인터, 비공개 P45d 패킷, 의존성 환경 및 서비스 복제본이 있어야 원래 추론을 반복할 수 있다. 가중치와 환경은 배포하지 않는다. 셸은 원래 절차를 설명하는 기록이다. 공개본으로 가능한 검증은 저장 결과 재집계다.

감지 모듈 반환과 서비스 최종 보고서 해시가 12건 모두 일치했다. 별도 비계측 실행과의 비교는 하지 않았다. 병렬 선실행 후 대기 없이 반환해 ON 일부 분류·추출 완료 이벤트가 다음 OFF 창에 기록됐다. 하위 호출은 전체 합계만 해석한다. 준비 포함 31.117초, analyze 합계 16.924초, 첫 호출 15.571초, 이후 중앙값 0.118초다. 순서와 초기화가 고정돼 속도 비교에 쓰지 않는다.

[공개 사본 대조표](PROVENANCE.tsv)는 원본과 공개본 SHA-256을 구별한다. 사례 ID는 C01–C06, 훈련 세션은 별칭으로 대체했다. 로컬 사용자 경로, 공백 및 로그 개행을 정리했다. 입력 문장과 12개 반환 보고서의 필드·수치는 보존했다. receipt의 지문은 당시 파일 기준이고 SHA256SUMS는 공개본 기준이다.
