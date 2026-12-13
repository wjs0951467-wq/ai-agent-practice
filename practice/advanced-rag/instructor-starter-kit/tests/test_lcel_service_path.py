"""Chapter 02 / B5: the /api/query answer-generation step is a LangChain Expression Language chain.

All offline: the real langchain ChatOpenAI / OpenAIEmbeddings objects run against httpx.MockTransport and sockets
are blocked (tests/offline_helpers.py), so no external call can happen. Test groups:
  1. the service path really runs prompt | model | parser (not a standalone script)
  2. what the earlier path guaranteed is preserved (sources, usage, call counts, schema, gates)
  3. new behaviour: citation check, hold on unknown source, no model call without evidence, error handling
"""
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable, RunnableSequence

import api.index as poc
import api.rag_chain as rc
from tests.offline_helpers import CHUNK_PREFIX, TOKEN, Upstream, offline, upstream  # noqa: F401 (fixtures)

OK_ID = f"{CHUNK_PREFIX}:3:0"


def live(q="발판 폭은 얼마인가요?", token=TOKEN):
    return TestClient(poc.app).post("/api/query", json={"question": q, "live": True},
                                    headers={"Authorization": "Bearer " + token})


def mock(q="발판 폭은 얼마인가요?"):
    return TestClient(poc.app).post("/api/query", json={"question": q})


class ChatReply(Upstream):
    """Upstream whose chat completion text and status are chosen by the test."""

    def __init__(self, content, **kw):
        super().__init__(**kw)
        self.content = content

    def handler(self, request):
        if request.url.host == "api.openai.com" and request.url.path.endswith("/chat/completions") and self.chat == 200:
            self.chat_req.append(request)
            return httpx.Response(200, json={"id": "c1", "object": "chat.completion", "created": 0, "model": "m",
                                             "choices": [{"index": 0, "finish_reason": self.finish,
                                                          "message": {"role": "assistant", "content": self.content}}],
                                             "usage": {"prompt_tokens": 11, "completion_tokens": 7, "total_tokens": 18}})
        return super().handler(request)


class EmptyRpc(Upstream):
    def handler(self, request):
        if request.url.host == "db.test" and request.url.path.endswith("/rpc/poc_match_chunks"):
            self.rpc_req.append(request)
            return httpx.Response(200, json=[])
        return super().handler(request)


def use(monkeypatch, up):
    monkeypatch.setattr(poc, "_transport", lambda: httpx.MockTransport(up.handler))
    return up


# ---------------- 1. the service path runs the LCEL chain ----------------
def test_chain_is_prompt_model_parser_sequence():
    chain = rc.build_answer_chain(FakeListChatModel(responses=["x"]))
    assert isinstance(chain, Runnable)
    seq = chain.bound if hasattr(chain, "bound") else chain
    assert isinstance(seq, RunnableSequence)
    assert len(seq.steps) == 3 and seq.steps[0] is rc.ANSWER_PROMPT


def test_service_path_calls_the_lcel_chain_exactly_once(upstream, monkeypatch):
    calls = []
    real = rc.build_answer_chain

    def spy(model):
        chain = real(model)
        calls.append(chain)
        return chain
    monkeypatch.setattr(poc, "build_answer_chain", spy)
    r = live()
    assert r.status_code == 200, r.text
    # the module-level name used by specialist is patched, so the spy sees the real service call
    assert len(calls) == 1
    assert len(upstream.chat_req) == 1 and r.json()["usage"]["chain"] == "lcel"


def test_mock_model_generates_through_service_path_without_network(upstream):
    r = live()
    body = r.json()
    assert r.status_code == 200 and body["mode"] == "LIVE"
    assert body["answer"] == f"답변 [{OK_ID}]"          # model text passes the parser unchanged
    assert len(upstream.chat_req) == 1                  # served by the mock transport, not the network


def test_prompt_messages_on_the_wire_match_build_messages(upstream):
    live()
    sent = json.loads(upstream.chat_req[0].content)["messages"]
    assert sent[0] == {"role": "system", "content": poc.LEGACY_SYSTEM}
    human = json.loads(sent[1]["content"])
    assert set(human) == {"role", "question", "evidence"} and human["question"] == "발판 폭은 얼마인가요?"


def test_braces_in_evidence_are_not_parsed_as_template_syntax(monkeypatch):
    class Braces(Upstream):
        def handler(self, request):
            if request.url.host == "db.test":
                self.rpc_req.append(request)
                return httpx.Response(200, json=[{"id": OK_ID, "source": "doc.pdf", "page": 3,
                                                  "content": "값은 {x} 와 {{y}} 이다", "similarity": 0.5}])
            return super().handler(request)
    up = use(monkeypatch, Braces())
    assert live().status_code == 200
    human = json.loads(json.loads(up.chat_req[0].content)["messages"][1]["content"])
    assert human["evidence"][0]["content"] == "값은 {x} 와 {{y}} 이다"


# ---------------- 2. preserved behaviour ----------------
def test_source_metadata_and_ranking_preserved(upstream):
    body = live().json()
    assert [(s["id"], s["source"], s["page"], s["similarity"]) for s in body["sources"]] == [
        (f"{CHUNK_PREFIX}:3:0", "doc.pdf", 3, 0.5), (f"{CHUNK_PREFIX}:1:0", "doc.pdf", 1, 0.4),
        (f"{CHUNK_PREFIX}:2:0", "doc.pdf", 2, 0.3)]
    assert body["route"] in ("regulation", "prevention")


def test_api_response_schema_is_additive_inside_usage_only(upstream):
    body = live().json()
    assert set(body) == {"mode", "route", "answer", "sources", "usage"}   # no new top-level key
    u = body["usage"]
    for k in ("embedding_calls", "llm_calls", "http_requests", "max_output_tokens", "input_tokens", "output_tokens",
              "reasoning_tokens", "finish_reason", "incomplete_reason", "truncated", "empty_answer"):
        assert k in u, k
    assert u["chain"] == "lcel"
    assert u["citations"] == {"cited_ids": [OK_ID], "violations": []}


def test_usage_survives_the_output_parser(upstream):
    u = live().json()["usage"]
    assert (u["input_tokens"], u["output_tokens"], u["reasoning_tokens"]) == (1234, 56, 40)
    assert u["finish_reason"] == "stop" and u["truncated"] is False and u["empty_answer"] is False
    assert u["llm_calls"] == 1 and u["embedding_calls"] == 1
    assert u["http_requests"] == {"embedding": 1, "db": 1, "llm": 1}


def test_model_call_cap_is_one_request_and_no_retry(monkeypatch):
    up = use(monkeypatch, Upstream(chat=500))
    r = live()
    assert r.status_code == 503
    assert len(up.chat_req) == 1                       # max_retries=0 is kept: an error is not retried
    assert len(up.emb_req) == 1 and len(up.rpc_req) == 1


def test_chat_max_tokens_is_still_sent(upstream, monkeypatch):
    monkeypatch.setenv("CHAT_MAX_TOKENS", "321")
    live()
    wire = json.loads(upstream.chat_req[0].content)       # langchain-openai names the cap max_completion_tokens or max_tokens
    assert (wire.get("max_completion_tokens") or wire.get("max_tokens")) == 321


def test_truncated_answer_flag_preserved(monkeypatch):
    up = use(monkeypatch, Upstream(finish="length"))
    u = live().json()["usage"]
    assert u["finish_reason"] == "length" and u["truncated"] is True
    assert len(up.chat_req) == 1


def test_mock_mode_makes_zero_external_calls(upstream):
    r = mock()
    assert r.status_code == 200 and r.json()["mode"] == "MOCK" and r.json()["sources"] == []
    assert not (upstream.emb_req or upstream.chat_req or upstream.rpc_req or upstream.other)
    assert r.json()["usage"] == {"embedding_calls": 0, "llm_calls": 0}


def test_unapproved_live_blocks_before_any_model_or_retrieval_call(upstream, monkeypatch):
    for r in (live(token="wrong"), TestClient(poc.app).post("/api/query", json={"question": "q", "live": True})):
        assert r.status_code == 403
    monkeypatch.setenv("LIVE_ENABLED", "0")
    assert live().status_code == 403
    assert not (upstream.emb_req or upstream.chat_req or upstream.rpc_req or upstream.other)


def test_live_request_cap_blocks_before_any_call(upstream, monkeypatch):
    monkeypatch.setenv("LIVE_MAX_REQUESTS", "1")
    assert live().status_code == 200
    n = (len(upstream.emb_req), len(upstream.chat_req), len(upstream.rpc_req))
    assert live().status_code == 429
    assert (len(upstream.emb_req), len(upstream.chat_req), len(upstream.rpc_req)) == n


def test_personal_db_evidence_flows_through_specialist_chain(upstream):
    """The personal PostgreSQL retriever returns rows shaped like this; specialist must treat them the same way."""
    rows = [{"id": OK_ID, "source": "doc.pdf", "page": 3, "content": "근거", "similarity": 0.61}]
    out = poc.specialist({"question": "q", "live": True, "route": "regulation", "evidence": rows,
                          "usage": {"embedding_calls": 1, "llm_calls": 0, "http_requests": {"embedding": 1, "db": 0},
                                    "db_sql_searches": 1}})
    u = out["usage"]
    assert u["db_sql_searches"] == 1 and u["embedding_calls"] == 1 and u["llm_calls"] == 1   # prior usage merged
    assert u["http_requests"] == {"embedding": 1, "db": 0, "llm": 1}
    assert out["answer"] == f"답변 [{OK_ID}]" and u["citations"]["violations"] == []


# ---------------- 3. new behaviour ----------------
def test_no_evidence_holds_without_calling_the_model(monkeypatch):
    up = use(monkeypatch, EmptyRpc())
    r = live()
    assert r.status_code == 200
    assert r.json()["answer"] == "검증된 근거가 없어 답변을 보류합니다. 교육용 파일럿입니다."
    assert r.json()["sources"] == [] and len(up.chat_req) == 0
    assert r.json()["usage"]["llm_calls"] == 0


def test_unknown_chunk_id_in_answer_holds_the_answer(monkeypatch):
    fake = f"{'e' * 64}:9:9"
    up = use(monkeypatch, ChatReply(f"발판 폭은 40cm 입니다 [{fake}]"))
    body = live().json()
    assert body["answer"] == rc.CITATION_HOLD_ANSWER and fake not in body["answer"]
    assert body["usage"]["citations"]["violations"] == ["UNKNOWN_SOURCE"]
    assert body["usage"]["llm_calls"] == 1 and len(up.chat_req) == 1
    assert len(body["sources"]) == 3                      # retrieved sources are still reported


def test_answer_without_any_citation_is_not_held(monkeypatch):
    use(monkeypatch, ChatReply("근거가 부족하여 판단할 수 없습니다."))
    body = live().json()
    assert body["answer"] == "근거가 부족하여 판단할 수 없습니다."
    assert body["usage"]["citations"] == {"cited_ids": [], "violations": []}


def test_cited_ids_reports_only_retrieved_ids(monkeypatch):
    use(monkeypatch, ChatReply(f"[{CHUNK_PREFIX}:1:0] 그리고 [{CHUNK_PREFIX}:2:0]"))
    c = live().json()["usage"]["citations"]
    assert c == {"cited_ids": [f"{CHUNK_PREFIX}:1:0", f"{CHUNK_PREFIX}:2:0"], "violations": []}


def test_empty_model_answer_is_flagged(monkeypatch):
    use(monkeypatch, ChatReply(""))
    u = live().json()["usage"]
    assert u["empty_answer"] is True


@pytest.mark.parametrize("field", ["chat", "emb"])
def test_provider_errors_return_503_with_trace_and_no_leak(monkeypatch, field):
    use(monkeypatch, Upstream(**{field: 500}))
    r = live()
    assert r.status_code == 503 and "trace_id=" in r.json()["detail"] and r.headers.get("X-Trace-Id")
    assert "placeholder" not in r.text and "근거" not in r.text


def test_parser_handles_list_content_without_leaking_reasoning_blocks():
    msg = AIMessage(content=[{"type": "reasoning", "summary": "SECRET-THOUGHT"}, {"type": "text", "text": "답"}])
    out = rc.parse_message(msg)
    assert "SECRET-THOUGHT" not in out["answer"]


def test_parse_message_keeps_provider_metadata():
    msg = AIMessage(content="답", usage_metadata={"input_tokens": 5, "output_tokens": 3, "total_tokens": 8,
                                                   "output_token_details": {"reasoning": 2}},
                    response_metadata={"finish_reason": "length"})
    out = rc.parse_message(msg)
    assert out["answer"] == "답" and out["usage"]["input_tokens"] == 5 and out["usage"]["reasoning_tokens"] == 2
    assert out["usage"]["truncated"] is True


def test_check_citations_unit():
    ev = [{"id": OK_ID}]
    assert rc.check_citations(f"[{OK_ID}]", ev) == {"cited_ids": [OK_ID], "violations": []}
    assert rc.check_citations("[abcdefgh:1:1]", ev)["violations"] == ["UNKNOWN_SOURCE"]
    assert rc.check_citations("출처 없음", ev) == {"cited_ids": [], "violations": []}
