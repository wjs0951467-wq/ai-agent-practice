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
Chapter 02 UI 회귀는 별도로 수행하지 않았다.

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
- LangSmith 신규 Trace: HOLD
- 튜터 Prompt V2 동일 조건 재현: NOT_RUN
- 공식 B2 strict structured invoke 별도 실행: NOT_RUN
- 모델 교체 후 실제 계약 유지 비교: NOT_RUN
- Chapter 02 UI 회귀: NOT_RUN

확인된 토큰 합계는 제공자 청구 총량이 아니다.
측정하지 않은 값은 임의로 추정하지 않는다.
비밀키 및 실제 문서 원문은 기록하지 않는다.

[Chapter 01 학생 평가 양식](../chapter01/baseline_evaluation.md)
