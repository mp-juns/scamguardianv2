# 자료 출처, 공개 범위와 재현 방법

[첫 화면](README.md) · [실험 연표](PILOTS.md) · [파일 지문](provenance.tsv)

## 공개한 것과 제외한 것

공개본은 직접 작성한 집계·해설과 이 연구에서 작성한 P29, P36b, P37b의 계약 코드, 가상 단위 테스트, 공개본 검산 도구로 구성된다. [저장소 라이선스](../../LICENSE)는 외부 말뭉치, 논문 및 모델의 재배포 권리를 부여하지 않는다. 공개 접근과 재사용 허가는 별개다.

- 제출 논문 원본, 서비스, 학습·배포 설정은 교체하지 않는다. 기존 연구 디렉터리와 서비스 저장소의 이력은 합치지 않았다. 연구 기록의 기준은 로컬 `0390ab5741f05341f79e1c524a78f9f8db74bdd8`이다. 로컬 연구 Git 식별자는 이 공개 저장소에서 조회하는 커밋이 아니다.
- 비공개 ZIP, AIHub 및 권리 미확인 텍스트·주석, 원문 발췌, 개별 예측, 정답 원장, 검수자 전용 패킷, 환경 파일·인증 정보, 개인 식별자, 모델·어댑터·특징 행렬·대형 로그를 싣지 않았다. 선행연구는 서지·링크와 비교 요지만 남겼다. 실행 실패가 있었던 코드나 실제 추론용 실행기는 운영 후보로 배포하지 않는다.
- `provenance.tsv`의 116개 식별자는 로컬 문서·집계 또는 기존 연구 ZIP의 바이트 SHA-256이다. P01–05는 확보된 네 개의 보고서 ZIP, P06–32는 단계별 대표 기록, 이후는 연구 헌장·결정·설계·보고서 등으로 구분한다. 모든 브리핑 HTML 22건과 선행연구 심사 1건을 포함했다. P03의 번호별 원본은 미확인이다. 지문은 허가받은 보유자의 대조용이며 원본을 복원하거나 진위를 보증하지 않는다.
- `SHA256SUMS`는 이 폴더에서 공개하는 파일의 체크섬이다. 비공개 원본의 해시와 구별한다. 별도 원시 데이터의 해시가 없는 경우 보고서 지문으로 대체 검증했다고 주장하지 않는다.

## 기록별 취득 경로와 통제

아래는 기존 기록에 남은 출처다. 이번 정리에서 원자료를 새로 수집하거나 접근 권한을 재판정하지 않았다. 파일명 뒤 64자 값은 SHA-256, 리비전은 해당 프로젝트의 Git 식별자다.

|단계|취득 경로와 사용 범위|
|---|---|
|P01–09|[한국어 사실 검증 자료](https://github.com/chelsseeey/korean-factcheck-dataset), 브리핑 출처 묶음과 연구용 대조. 개별 사례·원자료의 재배포 권리 미확인. 빈 근거와 오근거를 구분하고 동일 주장의 모든 근거 조건을 묶어 집계한다. 사적 연구 ZIP은 지문만 제공한다.|
|P10·19–22·40|[KLUE](https://huggingface.co/datasets/klue/klue) 리비전 `349481ec73fff722f88e0453ca05c77a447d967c`의 NLI·MRC, 별도 KLUE-DP 공식 훈련 분할. KLUE 배포 조건(CC BY-SA 4.0)과 원천별 조건을 확인해야 한다. P20의 [외부 독해 모델](https://huggingface.co/ainize/klue-bert-base-mrc)은 시험 노출이 불명확하다.|
|P11–13·18·22–28|공식 발표·결정의 버전과 발행 시점 및 새로 작성한 대조를 구분한다. 공개된 [Korean FrameNet](https://github.com/machinereading/koreanframenet) `5606eca7febd8794b126f0ed7c7804efd855992b`의 비상업 조건과 혼합 출처에 유의한다. 외부 서비스의 과거 검색 결과·시점은 동일하게 복원할 수 없다.|
|P14–17|[MeasEval](https://competitions.codalab.org/competitions/25770) 로컬 소스 리비전 `1fa738b6bc9b72c84c88a80344ca3ab39a310a44`. [OA-STM](https://github.com/elsevierlabs/OA-STM-Corpus) 기반. 문헌 단위 분리와 정답 수량 구간을 유지하며 대상·속성·한정어를 평가한다.|
|P29–32|[Claimify](https://huggingface.co/datasets/microsoft/claimify-dataset) `f75404df8b074965b55f5671a9dc1922148e6db4`. CDLA-Permissive-2.0과 기반 BingCheck 응답 권리 구분. [WiCE](https://github.com/ryokamoi/wice) `ddeb6c183665e2a20c5f03c5aa07f03888b9870f`. 주석 ODC-BY, 위키 본문 CC BY-SA, 웹 원문 권리 별도. P29는 가상 계약만 필요하다.|
|P33–35·38–43|[AIHub 71729](https://aihub.or.kr/aihubdata/data/view.do?aihubDataSe=&currMenu=115&dataSetSn=71729&topMenu=100)에서 [이용정책](https://www.aihub.or.kr/intrcn/guid/usagepolicy.do)에 따라 신청. 외부 서비스·제3자에 원문 제공 금지. 안내 7,216문서/17,625이벤트, 표 합계 7,041/17,233, 당시 TL+VL 6,337/15,533을 구별한다. 차이를 임의로 미공개 시험 자료로 추정하지 않는다. 후속 방향 시험은 이 자료의 모델을 사용했으며 별도 사례를 평가했다.|
|P36–37|[FEVEROUS](https://fever.ai/dataset/feverous.html)와 [논문 v3](https://arxiv.org/pdf/2106.05707v3). 주석 train 71,291·dev 7,890, dev 근거 집합 8,681 중 문장 전용 3,745집합·3,644주장. 원문 스냅샷 미확보. 공개 코드는 합성 구조만 처리한다.|
|P38–44|원문과 어순·역할을 바꾼 편집문은 같은 가족으로 센다. 방향과 외부 사실 일치 여부를 따로 채점한다. 감사자 전용 변형·정답, 과거 모델 헤드와 원천별 권리 미확인 자료는 배포하지 않는다.|
|P45–48|[공정거래위원회 가격 조사](https://m.korea.kr/briefing/pressReleaseView.do?newsId=156762385&pWise=mSub&pWiseSub=C3). P45d 작성 주장, P46 합성 학습·개발, P47 검수 탈락, P48의 실제 원천 적격성 조사는 각각 다른 단계다.|
|P49–51|[2026년 6월 최근경제동향](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156766301)과 [2026년 4월 산업활동동향](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156764269). 주장과 배경·근거를 분리한다. 확인된 당시 판본과 범위 정보 없이는 URL만으로 입력을 재구성할 수 없다.|

### 데이터와 모델 지문

```text
KLUE nli/validation-00000-of-00001.parquet  b809f8f0aac2a2f41cd095bf15d8dbca9c931d7539390b6ef6241ca976195423
KLUE mrc/train-00000-of-00001.parquet       45fcfd50b99aed4cd55c8c5856e42aa4a5139808cc36b36994b3c1991aca93dd
KLUE mrc/validation-00000-of-00001.parquet  f576c924f471702a6fa3369d314bea2e47545c56736f371a2adb90ed15913738
Claimify data.csv                           2f006e0a49f918bd5eb898e744c260fb3d8b9d4608e59a38225f80d71e5c4979
WiCE test claim                             4c91b9e9590cfcd8f8a0f7288b5ff315af8ade946d7bf26f50fbd671bb86dbe8
WiCE test subclaim                          3202b7bff5979dfbca745f48edd8da5ad166da0886fd15042cc1ab9d2010ee19
WiCE dev claim                              67531ca79bde4c81d3752fb69d9cb0d3d6763de5c3028f548b83ef053a6f8042
WiCE dev subclaim                           4747a5a60c85c0c12cbf1cc7a2ab4bc9279fd4fd01a83d36630b7151330b6f57
mBERT model.safetensors                     876f584f15ebf14887dec17539c114bb99a032e96b9e72507a51c41e205337fc
mDeBERTa NLI model.safetensors              65af59b1ff4450b09ecbf13ca35c840dbf038b26ff8e10e5ea89ca724828ed1e
P50 sealed predictions                      e986f2d900ef20e1cc975b5cecce872f91061311d3099cbee0c4b35731751ded
P50 score                                   93f9954d34052c0a051d062ed44a791f3184d90f2f699c5119161ee453aa33f8
P51 sealed packet                           8dc9f9c370f118657fb2a72949b21b8ac820b5b57a6a6631353827b132251fd0
P51 runtime                                 89c6fddaa4f5ab1dacb5d17a1e0da973f84563695f48235de1525cc1e1e890b7
```

기반 모델은 [Google 다국어 BERT cased](https://huggingface.co/google-bert/bert-base-multilingual-cased/blob/main/model.safetensors), [Microsoft mDeBERTa](https://huggingface.co/microsoft/mdeberta-v3-base/tree/a0484667b22365f84929a935b5e50a51f71f159d), [NLI 고정판](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli/tree/8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c)이다. 마지막 모델의 출력 순서는 지지·중립·모순이다. 중립 점수만으로 외부 자료 전체가 불충분하다고 결론 내리지 않는다.

## 재현의 세 수준

1. **공개 코드** — 루트에서 `python3 -B archive/aeye-p01-p51/verify.py`. 개별 확인은 각 `replay/p29`, `replay/p36b`, `replay/p37b` 폴더에서 `PYTHONHASHSEED=1 python3 -B -m unittest discover -v`를 실행하고 777로 반복한다. 이름이 같은 모듈은 별도 프로세스로 격리한다.
2. **공개 수치** — [results.json](results.json)의 정수 빈도에서 비율·짝 차이·구조적 최소 오류·상태별 분모를 확인한다. 원시 점수, 부트스트랩 표본, 학습 파라미터가 없어 신뢰구간과 예측을 새로 산출할 수 없다.
3. **권한이 필요한 검산** — 원 보유자가 지문과 기록 버전을 대조하고, 원천 가족과 분할, 입력 순서, 후보 예산, 정답 제공 범위를 고정한다. 봉인 예측을 사후 정답과 ID로 결합해 누락·오류까지 원 분모에 둔다. P30은 동일 60% 선택, P31–32는 상위 3개와 부모 완전 여부, P33–34는 동일 표본 및 고유 입력, P38–44는 가족 완전 여부, P45–46은 자동·참조 분리, P50은 채점 가능 범위만 대조한다. 미실행 P47·49·51에는 복원할 모델 점수가 없다. 별도 승인이 필요한 실행·학습은 이 공개본에 포함하지 않는다.
