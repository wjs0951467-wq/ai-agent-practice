# Chapter 02 학생용 검증 기록

## 1. 실행 환경

- 작성자: 전예진
- 실습 기간: 2026-12-09~2026-12-11
- OS: Windows / PowerShell
- Python: 3.14.6
- Python 실행 경로: C:\dev\ai-agent-practice\practice\advanced-rag\instructor-starter-kit\.venv\Scripts\python.exe
- langchain-core: 1.9.0
- langchain-openai: 1.8.6
- pydantic: 2.14.4
- 패키지 의존성 검사: PASS
- Starter Kit 실행 기준 HEAD: ca0ddb1
- 공식 Chapter 02 실습 파일 기준 SHA: 60e3aa1
- 기록 브랜치: chapter02-validation
- Chat Model: gpt-6-luna
- Embedding Model: text-embedding-3-small
- LangSmith Tracing: OFF
- LIVE 실습: 실행 (별도 PM 승인 및 비용 한도 기록 없음)

기존 Starter Kit 가상환경을 재사용하였다.
공식 가이드의 Python 3.12 대신 기존 Python 3.14.6을 유지하였다.
실행 환경과 검증 기록 보존용 Git Worktree는 서로 구분한다. 기존 Starter Kit 환경에 공식 Chapter 02 실습 파일을 추가하여 실행하였으며, 회귀 테스트 결과는 해당 실행 환경을 기준으로 한다.

## 2. 기본 실습 STEP 01~14

| STEP | 실제 출력 및 검증 결과 | 판정 |
|---|---|---|
| 01 | Python 3.14.6, pip check 정상 | PASS |
| 02 | SystemMessage 및 HumanMessage 확인 | PASS |
| 03 | 질문 변수 변경 및 누락 시 KeyError 확인 | PASS |
| 04 | invoke 실행 결과 8개 | PASS |
| 05 | dict, ChatPromptValue, AIMessage, TextAccessor 확인. isinstance(x, str)=True, str(x)=8개 | PASS |
| 06 | LCEL 실행 결과 필요 수량 10개 | PASS |
| 07 | 직접 Python과 LCEL 결과 3건 일치 | PASS |
| 08 | answer=8개, sources=[FALL-01], abstained=False | PASS |
| 09 | A: SCHEMA_ACCEPTED / CONTENT_MATCH=True. B: SCHEMA_REJECTED (sources 필수 필드 누락, abstained Boolean 자료형 오류). C: SCHEMA_ACCEPTED / CONTENT_MATCH=False | PASS |
| 10 | Fixture 어댑터 비교 결과 8개 일치 | PASS |
| 11 | batch 결과 8개, 10개, 근거 부족으로 보류 | PASS |
| 12 | async 결과 일치, stream 조각 8 및 개 확인 | PASS |
| 13 | 기본 테스트 8개, Extension 테스트 12개, 총 20개 OK | PASS |
| 14 | Starter Kit 370 passed, Supabase 읽기 전용 및 Local/Vercel MOCK 검증. UI 회귀 테스트는 별도로 수행하지 않음 | PARTIAL |

기본 Fixture 실습에서 실제 모델 API 호출은 0회이다.

## 3. Extension 오프라인 검증

- 정상 출처 ID 검증: PASS
- UNKNOWN_SOURCE_REJECTED: PASS
- 근거 부족 시 답변 보류: PASS
- 실제 모델 API 호출: 0
- DB 쓰기: 0

### Fixture 성능 측정

| 방식 | 측정 시간 (ms) |
|---|---:|
| Invoke | 24.863 |
| Batch | 4.870 |
| Async | 6.575 |
| Stream first | 1.070 |
| Stream total | 1.120 |

- 모든 결과 일치: True
- 단회 측정 결과이며 실제 모델 성능으로 일반화하지 않는다.

### 자동 테스트

- Extension: 12 passed
- Subtests: 25 passed
- Warnings: 17
- 실행 시간: 0.35초
- Chapter 02 통합 테스트: 20 tests OK
- 통합 테스트 실행 시간: 0.050초
- Starter Kit 회귀 테스트: 370 passed
- 회귀 테스트 경고: 17
- 마지막 회귀 테스트 실행 시간: 29.41초
- 테스트 실패: 0

## 4. 클라우드 및 출처 검증

### Supabase

- 사용 승인을 받은 개인 계정 및 스키마 확인: PASS
- 읽기 전용 조회: PASS
- RAG 테이블 존재: True
- 저장된 청크: 3개
- 합성 벡터 검사: (3, 0.0)

### Local / Vercel Preview

- Health API: PASS
- Regulation MOCK: PASS
- Prevention MOCK: PASS
- embedding_calls: 0
- llm_calls: 0
- 근거 부족 시 답변 보류: PASS

Vercel Preview는 인증된 CLI를 통해 검증하였다.
Preview MOCK 성공은 실제 Vercel-DB-LIVE 연결의 증거가 아니다.
Chapter 02 UI 회귀는 이 기록 이후 10.6에서 수행하였다. 당시 Preview 검증은 MOCK 기준이다.

### 실제 RAG 연계 실습

- 실제 임베딩, 검색 및 답변 생성 실행
- 검색 출처와 메타데이터 보존 확인
- DB 쓰기 없음
- 일반적인 답변 정확도는 별도의 평가가 필요함

## 5. 17.5 Advanced LIVE 실습

### 5.1 단일 Invoke

- 모델: gpt-6-luna
- 답변: 안전대 실제 수량은 8개입니다.
- 반환 타입: AIMessage
- Input Tokens: 54
- Output Tokens: 15
- Total Tokens: 69
- Latency: 2,120.976 ms
- Finish Reason: stop
- 판정: PASS

### 5.2 Invoke / Batch / Async 성능 비교

- 회차당 요청: 2건
- 워밍업: 방식별 1회 요청
- 본 측정: 방식별 3회 반복
- 단위: ms
- 대표값: 중앙값
- 처리량: 초당 성공 요청 수

| 방식 | 중앙값 (ms) | 처리량 (건/초) | 오류율 | 성공 요청 | 기록 토큰 |
|---|---:|---:|---:|---:|---:|
| Invoke | 2568.880 | 0.779 | 0% | 6/6 | 564 |
| Batch | 1414.102 | 1.414 | 0% | 6/6 | 558 |
| Async 개선 전 | 1380.247 | 0.725 | 50% | 3/6 | 278 |
| Async 개선 후 | 1307.826 | 1.529 | 0% | 6/6 | 551 |

### 5.3 Async 안정성 개선

- 단독 LIVE 진단: 2/2 성공
- 단일 이벤트 루프 Fixture 검증: 6/6 성공
- 하나의 이벤트 루프 내 워밍업 및 반복 실행
- LIVE 재검증: 6/6 성공
- 오류율: 50%에서 0%로 개선
- 정답 일치: 6/6
- Input Tokens: 312
- Output Tokens: 239
- Total Tokens: 551
- Usage 미수집 건수: 0

기존 실패 원인은 예외 로그가 없어 확정할 수 없다.
반복적인 이벤트 루프 생성 및 종료 과정에서 비동기 클라이언트 재사용 문제가 발생했을 가능성을 추정하였다.
개선 후 재검증에서는 기존 오류가 재현되지 않았다.
측정 시점과 정답 판정 기준의 차이가 있으므로 일반적인
성능 우위로 확대 해석하지 않는다.

### 5.4 Streaming 성능 측정

| 회차 | 첫 조각 (ms) | 전체 완료 (ms) | 청크 |
|---|---:|---:|---:|
| 1 | 855.549 | 987.878 | 16 |
| 2 | 978.994 | 1081.104 | 16 |
| 3 | 1042.262 | 1151.764 | 16 |
| 중앙값 | 978.994 | 1081.104 | 16 |

- 워밍업: 1회 성공
- 본 측정: 3/3 성공
- 오류율: 0%
- 정답 일치: 3/3
- 첫 조각은 첫 유효 텍스트와 다를 수 있음
- 청크 수는 토큰 수와 동일하지 않음
- Invoke, Batch, Async는 회차당 2건, Streaming은 회차당 1건을 측정하였다. 따라서 네 가지 실행 방식의 전체 시간을 동일 작업량 기준으로 직접 비교하지 않는다.

### 5.5 Streaming Usage

- Input Tokens: 52
- Output Tokens: 38
- Total Tokens: 90
- Reasoning Tokens: 17
- Usage 수집: PASS

### 5.6 Streaming 구조화 응답 계약

- 사전 환경 검증: PASS
- answer: 8개
- sources: [FALL-01]
- abstained: false
- JSON Parsing: PASS
- Schema Validation: PASS
- Source Validation: PASS
- Factual Validation: PASS
- 첫 조각: 2,650.191 ms
- 첫 텍스트: 2,651.066 ms
- 전체 완료: 2,789.793 ms
- 청크: 26개
- Input Tokens: 103
- Output Tokens: 70
- Total Tokens: 173
- Reasoning Tokens: 38
- 종료 코드: 0

JSON 모드와 애플리케이션 검증을 결합한 단일 합성 질문 실험이다.
제공자의 엄격한 JSON Schema 강제 기능 검증과는 구분한다.

## 6. Tool Calling

### FIXTURE 인자 검증

| 사례 | 결과 |
|---|---|
| 정상 인자 | PASS |
| 잘못된 자료형 | PASS |
| 필수 인자 누락 | PASS |
| 음수 수량 | PASS |
| 허용되지 않은 도구 | PASS |

- 총 5/5 PASS
- 모델 API 호출: 0
- DB 접근 및 쓰기: 0

### LIVE Tool Request

- 도구: check_safety_equipment
- item: 안전대
- quantity: 8
- Tool Call Count: 1
- Invalid Tool Call Count: 0
- Latency: 2,419.306 ms
- Input Tokens: 116
- Output Tokens: 27
- Total Tokens: 143
- Tool Request Contract: PASS

### ToolMessage 결과 반환

- 인자 검증: PASS
- 합성 도구 실행: PASS
- 실제 수량: 8
- ToolMessage 전달: PASS
- 최종 답변: 8개
- Content Match: True
- Input Tokens: 131
- Output Tokens: 36
- Total Tokens: 167
- 종료 코드: 0

Tool Calling 전체 모델 호출: 2회
기록된 총 사용 토큰: 310
DB 접근 및 쓰기: 0

도구 선택을 강제하고 이전 요청을 재구성한 실습이다.
자율적인 도구 선택 및 단일 자동화 실행 흐름은 미검증이다.

## 7. 로컬 CLI 및 온라인 API 실행 정책

| 구분 | 로컬 CLI | 온라인 API |
|---|---|---|
| 기본 방식 | Batch | Invoke |
| 동시성 상한 제안 | 2 | 1 |
| 요청 제한 시간 제안 | 60초 | 60초 이내 |
| 실패 처리 | 개별 실패 기록 | 구조화된 오류 반환 |
| 재시도 | 제한적 허용 | 제한적 허용 |
| 인증 정보 | 서버 또는 로컬 환경변수 | 서버 환경변수 |

위 값은 교육용 정책 설계이며 실제 운영 설정으로 적용하지 않았다.
온라인 제한 시간은 배포 플랫폼의 실제 제한을 추가 확인해야 한다.

## 8. 17.6 이해도 평가

- 기초 객관식 이해도 평가: 10/10
- 메시지 역할: 이해
- Prompt Template / Context: 이해
- Runnable / LCEL: 이해
- 직접 Python과 LCEL 비교: 이해
- 구조화 출력 및 근거 검증: 이해
- 모델 어댑터(Adapter): 이해
- Batch / Async: 이해
- Streaming: 이해
- 워밍업 / 반복 / 중앙값: 이해
- MOCK / LIVE: 이해

설명과 힌트를 제공한 객관식 평가 결과이다.
강의안에서 요구하는 독립적인 서술형 답변 및 독립적인 구현 역량 평가와는 구분한다.

- 공식 서술형 이해도 평가: NOT_RUN

## 9. 사용량 및 한계

- 12월 11일 Advanced 실습 모델 요청 시도: 39회
- 확인 가능한 Usage 합계: 2,702 토큰
- 워밍업 및 일부 Streaming 호출 usage 미수집
- 실패 요청의 실제 과금 여부 미확인
- 실제 총비용: 미산정
- 추가 모델 비교: HOLD
- LangSmith 신규 Trace: 합성 CHAIN 1회 PASS (10절 B4 참조). 실제 사용자 데이터 Trace 및 모델 호출 Trace는 NOT_RUN
- 튜터 Prompt V2 동일 조건 재현: NOT_RUN
- 공식 B2 strict structured invoke 별도 실행: NOT_RUN
- 모델 교체 후 실제 계약 유지 비교: NOT_RUN
- Chapter 02 UI 회귀: 수행하여 12/12 PASS (10.6 참조). 실제 DB CRUD와 PDF 원본 링크·페이지 이동도 10.6에서 검증

확인된 토큰 합계는 제공자 청구 총량이 아니다.
측정하지 않은 값은 임의로 추정하지 않는다.
비밀키 및 실제 문서 원문은 기록하지 않는다.

## 10. 확장 실습 B0~B6 최종 검증 (2026-12-11)

B0, B5, B6의 세부 판정 기준은 저장소의 강의안·검증 문서에 정의되어 있지 않다. 해당 단계는 작업 지시문의 범위를 기준으로 판정하였다. B1~B4는 `lesson17_extension.py`의 정의를 따른다.

### 10.1 회귀 오류 수정

| 오류 | 원인 | 수정 |
|---|---|---|
| 변경된 Evidence ID가 빈 sources 반환 | Fixture 모델이 `FALL-01:` 문자열을 고정 검사 | 전달된 근거 줄(`ID: 본문`)에서 수량 8개를 담은 근거의 ID를 사용 |
| 미승인 `live()`가 `CHAT_MODEL`을 참조해 KeyError | 승인 확인 없이 모델 객체 생성 | `live(approved=False)`는 환경 변수 조회, 모델 생성, 외부 호출 없이 2를 반환. CLI는 승인 및 Preflight 이후에만 `approved=True`로 호출 |
| 8개 변형 답변 거부 | `strip() == "8개"` 완전 일치 | 정량 답변 형태를 정규식으로 검증. 숫자 8과 단위 개가 단독으로 있어야 하며 부정, 범위, 근사, 반례, 다른 수량 표현은 거부. 근거 ID와 abstained는 별도로 검증 |

기존 테스트 파일의 기대값은 약화하거나 삭제하지 않았다. 테스트 2건(승인된 경로 목 검증, 미승인 시 모델 미생성)을 추가하였다.

### 10.2 단계별 판정

| 단계 | 상태 | 검증 근거 |
|---|---|---|
| B0 | PASS | Python 3.14.6 기존 가상환경 유지, 기존 worktree 2개 확인, 브랜치 main, origin/main과 0/0 동기 |
| B1 | PASS | `lesson17_extension.py offline` 종료 코드 0. 정상 출처 ID 통과, UNKNOWN_SOURCE_REJECTED, 근거 없음 시 보류, 변경된 ID(FALL-02) 처리. 모델 API 0회, DB 쓰기 0 |
| B2 | PASS (실측값은 사용자 제공) | 이 세션에서는 LIVE를 재실행하지 않았다. 사용자가 제공한 기존 실행 결과: Preflight PASS, 답변 "안전대 실제 수량은 8개입니다.", sources FALL-01, abstained false, 입력 135 / 출력 79 / 합계 214 토큰, DB 쓰기 0. 저장소에는 해당 실행 로그가 없다. 이 세션에서 확인한 것: Preflight PASS(네트워크 0회), 승인 게이트 및 정량 검증 단위 테스트 통과 |
| B3 | PASS (합성 지연) | 아래 10.3 참조 |
| B4 | PASS (합성 CHAIN) | 아래 10.4 참조 |
| B5 | 구분 판정: ① 실제 검색·응답 PASS(질문 1건) ② 서비스 LCEL 통합 PASS(오프라인 테스트 25건, 10.8) ③ 통합 후 LIVE 재검증 PASS(질문 1건, 2026-12-13, 10.9) | 10.5, 10.8, 10.9 참조. ①은 통합 이전의 `ChatOpenAI.invoke` 직접 호출 경로 결과이며 통합 후 코드의 실제 호출 결과가 아니다. 통합 후 코드의 실제 호출 결과는 10.9에 별도로 기록했다 |
| B6 | 구분 판정: 로컬 회귀 PASS / 최신 코드 배포 검증 NOT_RUN | 10.6, 10.8 참조. 실제 DB CRUD 4동작과 삭제 확인, PDF 원본 링크·페이지 이동, UI 회귀 12/12, Vite build. LCEL 통합 후 재회귀: Starter Kit 421 passed, UI 12/12. 기존 Preview에는 최신 코드가 없어 배포 검증은 PASS로 처리하지 않는다 |

### 10.3 B3 성능 측정 (이 세션 재측정)

- 명령: `python lesson17_extension.py measure` (합성 지연 50ms, 워밍업 2, 반복 5, 회차당 3건)
- 모델 API 호출: 0, DB 쓰기: 0
- 실제 LLM 성능이 아니라 합성 지연 기반 실행 방식 비교이다.

| 실행 방식 | 이 세션 중앙값 (ms) | 사용자 제공 측정 (ms) | 결과 일치 |
|---|---:|---:|---|
| Invoke x3 | 154.66 | 154.79 | True |
| Batch(c=2) | 106.31 | 106.97 | True |
| Async x3 | 64.53 | 62.01 | True |
| Stream 첫 조각 | 52.20 | 52.05 | True |
| Stream 전체 | 64.99 | 65.04 | True |

### 10.4 B4 LangSmith Trace

- 최초 Preflight: HOLD (LANGSMITH_PROJECT 없음, LANGSMITH_TRACING 미설정, `.env`의 LANGSMITH_AGENT_* 충돌)
- 조치: `.env` 파일은 수정하지 않고, 실행 프로세스에만 `LANGSMITH_PROJECT=ch02-lesson17-b4-synthetic`, `LANGSMITH_TRACING=true`, AGENT 변수 빈 값을 지정
- 재점검: PREFLIGHT PASS (네트워크 0회)
- 명령: `python lesson17_extension.py trace --approved --env-file <.env>` (1회만 실행)
- Run ID: `7e4e2dd2-53af-4dc9-b911-d846aa072aa4`
- 프로젝트: ch02-lesson17-b4-synthetic, Run 이름: ch02-synthetic-lcel
- LangSmith `read_run` 조회: 성공, status=success
- 모델 API 호출: 0, DB 쓰기: 0, 전송 데이터: 합성 질문 및 합성 응답만
- `trace()`가 Run ID를 직접 생성해 출력하고 조회하도록 수정하였다. 조회 실패 시 HOLD로 종료한다.
- LangSmith 웹 UI 화면에서의 육안 확인은 하지 않았다. API 조회로 기록 존재를 확인하였다.

### 10.5 B5 기존 산업안전 RAG 실제 검색·응답 검증

**판정: PASS (단일 질문 1건). 원본 PDF와의 직접 대조는 후속 작업에서 수행하여 일치를 확인하였다.**

- 질문: "안전대 착용 전 점검사항은 무엇인가요?" (`scripts/eval_questions.example.json`의 공식 예시 질문, 기대 근거 D18.pdf 3쪽, 기준선 Q01과 동일 문항)
- 파이프라인: 기존 `api/index.py`의 LangGraph `graph`를 코드 변경 없이 재사용 (Local LIVE, `RAG_DB_BACKEND=postgres`, legacy, `poc_match_chunks`, Top-K 4, 모델 gpt-6-luna)
- LCEL 범위 구분(실행 당시 기준, 이후 10.8에서 통합됨): 이 실행의 답변 생성은 `api/index.py`의 `ChatOpenAI.invoke` 직접 호출이다. Chapter 02의 LCEL 체인(`lesson17_*`)이나 `agentic/chains.py`의 `answer_chain`을 통과하지 않았다. 따라서 이 결과는 "기존 RAG 서비스 경로의 실제 검색·응답" 검증이며 "서비스 경로 내부 LCEL 통합" 검증이 아니다(10.7).
- 실행 명령: `python b5_real_rag_check.py preflight`, `python b5_real_rag_check.py run --approved`
- 사전 점검: 환경 변수 이름·값 형식, 개인 DB 설정, 승인된 OpenAI 기본 주소, legacy 모드, LangSmith 비활성화를 네트워크 없이 확인. 첫 점검은 HOLD였다(`api/crud.py`의 `load_dotenv`가 제거한 LangSmith 키를 재로딩). import 순서를 고친 뒤 PASS
- 호출 상한을 코드로 강제: 임베딩·LLM HTTP 요청은 각각 1회 초과 및 `api.openai.com` 외 호스트를 전송 전에 차단, 쓰기 계열 SQL은 실행 전에 차단, 읽기 전용 트랜잭션 사용. 차단 동작은 로컬 주소로 오프라인 확인
- 신규 임베딩 생성, 재색인, 스키마 변경: 없음

#### 검색 결과

| 순위 | 청크 ID (SHA256 접두 d0b34baa) | 문서 | 페이지 | 코사인 유사도 | 기대 근거 |
|---:|---|---|---:|---:|---|
| 1 | …:3:0 | D18.pdf | 3 | 0.550841 | Yes |
| 2 | …:1:0 | D18.pdf | 1 | 0.445817 | No |
| 3 | …:2:0 | D18.pdf | 2 | 0.443772 | No |

- 검색 적중: Hit@1 = 1, 기대 근거 페이지 3이 1위. 반환 청크 3개(Top-K 4, 문서 청크 총 3개)
- 기준선 Q01(0.550931 / 0.445946 / 0.443979)과 순위·페이지가 같고 유사도 차이는 약 0.0001 이내
- 청크 ID 접두는 BASELINE.md에 기록된 D18.pdf의 SHA256과 일치

#### 생성 답변과 근거 대조 (페이지 3 청크 원문과 수동 대조)

| 답변 항목 | 페이지 3 청크 근거 | 판정 |
|---|---|---|
| 벨트: D링 고정 재봉사 및 벨트 재봉사 손상 | 있음 | 일치 (원문의 "심한 손상"을 "심하게 마모"로 바꿔 표현) |
| 죔줄: 마모로 인한 직경 감소, 가닥 절단·꼬임, 불에 탐·풀림 | 있음 | 일치 |
| 부속 철물: 훅 스프링 작동, D링 누락·변형, 철물 손상·느슨함 | 있음 | 일치 |
| 작업 시작 전 안전대와 고정장치·연결장치 연결 상태 | 있음 | 일치 |
| 훼손 시 교체 | 있음 | 일치 (답변의 "사용하지 말고"는 원문에 직접 없는 경미한 부연) |
| 죔줄 길이 가능한 2m 이내, 예리한 구조물 접촉 방지 | 있음 | 일치 |
| 제조사 사용설명서 확인 | 있음 | 일치 |
| 출처 표시 | 인용 ID가 검색된 3:0 청크와 일치, 문서 D18.pdf, 3쪽 | 일치 |

- 근거 일치: PASS. 페이지 3 청크에 없는 사실을 새로 만든 항목은 발견하지 못했다.
- 완전성 한계: 원문의 "죔줄의 재봉상태 이상 여부 확인"은 답변에 직접 나오지 않았다. 기준선 Q01 기록과 같은 종류의 누락이며 핵심 답변 PASS, 완전성 개선 대상으로 기록한다.
- 출처 메타데이터 유지: id, source, page, similarity가 모든 반환 근거에 존재하고 답변 인용과 일치. PASS
- 답변 상태: finish_reason=stop, truncated=false, empty_answer=false

#### 호출량과 사용량

| 항목 | 값 |
|---|---:|
| 질문 임베딩 API 호출 | 1 |
| LLM API 호출 | 1 |
| 입력 토큰 | 1,369 |
| 출력 토큰 (추론 117 포함) | 455 |
| 총 입출력 토큰 | 1,824 |
| DB 연결 | 1 (읽기 전용 트랜잭션) |
| DB 벡터 검색(데이터 읽기) | 1 |
| DB 메타데이터 확인 SQL | 3 (신원 확인, 테이블 접근 확인 LIMIT 0, 함수 권한 확인) |
| 세션 설정 SQL | 2 (READ ONLY, search_path) |
| DB 쓰기 (INSERT/UPDATE/DELETE) | 0 |
| DB REST 요청 | 0 |
| LangSmith 전송 | 0 (프로세스에서 키 제거, tracing off) |

- 이번 실행에만 `CHAT_MAX_TOKENS=2000`을 프로세스 환경에 적용 (기준선과 동일, `.env`는 수정하지 않음)
- 직접 `graph.invoke`로 실행했으므로 HTTP 계층의 `LIVE_ENABLED`/`POC_TOKEN` 게이트는 거치지 않았다.
- 결과 JSON(문서 원문 포함)은 저장소 밖 임시 폴더에만 두었고 이 문서에는 원문을 기록하지 않았다.

#### 원본 PDF 대조 (후속 수행)

- `C:\temp\D18.pdf`: SHA256 `d0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b` 일치, 3쪽
- 검색된 청크 3개(1, 2, 3쪽)의 텍스트가 PDF 해당 페이지 추출 텍스트와 공백 정규화 기준으로 모두 동일 (3쪽 489자, 1쪽 284자, 2쪽 356자)
- 답변이 인용한 점검 항목(D링 고정 재봉사, 직경 감소, 훅 스프링, 2m 이내, 예리한 구조물, 제조사 설명서)은 PDF 3쪽 텍스트에 모두 존재
- 따라서 청크 ID의 페이지(3)와 원본 PDF 페이지가 일치한다. 이전 판정의 "원본 PDF 직접 대조 NOT_RUN" 한계는 해소되었다.

#### 한계

- 질문 1건의 결과이며 전체 정확도로 일반화하지 않는다. 수동 대조이고 실제 현장 기준의 독립 검증이 아니다.

### 10.6 B6 UI·실제 DB CRUD·PDF 링크·배포 회귀 검증

**판정: PASS.** 최초 B6 판정은 PARTIAL이었다(실제 DB CRUD NOT_RUN, PDF 링크 NOT_IMPLEMENTED). 사용자 승인 후 아래를 수행하여 PASS 조건을 충족하였다.

| 항목 | 판정 | 근거 |
|---|---|---|
| React UI 구조 확인 | PASS | `src.jsx`(질의·Agent·PDF 등록) + `CrudPage.jsx`(CRUD). JS 테스트 프레임워크는 없어 헤드리스 Edge 자동화 사용 |
| 실제 DB CRUD 4동작 | PASS | 10.6.1 |
| 테스트 데이터 삭제 확인 | PASS | 10.6.1 (삭제 후 독립 조회에서 테스트 행 0건, 기존 행 불변) |
| PDF 원본 링크 구현 | PASS | 10.6.2 |
| PDF 페이지 이동 | PASS | 10.6.2 (Edge PDF 뷰어에서 "3 / 3" 쪽 표시 확인) |
| UI 회귀 | PASS | 12/12 (10.6.3) |
| Vite production build | PASS | 23 modules, 약 240 kB(gzip 75 kB), PDF 링크 UI 포함 상태로 재빌드. 스크래치패드 출력으로 기존 `dist/`는 변경하지 않음 |
| 기존 기능 회귀 | PASS | Starter Kit 396 passed, Chapter 02 22 passed, 실패 0 (10.6.5) |
| Vercel Preview 상태 | PASS (기존 배포 읽기 전용) | 10.6.4. 새 코드는 Preview에 배포되지 않음 |

#### 10.6.1 실제 Supabase(개인 PostgreSQL) CRUD

- 대상: 개인 스키마의 `crud_test` 테이블. 사전 읽기 전용 점검 결과 컬럼 id(bigint, identity ALWAYS), content, created_at, 기존 행 0건, 사용자 트리거 0개, PK 제약 있음. 해당 스키마의 테이블은 `crud_test`와 `poc_chunks`뿐이며 `poc_chunks`는 건드리지 않았다.
- 인증·RLS: 기존 `CRUD_API_TOKEN` 인증을 그대로 사용했다. 이 테이블에는 RLS가 활성화되어 있지 않고 정책도 0개이다. RLS는 변경하지 않았다.
- 경로: 실제 React UI(프로덕션 빌드, `vite preview`) → 로컬 FastAPI(기존 `api/crud.py` 코드) → 실제 DB. 토큰은 `.env`에서 프로세스 내부로만 읽었고 출력하지 않았으며 `.env`는 수정하지 않았다.
- 테스트 식별자: `B6-CRUD-20261211174906-26905`, 생성된 테스트 행 ID: **8**
- 안전장치(코드로 강제): 가드 서버(`b6_guarded_crud_server.py`)가 DB 도달 전에 SQL을 검사한다. 허용은 SET/SELECT, 식별자로 시작하는 INSERT 1건, 그 INSERT가 돌려준 ID에 대한 UPDATE 1건과 DELETE 1건뿐이며 TRUNCATE, DROP, ALTER, 전체 DELETE 등 나머지는 실행 전에 차단한다.
- 가드 음성 시험(쓰기 전): 허용되지 않은 요청 3건(INSERT 이전의 DELETE, INSERT 이전의 UPDATE, 식별자 없는 INSERT)이 모두 차단되었고(HTTP 503) DB 쓰기는 0이었다. 토큰 없는 요청은 401.

| 단계 | 동작 | 결과 | 독립 검증(별도 읽기 전용 연결) |
|---|---|---|---|
| C0 | 사전 확인 | 테스트 행 0건, 기존 행 0건 | - |
| C1 | 잘못된 토큰 | HTTP 401 거부 | - |
| C2 | 인증 + DB 연결(health) + 목록 조회(READ) | 성공 | - |
| C3 | CREATE (INSERT 1건) | ID 8 생성 | 행 1건, 내용 일치. 기존 행 개수·해시 불변 |
| C4 | READ (SELECT) | 화면 목록에 테스트 행 표시 | - |
| C5 | UPDATE 1건 | ID 8 수정 | 변경된 내용 일치 |
| C6 | DELETE 1건 | ID 8 삭제 | 테스트 행 0건. 기존 행 개수·해시 불변 |
| C7 | 인증 해제 | 목록 비움 | - |
| C8 | 외부 호스트 요청 | 0건 | - |

- 11/11 PASS. 서버 가드 기록상 **DB 쓰기 3회**(INSERT 1, UPDATE 1, DELETE 1, 모두 ID 8). 차단된 쓰기 시도 3건은 음성 시험이며 DB에 도달하지 않았다.
- 가드 서버가 처리한 SQL은 32문이다(허용된 쓰기 3 + 차단 3 + 세션 설정·조회 26). 별도 읽기 전용 연결은 사전 점검 2회와 단계별 독립 검증 5회이다.
- 최종 상태: `crud_test` 테이블은 시작 시와 같은 0행이다. 단, identity 시퀀스는 ID 8을 소모했으며 이는 되돌리지 않았다(스키마·시퀀스 변경 없음).
- LLM, 임베딩, LangSmith 호출: 0. 로컬 서버에서만 실행했고 Vercel에서는 CRUD를 실행하지 않았다(코드상 CRUD는 Vercel Production에서만 허용, Preview는 토큰 미설정으로 fail-closed).

#### 10.6.2 PDF 원본 링크와 페이지 이동

- 원본: `C:\temp\D18.pdf`, SHA256 `d0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b` (기대값과 일치), 1,001,321 bytes, 3쪽
- 구현(기존 구조에 추가):
  - `api/source_pdf.py`(신규): `GET /api/source-pdf`(제공 가능한 문서 목록), `GET /api/source-pdf/{name}`(PDF, `inline`, `nosniff`). 허용 목록(`D18.pdf` → 기대 SHA256)에 있는 이름만, 파일 해시가 일치할 때만 제공한다. `SOURCE_PDF_DIR`이 없으면 아무것도 제공하지 않는다. Vercel은 `*.pdf`를 업로드하지 않고 이 변수도 없으므로 노출되지 않는다.
  - `api/index.py`: 라우터 등록 3줄 추가
  - `src.jsx`: 서버가 제공 가능하다고 알린 문서에만 링크 표시. 검색 후보에 페이지 번호 링크(`#page=N`, 새 탭)와 "원본 PDF 열기" 링크. 안내 문구를 "검증된 인용이 아니며 원본 PDF 링크는 해시가 확인된 문서에만 제공"으로 수정
- 검증:
  - 링크 대상: 서빙된 파일의 SHA256이 기대값과 일치, `application/pdf`, `inline`
  - 페이지 이동: 페이지 번호 "3" 클릭 시 새 탭 URL `/api/source-pdf/D18.pdf#page=3`이 열리고 Edge PDF 뷰어가 "3 / 3"쪽, 인용된 "안전대 착용 시 주요 점검사항" 화면을 표시
  - 링크 비노출: 서버가 제공하지 않는 문서, 또는 `available=[]`을 돌려주는 배포(Preview 상황)에서는 링크 0건이고 텍스트 출처·페이지는 유지
  - 단위 테스트 10건(`tests/test_source_pdf.py`): 기본 비활성, 정상 제공, 해시 불일치 거부, 파일 없음, 미등록 이름과 경로 조작 거부, 기준 해시
- 한계: PDF는 로컬(`SOURCE_PDF_DIR` 지정) 서버에서만 제공된다. 배포 환경 제공은 구현하지 않았고 승인 범위 밖이다.

#### 10.6.3 UI 회귀 (헤드리스 Edge, 12개 점검 12/12 PASS)

- 로드·제목·주요 섹션, MOCK 질의(실제 로컬 API), 검색 결과 출처·페이지·합성 자료 고지, PDF 링크 3종과 파일 해시, 페이지 번호 클릭 이동, 링크 비노출, 오류 표시(503, 비JSON 502, 네트워크 실패), LIVE 토큰 입력과 미승인 403, 가짜 API 기반 CRUD 화면, Agent MOCK, PDF 등록 화면, 페이지·콘솔 오류 0건과 외부 요청 0건
- 로컬 서버에 도달한 API: `/api/source-pdf`, `/api/query`, `/api/agent/runs/stream`뿐이며 회귀 실행 중 DB 쓰기는 없었다.
- 스크립트: `b6_ui_regression.cjs`, `b6_real_crud_e2e.cjs`(playwright-core는 저장소 의존성이 아니며 별도 폴더에 설치). 서버는 검증 후 종료하였다.

#### 10.6.4 Vercel Preview (읽기 전용, 재배포·환경 변수 변경 없음)

- `vercel inspect`: Ready, target preview, 2026-12-09 생성. 인증된 CLI로 확인(Preview는 Vercel Authentication 보호)
- `/api/health`: `{"status":"ok"}`. MOCK 질의 HTTP 200, `embedding_calls=0`, `llm_calls=0`
- `/api/crud`(토큰 없음): 503 `CRUD token is not configured` (fail-closed)
- `/api/source-pdf`: 404. 이 Preview는 이번 코드 변경 이전 배포이므로 새 엔드포인트와 PDF 링크 UI는 Preview에 없다. 재배포는 승인되지 않아 수행하지 않았다.

#### 10.6.5 전체 회귀 테스트

| 대상 | 결과 |
|---|---|
| Chapter 02 (pytest) | 22 passed, subtests 25 passed |
| Chapter 02 (unittest) | 22 tests OK |
| Starter Kit 전체 (Chapter 01 포함) | 396 passed, 실패 0 (기존 370 + PDF 10 + CRUD 인증 16) |
| 신규 CRUD 인증 테스트(`tests/test_crud_auth.py`) | 16건. 토큰 미설정 503, 잘못된 토큰 401, CRUD 비활성 시 DB 연결 전 403, 입력 검증. 저장소에 기존 CRUD API 테스트가 없어 추가하였다 |
| Vite build | 통과 |
| `git diff --check` | 이상 없음 |

- 실제 DB CRUD 동작 자체는 단위 테스트가 아니라 10.6.1의 실제 실행으로 검증하였다.
- 커밋, Push, PR, 재배포는 수행하지 않았다.

### 10.7 최종 검수 (Git·배포 전 점검)

이 절은 추가 실행 없이 기존 결과와 저장소 상태를 검수한 기록이다. 확인하지 않은 항목은 PASS로 처리하지 않았다.

#### 최종 판정

| 단계 | 판정 | 비고 |
|---|---|---|
| B0 | PASS | 정의 문서가 저장소에 없어 지시문 기준으로 판정 |
| B1 | PASS | 오프라인 Fixture 체인 |
| B2 | PASS | 실측값은 사용자 제공, 이 저장소에 실행 로그 없음 |
| B3 | PASS | 합성 지연 기반이며 실제 LLM 성능이 아님 |
| B4 | PASS | 합성 CHAIN, Run ID `7e4e2dd2-53af-4dc9-b911-d846aa072aa4` |
| B5-a 실제 검색·응답 | PASS | 질문 1건, 임베딩 1 / LLM 1 / DB 읽기 1 / DB 쓰기 0, 입력 1,369 + 출력 455 = 1,824 토큰 |
| B5-b LCEL 서비스 경로 통합 | PASS (오프라인 테스트로 검증) → 10.8. 이 검수 시점에는 PARTIAL(미구현)이었으며 이후 구현함 | 아래 LCEL 범위 구분은 통합 전 기록 |
| B6 | PASS | 실제 CRUD 11/11, UI 회귀 12/12, 빌드 통과 |

- 테스트(이 검수 시점): Chapter 02 22 passed(subtests 25), Starter Kit 396 passed, 실패 0. LCEL 통합 후 수치는 10.8
- 실제 DB 쓰기는 CRUD 검증의 3회(INSERT 1, UPDATE 1, DELETE 1, 테스트 ID 8)뿐이며 삭제 후 테스트 행 0건, 기존 행 불변
- B5 답변 완전성 한계: 원문의 "죔줄 재봉상태 확인" 항목이 답변에 직접 나오지 않았다. 핵심 답변은 PASS이며 완전성은 개선 대상이다. 질문 1건의 결과로 일반화하지 않는다.

#### LCEL 연결 범위 구분 (통합 전 기록. 현재 상태는 10.8)

| 구분 | 위치 | 상태 |
|---|---|---|
| 독립 실습 스크립트 | `lesson17_lab.py`, `lesson17_extension.py`(B1~B4) | LCEL 실행 검증됨. 서비스 코드(`practice/`)에서 import하지 않음 |
| `/api/query` 서비스 경로 | `api/index.py` (LangGraph 노드, `ChatOpenAI.invoke` 직접 호출) | 통합 전에는 LCEL로 연결되어 있지 않았고 B5 실제 실행은 이 경로였다. 10.8에서 `api/rag_chain.py`의 LCEL 체인으로 교체함 |
| Agent 경로 | `agentic/chains.py`의 `answer_chain`(프롬프트 \| 구조화 출력 모델 \| 파서)을 `agentic/agents.py`에서 사용 | 기존 구현. 테스트는 가짜 모델 기반 오프라인(`tests/test_gate_d_agent.py`)이며 Agent LIVE는 이번에 실행하지 않음 |

- 공식 강의안의 B5가 기존 RAG API 내부 LCEL 통합을 요구한다면 이 시점의 `/api/query`에는 구현되어 있지 않았다. 이후 사용자 지시로 10.8에서 구현하였다. 공식 B5 문구는 저장소에서 확인할 수 없어 지시문 기준으로 기록한다.

#### 보안·데이터 검수

- 비밀값 검사: `.env`의 값을 기준으로 커밋 후보 18개 파일을 검사하여 실제 비밀값(OpenAI·LangSmith 키, CRUD 토큰, DB 비밀번호·호스트·사용자·스키마, Supabase 키, POC 토큰) 일치 0건. 키·토큰·DB URL 형태의 패턴 검사도 0건. 설정 값 이름이 우연히 일치한 경우(`require`, `legacy`, `postgres` 등 일반 값)만 있었다.
- Git 비포함 확인: `.env`, `.venv`, `node_modules`, `dist`, 캐시, `body.json`, 수동 DB 스크립트는 `.gitignore` 대상. 저장소 안에 PDF 파일 없음(`D18.pdf`는 `C:\temp`에만 있음). B5 실행 결과 JSON(문서 원문 포함)은 저장소 밖에 있음
- PDF 제공 API(`api/source_pdf.py`): 허용 목록의 이름만 제공(클라이언트 경로가 파일 시스템에 닿지 않음), 파일 SHA256이 등록값과 다르면 거부, `SOURCE_PDF_DIR` 미설정 시 비활성, 경로 조작·미등록 이름·대소문자 변형 거부 테스트 통과. 주의: 이 엔드포인트에는 인증이 없으므로 공개 배포 환경에 `SOURCE_PDF_DIR`을 설정하지 않는다.
- `crud_test` 테이블은 RLS가 비활성이고 정책이 0개이다. 보안상 제약으로 기록하며 변경하지 않았다. 접근 제어는 `CRUD_API_TOKEN` 인증과 개인 스키마 계정 권한에 의존하고, 코드상 CRUD는 Vercel Production에서만 허용된다.
- 기존에 추적 중인 `collaboration.log`, `workflow_runs.log`, `.env.example`은 이번 변경 대상이 아니다.

#### 로컬과 배포의 기능 차이

| 기능 | 로컬(`SOURCE_PDF_DIR` 지정) | Vercel |
|---|---|---|
| PDF 원본 링크·페이지 이동 | 제공(해시 검증) | 제공하지 않음(`*.pdf`는 업로드 제외, 변수 없음). UI도 링크를 표시하지 않음 |
| 실제 DB CRUD | 검증함 | Preview는 토큰 미설정으로 fail-closed(503). Production 동작은 이번에 검증하지 않음 |
| 실제 검색·답변(LIVE) | 검증함(개인 PostgreSQL) | 개인 PostgreSQL은 로컬 전용이며 Preview는 MOCK 유지 |

- 기존 Preview(2026-12-09 배포)에는 최신 코드(PDF 링크 UI, `/api/source-pdf`, 신규 테스트 대상)가 반영되어 있지 않다. 최신 코드 기준의 Preview 검증은 NOT_RUN이다.

#### 작업 경로 정리 상태

- 추가 worktree `C:\dev\ai-agent-practice-ch02`: 브랜치 `chapter02-validation-pr`(46041b0)는 `main`의 조상이며 작업 트리가 깨끗하고 `main`에 없는 고유 파일이 없다. 삭제는 승인 전이라 수행하지 않았다.
- stash 1개(`Chapter02 work before main sync`): 초안 상태의 Chapter 02 파일 8개이며 현재 파일이 그 상위 버전이다(`check_*` 5개는 줄바꿈 제외 동일, 확장 스크립트와 테스트는 확장됨, 검증 문서의 해당 값은 이미 반영됨). 삭제는 승인 전이라 수행하지 않았다.

#### Git·배포 상태

- 커밋, Push, 배포는 수행하지 않았다(승인 대기). 변경은 모두 로컬 작업 트리에만 있다.
- Vercel 프로젝트 `ai-agent-practice-yj`(읽기 전용 확인): GitHub 저장소 `wjs0951467-wq/ai-agent-practice`와 연결, Production 브랜치 `main`, Root Directory `practice/advanced-rag/instructor-starter-kit`, Framework Vite. 따라서 `main` Push는 Production 자동 배포를 유발한다. Production 변경은 별도 승인이 필요하며 이 확인에서 설정과 환경 변수는 변경하지 않았다.
- 이 문서의 "기존 Preview" 비교는 2026-12-09 배포(`ioojdy0l0`) 기준이다. 이후 생성된 다른 Preview·Production 배포는 코드 수준을 확인하지 않았다.

### 10.8 B5 서비스 LCEL 통합 및 통합 후 회귀 (2026-12-12)

#### 구조 변경 (전 / 후)

```
전: route → retrieve → 근거 구성(build_messages) → ChatOpenAI.invoke → usage·텍스트 추출 → 기존 API 응답
후: route → retrieve → 근거 구성(build_messages)
      → ChatPromptTemplate | ChatOpenAI | RunnableLambda(parse_message)   (LCEL, api/rag_chain.py)
      → check_citations(출처 검증, 위반 시 답변 보류) → 기존 API 응답
```

- LangGraph 구조(route → retrieve → regulation/prevention 노드)는 그대로이며 `specialist` 노드 안의 생성 단계만 교체했다.
- 코드 위치: `practice/advanced-rag/instructor-starter-kit/api/rag_chain.py`(신규: `ANSWER_PROMPT`, `parse_message`, `build_answer_chain`, `check_citations`, `message_text` 이동), `api/index.py`의 `specialist`(체인 호출로 교체)와 `message_text` 정의 제거·import.
- 프롬프트: `build_messages()`가 만든 시스템 문구와 사용자 JSON을 변수로 템플릿에 넣는다. 와이어 상 메시지는 이전과 바이트 단위로 동일하다(기존 `test_gate_c_remediation.py` r13/r14 무수정 통과). 근거 본문의 `{}`는 템플릿 문법으로 해석되지 않는다.
- 출력 파서: `StrOutputParser`가 아니라 `parse_message`를 사용한다. 답변 텍스트와 함께 토큰 사용량(입력·출력·추론), finish_reason, 잘림·빈 답변 플래그를 모두 유지한다.
- 출처 검증: 답변의 `<id>:<page>:<n>` 형태 토큰이 이번 요청에서 검색된 근거에 없으면 `UNKNOWN_SOURCE`로 답변을 보류한다. 가짜 청크 ID를 탐지할 뿐이며 인용 문장이 실제로 그 근거에서 나왔는지는 검증하지 않는다.
- 유지된 것: 질문 분류, 개인 PostgreSQL/Supabase 검색 코드, 임베딩, 점수·순위, 문서·청크 ID·페이지·출처 메타데이터, 근거 없음 시 모델 미호출 보류, MOCK/LIVE 분리, LIVE 승인 게이트, `LIVE_MAX_REQUESTS`, `max_retries=0`(모델 호출 1회·재시도 없음), `CHAT_MAX_TOKENS`, 사용량 집계, React UI, CRUD·PDF 링크.
- API 응답 스키마: 최상위 키 `mode, route, answer, sources, usage`는 그대로다. `usage` 안에 `chain: "lcel"`, `citations: {cited_ids, violations}` 두 키만 추가(추가 전용)했다.
- 행동 변화 1건: 답변이 검색되지 않은 청크 ID 형태를 인용하면 답변이 보류 문구로 바뀐다(이전에는 그대로 반환). 정상 인용·무인용 답변은 변화 없다.

#### 신규 테스트 `tests/test_lcel_service_path.py` (25건, 모두 오프라인)

httpx MockTransport와 소켓 차단 하에서 실제 `ChatOpenAI`/`OpenAIEmbeddings` 객체가 동작한다. 외부 호출은 불가능하다.

| 요구 항목 | 테스트 | 결과 |
|---|---|---|
| MOCK 외부 호출 0 | `test_mock_mode_makes_zero_external_calls` | PASS |
| LIVE 미승인 시 모델 미호출 | `test_unapproved_live_blocks_before_any_model_or_retrieval_call`, `test_live_request_cap_blocks_before_any_call` | PASS |
| Mock 모델로 서비스 경로 생성 | `test_mock_model_generates_through_service_path_without_network` | PASS |
| LCEL 체인 호출 횟수 | `test_service_path_calls_the_lcel_chain_exactly_once`, `test_chain_is_prompt_model_parser_sequence` | PASS |
| 출처 메타데이터·순위 보존 | `test_source_metadata_and_ranking_preserved` | PASS |
| 구조화 API 응답 | `test_api_response_schema_is_additive_inside_usage_only` | PASS |
| 근거 없음 보류(모델 미호출) | `test_no_evidence_holds_without_calling_the_model` | PASS |
| 모델 오류 처리 | `test_provider_errors_return_503_with_trace_and_no_leak`, `test_model_call_cap_is_one_request_and_no_retry` | PASS |
| usage 보존 | `test_usage_survives_the_output_parser`, `test_parse_message_keeps_provider_metadata`, `test_truncated_answer_flag_preserved` | PASS |
| 호출 상한 유지 | `test_model_call_cap_is_one_request_and_no_retry`, `test_chat_max_tokens_is_still_sent` | PASS |
| 개인 DB 근거 → 체인 | `test_personal_db_evidence_flows_through_specialist_chain`(개인 PostgreSQL 검색 자체는 기존 `test_personal_db.py`가 검증) | PASS |
| 출처 검증 | 미지 ID 보류, 무인용 비보류, 인용 ID 목록, 단위 테스트 | PASS |

- `max_completion_tokens`: 설치된 langchain-openai는 상한을 `max_completion_tokens`로 전송한다. 테스트는 두 키 중 하나를 허용한다(ChatOpenAI 생성 인자는 통합 전과 동일).

#### 통합 후 회귀 결과

| 대상 | 결과 |
|---|---|
| Starter Kit 전체 | **421 passed**, 실패 0 (기존 396 무수정 통과 + 신규 25) |
| Chapter 02 pytest | 22 passed, subtests 25 passed |
| API 응답 계약 | 위 `test_api_response_schema_is_additive_inside_usage_only` 및 기존 `test_api.py`·`test_regressions.py` 통과 |
| UI 회귀(프로덕션 빌드 + 로컬 MOCK API) | 12/12 PASS, 외부 요청 0건, PDF 링크·`#page=3` 이동 PASS |
| CRUD 인증 게이트(오프라인) | `tests/test_crud_auth.py` 16건 포함 통과. 실제 DB CRUD는 재실행하지 않음 |
| Vite production build | 통과 |
| `git diff --check` | 이상 없음 |
| 비밀값 검사 | 변경·신규 파일 패턴 검사 0건 |

#### B5 통합 후 LIVE 검증 (10.8 작성 시점 기록: NOT_RUN → 2026-12-13 승인·실행 후 10.9에서 PASS)

- 10.5의 실제 실행(임베딩 1 / DB 벡터 검색 1 / LLM 1)은 통합 이전 코드로 수행한 것이다. 통합 후 코드의 실제 호출 결과로 재사용하지 않는다.
- 통합 후 코드로 실제 검증하려면 임베딩 1회, DB 벡터 검색 1회, LLM 1회의 신규 승인이 필요하다. 승인 전이므로 호출하지 않았다. 통합 후 실제 호출 0회, DB 쓰기 0회.

#### B6 최신 코드 배포 검증: NOT_RUN

- 기존 Preview(2026-12-09)에는 PDF 링크 UI, `/api/source-pdf`, LCEL 통합이 없다. 최신 코드 기준 Preview·Production 검증은 수행하지 않았으며 PASS로 처리하지 않는다. 로컬 회귀(위 표)만 PASS이다.
- `main` Push는 Production 자동 배포를 유발한다(10.7). Vercel 공개 배포에는 `SOURCE_PDF_DIR`을 설정하지 않는다.

### 10.9 B5 통합 후 LIVE 실측 (2026-12-13, 사용자 승인 범위 내 1회)

**판정: PASS (질문 1건). 단일 질문의 결과이며 전체 RAG 정확도로 일반화하지 않는다.**

실행: `b5_real_rag_check.py run --approved`. 이 드라이버는 이번부터 `POST /api/query`(FastAPI TestClient, 프로세스 내부 LIVE 게이트, 실행마다 생성한 임시 토큰)를 호출한다. 즉 통합된 서비스 경로 전체를 통과한다. 질문은 10.5와 같은 "안전대 착용 전 점검사항은 무엇인가요?"이다. 이 프로세스에서는 LangSmith 키를 제거하고 추적을 껐으며 `CHAT_MAX_TOKENS=2000`(10.5와 동일, 프로세스 한정)이다.

| 항목 | 통합 전(10.5) | 통합 후(이번) |
|---|---|---|
| 호출 경로 | `graph.invoke` → `ChatOpenAI.invoke` 직접 호출 | `POST /api/query` → LCEL 체인 |
| LCEL 체인 실행 | 해당 없음 | 실행됨: 호출 1회, 단계 `ChatPromptTemplate → ChatOpenAI → RunnableLambda`, 변수 `system`, `payload`. 응답 `usage.chain="lcel"` |
| 검색 순위 | #1 p.3 (0.5508), #2 p.1 (0.4458), #3 p.2 (0.4438) | 동일(ID·페이지·유사도 모두 일치) |
| Hit@1 (gold_pages=[3]) | 1위 | 1위 |
| 입력 토큰 | 1,369 | 1,369 (동일 입력, 프롬프트 불변 확인) |
| 출력 / 추론 토큰 | 455 / 117 | 577 / 234 |
| 합계 | 1,824 | 1,946 |
| finish_reason / truncated / empty_answer | stop / false / false | stop / false / false |
| 출처 검증(`usage.citations`) | 해당 없음 | cited_ids = `d0b34baa…6bd83b:3:0` 1건, violations 없음 |
| 응답 최상위 키 | mode, route, answer, sources, usage | 동일(`answer, mode, route, sources, usage`) |

- 실제 호출량: 임베딩 1회, LLM 1회, DB 벡터 검색 1회(읽기 전용 SELECT). `http_requests = {embedding: 1, llm: 1, db: 0}`. DB 쓰기 0회(쓰기 구문 차단 스파이가 INSERT/UPDATE/DELETE 등 0건 확인, 실행된 구문은 SET 2, SELECT 4). LangSmith 전송 0회. 재시도와 추가 모델 호출 없음.
- 답변 정확성: 답변의 모든 점검 항목(벨트·D링 고정 재봉사, 죔줄 마모·꼬임·절단·풀림, 훅 스프링·D링·철물 손상, 연결 상태 점검, 죔줄 2m 이내·예리한 구조물 주의, 제조사 설명서 확인)이 3쪽 청크 텍스트에 있다. 청크 본문은 ID가 같은 10.5의 청크와 동일하며 10.5에서 D18.pdf 원본(SHA256 일치)과 텍스트 동일을 확인했다. 이번에는 청크 본문을 다시 읽지 않았다(DB 읽기 1회 제한).
- 출처 일치: 답변이 표시한 출처 `D18.pdf p.3`와 청크 ID가 검색 결과 1위(`…:3:0`, 3쪽)와 일치한다.
- **완전성(개선되지 않음):** 원문의 "죔줄의 재봉상태에 이상 없는지" 항목은 이번 답변에도 직접 나타나지 않는다. 답변의 "재봉"은 벨트·D링 고정 재봉사에 대한 것이다. LCEL 통합은 생성 경로의 구조를 바꾼 것이며 프롬프트와 모델 설정은 그대로이므로 이 누락은 해결 대상이 아니었고 그대로 남아 있다. 출력은 호출마다 달라질 수 있어 이번 1회 결과로 일반화하지 않는다.
- 결과 JSON(`b5_result_lcel.json`)은 저장소 밖에만 있다. 이번 응답에는 청크 본문이 없고 ID·페이지·유사도만 있다.

[Chapter 01 학생 평가 양식](../chapter01/baseline_evaluation.md)
