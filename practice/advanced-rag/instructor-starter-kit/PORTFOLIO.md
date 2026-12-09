
# My Safety RAG Portfolio

## Chapter 01 — Basic RAG Baseline

- 실습 기간: 2026.12.08 ~ 2026.12.09
- 서비스명: My Safety AI Assistant

## 1. 서비스 목적 및 대상 사용자

산업안전 관련 공식 문서를 기반으로 사용자의 질문을 분석하고,
관련 문서 및 페이지를 검색하여 근거 중심의 답변을 제공하는
교육용 RAG 서비스.

### 대상 사용자

- 산업안전 관련 정보를 확인하려는 작업자
- 현장 안전관리 담당자
- 산업안전 교육 및 학습이 필요한 사용자

### 핵심 기능

- PDF 문서 파싱 및 품질 검사
- 문서 청킹 및 벡터 임베딩
- 질문 유형 분류 및 근거 검색
- 검색 문서 기반 답변 생성
- 근거 부족 시 답변 보류
- 문서명 및 페이지 단위 검색 후보 표시
- LangSmith 기반 실행 과정 추적

본 서비스는 교육용 파일럿이며 실제 현장의 안전 판단을
대체하지 않는다.

## 2. 기술 스택

| 영역 | 기술 |
|---|---|
| Language | Python 3.14.6 |
| Backend | FastAPI |
| Frontend | React, Vite |
| AI Framework | LangChain, LangGraph |
| Database | Supabase PostgreSQL |
| Vector Database | pgvector |
| DB Adapter | psycopg |
| PDF Parser | pypdf, pypdfium2 |
| Embedding | text-embedding-3-small |
| LLM | gpt-6-luna |
| Observability | LangSmith APAC |
| Testing | pytest |
| Version Control | Git, GitHub |
| Deployment | Vercel |

## 3. 전체 아키텍처

### 문서 적재 파이프라인

공식 PDF
→ 파일 검증 및 SHA256 생성
→ PDF 파싱
→ Quality Gate
→ 파서 자동 Fallback
→ 청킹 및 출처 메타데이터 생성
→ OpenAI Embedding
→ psycopg 기반 PostgreSQL 적재
→ 개인 Schema의 pgvector 테이블

### 질문 처리 파이프라인

React 사용자 질문
→ FastAPI
→ LIVE 인증 및 실행 제어
→ LangGraph Route
→ 질문 임베딩
→ PostgreSQL 코사인 유사도 검색
→ Top-4 근거 후보
→ LLM 답변 생성
→ 답변 및 검색 후보 반환
→ React UI 표시

### 관측 및 평가

LangSmith Trace를 활용하여 질문 분류, 검색,
답변 생성 과정과 토큰 사용량, 실행 시간을 분석한다.

## 4. 직접 구현 및 수정한 기능

### 4.1 개인 Schema 기반 RAG 데이터베이스 구축

공용 Supabase 환경에서 기존 REST API 기반 연결을
개인 PostgreSQL 계정과 Schema 기반 연결로 개선하였다.

- 개인 RAG 테이블 및 검색 함수 생성
- 1536차원 벡터 컬럼 구성
- 코사인 유사도 기반 Top-K 검색 함수 구현
- 공용 역할의 테이블 및 함수 접근 권한 제거
- RLS 활성화
- 개인 계정 및 Schema 일치 검증
- 합성 벡터 적재, 검색 및 트랜잭션 롤백 검증

### 4.2 공통 PostgreSQL 연결 모듈 개발

- psycopg 기반 DB 연결 모듈 분리
- 필수 환경변수 검사
- 개인 Schema 및 계정 검증
- 실제 접속 계정과 세션 계정 검사
- SSL 연결 검증
- 읽기 전용 검색 트랜잭션
- 파라미터 바인딩 및 SQL Identifier 적용
- Vercel에서 개인 RAG DB 실행 차단

### 4.3 PDF 적재 파이프라인 개선

기존 PDF 파싱, Quality Gate, 청킹 및 보고서
생성 기능을 유지하면서 개인 DB 적재 경로를 추가하였다.

- --personal-db 실행 옵션 추가
- 임베딩 전 DB 연결 및 쓰기 권한 사전 검증
- 배치 단위 청크 저장
- 청크 ID 기반 Upsert
- 잘못된 DB 설정에서 외부 모델 호출 차단
- 임베딩 벡터 차원 및 유효성 검사
- 기존 REST 방식과의 호환성 유지

### 4.4 RAG 검색 파이프라인 개선

- 개인 PostgreSQL 검색 경로 추가
- RAG_DB_BACKEND=postgres 지원
- 읽기 전용 DB 연결
- DB 연결 실패 시 임베딩 실행 차단
- 개인 DB 환경의 REST 우회 차단
- 개인 DB 환경에서 미지원 Hybrid 모드 차단
- SQL 검색 횟수와 HTTP 요청 횟수 구분

### 4.5 테스트 환경 개선

개인 DB 환경변수와 기존 REST 테스트 환경이 충돌하는
문제를 확인하고 pytest 환경을 자동 분리하였다.

- conftest.py 기반 테스트 환경 격리
- 로컬 .env 자동 로딩 차단
- 테스트 환경의 LIVE 및 LangSmith 기본 비활성화
- 기존 테스트 기준 유지
- 개인 DB 전용 신규 테스트 20개 추가

### 4.6 React UI 개인화

- 서비스 제목 변경
- 배경색 및 포인트 색상 변경
- AI 답변 영역 분리
- 실행 모드 및 질문 분류 표시
- 검색 후보 문서명 및 페이지 표시
- 빈 검색 후보 안내
- 빈 답변 안내
- 기존 JSON 출력 및 HTTP 오류 표시 유지
- 기존 Agent, PDF 등록, CRUD 화면 보존

검색 후보는 검증된 인용이나 원본 PDF 링크와 구분한다.

## 5. 주요 개발 파일

| 파일 | 역할 |
|---|---|
| supabase/personal_schema.sql | 개인 RAG 테이블 및 검색 함수 정의 |
| scripts/personal_db.py | 개인 DB 연결, 벡터 검증, 적재 및 검색 |
| scripts/ingest.py | PDF 적재 파이프라인 개선 |
| api/index.py | 개인 DB 검색 경로 및 실행 제어 |
| conftest.py | pytest 환경 격리 |
| tests/test_personal_db.py | 신규 개인 DB 회귀 테스트 |
| src.jsx | React UI 개인화 및 근거 표시 |
| BASELINE.md | 실제 RAG 성능 및 실행 결과 기록 |
| PORTFOLIO.md | 프로젝트 개발 및 학습 기록 |

## 6. 데이터셋 및 검색 설정

| 항목 | 설정 |
|---|---|
| 데이터 | 산업안전 공식 교육자료 D18.pdf |
| 문서 수 | 1 |
| 페이지 수 | 3 |
| 실제 청크 수 | 3 |
| 추출 문자 수 | 1,521 |
| Parser | pypdfium2 |
| Chunk Size | 1000 |
| Chunk Step | 800 |
| Overlap 설정 | 200 |
| Embedding Model | text-embedding-3-small |
| Vector Dimension | 1536 |
| Retrieval | Cosine Similarity |
| Retrieval Mode | legacy |
| Top-K | 4 |
| Chat Model | gpt-6-luna |
| Max Output Tokens | 2000 |

공식 Manifest 해시 대조는 미확인 상태이며,
파일 사본의 무결성 및 파싱 품질 검증을 수행하였다.

## 7. 실제 측정 결과

### 검색 성능

실제 문서 1종, 질문 1종에 대한 부분 기준선.

| 지표 | 결과 |
|---|---:|
| 정답 근거 검색 순위 | Top-1 |
| 정답 근거 유사도 | 0.550931 |
| Hit@1 | 1.0 |
| Hit@3 | 1.0 |
| MRR | 1.0 |

동일 질문을 반복 실행했을 때 검색 순위는 유지되었다.

전체 공통 개발셋에 대한 성능으로 해석하지 않는다.

### 실행 및 토큰 사용량

| 지표 | 결과 |
|---|---:|
| Embedding Calls | 1 |
| PostgreSQL Search | 1 |
| DB REST HTTP Requests | 0 |
| LLM Calls | 1 |
| Input Tokens | 1369 |
| Output Tokens | 433 |
| Reasoning Tokens | 137 |
| Total Tokens | 1802 |
| Truncated | false |
| Empty Answer | false |

### LangSmith 실행 시간

| 실행 노드 | 소요 시간 |
|---|---:|
| route | 0.00초 |
| retrieve | 7.72초 |
| prevention | 4.08초 |
| LLM | 3.98초 |

상위 노드의 실행 시간 합계는 약 11.80초이며,
LLM 실행 시간은 prevention에 포함된다.

전체 HTTP 응답 시간 및 임베딩과 SQL 검색의 개별
지연은 별도로 측정하지 않았다.

## 8. 문제 해결 및 개선 경험

### PDF 문자 깨짐

pypdf의 한글 추출 품질 저하를 확인하고
pypdfium2 자동 Fallback을 통해 품질 검사를 통과하였다.

### 테스트 환경 충돌

개인 DB 설정과 기존 REST 테스트 환경 충돌로
3개 테스트가 실패하였다.

pytest 환경을 자동 분리하여 기존 테스트 350개를
모두 복구하고 신규 테스트 20개를 추가하였다.

### LIVE 인증 오류

Swagger에서 HTTP 403 오류가 발생하여
PowerShell Bearer 인증 방식으로 해결하였다.

### OpenAI 모델 접근 권한

기존 설정 모델에서 권한 오류가 발생하였다.
접근 가능한 모델을 조회하고 gpt-6-luna로 변경하여
LIVE 답변 생성에 성공하였다.

### 출력 토큰 부족

800토큰 제한에서 추론 토큰이 모두 소진되어
빈 답변이 반환되는 사례를 확인하였다.

최대 출력 토큰을 2000으로 조정한 후 정상 답변을
확인하였다. 반복 실행에 대한 안정성 검증은 필요하다.

### LangSmith 추적 충돌

프로젝트 기반 설정과 Agent 기반 설정이 충돌하여
자동 추적이 기록되지 않는 문제를 해결하였다.

Agent 기반 설정으로 통일한 후 MOCK 및 LIVE
LangGraph 실행 기록을 확인하였다.

## 9. 테스트 및 빌드 결과

| 검증 항목 | 결과 |
|---|---|
| 기존 회귀 테스트 | 350/350 PASS |
| 신규 개인 DB 테스트 | 20/20 PASS |
| 전체 회귀 테스트 | 370/370 PASS |
| Schema 설정 격리 | 8/8 PASS |
| 합성 벡터 검색 | PASS |
| 실제 PDF 적재 | PASS |
| 실제 LIVE RAG | PASS |
| LangSmith MOCK Trace | PASS |
| LangSmith LIVE Trace | PASS |
| React MOCK UI | PASS |
| Vite Build | PASS (624ms) |
| UI 변경 후 최종 회귀 | PENDING |
| LIVE 검색 후보 UI | NOT_RUN |

기존 Deprecation Warning 17건은 유지되었다.

## 10. 현재 한계

- 공통 개발셋 전체 평가는 미실행
- 실제 문서 1종 및 질문 1종만 검증
- 일부 답변의 원문 근거 누락 확인
- 복합 질문 및 무관 질문 LIVE 검증 미실행
- 검색 후보와 검증된 인용의 구분 필요
- 임베딩 및 SQL 검색 개별 지연 미측정
- 출력 토큰 한도 변경의 반복 검증 필요
- 공식 해시 대조 및 학원 비용 한도 미확인
- 원본 PDF 페이지 이동 및 링크 기능 미구현

## 11. 다음 Chapter 개선 방향

- 검색 정확도 및 근거 충실도 개선
- 문서 구조를 고려한 청킹 전략 실험
- 검색 지연 원인 분석
- 관련 문서 및 근거 선택 최적화
- 복합 질문 처리 개선
- 무관 질문의 답변 보류 적절성 검증
- 답변 누락 및 토큰 사용량 개선
- 검수된 개발셋을 활용한 정량 평가
- 근거 문서와 페이지 단위 출처 추적 고도화

## 12. 배포 및 운영

- 개인 Fork 사용
- 작업 브랜치: day1-ui
- Preview URL: PENDING
- Preview Health: PENDING
- Preview MOCK 검증: PENDING
- 공개 Preview는 MOCK 모드 유지
- Production 변경 및 배포는 실습 범위에서 제외

API Key, 인증 토큰, DB 비밀번호, 원본 PDF 및
비공개 Trace URL은 저장소에 포함하지 않는다.
