"""Chapter 02 optional 6-7: local batch vs online API execution policy, read from the ACTUAL code/config.

Values are extracted from the source files (no import of api.index, which would load the local .env) and from
vercel.json, so the table cannot drift from the code without a test failing.

  python execution_policy.py          print the policy table (markdown)
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[3] / "practice" / "advanced-rag" / "instructor-starter-kit"


def _src(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def online_settings() -> dict:
    src = _src(KIT / "api" / "index.py")
    tree = ast.parse(src)
    timeouts = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Tuple):
            names = [t.id for t in n.targets[0].elts]
            if "LIVE_TIMEOUT_CHAT_S" in names:
                timeouts = dict(zip(names, (v.value for v in n.value.elts)))
    default_tokens = int(re.search(r"def chat_max_tokens\(\).*?return (\d+)", src, re.S).group(1))
    cap = re.search(r"min\(max\(value, (\d+)\), (\d+)\)", src)
    vercel = json.loads(_src(KIT / "vercel.json"))
    return {
        "timeouts_s": timeouts,
        "max_retries": sorted(set(int(x) for x in re.findall(r"max_retries=(\d+)", src))),
        "postgrest_retry": "postgrest_client_retry=False" in src,
        "chat_max_tokens_default": default_tokens,
        "chat_max_tokens_range": (int(cap.group(1)), int(cap.group(2))),
        "live_max_requests_env": "LIVE_MAX_REQUESTS" in src,
        "llm_calls_per_query": 1,
        "function_max_duration_s": vercel["functions"]["api/index.py"]["maxDuration"],
        "query_streaming": "StreamingResponse" in src,
    }


def local_settings() -> dict:
    src = _src(HERE / "lesson17_extension.py")
    conc = sorted(set(int(x) for x in re.findall(r'"max_concurrency":\s*(\d+)', src)))
    return {
        "max_concurrency": conc,
        "timeout_s": sorted(set(int(x) for x in re.findall(r"\btimeout=(\d+)", src))),
        "max_retries": sorted(set(int(x) for x in re.findall(r"max_retries=(\d+)", src))),
        "max_tokens": sorted(set(int(x) for x in re.findall(r"max_tokens=(\d+)", src))),
        "approval_flag": "approved" in src,
    }


def table() -> str:
    o, l = online_settings(), local_settings()
    t = o["timeouts_s"]
    rows = [
        ("실행 방식", f"Batch(`max_concurrency` {l['max_concurrency']}) · Async · Stream 측정 스크립트(`lesson17_extension.py`)",
         "요청당 Invoke 1회(`POST /api/query`, LangGraph 노드 안의 LCEL 체인)"),
        ("동시성 상한", f"클라이언트 측 {l['max_concurrency']} (코드 고정값)",
         "요청 단위 처리. 프로세스당 LIVE 누적 상한 `LIVE_MAX_REQUESTS`(미설정 시 상한 없음, 잘못된 값은 0으로 차단)"),
        ("제한 시간", f"모델 요청 {l['timeout_s']}초",
         f"임베딩 {t.get('LIVE_TIMEOUT_EMBED_S')}초 · DB {t.get('LIVE_TIMEOUT_DB_S')}초 · 모델 {t.get('LIVE_TIMEOUT_CHAT_S')}초, "
         f"Vercel 함수 최대 {o['function_max_duration_s']}초"),
        ("호출 한도", "실행 인자 `--approved` 없으면 외부 호출 0, 측정 횟수는 스크립트 고정",
         f"질의당 LLM {o['llm_calls_per_query']}회, 임베딩 1회, DB 검색 1회 (근거 없으면 LLM 0회)"),
        ("오류 처리", "개별 실패를 기록하고 다음 측정 계속, 오류율 집계",
         "503 + trace_id (예외 유형·위치만 서버 로그, 원문·키 미기록). 설정 오류는 외부 호출 전 503"),
        ("재시도 정책", f"max_retries={l['max_retries']} (재시도 없음)",
         f"max_retries={o['max_retries']}, PostgREST 재시도 끔={o['postgrest_retry']} (재시도 없음)"),
        ("Streaming", "측정 스크립트에서 사용(첫 조각·전체 시간)",
         "`/api/query`는 Streaming 없음(전체 응답). Agent 경로 `/api/agent/runs/stream`만 스트림"),
        ("토큰·비용 관리", f"max_tokens={l['max_tokens']}, usage 기록, 단가 미확인으로 비용 미산정",
         f"CHAT_MAX_TOKENS 기본 {o['chat_max_tokens_default']} (허용 {o['chat_max_tokens_range'][0]}~"
         f"{o['chat_max_tokens_range'][1]}), 응답 usage에 토큰·finish_reason·truncated 포함"),
        ("응답 계약", "`RagAnswer`(answer, sources, abstained) / Fixture는 같은 계약",
         "mode, route, answer, sources, usage (불변). ANSWER_FORMAT=structured 일 때 같은 `RagAnswer` 계약 사용"),
    ]
    lines = ["| 항목 | 로컬 일괄 처리 | 온라인 API |", "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    return "\n".join(lines)


if __name__ == "__main__":
    print(table())
