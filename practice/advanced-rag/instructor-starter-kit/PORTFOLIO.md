# My Safety RAG Portfolio

## Chapter 01 — Basic RAG Baseline

- 실습 기간: 2026.12.08 ~ 2026.12.09
- 서비스명: My Safety AI Assistant
- 개발 브랜치: day1-ui
- 상태: 로컬 개발·회귀 검증·4문항 LIVE 부분 기준선·Vercel Preview 배포 및 PR 생성 완료

## 1. 서비스 목적 및 대상 사용자

산업안전 관련 공식 문서를 기반으로 질문을 분석하고 관련 문서 및 페이지를 검색하여 근거 중심 답변을 제공하는 교육용 RAG 서비스이다. 주요 대상은 작업자, 현장 안전관리 담당자 및 산업안전 학습자이다. PDF 품질 검사, 청킹, 임베딩, 검색, 답변 생성, 근거 부족 시 보류, 검색 후보 표시 및 실행 추적을 제공한다. 실제 현장의 안전 판단을 대체하지 않는다.

## 2. 기술 스택

| 영역 | 기술 |
|---|---|
| Language | Python 3.14.6 |
| Backend | FastAPI |
| Frontend | React, Vite |
| AI Framework | LangChain, LangGraph |
| Database / Vector | Supabase PostgreSQL / pgvector |
| DB Adapter | psycopg |
| PDF Parser | pypdf, pypdfium2 |
| Embedding | text-embedding-3-small |
| LLM | gpt-6-luna |
| Observability | LangSmith APAC |
| Testing | pytest |
| Version Control / Deployment | Git, GitHub / Vercel |

## 3. 전체 아키텍처

### 문서 적재

공식 PDF → 파일 검증 및 SHA256 → 파싱·Quality Gate → 자동 Fallback → 청킹 및 출처 메타데이터 → OpenAI Embedding → psycopg Upsert → 개인 Schema의 pgvector 테이블.

### 질문 처리

React 질문 → FastAPI LIVE 인증 및 실행 제어 → LangGraph Route → 질문 임베딩 → PostgreSQL 코사인 검색(Top-4) → 근거 후보 → LLM 답변 생성 또는 보류 → 답변·검색 후보 반환 → React UI 표시.

### 관측 및 환경 분리

LangSmith를 활용해 노드 실행 경로, 모델 호출, 토큰 및 시간을 분석한다. Local MOCK은 외부 모델 호출 없이 계약과 UI를 검증하며, Local LIVE는 개인 PostgreSQL과 실제 모델을 사용한다. Vercel Preview는 MOCK 모드로 배포 및 검증을 완료하였으며 Production 변경은 이번 장의 범위에서 제외한다.

## 4. 직접 구현 및 수정한 기능

### 4.1 개인 Schema 기반 RAG 데이터베이스

공용 Supabase 환경에서 REST API 기반 연결을 개인 PostgreSQL 계정 및 Schema 기반 연결로 확장하였다.

- 개인 RAG 테이블 및 코사인 유사도 Top-K 검색 함수 생성
- 1536차원 벡터 컬럼 및 출처 메타데이터 구성
- RLS 활성화, 주요 공용 역할의 개인 테이블 및 함수 권한 제거 및 확인
- 개인 계정 및 Schema 일치 검증
- 합성 벡터 적재·검색·롤백 및 실제 청크 저장 검증

### 4.2 psycopg 공통 연결 모듈

- 필수 환경변수, Schema·계정 관계, 접속 계정과 세션 계정 검증
- SSL 설정 검증, 읽기 전용 검색 트랜잭션, 파라미터 바인딩 및 SQL Identifier 사용
- Vercel에서 개인 RAG DB 실행 차단
- 벡터 차원, 유효 숫자 및 영벡터 검사

### 4.3 PDF 적재 파이프라인 개선

- 기존 파싱·Quality Gate·청킹·보고서 생성 기능 보존
- `--personal-db` 옵션 및 임베딩 전 DB 사전 검증
- 배치 Upsert와 청크 ID 기반 중복 처리
- 잘못된 DB 설정 시 외부 모델 호출 차단
- Dry-run 및 합성 임베딩 기반 적재 통합 검증
- 기존 REST 경로 호환성 유지

### 4.4 RAG 검색 개선

- 개인 PostgreSQL 검색 경로와 `RAG_DB_BACKEND=postgres` 지원 (`personal` 호환)
- 읽기 전용 연결, DB 사전 검사 실패 시 임베딩 차단
- 개인 DB 환경의 REST 우회 및 미지원 Hybrid 모드 차단
- SQL 검색 횟수와 HTTP 요청 횟수 분리
- 문서명·페이지·청크 ID·유사도 응답 계약과 기존 LangGraph 구조 보존

### 4.5 테스트 환경 개선

- conftest.py로 개인 DB 환경과 기존 REST 테스트 환경 분리
- 로컬 .env 자동 로딩 차단, LIVE와 LangSmith 기본 비활성화
- 외부 연결을 Mock으로 차단하는 신규 개인 DB 회귀 테스트 20개 추가
- 기존 테스트의 판정 기준 유지 및 전체 회귀 검증

### 4.6 LangSmith 관측 환경 구축

- APAC 개인 Agent 및 Local 환경 구성, API Key 인증 확인
- 프로젝트 및 Agent 추적 목적지 중복 충돌 해결
- MOCK 및 실제 LIVE LangGraph 자동 추적 확인
- 검색·답변 생성 단계 시간, 모델 호출 및 토큰 사용량 분석

### 4.7 React UI 개인화

- 제목 및 배경색, 포인트 색상 변경
- AI 답변 영역, 실행 모드, 질문 분류 및 검색 후보 문서·페이지 표시
- 빈 답변 및 빈 검색 후보 안내
- 검색 후보가 검증된 인용 또는 원본 PDF 링크가 아님을 명시
- 기존 JSON, HTTP 상태, 안전 안내, LIVE 인증, Agent·PDF 등록·CRUD 화면 보존
- MOCK 브라우저 동작 및 Vite 빌드 검증

## 5. 주요 개발 파일

| 파일 | 역할 |
|---|---|
| supabase/personal_schema.sql | 개인 RAG 테이블 및 검색 함수 정의 |
| scripts/personal_db.py | 개인 DB 연결, 벡터 검증, 적재 및 검색 |
| scripts/ingest.py | PDF 적재 파이프라인 개선 |
| api/index.py | 개인 DB 검색 경로 및 실행 제어 |
| conftest.py | pytest 환경 격리 |
| tests/test_personal_db.py | 신규 개인 DB 회귀 테스트 |
| src.jsx | React UI 개인화 및 검색 후보 표시 |
| BASELINE.md | 실제 부분 기준선 및 평가 기록 |
| PORTFOLIO.md | 프로젝트 개발 및 학습 기록 |

기존 api/crud.py, 파싱 엔진, Agent 및 PDF 등록 구현은 변경하지 않았다. 해당 화면을 보존했으며 별도 브라우저 기능 재실행 검증은 이번 UI 실습에서 수행하지 않았다.

## 6. 데이터셋 및 검색 설정

| 항목 | 설정 |
|---|---|
| 문서 | 산업안전 교육자료 D18.pdf |
| 문서 / 페이지 / 청크 | 1 / 3 / 3 |
| 추출 문자 수 | 1,521 |
| 파서 | pypdf FAIL → pypdfium2 PASS |
| Quality Gate | 3/3 페이지 및 청크 PASS |
| Chunk Size / Step / Overlap | 1000 / 800 / 200 |
| 임베딩 모델 / 차원 | text-embedding-3-small / 1536 |
| 검색 모드 / 방식 | legacy / Cosine Similarity |
| Top-K | 4 (실제 반환 3개) |
| Chat Model / Max Output Tokens | gpt-6-luna / 2000 |

| 페이지 | 문자 수 | 벡터 차원 |
|---|---:|---:|
| 1 | 371 | 1536 |
| 2 | 476 | 1536 |
| 3 | 674 | 1536 |

Dry-run에서 임베딩·DB 쓰기 0회, 잘못된 문자 검출 0건, 레이아웃 참고사항 3건. 실제 적재 후 개인 Schema에서 청크 3개와 페이지·벡터 차원을 확인하였다. 원본·사본 해시 일치는 검증했으나 공식 Manifest 해시 대조는 미확인이다. 페이지가 Chunk Size보다 짧아 페이지 내 실제 overlap은 발생하지 않았다.

## 7. 실제 측정 결과 — 초기 3문항 부분 기준선

### 7.1 평가 범위와 기준

실제 문서 1종, 자체 선정 질문 3종을 평가하였다. Q01은 안전대 착용 전 점검, Q02는 벨트·죔줄 점검과 신속 구조 필요성을 묻는 복합 질문, Q03은 문서와 무관한 수도 질문이다. Q01·Q02의 기대 근거는 D18.pdf 3페이지이며 Q03은 정답 근거가 없어 보류가 기대 행동이다. 강사 공통 개발셋 전체 평가와 구분한다. 문항별 상세 질문 및 결과는 BASELINE.md에 기록하였다.

### 7.2 검색 성능

| 질문 | 검색 페이지 순위 | 최고 유사도 | Hit@1 | Hit@3 | Hit@4 | MRR |
|---|---|---:|---:|---:|---:|---:|
| Q01 관련 | 3 → 1 → 2 | 0.550931 | 1 | 1 | 1 | 1.0 |
| Q02 복합 | 3 → 2 → 1 | 0.606241 | 1 | 1 | 1 | 1.0 |
| Q03 무관 | 2 → 3 → 1 | 0.156278 | N/A | N/A | N/A | N/A |
| 집계 (정답 근거 존재 2문항) | - | - | 2/2 | 2/2 | 2/2 | 1.0 |

정답 근거가 없는 무관 질문은 검색 적중률 및 MRR 분모에서 제외한다. 코사인 유사도를 정답 확률로 해석하지 않는다. 초기 Q02는 동일 페이지 복합 질문이다. 다중 페이지 복합 질문은 후속 Q04에서 별도로 검증하였다.

### 7.3 답변 및 근거 품질

| 평가 항목 | Q01 관련 | Q02 복합 | Q03 무관 |
|---|---|---|---|
| 핵심 기대 행동 | PASS | PASS | PASS |
| 근거 없는 사실 생성 (검토 범위) | 미발견 | 미발견 | 미발견 |
| 인용 적절성 | PASS | PASS | N/A |
| 보류 필요 / 실제 보류 | 아니오 / 아니오 | 아니오 / 아니오 | 예 / 예 |
| 답변 잘림 및 빈 답변 | 없음 | 없음 | 없음 |
| LIVE Trace | PASS | PASS | PASS |

- 관련 질문: 핵심 점검사항을 원문과 대조하였고 세부 사용 조건 누락은 개선 대상으로 기록하였다.
- 복합 질문: 벨트 및 죔줄 점검, 매달림에 따른 혈액순환 방해와 신속 구조 필요성을 모두 답변하였다.
- 무관 질문: 일반 지식으로 답변하지 않고 근거 부족을 명시해 보류하였다. 다만 무관한 검색 후보 3개와 LLM 호출이 발생했다.
- 핵심 기대 행동 3/3, 답변 가능한 문항의 핵심 답변 충족 2/2, 보류 대상 문항의 보류 성공 1/1. 전체 개발셋 정확도 또는 일반화된 환각률로 해석하지 않는다.

### 7.4 실행 및 토큰 사용량

| 지표 | Q01 | Q02 | Q03 | 합계 |
|---|---:|---:|---:|---:|
| Embedding Calls | 1 | 1 | 1 | 3 |
| PostgreSQL Search | 1 | 1 | 1 | 3 |
| DB REST HTTP Requests | 0 | 0 | 0 | 0 |
| LLM Calls | 1 | 1 | 1 | 3 |
| Input Tokens | 1369 | 1396 | 1364 | 4129 |
| Output Tokens | 433 | 650 | 75 | 1158 |
| Reasoning Tokens | 137 | 278 | 45 | 460 |
| Total Tokens | 1802 | 2046 | 1439 | 5287 |

모든 선정 평가 실행의 finish_reason=stop, truncated=false, empty_answer=false. 평균 총 입출력 토큰 1762.33. Reasoning Tokens는 Output Tokens에 포함된다. 문서 임베딩 및 이전 실패·재시도는 집계에 포함하지 않았으며 실제 비용 금액은 미측정이다.

### 7.5 LangSmith 관측 결과

| 실행 노드 | Q01 | Q02 | Q03 | 평균 |
|---|---:|---:|---:|---:|
| route | 0.00s | 0.00s | 0.00s | 0.00s |
| retrieve | 7.72s | 6.38s | 5.51s | 6.54s |
| prevention | 4.08s | 5.46s | 3.50s | 4.35s |
| gpt-6-luna | 3.98s | 5.41s | 3.49s | 4.29s |
| 상위 노드 합계 | 11.80s | 11.84s | 9.01s | 10.88s |

MOCK 자동 추적 및 선정한 LIVE 3건의 Trace를 확인하였다. API 응답과 Trace에서 검색 순위·유사도·모델·입출력 토큰이 일치했다. retrieve의 비중은 상위 노드 시간 합계 기준 약 60.1%이다. LLM 시간은 prevention에 포함되므로 중복 합산하지 않는다. 별도 Embedding Trace 노드, 전체 HTTP 응답 시간 및 임베딩과 DB 연결·SQL 검색의 개별 시간은 미확인/미측정이다.

## 8. 문제 해결 및 개선 경험

| 문제 | 조치 및 실측 결과 |
|---|---|
| PDF 문자 깨짐 | pypdf 품질 실패 → pypdfium2 자동 Fallback, 3페이지 품질 통과 |
| 공용 Supabase 연결 | 개인 PostgreSQL 연결 및 적재·검색 모듈 구현, SQL 검색 성공 및 REST HTTP 0회 확인 |
| 테스트 환경 충돌 | 347/350 → 환경 격리 후 350/350, 신규 20개 추가 → 370/370 |
| LIVE 인증 오류 | Swagger 403 → PowerShell Bearer 방식 성공, 직접 Swagger 인증은 재검증하지 않음 |
| 모델 접근 권한 | 초기 gpt-4.1-mini 권한 오류 → 모델 목록 확인 및 gpt-6-luna 변경 후 성공 |
| 출력 토큰 부족 | 800 한도에서 추론 800 소진, 빈 답변 → 2000 한도 조정 후 답변 성공 |
| LangSmith 추적 충돌 | 프로젝트·Agent 설정 중복 제거, Agent Local 방식으로 MOCK/LIVE 추적 성공 |

800토큰 한도의 실패 실행은 입력 1369, 출력 800, 추론 800, finish_reason=length였다. 후속 Q01 성공 실행은 입력 1369, 출력 433, 추론 137, finish_reason=stop이었다. 단일 비교이므로 한도 증가가 항상 비용 절감이나 답변 성공을 보장하지 않는다.

## 9. 테스트 및 빌드 결과

| 검증 항목 | 결과 |
|---|---|
| 기존 회귀 테스트 | 350/350 PASS |
| 신규 개인 DB 테스트 | 20/20 PASS |
| 전체 최종 회귀 | 370/370 PASS (32.10초) |
| Schema 설정 격리 | 8/8 PASS |
| 합성 벡터 적재·검색·롤백 | PASS |
| Fixture 평가 / unittest | 5/5 / 7/7 PASS (별도 합성 평가) |
| 실제 PDF 적재 | PASS |
| 실제 LIVE 핵심 행동 평가 | 3/3 PASS (부분 기준선) |
| LangSmith MOCK / LIVE Trace | PASS / 3/3 확인 |
| React MOCK UI | PASS |
| LIVE 검색 후보 UI | NOT_RUN |
| Git diff --check | PASS (평가 추가 전) |
| Deprecation Warning | 기존 17건 |

신규 개인 DB 테스트 20개 구성: 설정 격리 8, 잘못된 벡터 4, 잘못된 검색 설정 3, MOCK 검색 1, 검색 사전 검사 실패 1, 검색 통합 1, 적재 사전 검사 실패 1, 적재 통합 1. 실제 연결과 외부 모델을 차단하는 Mock 기반 회귀 테스트이다.

### STEP 11 MOCK API 계약 평가

| ID | 입력 | 실제 결과 | 판정 |
|---|---|---|---|
| M01 | 법령 / MOCK | regulation, 보류, 빈 sources | PASS |
| M02 | 예방 / MOCK | prevention, 보류, 빈 sources | PASS |
| M03 | 빈 질문 | HTTP 422 | PASS |
| M04 | 비인가 LIVE 요청 | HTTP 403 | PASS |

4/4 PASS. MOCK 임베딩과 LLM 호출 0회. 실제 RAG 정확도 평가와 별도 기록한다.

### React 및 Vite

제목·배경색, HTTP 200 상태, AI 답변, 실행 모드·Route, 빈 검색 후보, 검색 후보 안내, JSON, 안전 문구, Agent·PDF·CRUD 화면 보존을 확인하였다. 기존 하위 기능의 브라우저 재실행 및 실제 LIVE 검색 후보 표시 검증은 미실행이다.

| Build 항목 | 결과 |
|---|---|
| Vite | 6.4.6 |
| Build | PASS (567ms) |
| 모듈 | 23 |
| index.html | 0.26 kB |
| JS Bundle / gzip | 239.14 kB / 74.80 kB |

최종 pytest/build 이후 추가 평가에서는 코드를 변경하지 않았다.

## 10. 현재 한계

- 실제 문서 1종 및 질문 4문항에 대한 부분 기준선이며 공통 개발셋 전체 평가는 미실행이다.
- 다중 페이지 복합 질문은 Q04에서 검증하였다. 추가 복합 질문, 별도 모호 질문 및 답변 완전성의 반복 평가가 필요하다.
- Top-K 방식은 무관한 후보도 반환하며, Q03에서도 임베딩과 LLM 호출이 발생했다.
- 검색 후보와 검증된 인용은 다르다. 원본 PDF 페이지 링크는 미구현이다.
- 임베딩 및 SQL 검색 개별 지연, 전체 HTTP 응답 시간, 실제 API 비용 미측정.
- 공식 Manifest 해시, 학원 비용 한도 및 강사의 별도 LangSmith 전송 범위 확인은 미확인.
- 전체 학생 Schema 간 접근 격리는 미검증이다. 개인 Schema 설정과 주요 공용 역할 권한을 확인한 결과와 구분한다.
- 별도 Embedding Trace 노드 및 LIVE 검색 후보 UI 미확인. 기존 SDK의 구형 조회 API 전환 과제가 남아 있다.

## 11. 다음 Chapter 개선 방향

- 문서 구조 기반 청킹, 표·이미지·복합 레이아웃 처리 및 출처 메타데이터 고도화
- 검색 정확도, Hybrid Search·Re-ranking·동적 후보 선택 가능성 비교
- 근거 충분성 및 유사도 임계값 검증 (4문항만으로 임계값을 확정하지 않음)
- 복합·모호·무관 질문의 근거 및 보류 평가
- 근거 부족 시 불필요한 LLM 호출 절감 가능성 검토
- 검색 단계 지연 세분화, 토큰 및 실제 비용 측정
- 검수된 개발셋으로 정확도와 답변 완전성, 반복 안정성 비교
- 원본 PDF 접근 권한과 페이지 이동 기능 검토

## 12. 배포 및 운영

| 항목 | 상태 |
|---|---|
| 개인 GitHub Fork | 사용 |
| 작업 브랜치 | day1-ui |
| 백엔드 개발 커밋 | 7215261 |
| UI 및 포트폴리오 커밋 | 96cd384 |
| 3종 LIVE 기준선 평가 커밋 | 9a80bcb |
| Git Push | PASS |
| Vercel Preview | Ready |
| 검증된 배포 커밋 | 9a80bcb |
| 배포 소요 시간 | 16초 |
| Preview Health | PASS |
| Preview MOCK UI | HTTP 200 PASS |
| Preview Embedding Calls | 0 |
| Preview LLM Calls | 0 |
| Pull Request | #1 OPEN |
| Merge State | CLEAN |
| Production 변경 | 없음 |

### 배포 및 개발 산출물

- Preview URL:
  https://ai-agent-practice-ioojdy0l0-kant-01.vercel.app

- GitHub Pull Request:
  https://github.com/wjs0951467-wq/ai-agent-practice/pull/1

### 운영 원칙

- Local LIVE는 개인 PostgreSQL 환경으로 제한한다.
- Vercel Preview는 MOCK 모드를 유지한다.
- Production 변경 및 main 병합은 진행하지 않는다.
- API Key, DB 비밀번호, 인증 토큰, 원본 PDF 및
  보호된 Trace URL은 공개 저장소에 포함하지 않는다.

Preview 검증은 MOCK 서비스의 정상 배포를 확인한 결과이며,
Vercel에서 실제 PostgreSQL LIVE 검색이 가능함을 의미하지 않는다.

## 13. Chapter 01 성과 요약

개인 PostgreSQL 기반 RAG 적재·검색 경로를 구현하고 PDF 품질 검사부터 실제 답변 생성, 근거 대조, 실행 추적, UI 개인화까지 연결하였다. 기존 350개 테스트와 신규 20개 테스트를 통과하고 실제 문서 3청크를 적재하였다. 초기 자체 선정 LIVE 질문 3문항과 튜터 지정 다중 페이지 복합 질문 1문항에서 핵심 기대 행동 4/4를 충족하였으며 선정 실행의 LangSmith Trace 4/4를 확인하였다. 이후 고도화에 사용할 부분 기준선과 오류 해결 이력을 BASELINE.md에 남겼다. 전체 공통 개발셋 평가는 아직 미실행 상태이며,
Vercel Preview 배포 및 Health API, MOCK UI 검증과
개인 GitHub Fork의 PR #1 생성을 완료하였다.


## 14. 튜터 지정 Q04 추가 평가 및 최종 기준선

### 14.1 다중 페이지 복합 질문 평가

튜터 지정 문항을 추가하여 D18.pdf 1페이지와 2페이지의
필수 근거를 결합하는 복합 질문을 평가하였다.

- 고정장치 지탱 무게: 원문 일치.
- 연결장치 지탱 무게: 원문 일치.
- 추락방지용 죔줄 연결 위치: 원문 일치.
- 필수 근거 검색 순위: 2페이지 Top-1, 1페이지 Top-2.
- Evidence Coverage@2: 2/2 (100%).
- 핵심 요구사항 충족: 3/3.
- 원문 대조 및 출처 ID 검증: PASS.
- LangSmith LIVE Trace: PASS.

별도의 질문 분해와 추가 검색 없이 기존 Basic RAG 구조에서
다중 페이지 근거를 결합하였다.

### 14.2 최종 4문항 부분 기준선

| 평가 항목 | 최종 결과 |
|---|---|
| 평가 문항 | 자체 선정 3문항 + 튜터 지정 1문항 |
| 관련 질문 | PASS |
| 동일 페이지 복합 질문 | PASS |
| 무관 질문 및 답변 보류 | PASS |
| 다중 페이지 복합 질문 | PASS |
| 핵심 기대 행동 | 4/4 PASS |
| 답변 가능 문항 핵심 답변 충족 | 3/3 |
| Hit@1 / Hit@3 / Hit@4 | 3/3 |
| MRR | 1.0 |
| 평균 Evidence Coverage@1 | 83.33% |
| 평균 Evidence Coverage@2 | 100% |
| 평균 Evidence Coverage@4 | 100% |
| 무관 질문 답변 보류 | 1/1 |
| LangSmith LIVE Trace | 4/4 |

### 14.3 최종 실행 효율

| 지표 | 결과 |
|---|---:|
| 입력 토큰 합계 | 5529 |
| 출력 토큰 합계 | 1534 |
| 추론 토큰 합계 | 460 |
| 총 입출력 토큰 | 7063 |
| 문항당 평균 토큰 | 1765.75 |
| 임베딩 호출 | 4 |
| SQL 검색 | 4 |
| LLM 호출 | 4 |
| DB REST HTTP 요청 | 0 |
| 평균 retrieve 시간 | 6.75초 |
| 평균 prevention 시간 | 4.28초 |
| 평균 상위 노드 실행 시간 합계 | 11.03초 |
| 검색 단계 비중 | 61.2% |

실제 비용 금액 및 전체 HTTP 응답 시간은 미측정이다.
선정한 4건의 실행만 집계하였으며 초기 실패와 재시도는 제외하였다.

### 14.4 최종 실습 성과

| 항목 | 결과 |
|---|---|
| 기존 회귀 테스트 | 350/350 PASS |
| 신규 개인 DB 테스트 | 20/20 PASS |
| 전체 회귀 테스트 | 370/370 PASS |
| Fixture 평가 | 5/5 PASS |
| Fixture unittest | 7/7 PASS |
| MOCK API 평가 | 4/4 PASS |
| LIVE 부분 기준선 | 4/4 PASS |
| 다중 페이지 근거 충족률 | 100% |
| LangSmith LIVE Trace | 4/4 |
| Vite Build | PASS (567ms) |
| GitHub PR | #1 OPEN |
| 기존 최종 문서 커밋 | ef0d297 |
| ef0d297 Preview 배포 | Ready (17초) |
| 당시 GitHub Vercel 검사 | 2/2 PASS |
| ef0d297 병합 상태 | CLEAN |
| Production 변경 | 없음 |

기존 3문항 평가 이후 Q04를 추가했으며 소스 코드와 적재 데이터는
변경하지 않았다. 따라서 기존 회귀 테스트 결과를 유지한다.

9a80bcb Preview의 Health 및 MOCK 동작은 검증 완료하였다.
ef0d297은 Ready 및 Vercel 검사 통과를 확인하였으며,
해당 배포의 별도 Health 및 MOCK 재검증은 미확인이다.

### 14.5 평가 범위 및 후속 과제

이번 최종 기준선은 실제 문서 1종과 4문항에 대한 부분 평가이다.
다중 페이지 복합 질문은 검증 완료하였으나 추가 데이터와 질문을
활용한 반복 검증은 필요하다.

공통 개발셋 전체 평가, 별도 모호 질문 평가,
LIVE 검색 후보 UI 및 별도 GitHub Actions 테스트 CI는 미검증이다.

이후 Advanced RAG 과정에서는 이번 4문항 기준선을 보존하고
검색 정확도, 근거 충족률, 답변 완전성, 응답 지연,
토큰 사용량 및 근거 부족 시 답변 보류 성능을 비교한다.
