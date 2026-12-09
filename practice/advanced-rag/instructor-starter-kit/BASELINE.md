
# Chapter 01 — Basic RAG Baseline

- 실습일: 2026-12-09
- 실습 환경: Windows / Python 3.14.6
- 평가 범위: 실제 문서 1종, 질문 1종
- 평가 상태: 부분 기준선 (Partial Baseline)

## 1. 문서 및 데이터 처리

| 항목 | 결과 |
|---|---|
| 문서 | D18.pdf |
| 페이지 | 3 |
| 추출 문자 수 | 1,521 |
| 최초 파서 | pypdf — FAIL |
| Fallback 파서 | pypdfium2 — PASS |
| Quality Gate | PASS |
| Chunk Size | 1000 |
| Chunk Step | 800 |
| Overlap 설정 | 200 |
| 실제 청크 수 | 3 |
| 임베딩 모델 | text-embedding-3-small |
| 벡터 차원 | 1536 |
| 저장 방식 | PostgreSQL / pgvector / psycopg |
| 검색 방식 | Cosine Similarity |
| Top-K | 4 |
| 검색 모드 | legacy |

SHA256:
d0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b

원본과 사본 해시 일치 및 품질 검사 완료.
강사 제공 공식 해시 대조는 미확인.

## 2. 개발 질문

안전대 착용 전 점검사항은 무엇인가요?

- 기대 근거: D18.pdf, 3페이지
- 기대 Route: prevention
- 실제 Route: prevention
- 생성 모델: gpt-6-luna

## 3. 검색 성능

| Rank | Source | Page | Similarity |
|---|---|---|---:|
| 1 | D18.pdf | 3 | 0.550931 |
| 2 | D18.pdf | 1 | 0.445946 |
| 3 | D18.pdf | 2 | 0.443979 |

| 지표 | 결과 |
|---|---:|
| Hit@1 | 1.0 |
| Hit@3 | 1.0 |
| Hit@5 | 1.0 |
| MRR | 1.0 |

단일 질문 기준 결과이며 전체 개발셋 성능이 아님.

## 4. 답변 품질 검증

- 벨트 및 재봉사 점검: 일치
- 죔줄 마모, 절단, 꼬임, 풀림: 일치
- 부속 철물 점검: 일치
- 안전대와 고정장치의 연결 상태: 일치
- 죔줄 재봉 상태: 일치
- 훼손 시 교체: 일치
- 제조사 설명서 확인: 일치
- 출처 문서 및 페이지: 일치
- 죔줄 2m 이내 사용 조건: 누락
- 예리한 구조물 접촉 방지: 누락

판정: 핵심 점검사항과 근거는 일치하나
일부 사용 조건에 대한 답변 완전성 개선 필요.

## 5. API 실행 및 토큰 사용량

| 항목 | 결과 |
|---|---:|
| Embedding Calls | 1 |
| LLM Calls | 1 |
| PostgreSQL Search | 1 |
| DB REST HTTP Requests | 0 |
| Max Output Tokens | 2000 |
| Input Tokens | 1369 |
| Output Tokens | 433 |
| Reasoning Tokens | 137 |
| Total Tokens | 1802 |

- Finish Reason: stop
- Truncated: false
- Empty Answer: false

Reasoning Tokens는 Output Tokens에 포함됨.

## 6. LangSmith 실행 시간

| Node | Latency |
|---|---:|
| route | 0.00s |
| retrieve | 7.72s |
| prevention | 4.08s |
| gpt-6-luna | 3.98s |

- 노드 실행 시간 합계: 11.80초
- retrieve 비중: 약 65.4%
- gpt-6-luna 실행 시간은 prevention에 포함
- 전체 HTTP 응답 시간은 별도 미측정
- 임베딩과 SQL 검색의 개별 지연은 미측정
- MOCK 자동 추적: PASS
- LIVE 자동 추적: PASS
- 별도 Embedding Trace 노드: 미확인

## 7. 오류 및 개선 이력

### 인증 오류

- Swagger LIVE 요청에서 HTTP 403 발생
- PowerShell Bearer 인증 방식으로 해결

### OpenAI 모델 권한 오류

- gpt-4.1-mini 사용 시 권한 오류 발생
- 접근 가능 모델 조회 후 gpt-6-luna로 변경
- 실제 LIVE 답변 생성 성공

### 출력 토큰 부족

- 800토큰 한도에서 추론 토큰 800개 소진
- 빈 답변 및 finish_reason=length 발생
- 출력 한도를 2000으로 조정
- 후속 실행에서 정상 답변 확인
- 반복 실행 안정성은 추가 검증 필요

### LangSmith 추적 설정 충돌

- LANGSMITH_PROJECT와 Agent 환경 설정 충돌
- Agent 기반 추적 방식으로 통일
- MOCK 및 LIVE Trace 수신 확인

## 8. 회귀 테스트

| 구분 | 결과 |
|---|---:|
| 기존 테스트 | 350/350 |
| 신규 개인 DB 테스트 | 20/20 |
| 전체 테스트 | 370/370 |
| Schema 설정 격리 테스트 | 8/8 |

기존 LangSmith Deprecation Warning 17건.

## 9. 향후 개선 목표

- 검색 단계 지연 원인 세분화
- 관련 문서 검색 정확도 개선
- 답변 누락 및 근거 충실도 개선
- 복합 질문 대응
- 무관 질문에 대한 보류 적절성 검증
- 검수된 공통 개발셋 기반 정량 평가
- 출력 토큰 사용량 및 답변 안정성 개선

## 10. 평가 범위 및 제한사항

- 실제 문서 1종, 질문 1종에 대한 부분 기준선
- 전체 공통 개발셋 평가는 미실행
- 공식 문서 해시 대조 및 학원 비용 한도 미확인
- API Key, 인증 토큰, 문서 원문 및 비공개 Trace URL은 기록하지 않음
- 공개 Preview는 MOCK 모드 유지
- Production 배포는 이번 실습 범위에서 제외