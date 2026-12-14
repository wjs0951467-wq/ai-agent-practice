# Chapter 02 최종 완료 감사 (2026-12-13)

- 대상 저장소: `C:\dev\ai-agent-practice` (`main`, 기준 커밋 `e600aa9`)
- Python 3.14.6, 기존 Starter Kit 가상환경
- 이번 작업의 외부 호출: 모델 0, 임베딩 0, DB 0, LangSmith 0, Storage 0. DB 쓰기 0
- 이 문서의 "이번"은 2026-12-13 작업을 뜻한다. 이번 변경은 로컬 검증만 끝났고 커밋·Push·배포 전이다.

## 1. 공식 강의안 요구사항과 확인 범위

| 출처 | 확인 방법 | 확인 결과 |
|---|---|---|
| `verification_guide.md` (Lesson 17 Fixture 11개 명령, 판정표 6항목) | 저장소 파일 | 확인 |
| `README.md` (학생용 실행 파일 표) | `upstream/main` 읽기 전용 | 확인 |
| 공식 완료 예제 `completed-examples/advanced-rag/chapter02` (순차 실행 API, `PydanticOutputParser` `RagAnswer`, `validate_sources`, 모델 어댑터, 실행 방식 비교) | `upstream/main` 읽기 전용 | 확인 (B5 정합성 판단 기준으로 사용) |
| 17.5 Advanced, Tool Calling, 17.6 이해도 평가 10개 영역, 실행 정책 | `validation.md` 4~9절에 기록된 항목명 | 항목명만 확인 |
| 공식 강의 본문(B0~B6 원문, 이해도 평가 1~10번 문항 원문) | 저장소·upstream 검색 | **출처 미확인.** 퀴즈 그림은 5장(`images/chapter02_quiz/q1~q5`, 지식 컷오프·환각·RAG·RAG vs 파인튜닝·`{context}`)만 있다. B0~B6 판정은 사용자 지시문 기준이다 |

## 2. 미완료 항목 전수조사

검색어: PARTIAL, HOLD, NOT_RUN, FAIL, NOT_IMPLEMENTED, TODO, FIXME, 미구현, 미완료, 미검증, 승인 대기, 검증 필요, 미산정, 미수집. 대상: Chapter 02 문서·코드·테스트, Starter Kit `BASELINE.md`·`PORTFOLIO.md`·`api/`·`agentic/`, Git 이력.

### 2.1 이미 해결된 과거 기록 (현재 미완료 아님)

| 기록 위치 | 과거 상태 | 해결 근거 |
|---|---|---|
| validation 10.6 B6 최초 판정 | PARTIAL (실제 CRUD NOT_RUN, PDF 링크 NOT_IMPLEMENTED) | 실제 CRUD 11/11, PDF 링크·페이지 이동 PASS (10.6) |
| validation 10.5 원본 PDF 직접 대조 | NOT_RUN | SHA256 일치·텍스트 동일 확인 (10.5) |
| validation 10.7 B5-b LCEL 서비스 통합 | PARTIAL(미구현) | 10.8 구현, 10.9 LIVE PASS |
| validation 10.8 통합 후 LIVE | NOT_RUN | 10.9 PASS |
| validation 10.8 B6 최신 코드 배포 | NOT_RUN | 10.10 e600aa9 Production PASS |
| validation 10.7 Git·배포 | 승인 대기 | e600aa9 Push·배포 (10.10) |
| validation 10.4 B4 최초 Preflight | HOLD | 환경 충돌 해소 후 Trace PASS |
| `BASELINE.md` 127행, `PORTFOLIO.md` 231·267행 (Chapter 01) | 원본 PDF 페이지 링크 미구현, LIVE 검색 후보 UI NOT_RUN | Chapter 02 B6에서 로컬 구현·검증(10.6). Chapter 01 기록은 당시 기록으로 보존하고 수정하지 않았다 |
| stash 초안의 STEP 10 | 구조화 출력 결과를 STEP 10(모델 어댑터)에 기록한 혼동 | 현재 STEP 10은 "Fixture 어댑터 비교 결과 8개 일치", 구조화 출력은 STEP 08로 분리되어 있다. `verification_guide.md`의 `adapter` 명령(두 모델 교체 후 같은 결과)과 일치한다 |

### 2.2 이번 작업 시작 시점의 미완료 항목

| # | 분류 | 항목 | 시작 상태 |
|---|---|---|---|
| 1 | 기본 실습 | STEP 14 (UI 회귀 미수행) | PARTIAL |
| 2 | 확장 실습 | B5 공식 정합성: 순차 실행 경로, `PydanticOutputParser`, 구조화 출처 계약의 서비스 적용 | 차이 존재 |
| 3 | 선택 심화 6-1 | 실행 방식 기록의 파생 지표(오류율·성공당 토큰·최소/최대·첫 텍스트) | 일부 미정리 |
| 4 | 선택 심화 6-2 | 모델 교체 후 계약 유지 | NOT_RUN |
| 5 | 선택 심화 6-3 | Prompt V2 비교 | NOT_RUN |
| 6 | 선택 심화 6-4 | 총비용 | 미산정 |
| 7 | 선택 심화 6-5 | Tool Calling 오류 사례·권한·횟수 제한 (Fixture 5건만 존재, 코드 저장소에 없음) | 일부 |
| 8 | 선택 심화 6-6 | 로컬 모델 비교 | 미착수 |
| 9 | 선택 심화 6-7 | 실행 정책표 (설계값, 실제 설정 미대조) | 일부 |
| 10 | 선택 심화 | B2 strict structured 별도 실행 | NOT_RUN |
| 11 | 선택 심화 | 추가 모델 비교 | HOLD |
| 12 | 선택 심화 | 실제 사용자 데이터·모델 호출 LangSmith Trace | NOT_RUN |
| 13 | 이해도 평가 | 서술형 이해도 평가 | NOT_RUN |
| 14 | 서비스 보완 7-1 | 온라인(비공개 Storage) PDF 제공 | 미구현 |
| 15 | 서비스 보완 7-2 | 출처 검증 고도화(ID 외 검사) | 미구현 |
| 16 | 서비스 보완 7-3 | 답변 완전성 평가 기준(죔줄 재봉상태 누락) | 평가 기준 없음 |
| 17 | 서비스 보완 7-4 | RLS 비활성, Production LIVE·CRUD 미검증, PDF 엔드포인트 무인증 | 한계로 기록만 됨 |
| 18 | Tool Calling | 실제 모델의 자율 도구 선택 | 미검증 |

## 3. 기존 완료 항목의 검증 근거 (재사용, 재실행하지 않음)

| 항목 | 근거 |
|---|---|
| STEP 01~13 | validation 2절 표, Fixture 명령 종료 코드 0, `model_api_calls=0` |
| B0 | 10.2: Python 3.14.6, 개인 DB 계정·스키마 읽기 전용 확인, 기준 SHA |
| B1 | `lesson17_extension.py offline`, 출처 ID·변경 ID·빈 근거 보류, 형식 검증과 사실 검증 분리 |
| B2 | 입력 135 / 출력 79 / 합계 214 토큰, "8개", FALL-01, abstained=false, factual check=True. **사용자 제공 기록**(저장소에 실행 로그 없음), 재호출하지 않음 |
| B3 | 10.3: 합성 지연(0ms·50ms), 워밍업·반복·중앙값·최소·최대, 결과 동일. **합성 지연 기반**이며 실제 모델 성능이 아니다 |
| B4 | 합성 CHAIN Trace Run ID `7e4e2dd2-53af-4dc9-b911-d846aa072aa4`. 새 Trace 전송 없음 |
| B5 | 실제 검색·응답(10.5), 서비스 LCEL 통합(10.8, 25건), 통합 후 LIVE(10.9: 임베딩 1·DB 검색 1·LLM 1, 1,369/577 토큰, Hit@1) |
| B6 | 로컬: 실제 CRUD 11/11, UI 12/12, PDF 링크·페이지 이동, Vite build (10.6). 배포: e600aa9 Production (10.10) |
| 17.5 Advanced 실측 | validation 5절 (Invoke·Batch·Async·Streaming·Streaming 구조화) |
| Tool Calling LIVE | validation 6절 (요청 1회, ToolMessage 반환 1회, 310 토큰) |

## 4. 이번 신규 구현

| 항목 | 내용 | 위치 |
|---|---|---|
| B5 공식 정합 | `RagAnswer` + `PydanticOutputParser`, 공식 출처 계약(`[출처: id]` 단일 표기, 본문 인용 = sources, 미지 ID 우선, 보류 시 인용 금지), 보류 문구 고정, 근거 없으면 모델 미호출. 출력 파서 앞에서 usage·finish_reason·잘림 정보를 먼저 꺼내 유실하지 않는다 | `practice/.../api/structured_rag.py` |
| 공식 순차 실행 경로 | `answer_sequential()`: route → retrieve → chain → 출처 검증 → 응답 (그래프 없음). 서비스 LangGraph·Agent 기능은 그대로 둠 | 같은 파일 |
| 서비스 적용 | `ANSWER_FORMAT=structured`일 때만 `/api/query`가 구조화 계약 사용. 기본값 `text`는 LIVE 검증된 경로 그대로. 잘못된 값은 외부 호출 전 503. 응답 최상위 키 불변, 추가 정보는 `usage.structured`, `usage.citations` | `practice/.../api/index.py` |
| 구조화 출력 지원·미지원 모델 | `prompt_json`(모든 텍스트 모델) / `native_schema`(`with_structured_output`, json_schema strict, include_raw). 미지원 모델에 `native_schema`를 요청하면 `UnsupportedFeatureError`. 자동 대체 없음 | `structured_rag.py` |
| 모델 응답 공통 계약 (6-2) | 문자열·AIMessage(문자열/목록 content)·dict·Pydantic·include_raw를 하나의 `ModelOutput`으로 변환. 오류 코드 INVALID_JSON, MISSING_FIELD, WRONG_TYPE, CONTRACT_VIOLATION, EMPTY_RESPONSE, UNEXPECTED_TOOL_CALL, UNSUPPORTED_OUTPUT. usage 없음(None)과 0을 구분 | `practice/.../api/model_contract.py` |
| 출처 검증 고도화 (7-2) | 결정적 검사 8종. 보고 전용이며 서비스 답변을 바꾸지 않는다. `semantic_grounding`은 항상 NOT_VERIFIED | `practice/.../api/grounding.py` |
| 온라인 PDF (7-1) | 비공개 버킷 서명 URL: Bearer 토큰 필수(미설정 503), 허용 목록, SHA256 기반 객체 키, 공개 버킷·공개 여부 불명 버킷 거부, TTL 30~300초, 페이지 범위 검사, 제공자 오류 문구 비노출. **앱에 연결하지 않음** | `practice/.../api/source_pdf_storage.py` |
| Prompt V1/V2·완전성 (6-3, 7-3) | V1 = 서비스 프롬프트(소스에서 일치 검사), V2 = 일반 규칙 강화(정답 항목을 언급하지 않음). 체크리스트 14항목(죔줄의 재봉상태 포함). 검색 실패(RETRIEVAL_MISS)와 생성 누락(GENERATION_OMISSION) 구분. 보류 적절성, 형식, 출처 정확성, 근거에 없는 수치, 토큰·지연, 비용(단가 입력 시에만) | `chapter02/prompt_eval.py` |
| Tool Calling (6-5) | 요청과 실행 분리. UNKNOWN_TOOL, TOOL_NOT_ALLOWED, PERMISSION_DENIED(쓰기 도구는 허용 목록에 있어도 별도 권한 필요), MISSING_ARGUMENT, WRONG_ARGUMENT_TYPE, ARGUMENT_OUT_OF_RANGE, CALL_LIMIT_EXCEEDED, TOOL_FAILED(예외 대신 결과로 반환), ToolMessage `tool_call_id` 일치 | `chapter02/tool_calling_lab.py` |
| 실행 방식 파생 지표·비용 (6-1, 6-4) | 기록된 값만으로 계산. 기록 없는 최소·최대는 None | `chapter02/usage_report.py` |
| 실행 정책표 (6-7) | 코드·`vercel.json`에서 값 추출. CLI(batch)와 API(순차 경로)가 같은 `RagAnswer` 계약을 내는지 테스트 | `chapter02/execution_policy.py` |
| 로컬 모델 (6-6) | 사전 점검(루프백만), 루프백 OpenAI 호환 어댑터(기존 `langchain-openai` 사용, 새 패키지 없음), 같은 계약으로 검증 | `chapter02/local_model_check.py` |

## 5. 이번 신규 실험 결과 (모두 외부 호출 0)

### 5.1 기존 실제 답변의 오프라인 평가 (6-3, 7-3)

저장소 밖에 보관한 B5 결과 파일(통합 전 10.5, 통합 후 10.9)을 `prompt_eval.py score`로 평가했다. 원문은 저장소에 넣지 않았다.

| 지표 | 통합 전 답변 | 통합 후 답변 |
|---|---|---|
| 체크리스트 포함 | 13/14 (0.929) | 13/14 (0.929) |
| 누락 항목 | 죔줄의 재봉상태 | 죔줄의 재봉상태 |
| 누락 원인 | GENERATION_OMISSION (검색된 3쪽 근거에 있음) | GENERATION_OMISSION |
| 정답 출처(3쪽) 인용 | 예 | 예 |
| 미지 ID / 페이지 불일치 | 없음 / 없음 | 없음 / 없음 |
| 근거에 없는 수치 | 없음 | 없음 |
| 어휘 근거 약함 문장 | "손상된 부품은 사용하지 말고 교체", 맺음 문장 1개 | "훼손된 부품은 …교체", 맺음 문장 2개 |
| 입력 / 출력 토큰 | 1,369 / 455 | 1,369 / 577 |

- 어휘 근거 약함 플래그는 원문 "훼손 시 교체 필수"를 바꿔 쓴 문장과 면책 문장에서 나왔다. 바꿔 쓰기는 어휘 검사로는 오탐이 된다는 한계를 보여 주며, 의미 검증이 아니다.
- V1/V2 실제 비교는 실행하지 않았다. Fixture 결과(합성 답변 V1 0.929, V2 1.0)는 평가기 동작 확인용이며 V2가 더 낫다는 근거가 아니다. V2는 서비스에 적용하지 않았다.

### 5.2 실행 방식 파생 지표 (6-1, `usage_report.py`)

| 방식 | 중앙값(ms) | 처리량(건/초) | 오류율 | 성공당 토큰 | 최소·최대 |
|---|---:|---:|---:|---:|---|
| Invoke | 2,568.880 | 0.779 | 0% | 94.0 | 기록 없음 |
| Batch | 1,414.102 | 1.414 | 0% | 93.0 | 기록 없음 |
| Async 개선 전 | 1,380.247 | 0.725 | 50% | 92.7 | 기록 없음 |
| Async 개선 후 | 1,307.826 | 1.529 | 0% | 91.8 | 기록 없음 |

- 워밍업: 방식별 1회, 반복: 3회, 회차당 2건(5.2).
- Streaming(5.4, 3회): 첫 조각 중앙값 978.994ms(최소 855.549, 최대 1,042.262), 전체 중앙값 1,081.104ms(최소 987.878, 최대 1,151.764), 첫 조각 이후 중앙값 109.502ms. 5.4의 첫 텍스트 시간은 기록 없음.
- Streaming 구조화(5.6): 첫 조각 2,650.191ms, 첫 텍스트 2,651.066ms(차이 0.875ms), 전체 2,789.793ms.
- 2026-12-11 세션 토큰: 5·6절 기록 합계 2,593, 9절 기록 2,702. 차이 109는 원인을 확인할 수 없다(워밍업·일부 Streaming usage 미수집 기록과 관련 가능성, 추정하지 않음).

### 5.3 비용 (6-4)

- 기록된 전체 토큰(12개 기록, B2·B5 포함): 6,577. 입력·출력이 구분된 기록: 입력 3,641 / 출력 1,536.
- 비용: **NOT_COMPUTED.** `gpt-6-luna`의 승인 단가가 확인되지 않았다. 단가를 받으면 `python usage_report.py --price-in X --price-out Y`로 계산한다. 입력·출력 구분이 없는 기록(5.2 Invoke·Batch·Async 개선 전)은 계산에서 빼고 목록으로 표시한다.

### 5.4 로컬 모델 사전 점검 (6-6)

| 항목 | 결과 |
|---|---|
| Ollama 실행 파일 / 기본 설치 폴더 / 11434 포트 | 없음 / 없음 / 닫힘 |
| `langchain-ollama` | 미설치 (불필요: 루프백 OpenAI 호환 어댑터 사용) |
| RAM / GPU | 31.4 GB / NVIDIA GeForce RTX 5060 Laptop GPU (VRAM 용량은 확인하지 않음) |
| Python 호환 | 어댑터는 기존 `langchain-openai 1.8.6`만 사용, Python 3.14.6에서 테스트 통과 |

실행 조건: 런타임 설치와 모델 다운로드(별도 승인) 후 `python local_model_check.py run --approved --model <이름>`. 합성 근거 1건으로 같은 `RagAnswer` 계약을 검증한다.

### 5.5 실행 정책표 (6-7, `execution_policy.py` 출력, 코드 값 기준)

| 항목 | 로컬 일괄 처리 | 온라인 API |
|---|---|---|
| 실행 방식 | Batch(`max_concurrency` 2) · Async · Stream 측정 스크립트 | 요청당 Invoke 1회(`POST /api/query`, LangGraph 노드 안의 LCEL 체인) |
| 동시성 상한 | 클라이언트 측 2 | 요청 단위. 프로세스당 LIVE 누적 상한 `LIVE_MAX_REQUESTS`(미설정 시 상한 없음, 잘못된 값은 0) |
| 제한 시간 | 모델 요청 20초 | 임베딩 15초 · DB 15초 · 모델 20초, Vercel 함수 최대 120초 |
| 호출 한도 | `--approved` 없으면 외부 호출 0 | 질의당 LLM 1·임베딩 1·DB 검색 1 (근거 없으면 LLM 0) |
| 오류 처리 | 개별 실패 기록, 오류율 집계 | 503 + trace_id, 설정 오류는 외부 호출 전 503 |
| 재시도 정책 | max_retries=0 | max_retries=0, PostgREST 재시도 끔 |
| Streaming | 측정에서 사용 | `/api/query` 없음, Agent 경로만 스트림 |
| 토큰·비용 관리 | max_tokens=400, usage 기록 | CHAT_MAX_TOKENS 기본 800 (1~4000), 응답 usage에 토큰·finish_reason·truncated |
| 응답 계약 | `RagAnswer` | mode·route·answer·sources·usage 불변, structured 모드는 같은 `RagAnswer` |

CLI와 온라인 API가 같은 계약을 내는지는 `test_cli_batch_and_api_path_share_the_answer_contract`로 확인했다.

### 5.6 B3 보완 측정 (합성 지연 0ms·50ms)

B3 보완 측정(2026-12-13, `lesson17_extension.py measure --delay-ms 0|50`, 워밍업 2·반복 5·회차당 3건, 모델 호출 0, DB 쓰기 0, 합성 지연):

| 실행 방식 | 0ms 중앙값 (최소~최대) | 50ms 중앙값 (최소~최대) | 결과 일치 |
|---|---|---|---|
| Invoke x3 | 1.67 (1.36~2.03) | 154.96 (154.90~156.33) | True |
| Batch(c=2) | 3.69 (3.41~3.77) | 105.60 (104.54~107.64) | True |
| Async x3 | 4.10 (3.70~6.11) | 61.80 (60.74~63.45) | True |
| Stream 첫 조각 / 전체 | 0.61 / 0.64 | 52.36 / 65.42 | True |

지연이 0ms이면 동시 실행의 준비 비용 때문에 Batch·Async가 Invoke보다 느리고, 50ms이면 대기 시간이 겹쳐 Async < Batch < Invoke 순이 된다. 합성 지연 결과이며 실제 모델 성능이 아니다.

## 6. 기존 상태와 최종 상태

> 2026-12-13 2차 갱신: 아래 "최종" 열은 1차 감사 시점 값이다. 이후 바뀐 항목은 15절 표가 우선한다.

| # | 항목 | 기존 | 최종 |
|---|---|---|---|
| 1 | STEP 14 | PARTIAL | PASS (UI 회귀 12/12 실행 근거) |
| 2 | B5 공식 정합 | 차이 존재 | 오프라인 PASS. structured 모드 LIVE는 NOT_RUN(승인 필요) → 15절: LIVE PASS |
| 3 | 6-1 파생 지표 | 일부 | PASS (기록 기반 계산. 기록 없는 값은 기록 없음으로 표시) |
| 4 | 6-2 모델 교체 계약 | NOT_RUN | Mock 모델 5종 PASS. 실제 모델 비교 HOLD |
| 5 | 6-3 Prompt V2 | NOT_RUN | 평가기 PASS, 실제 A/B NOT_RUN(승인 필요) |
| 6 | 6-4 총비용 | 미산정 | 계산기 PASS, 비용은 NOT_COMPUTED(단가 미확인) |
| 7 | 6-5 Tool Calling | 일부 | 오프라인 계약 PASS. 자율 도구 선택 LIVE 미검증 |
| 8 | 6-6 로컬 모델 | 미착수 | 사전 점검·어댑터 PASS. 실행 NOT_RUN(런타임 없음) |
| 9 | 6-7 실행 정책 | 설계값 | 코드 값 기반 표 + 계약 공유 테스트 PASS |
| 10 | B2 strict structured | NOT_RUN | `native_schema` 경로 Mock PASS. 실측 NOT_RUN |
| 11 | 추가 모델 비교 | HOLD | HOLD (승인 모델 목록·예산 없음) |
| 12 | 실제 LangSmith Trace | NOT_RUN | NOT_RUN (새 Trace 금지) |
| 13 | 서술형 이해도 평가 | NOT_RUN | NOT_RUN. 학습용 해설 작성(8절, 사용자 점수 아님) |
| 14 | 온라인 PDF | 미구현 | Mock PASS, 미연결. 실제 Storage NOT_RUN(승인 필요) |
| 15 | 출처 검증 고도화 | 미구현 | 결정적 검사 PASS(보고 전용). 의미 검증 NOT_VERIFIED |
| 16 | 답변 완전성 | 기준 없음 | 체크리스트·원인 구분 PASS. 실제 개선은 미검증 |
| 17 | 보안 한계 | 기록만 | 위험·개선안 정리(13절), 신규 경로 보안 테스트 PASS. 실제 변경 NOT_RUN |
| 18 | 자율 도구 선택 | 미검증 | 미검증 |

## 7. 구현 위치와 테스트

| 파일 (신규 / 수정) | 테스트 | 건수 |
|---|---|---:|
| `practice/.../api/model_contract.py` (신규) | `tests/test_structured_contract.py` | 49 (구조화 체인·서비스 모드 포함) |
| `practice/.../api/structured_rag.py` (신규) | 같은 파일 | — |
| `practice/.../api/index.py` (수정: `ANSWER_FORMAT`, structured 분기) | 같은 파일 + 기존 전체 | — |
| `practice/.../api/grounding.py` (신규) | `tests/test_grounding.py` | 9 |
| `practice/.../api/source_pdf_storage.py` (신규) | `tests/test_source_pdf_storage.py` | 19 |
| `chapter02/prompt_eval.py` (신규) | `test_prompt_eval.py` | 9 |
| `chapter02/tool_calling_lab.py` (신규) | `test_tool_calling_lab.py` | 7 (subtests 5) |
| `chapter02/usage_report.py` (신규) | `test_usage_report.py` | 3 |
| `chapter02/execution_policy.py`, `local_model_check.py` (신규) | `test_policy_and_local_model.py` | 6 |

최종 회귀: Starter Kit 498 passed(기존 421 + 신규 77), Chapter 02 47 passed(기존 22 + 신규 25, subtests 30), 합계 545. UI 회귀 12/12, Vite build 통과, pip check 이상 없음, `git diff --check` 이상 없음. 기존 테스트는 수정·삭제하지 않았다.

2차 갱신 후: `test_structured_contract.py` 53(+4, 순차 경로), `test_grounding.py` 10(+1), `test_source_pdf_storage.py` +8(신규 9, 라우터 연결 결정으로 `test_not_mounted_on_the_served_app` 1건 교체 삭제), `test_prompt_eval.py` 11(+2), `test_usage_report.py` 비용 기대값 갱신. Starter Kit 511, Chapter 02 49, 합계 560 passed. UI 회귀 13/13.

## 8. 실제 호출량과 토큰

| 시점 | 모델 | 임베딩 | DB 검색 | DB 쓰기 | 토큰 |
|---|---:|---:|---:|---:|---|
| 2차(2026-12-13, 승인) B5 structured LIVE | 1 | 1 | 1 | 0 | 1,488 / 636 / 2,124 |
| 2차(2026-12-13, 승인) Prompt V1 / V2 | 2 | 0 | 0 | 0 | 1,369 / 444 / 1,813 · 1,512 / 753 / 2,265 |
| 2차 Dry-run 1회차 (의도하지 않은 접속) | 0 | 0 | 0 (읽기 전용 SET 2·SELECT 3) | 0 | — |
| 1차(2026-12-13 감사·구현) | 0 | 0 | 0 | 0 | 0 |
| 10.9 통합 후 LIVE (2026-12-13, 승인) | 1 | 1 | 1 | 0 | 1,369 / 577 / 1,946 |
| 10.5 통합 전 LIVE (2026-12-11, 승인) | 1 | 1 | 1 | 0 | 1,369 / 455 / 1,824 |
| B6 실제 CRUD (승인) | 0 | 0 | 0 | 3 (INSERT·UPDATE·DELETE 각 1, 정리 확인) | — |
| 2026-12-11 Advanced 세션 | 시도 39 | 0 | 0 | 0 | 확인 가능 합계 2,702 |

## 9. 외부 호출 없이 완료한 항목

STEP 14 근거 보완, B5 공식 구조화 계약·순차 경로·서비스 선택 모드, 모델 응답 공통 계약, 출처 검증 고도화, 비공개 Storage 서명 URL(Mock), Prompt V1/V2 평가기와 기존 답변 평가, 답변 완전성 체크리스트, Tool Calling 계약, 파생 지표·비용 계산기, 실행 정책표, 로컬 모델 사전 점검·어댑터, 학습용 해설, 전체 회귀.

## 10. 승인이 필요해 실행하지 않은 항목

| 항목 | 필요한 승인 | 예상 호출량·변경 범위 | 승인 후 실행 명령 (Starter Kit venv) |
|---|---|---|---|
| ~~B5 structured 모드 LIVE~~ | 2차에서 승인·실행 완료(15절) | — | — |
| ~~Prompt V1/V2 실제 비교~~ | 2차에서 승인·실행 완료(15절) | — | — |
| ~~B2 strict structured 실측~~ | 불필요: 사용자 제공 strict JSON Schema 성공 기록으로 정정(15절) | — | — |
| 실제 모델 간 비교 | 승인 모델 목록·예산·질문 수 | 모델 수 × 질문 수, 재시도 0 | `prompt_eval.py live` 방식(저장 근거, LLM만 호출) |
| 로컬 모델 실행 | 런타임 설치·모델 다운로드(수 GB) | 로컬 1회, 외부 0 | `python local_model_check.py run --approved --model <이름>` |
| 온라인 PDF 실제 제공 | 비공개 버킷 생성, PDF 업로드, `SOURCE_PDF_BUCKET`·`SOURCE_PDF_TOKEN` 환경 변수 | Storage 쓰기 1, Production 환경 변수 변경 | 업로드 스크립트 미작성. 라우터 연결은 2차에서 완료(설정 없으면 비활성) |
| `crud_test` RLS | DB 정책 변경 | 스키마 변경 + CRUD 회귀 1회(DB 쓰기) | 정책 SQL 설계는 validation 12.4(미실행) |
| Production LIVE 검증 | 유료 호출 + Production 설정 확인 | 임베딩 1, DB 1, LLM 1 | 미작성 |
| 실제 LangSmith Trace | 신규 Trace 전송 | Trace 1 | `lesson17_extension.py` trace 경로 |
| 비용 산정 | 단가 확인(호출 없음) | 없음 | `python usage_report.py --price-in X --price-out Y` |
| 이번 변경 반영 | 커밋·Push(=Production 자동 배포) | Production 재배포 | `git add <파일>`, `git commit`, `git push origin main` |

## 11. 공식 강의안과 현재 구현의 차이

- 실행 구조: 공식 완료 예제는 그래프 없는 순차 실행이다. 서비스 `/api/query`는 기존 LangGraph(route → retrieve → specialist)를 유지하고 그 안에서 LCEL 체인을 실행한다. 공식 순차 경로는 `answer_sequential()`로 별도 제공하며 테스트로 검증했다.
- 출력 파서: 서비스 기본값(text)은 사용자 정의 파서 `parse_message`(텍스트+usage)이며 LIVE 검증된 경로다. 공식 `PydanticOutputParser`는 `ANSWER_FORMAT=structured`에서 사용하며 LIVE 미검증이다.
- 응답 필드: 공식 예제는 `abstained/cited_ids/validation/chain`을 최상위에 추가한다. 이 서비스는 최상위 계약을 바꾸지 않기 위해 `usage` 안에 넣는다.
- 인용 표기: text 모드는 청크 ID 형태 검사만 한다. 공식 `[출처: id]` 단일 표기 규칙은 structured 모드에서만 적용된다.
- 배포 절차: 공식 안내는 개인 Fork·브랜치·Preview·PR 흐름이다. 현재는 `main` Push가 Production 자동 배포를 일으키는 방식이며, 차이를 없애려고 새 브랜치나 PR을 만들지 않았다.
- Python: 공식 가이드는 3.12, 실습은 기존 3.14.6 환경을 유지했다.

## 12. Chapter 02 범위 밖 후속 과제

- 의미적 근거 검증(LLM Judge, NLI): 이번 범위에서 제외. 결정적 검사만 구현.
- 다중 질문 평가셋 기반 RAG 정확도 측정(Chapter 01 공통 개발셋 NOT_RUN 포함).
- Agent 경로(`agentic/`)의 LIVE 검증, MCP 경로.
- Vercel 다중 인스턴스 환경의 전역 호출 상한(현재 상한은 프로세스 단위).

## 13. 알려진 한계와 보안 검토 (7-4, 읽기 전용 검토)

| 항목 | 위험 | 개선안 | 상태 |
|---|---|---|---|
| `crud_test` RLS 비활성, 정책 0 | 다른 경로(PostgREST anon/authenticated 권한 등)로 테이블이 노출되면 행 단위 보호가 없다 | RLS 활성화 + 서비스 계정 전용 정책, anon·authenticated 권한 회수 확인 | 변경 NOT_RUN(승인 필요) |
| `LIVE_MAX_REQUESTS` | 프로세스 단위 상한이라 서버리스 인스턴스가 여러 개면 전체 상한이 아니다 | 공유 저장소 기반 카운터 또는 플랫폼 요청 제한 | 기록만 |
| POC 토큰 단일 Bearer | 토큰 유출 시 LIVE 호출 가능 | 사용자별 토큰·만료·요청 제한 | 기록만 |
| `/api/source-pdf` 무인증 | 로컬 전용(`SOURCE_PDF_DIR` 설정 시)이며 Production은 비활성 | 온라인 제공은 토큰 필수 서명 URL 경로 사용(`source_pdf_storage.py`) | Production 비노출 PASS(10.10) |
| Production LIVE·CRUD | 실제 동작 미검증(게이트만 확인) | 승인된 1회 검증 | NOT_RUN |
| 출처 검증 | ID·표기·어휘 기반이며 의미 검증 아님. 바꿔 쓰기 오탐, 반대 의미 미탐 가능 | 평가셋 + 별도 판정 | 한계 |
| 원격 PDF 무결성 | 서버가 원격 객체를 다시 해시하지 않음(해시 기반 키에 의존) | 업로드 단계에서 해시 후 키 생성, 주기적 대조 | 한계 |
| 단일 질문 결과 | B5·완전성 평가는 질문 1건 | 평가셋 확대 | 일반화하지 않음 |

이번 신규 경로의 보안 테스트(Mock): structured 모드 잘못된 설정의 사전 차단(외부 호출 0), 서명 URL 경로의 토큰·허용 목록·경로 조작·공개 버킷·오류 문구 비노출, Tool Calling 쓰기 권한 차단, 로컬 모델 원격 주소 거부.

## 14. 최종 판정

| 범주 | 판정 |
|---|---|
| Chapter 02 필수 실습 (STEP 01~14) | PASS (STEP 14 보완 포함) |
| Chapter 02 확장 실습 (B0~B6) | PASS. B2는 사용자 제공 실측, B3는 합성 지연 기반. B5 structured 모드 LIVE는 NOT_RUN |
| Chapter 02 선택 심화 | 부분 완료: 오프라인 구현·검증 PASS. 실제 V1/V2 비교·모델 비교·strict 실측·로컬 모델 실행·비용 산정·실제 Trace는 NOT_RUN/HOLD |
| 기존 부분 구현·미완료 항목 | 18개 중 오프라인으로 해소 가능한 항목은 모두 처리. 남은 항목은 모두 승인 또는 사용자 본인 수행(서술형 평가)이 필요 |
| 기존 서비스 고도화 | 코드·Mock 테스트 PASS. 실제 Storage·RLS·Production LIVE는 NOT_RUN |
| 로컬 검증 | PASS (545 tests, UI 12/12, build) |
| GitHub 반영 | e600aa9까지 반영. 이번 변경은 미커밋 |
| 최신 코드 배포 | e600aa9 Production PASS. 이번 변경은 미배포 |

(14절은 1차 감사 시점 판정이다. 현재 판정은 15.3)

## 15. 2차 갱신: 잔여 LIVE 실험 및 부분 구현 마무리 (2026-12-13)

상세 기록은 [validation.md 12절](validation.md)에 있다.

### 15.1 상태 변경

| # | 항목 | 1차 감사 후 | 2차 후 |
|---|---|---|---|
| 2 | B5 공식 정합 (structured LIVE) | NOT_RUN | **PASS (LIVE 1회)**: 일반 Python 순차 실행(`run_sequential`, 그래프 0회), LCEL 3단계, PydanticOutputParser, 스키마·출처 ID PASS, API 계약 불변, 14항목 중 12. 의미 검증 NOT_VERIFIED |
| 5 | 6-3 Prompt V1/V2 | 실제 A/B NOT_RUN | **실측 1회씩**: V1 11/14, V2 12/14(죔줄 재봉 포함), 토큰 V2 +452, 지연 +1.9초. 질문 1건이라 전반 개선으로 판단하지 않음. 서비스 프롬프트 변경 없음 |
| 4·11 | 모델 교체·추가 모델 비교 | HOLD | HOLD 유지. 준비 표 작성(validation 12.5), 승인 모델 목록·예산 없음 |
| 6 | 6-4 총비용 | NOT_COMPUTED | NOT_COMPUTED 유지(기록 15건 반영, 단가 미확인) |
| 8 | 6-6 로컬 모델 | 실행 NOT_RUN | NOT_RUN 유지. 후보·크기·VRAM 조건표 작성(validation 12.7), 설치·다운로드 없음 |
| 10 | B2 strict structured | 실측 NOT_RUN | **정정**: 사용자 제공 strict JSON Schema 성공 기록(135/79/214 토큰). 재호출 없음 |
| 14 | 온라인 PDF | Mock PASS, 미연결 | **코드 연결 완료(fail-closed)** + React UI + MOCK E2E(UI T3e) PASS. 실제 Storage NOT_RUN |
| 16 | 답변 완전성 | 실제 개선 미검증 | 평가기 오류 2건 수정 후 5개 답변 재채점. 질문 1건에서 V2가 누락 1건을 해소 |
| 17 | 보안 한계 | 위험·개선안 | RLS 정책 SQL 설계(미실행), API 게이트·서명 URL 유출 대책 정리, 전역 호출 상한은 후속 과제 |

### 15.2 실측 호출 (승인 상한 LLM 3·임베딩 1·DB 벡터 검색 1·DB 쓰기 0·LangSmith 0·재시도 0)

LLM 3, 임베딩 1, DB 벡터 검색 1, DB 쓰기 0, LangSmith 0, 재시도 0. 상한 이내. 단, Dry-run 1회차에서 psycopg가 소켓 차단을 우회해 개인 DB에 읽기 전용 SET 2·SELECT 3을 실행했다(벡터 검색·쓰기 0). 이후 Dry-run은 DB 문장 0으로 확인했다.

### 15.3 현재 판정

| 범주 | 판정 |
|---|---|
| Chapter 02 필수 실습 (STEP 01~14) | PASS |
| Chapter 02 확장 실습 (B0~B6) | PASS. B2는 사용자 제공 실측, B3는 합성 지연 기반, B5는 text·structured 모두 LIVE PASS |
| Chapter 02 선택 심화 | 부분 완료: V1/V2 실측 완료. 모델 비교·로컬 모델 실행·비용 산정·실제 Trace는 HOLD/NOT_RUN(승인 또는 단가 필요) |
| 기존 서비스 고도화 | 코드·Mock·UI E2E PASS. 실제 Storage·RLS 변경·Production LIVE는 NOT_RUN |
| 로컬 검증 | PASS: Starter Kit 511 + Chapter 02 49 = 560 passed, UI 13/13, build, pip check, diff check, UTF-8, 비밀값 검사 |
| GitHub 반영 | e600aa9까지. 1·2차 변경은 미커밋 |
| 최신 코드 배포 | e600aa9 Production PASS. 1·2차 변경은 미배포(e600aa9 성공을 이번 코드의 배포 성공으로 보지 않음) |

(15.3은 2차 시점 판정이다. 최종 판정은 16절)

## 16. 최종 판정 (2026-12-13, Chapter 02 개발 종료 시점)

이 절이 Chapter 02의 현재 최종 상태이다. 앞 절과 validation.md의 FAIL·PARTIAL·HOLD·NOT_RUN 기록은 당시 이력이며, 이 절과 다르면 이 절이 우선한다. 근거 상세는 validation.md 12.10.

### 16.1 필수 실습 (공식 강의안 STEP 01~14)

**PASS.** STEP 14는 UI 회귀 실행 근거로 보완했다(1차). 필수 실습은 재실행하지 않았다.

### 16.2 확장 실습 (B0~B6)

**PASS.**

| 단계 | 최종 근거 |
|---|---|
| B0~B1 | 10.2 기록 |
| B2 | 사용자 제공 strict JSON Schema 실측(135/79/214 토큰, 재호출 없음). 저장소에 실행 로그 없음 |
| B3 | 합성 지연 측정(모델 성능 아님) |
| B4 | 합성 체인 Trace 1건(Run ID `7e4e2dd2-53af-4dc9-b911-d846aa072aa4`), 이후 추가 Trace 없음 |
| B5 | text LCEL LIVE(10.9), structured LIVE(12.1) PASS. 질문 1건 |
| B6 | 실제 CRUD 11/11, PDF 링크·페이지 이동, UI 회귀 13/13 |

### 16.3 선택 심화

| 완료 | 미완료 (선택 심화로 분리, 승인 필요) |
|---|---|
| 17.5 Advanced LIVE(Invoke·Batch·Async·Stream, 5절) | 실제 다른 모델과의 계약 유지 비교 (승인 모델·예산 없음, HOLD) |
| Tool Calling 요청·ToolMessage LIVE + 오프라인 계약 | 모델의 자율 도구 선택 검증 |
| Prompt V1/V2 실측 비교(질문 1건) | 다중 질문 평가셋 기반 비교 |
| 파생 지표 계산, 실행 정책표 | 비용 산정 (공식 단가 미확인, HOLD) |
| 모델 응답 공통 계약(Mock 5종), 로컬 모델 어댑터·사전 점검 | 로컬 모델 실행 (Ollama 설치·다운로드 승인 필요) |
| 답변 완전성 체크리스트·원인 구분 | 실제 문서·모델 호출 LangSmith Trace (금지 유지) |
| | 17.6 서술형 이해도 평가: 사용자 본인 수행 항목. 부록 A는 에이전트 해설이며 사용자 답변이 아니다 |

### 16.4 서비스 고도화 (Chapter 02 범위 밖 후속 과제와 구분)

| 완료 (코드·테스트) | 후속 서비스 과제 (미실행) |
|---|---|
| `ANSWER_FORMAT=structured` 선택 모드(기본 text 불변) | 실제 비공개 Storage 버킷·PDF 업로드·환경 변수 설정 |
| 비공개 Storage 서명 URL 라우터(fail-closed) + React UI + MOCK E2E | `crud_test` RLS 적용(설계만, validation 12.4) |
| 결정적 근거 검사(보고 전용) | 전역 호출 상한(현재 `LIVE_MAX_REQUESTS`는 프로세스 단위) |
| 테스트 공통 DB·네트워크 차단, B5 dry-run 모드 | 기존 게이트의 str `compare_digest` 정리(현재도 거부는 유지, 응답 500) |
| | Production LIVE·CRUD 실동작 검증, 의미적 근거 검증, 사용자별 토큰 |

### 16.5 실제 호출 누계 (Chapter 02 문서화 범위)

| 실험 | LLM | 임베딩 | DB 검색 | DB 쓰기 | 토큰 (입력/출력/합계) |
|---|---:|---:|---:|---:|---|
| 10.5 B5 text 통합 전 | 1 | 1 | 1 | 0 | 1,369 / 455 / 1,824 |
| 10.9 B5 text 통합 후 | 1 | 1 | 1 | 0 | 1,369 / 577 / 1,946 |
| 12.1 B5 structured | 1 | 1 | 1 | 0 | 1,488 / 636 / 2,124 |
| 12.2 V1 / V2 | 2 | 0 | 0 | 0 | 1,369 / 444 / 1,813 · 1,512 / 753 / 2,265 |
| B6 실제 CRUD | 0 | 0 | 0 | 3 | — |
| 최종 검수(12.10) | 0 | 0 | 0 | 0 | 0 |

비용: HOLD(NOT_COMPUTED). 공식 단가 미확인. 저장소의 참고 단가는 예산 차단용 NOT_VERIFIED 값이라 비용 기록에 쓰지 않는다.

### 16.6 로컬 검증과 배포

- 자동 테스트 562 passed(Starter Kit 513 + Chapter 02 49), UI 회귀 13/13, Vite build, pip check, `git diff --check`, UTF-8, 비밀값 검사 통과.
- 이 문서 작성 시점: 커밋·Push 전. 배포 결과(커밋 SHA, Production 배포 SHA·URL, 읽기 전용 확인 항목)는 배포 후 별도 보고로 남기며, 문서 갱신만을 위해 다시 배포하지 않는다.

## 17. 선택 심화 최종 실습: 모델 비교·비용·Ollama (2026-12-13)

> 이력 기록. `gpt-6.1-terra` 선정은 19절에서 정정되었고, 현재 유효한 판정은 20절이다.

상세는 validation.md 13절. 기준 커밋 `97d83a3`(Production 배포 Ready, 16절 이후 배포 검증은 별도 보고). 앞 절의 기록은 바꾸지 않았다. 이 절은 16.3·16.5의 아래 항목만 갱신한다.

| 항목 | 16절 상태 | 현재 상태 |
|---|---|---|
| 비용 산정 | HOLD (공식 단가 미확인) | **완료(기록 기반)**: 공식 단가(developers.openai.com, 2026-12-13 확인) × 입력·출력 구분 기록 17회 = 0.0024855 USD. 구분 없는 5.2 기록·임베딩은 HOLD |
| 다른 모델 비교 | HOLD (승인 모델·예산 없음) | **준비 완료, 실행 HOLD**: 비교 모델 `gpt-6.1-terra` 선정, 스크립트·테스트·preflight PASS. 호출 승인 대기(1회, 최대 0.012 USD) |
| 로컬 모델 실행 | NOT_RUN | **준비 완료, 실행 HOLD**: PC 자원 적합, `qwen2.5:7b`(4.7GB) 선정. Ollama 설치·다운로드 승인 대기 |

- 구현: `model_compare.py`, `test_model_compare.py`(10). Chapter 02 59 passed. 서비스 코드 변경 없음.
- 이번 단계 외부 호출: 모델·임베딩·DB·LangSmith·Storage 모두 0.
- 결과표의 기존 모델 열은 12.1 실측 기록이다. 비교 모델·Ollama 열은 실행 전이므로 판정하지 않는다.

## 18. 선택 심화 최종 실측 결과와 Chapter 02 종료 (2026-12-14)

> 이력 기록. Luna·Ollama 실측은 유효하다. "다른 API 모델 비교" 행은 19절에서 HOLD로 정정되었고, 현재 유효한 판정은 20절이다.

상세는 validation.md 14절. 17절의 "실행 HOLD" 항목을 아래와 같이 갱신한다(17절 기록은 보존).

| 항목 | 17절 상태 | 최종 상태 |
|---|---|---|
| 기존 모델 같은 조건 재측정 | 승인 대기 | **완료**: `gpt-6-luna` 1회, 구조화·출처 계약 PASS, 11/14, 4.50초, 0.0004018 USD |
| 다른 API 모델 비교 | 실행 HOLD | **실행했으나 불가**: `gpt-6.1-terra` 403 `PermissionDeniedError`(모델 접근 권한 없음). 대체·재시도 없음 |
| 로컬 모델 실행 | 실행 HOLD | **완료**: Ollama 0.40.22 설치(서명 Valid), `qwen2.5:7b` GPU 실행. 스키마 PASS, 출처 계약 FAIL(근거에 없는 ID) → 보류 |
| 비용 비교 | 기록 기반 완료 | **완료**: 공식 단가 기준 Luna 실측 비용, Terra는 사용량 없음, 로컬은 API 과금 없음 |

- 이번 실측의 실제 API 호출: 2회(성공 1, 거부 1). 기록된 비용 0.0004018 USD(승인 상한 0.0132 USD 이내). 임베딩·DB·LangSmith 0.
- 자동 실행 비활성화(시작프로그램 바로가기를 백업 폴더로 이동), 이번에 시작한 프로세스만 종료, Ollama와 모델은 보존.
- 테스트: Chapter 02 61 passed. 서비스 코드 변경 없음.

**Chapter 02 선택 심화 최종 판정**

| 선택 심화 항목 | 최종 |
|---|---|
| 17.5 Advanced LIVE, Tool Calling, Prompt V1/V2, 파생 지표, 실행 정책, 답변 완전성 | 완료 |
| 비용 분석 | 완료(공식 단가) |
| 로컬 모델 실행 | 완료(질문 1건, 출처 계약 FAIL 결과 포함) |
| 다른 API 모델 비교 | 시도 완료, 접근 권한 없음으로 결과 없음. 권한 확보 시 같은 명령으로 1회 실행 가능 |
| 모델의 자율 도구 선택, 실제 문서 Trace | 미수행(범위 밖으로 종료) |
| 17.6 서술형 이해도 평가 | 사용자 본인 수행 항목 |

이 절로 Chapter 02의 개발과 실험을 종료한다. 모든 결과는 질문 1건 기준이며 모델 전반 성능으로 일반화하지 않는다.

## 19. 비교 모델 선정 정정 (2026-12-14)

17·18절의 `gpt-6.1-terra` 선정은 공식 모델 목록의 등급만 근거로 했고, 강의안 지정 모델이나 교육용 계정 사용 기록에 근거하지 않았다(validation.md 15절). 17·18절은 이력으로 보존하고 아래가 우선한다.

- `gpt-6.1-terra`: 유효한 성능·비용 비교 대상에서 제외. 403 실행은 오류 이력으로만 보존.
- 강의 실습·계정에서 실제 사용한 대화 모델은 `gpt-6-luna`뿐이다(`gpt-4.1-mini`는 권한 오류로 교체된 기록). 강의안 원문의 지정 모델과 강사 허용 모델 목록은 저장소에 없어 확인하지 못했다.
- 유효한 비교: `gpt-6-luna`(API) 대 `qwen2.5:7b`(로컬). 두 실측 결과는 그대로 유지.
- 18절 표의 "다른 API 모델 비교"는 "시도 완료, 결과 없음"이 아니라 **HOLD(강의안·계정 근거가 있는 비교 모델 없음)**로 정정한다.

## 20. 선택 심화 최종 판정과 Chapter 02 종료 (2026-12-14, 현재 유효)

상세는 validation.md 16절. 17~19절은 이력으로 보존하고 아래 판정이 우선한다.

| 항목 | 최종 판정 |
|---|---|
| Luna 실제 실행 (`gpt-6-luna`) | **PASS** |
| Ollama 실제 실행 (`qwen2.5:7b`) | **PASS** |
| Ollama 구조화 출력 | **PASS** |
| Ollama 출처 계약 | **FAIL** (정상적으로 보류 응답 처리) |
| API 대 로컬 모델 비교 | **완료** (`gpt-6-luna` 대 `qwen2.5:7b`) |
| 추가 API 모델 비교 | **HOLD**: 교육용 계정에서 사용 가능한 추가 모델 미확인 |
| 모델별 비용 분석 | **완료**: 확인된 공식 단가와 실측 사용량 기준(Luna 0.0004018 USD/요청, 로컬은 API 과금 없음) |
| `gpt-6.1-terra` 403 | 모델 선정 오류 이력으로만 보존 |

- 비교 스크립트 정정: `model_compare.py`는 승인 목록(`APPROVED_BASE_MODEL`=`gpt-6-luna`, `APPROVED_COMPARE_MODELS`=빈 목록, `APPROVED_LOCAL_MODELS`=`qwen2.5:7b`)에 있는 모델만 실행한다. 공식 단가표에 있다는 이유로는 호출하지 않으며, 승인 목록이 비면 추가 API 비교는 HOLD이고 호출 0이다. 자동 선택·대체 없음.
- 테스트: `test_model_compare.py` 18건(기존 12 유지 + 6 추가), Chapter 02 67 passed. Starter Kit 전체 회귀는 코드 변경이 없어 재실행하지 않았다(513 유지).
- 이번 정정의 외부 호출: 모델·모델 목록 조회·임베딩·DB·LangSmith·다운로드 모두 0.
- 모든 결과는 질문 1건 기준이며 모델 전반 성능으로 일반화하지 않는다.

이 절로 Chapter 02 개발을 종료한다.

## 21. 튜터 공식 Lesson 17.5 추가 실습 반영 (2026-12-14, 현재 유효)

상세는 validation.md 17절. 20절 판정은 그대로 유지하고 아래 항목만 추가한다.

| 항목 | 최종 |
|---|---|
| 공식 benchmarks 동기화 | 로컬 `main`에 `upstream/main`(`2a510e7`) 병합. 충돌 7개를 변경 목적별로 해결(개인 구현 유지 + 공식 변경 추가). 복구 지점 `backup/pre-upstream-sync-20261214`(`12a1f12`). Push·배포는 별도 승인 대기 |
| 공식 결과 재검증 | 저장소 밖 사본으로 실행, 공식 저장 결과와 일치(11:30 24/21/0/3, 회복 5, 회귀 0, v3 V1·V2.0 각 24/24) |
| 자율 Tool 선택 LIVE E2E | **PASS** (개인 실측: LLM 2회, Tool 1회, 4,712.05 ms, 토큰 460/37, 0.0000645 USD, 최종 답변 "안전대 2개가 부족합니다.") |
| 공식 Tool 보안 | 10/10 PASS 유지 |
| 회귀 | Chapter 02 74, Starter Kit 642(기존 513 그대로 + 공식 129), UI 13/13, Vite build, pip check |
| 17.6 서술형 이해도 평가 | 답변지 준비 완료, 사용자 작성 전(NOT_RUN) |
| 17.7 공식 기록 양식 | 모든 항목 기록 확인 |
| 남은 항목 | 17.6 사용자 작성, 추가 API 모델 비교 HOLD, 공식 11:30 async 응답 없음 3건 HOLD(튜터 기록) |

주의: 병합 후 `RAG_DB_BACKEND=postgres`는 공식 STEP 14 학생 DB 경로로 연결된다. 개인 DB 경로는 `RAG_DB_BACKEND=personal`(검색)과 `--personal-db`(적재)로 그대로 사용할 수 있다.

---

## 부록 A. 17.6 이해도 평가 학습 해설

> 에이전트가 작성한 학습용 해설이다. 사용자 본인의 답변이나 점수가 아니다(사용자 기록: 객관식 10/10, 서술형 NOT_RUN). 공식 문항 원문은 확인하지 못해 validation 8절의 10개 영역을 기준으로 작성했다.

| # | 영역 | 핵심 개념 | 답변 예시 (2~3문장) | 관련 STEP / 실습 결과 | 주의할 오개념 |
|---|---|---|---|---|---|
| 1 | 메시지 역할 | System·Human·AI 메시지 | System은 애플리케이션 규칙, Human은 사용자 질문과 데이터, AI는 모델 응답이다. 검색 문서는 신뢰할 수 없는 데이터이므로 Human 쪽에 두고 System 지시와 섞지 않는다. | STEP 02, 서비스 프롬프트(LEGACY_SYSTEM + human JSON) | 문서를 System에 넣으면 문서 속 지시가 규칙처럼 동작할 수 있다 |
| 2 | Prompt Template / Context | 변수 치환, `{context}` | 템플릿은 변수 자리에 값을 넣어 메시지를 만든다. 변수가 빠지면 KeyError로 실패하므로 조용히 빈 값이 들어가지 않는다. | STEP 03, 퀴즈 Q5 그림, 근거 본문의 `{}`가 템플릿으로 해석되지 않음을 테스트 | 근거 본문을 템플릿 문자열에 직접 이어 붙이면 중괄호가 변수로 해석된다 |
| 3 | Runnable / LCEL | `|` 연결, RunnableSequence | 각 단계는 invoke·batch·stream을 공유하는 Runnable이고 `|`로 앞 단계 출력이 다음 입력이 된다. 서비스는 `ChatPromptTemplate | ChatOpenAI | 파서`로 실행한다. | STEP 05·06, 10.8 체인 단계 3개 확인 | LCEL을 쓰면 정확도가 오른다는 생각(구조가 바뀔 뿐 프롬프트·모델이 같으면 결과 품질은 같다) |
| 4 | 직접 Python vs LCEL | 같은 결과, 다른 실행 인터페이스 | 같은 규칙이면 결과가 같아야 하고 이를 비교로 확인한다. LCEL의 이점은 일괄·비동기·스트림·추적을 같은 인터페이스로 얻는 것이다. | STEP 07 (3건 일치), `answer_sequential` | LCEL이 순차 Python보다 항상 빠르다는 생각 |
| 5 | 구조화 출력과 근거 검증 | 스키마 검증 ≠ 사실 검증 | Pydantic은 형식만 확인하고, 출처 ID 검사는 인용 일관성만 확인한다. 내용이 근거와 맞는지는 별도 검증이 필요하며 여기서는 NOT_VERIFIED로 표시한다. | STEP 08·09, B1, B2 factual check, `structured_rag`·`grounding` | 스키마를 통과하면 답이 맞다는 생각 |
| 6 | 모델 어댑터 | 같은 계약, 다른 모델 | 모델이 달라도 같은 입력·출력 계약을 지키면 체인 코드는 바뀌지 않는다. 지원하지 않는 기능은 명시적으로 실패시키고 다른 모델로 자동 대체하지 않는다. | STEP 10, Mock 모델 5종 계약 테스트, 로컬 어댑터 | 어댑터가 모델 품질 차이까지 숨겨 준다는 생각 |
| 7 | Batch / Async | 동시 처리 | Batch는 여러 입력을 동시성 상한 안에서 처리하고, Async는 이벤트 루프에서 대기 시간을 겹친다. 같은 작업량에서 비교해야 한다. | STEP 11, 5.2·5.3 (Async 오류율 50% → 0%) | 이벤트 루프를 반복 생성해도 문제없다는 생각(5.3에서 실패 원인 후보) |
| 8 | Streaming | 첫 조각 vs 전체 시간 | Streaming은 체감 대기를 줄이지만 전체 시간을 줄이지는 않는다. 첫 조각과 첫 유효 텍스트는 다를 수 있고 청크 수는 토큰 수가 아니다. | STEP 12, 5.4 (첫 조각 978.994ms / 전체 1,081.104ms) | 구조화 JSON을 스트림 도중에 검증할 수 있다는 생각(완료 후 검증) |
| 9 | 워밍업·반복·중앙값 | 측정 방법 | 첫 호출의 연결·초기화 비용을 워밍업으로 빼고, 여러 번 반복해 중앙값을 대표값으로 쓴다. 최소·최대로 흔들림을 함께 본다. | B3(합성 지연), 5.2, `usage_report.py` | 1회 측정이나 평균만으로 결론 내리기, 합성 지연 결과를 실제 모델 성능으로 해석하기 |
| 10 | MOCK / LIVE | 외부 호출 분리 | MOCK·FIXTURE는 외부 호출 0으로 개발·테스트하고, LIVE는 승인·토큰·호출 상한이 있을 때만 실행한다. 이전 승인은 새 실험에 재사용하지 않는다. | 모든 테스트의 소켓 차단, LIVE 게이트 403, 10.9 승인 1회 | MOCK 통과가 LIVE 정상을 뜻한다는 생각 |

## 부록 B. 학습 정리

- **LCEL 적용 전후:** 전 `build_messages → ChatOpenAI.invoke → 직접 추출`, 후 `ChatPromptTemplate | ChatOpenAI | parse_message → check_citations`. 입력 토큰이 1,369로 같아 프롬프트가 바뀌지 않았음을 실측으로 확인했다(10.9).
- **구조화 출력과 사실 검증:** `RagAnswer` 통과는 형식, `validate_sources` 통과는 인용 일관성, 의미적 근거는 미검증이다. 세 단계를 섞어 PASS로 적지 않는다.
- **모델 어댑터:** `as_runnable`(invoke만 있는 객체도 체인에 연결), `normalize_output`(응답 모양 통일), `native_schema` 미지원 시 명시적 오류.
- **실행 방식:** 온라인 API는 요청당 Invoke 1회, 로컬 측정은 Batch·Async·Stream. 같은 작업량 비교가 아니면 우열을 말하지 않는다.
- **LangSmith:** 실행 단계·입출력·토큰을 추적하는 관측 도구다. 이 실습에서는 합성 체인 Trace 1건만 보냈고, 실제 문서·질문이 담긴 Trace는 보내지 않았다.
- **Tool Calling과 권한:** 모델은 도구 실행을 "요청"할 뿐이고 실행 여부는 애플리케이션이 허용 목록·인자 검증·권한·횟수 제한으로 결정한다.
- **기존 RAG와 LCEL:** 검색(LangGraph 노드, 개인 PostgreSQL/Supabase)은 그대로이고 생성 단계만 LCEL이다. LCEL은 검색 품질이나 답변 완전성을 바꾸지 않는다(통합 전후 모두 같은 항목 누락).
- **실측과 합성 측정:** B3·Fixture는 합성(재현 가능, 모델 성능 아님), 5절·10.9는 실측(1회성, 일반화 불가).
