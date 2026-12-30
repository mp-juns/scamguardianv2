# P54 · Claude 검증 필요성 게이트

[8개 입력과 비교표](comparison.csv) · [실제 요청 본문](live/request.json) · [식별자를 제거한 응답](live/response.json) · [시간과 사용량](live/receipt.json) · [정책과 프롬프트](gate54.py) · [P53](../P53_integration/README.md)

2026-12-30 04:34:46 UTC에 claude-haiku-4-5-20251001로 **한 배치 한 번** 요청했다. HTTP 200, 1.809초, 재시도 0회, 입력 1,405토큰과 출력 64토큰. 당시 프로젝트 단가(백만 토큰당 입력 0.80달러, 출력 4달러)로 0.00138달러로 추정했다. 실제 청구액은 확인하지 않았다.

- P53과 같은 6개 문장 모두 VERIFY였다. 정확한 주장도 대조할 수 있다. 이 응답은 어느 문장이 맞는지 알려 주지 않는다.
- 별도로 작성한 인사와 감상은 2개 모두 NO_VERIFIABLE_CLAIM이었다. UNCERTAIN, 오류 대체는 실측 0건이다.
- [공정거래위원회·한국소비자원 통계](https://m.korea.kr/briefing/pressReleaseView.do?newsId=156762385&pWise=mSub&pWiseSub=C3)를 이용한 연구용 편집 입력이다. 2026-05-19, 온라인 쇼핑몰 가격할인 표시방식 개선 권고, 공공누리 제1유형. [출처 및 가공 범위](../P53_integration/README.md) 참조. 모델에는 입력 문장과 분류 지시만 보냈다. 같은 출처 6개와 쉬운 대조 2개를 섞어 한 번에 물어 문장 간 영향을 배제할 수 없다.
- P53은 일반 6건의 검증기를 생략했고 심층 6건은 검증기에 진입했지만 검색어를 만들지 않았다. **P54는 별도 게이트만 실행**했다. 후속 검증·검색·신호 생성은 실행하지 않았다. 서비스 변경 후 통합 성능, 기만 검출, 비용 절감이나 일반화의 증거로 사용하지 않는다.

## 오프라인 검산

저장소 루트에서 실행한다. verify54.py는 P53 입력, P54 요청 순서와 응답, CSV, 토큰과 추정 비용을 대조한다. 로컬 15개 시험은 통제 응답으로 분류·중복 키·예외 정책을 검사한다. 네트워크나 인증이 필요 없다.

~~~sh
python3 -B experiments/P54_claude_gate/verify54.py
(cd experiments/P54_claude_gate && python3 -B -m unittest -v test_gate54 && python3 -B probe54.py --check && sha256sum -c SHA256SUMS)
~~~

당시 호출 명령은 Python 3.12 환경의 python -B probe54.py --once였다. [연결 코드](probe54.py)의 공개판은 의도하지 않은 비용과 기존 출력 변경을 막기 위해 기본 실행을 차단했다. 별도 승인된 재실행에는 P54_SERVICE_SOURCE로 서비스 소스, 환경 변수로 Anthropic 인증과 명시적 유료 호출 허용이 필요하다. 새 결과는 new_live로만 쓴다. 모델 응답이 그대로 반복된다는 보장은 없다.

[지문 대조표](PROVENANCE.tsv)에서 당시 해시와 공개 해시를 구분한다. 요청 헤더와 인증 정보는 포함하지 않는다. 응답의 ID, container, diagnostics, stop_details를 제외했고 모델명, 출력 내용, 종료 이유와 사용량을 원본과 대조했다. 공개판 입력 확인은 P53의 별칭 적용 파일 지문을 사용한다. 실제 출력은 live_stdout.log, 통제 시험은 contract.log다. 공개용 검산기는 당시 비공개 의존 경로의 검사기를 대체한다.
