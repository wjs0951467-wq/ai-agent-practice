"""Chapter 02 / B5 + Advanced 6-2: model output contract, PydanticOutputParser chain, source contract, model swap.

Offline only (sockets blocked by tests/offline_helpers.offline; HTTP via httpx.MockTransport)."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda

import api.index as poc
import api.structured_rag as sr
from api.model_contract import ModelContractError, RagAnswer, normalize_output, parse_rag_answer
from tests.offline_helpers import CHUNK_PREFIX, TOKEN, Upstream, offline, upstream  # noqa: F401 (fixtures)

ID3, ID1 = f"{CHUNK_PREFIX}:3:0", f"{CHUNK_PREFIX}:1:0"
EVIDENCE = [{"id": ID3, "source": "doc.pdf", "page": 3, "content": "발판 폭은 40센티미터 이상", "similarity": 0.5},
            {"id": ID1, "source": "doc.pdf", "page": 1, "content": "난간 높이", "similarity": 0.4}]
GOOD = {"answer": f"발판 폭은 40센티미터 이상이다 [출처: {ID3}]", "sources": [ID3], "abstained": False}


def j(d):
    return json.dumps(d, ensure_ascii=False)


def usage_msg(content, finish="stop", **kw):
    return AIMessage(content=content, usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15,
                                                      "output_token_details": {"reasoning": 2}},
                     response_metadata={"finish_reason": finish}, **kw)


# ---------------- 6-2: normalize_output / parse_rag_answer ----------------
@pytest.mark.parametrize("raw", [j(GOOD), "```json\n" + j(GOOD) + "\n```", AIMessage(content=j(GOOD)), GOOD,
                                 RagAnswer(**GOOD), {"raw": AIMessage(content=""), "parsed": RagAnswer(**GOOD),
                                                     "parsing_error": None}])
def test_every_supported_shape_maps_to_the_same_contract(raw):
    assert parse_rag_answer(normalize_output(raw)) == RagAnswer(**GOOD)


@pytest.mark.parametrize("raw,code", [
    ("not json", "INVALID_JSON"), ("[1, 2]", "INVALID_JSON"),
    (j({"answer": "x", "abstained": True}), "MISSING_FIELD"),
    (j({"answer": "x", "sources": [], "abstained": "true"}), "WRONG_TYPE"),
    (j({"answer": "x", "sources": "a", "abstained": False}), "WRONG_TYPE"),
    (j({**GOOD, "extra": 1}), "CONTRACT_VIOLATION"),
    (j({"answer": " ", "sources": [], "abstained": True}), "CONTRACT_VIOLATION"),
    (j({"answer": "x", "sources": [], "abstained": False}), "CONTRACT_VIOLATION"),
    ("", "EMPTY_RESPONSE"), (AIMessage(content=""), "EMPTY_RESPONSE"),
    (AIMessage(content="", tool_calls=[{"name": "lookup", "args": {}, "id": "t1"}]), "UNEXPECTED_TOOL_CALL"),
])
def test_contract_errors_have_codes(raw, code):
    with pytest.raises(ModelContractError) as e:
        parse_rag_answer(normalize_output(raw))
    assert e.value.code == code
    assert "not json" not in str(e.value) and "lookup" not in str(e.value)   # codes only, no raw text


def test_unsupported_shape_is_an_explicit_error():
    with pytest.raises(ModelContractError) as e:
        normalize_output(12345)
    assert e.value.code == "UNSUPPORTED_OUTPUT"


def test_usage_presence_is_kept_distinct_from_zero():
    assert normalize_output(AIMessage(content="x")).usage is None
    out = normalize_output(usage_msg("x", finish="length"))
    assert out.usage == {"input_tokens": 10, "output_tokens": 5, "reasoning_tokens": 2}
    assert out.truncated is True and out.finish_reason == "length"


def test_list_content_keeps_text_blocks_only():
    msg = AIMessage(content=[{"type": "reasoning", "summary": "HIDDEN"}, {"type": "text", "text": j(GOOD)}])
    out = normalize_output(msg)
    assert "HIDDEN" not in out.text and parse_rag_answer(out).sources == [ID3]


# ---------------- PydanticOutputParser chain ----------------
def test_parse_step_uses_the_official_pydantic_output_parser(monkeypatch):
    assert isinstance(sr.ANSWER_PARSER, PydanticOutputParser) and sr.ANSWER_PARSER.pydantic_object is RagAnswer
    seen = []
    real = sr.ANSWER_PARSER.parse
    monkeypatch.setattr(type(sr.ANSWER_PARSER), "parse", lambda self, text: seen.append(1) or real(text))
    out = sr.parse_step(usage_msg(j(GOOD)))
    assert seen and out["parsed"] == RagAnswer(**GOOD)


def test_structured_chain_keeps_usage_and_finish_reason():
    model = RunnableLambda(lambda pv: usage_msg(j(GOOD)))
    r = sr.generate_structured_answer("SYS", "{}", EVIDENCE, model)
    assert r["answer"] == GOOD["answer"] and r["cited_ids"] == [ID3] and r["abstained"] is False
    assert r["usage"]["input_tokens"] == 10 and r["usage"]["output_tokens"] == 5 and r["usage"]["reasoning_tokens"] == 2
    assert r["usage"]["finish_reason"] == "stop" and r["usage"]["truncated"] is False
    assert r["validation"] == {"schema": "PASS", "source_ids": "PASS", "semantic_grounding": "NOT_VERIFIED"}


def test_prompt_appends_output_instructions_without_changing_system_text():
    seen = []
    model = RunnableLambda(lambda pv: seen.append(pv.to_messages()) or AIMessage(content=j(GOOD)))
    sr.generate_structured_answer(poc.LEGACY_SYSTEM, '{"q": "{x}"}', EVIDENCE, model)
    system, human = seen[0]
    assert system.content == poc.LEGACY_SYSTEM + "\n" + sr.OUTPUT_INSTRUCTIONS
    assert human.content == '{"q": "{x}"}'           # braces in data are not template syntax


def test_no_evidence_never_calls_the_model():
    calls = []
    r = sr.generate_structured_answer("SYS", "{}", [], RunnableLambda(lambda pv: calls.append(1)))
    assert not calls and r["chain_invoked"] is False and r["answer"] == sr.NO_EVIDENCE_ANSWER


def test_truncated_invalid_output_is_held_and_usage_kept():
    r = sr.generate_structured_answer("SYS", "{}", EVIDENCE, RunnableLambda(lambda pv: usage_msg('{"answer": "발', "length")))
    assert r["answer"] == sr.INVALID_OUTPUT_ANSWER and r["abstained"] is True
    assert r["validation"]["reason"] == "OUTPUT_INVALID" and r["validation"]["error"] == "INVALID_JSON"
    assert r["usage"]["truncated"] is True and r["usage"]["output_tokens"] == 5


@pytest.mark.parametrize("payload,reason,violation", [
    ({"answer": "x [출처: zzzzzzzz:9:9]", "sources": ["zzzzzzzz:9:9"], "abstained": False}, "UNKNOWN_SOURCE", "UNKNOWN_SOURCE_ID"),
    ({"answer": f"x 【출처: {ID3}】", "sources": [ID3], "abstained": False}, "CITATION_CONTRACT", "MALFORMED_CITATION"),
    ({"answer": f"x {ID3}", "sources": [ID3], "abstained": False}, "CITATION_CONTRACT", "BARE_SOURCE_ID"),
    ({"answer": "x", "sources": [ID3], "abstained": False}, "CITATION_CONTRACT", "MISSING_INLINE_CITATION"),
    ({"answer": f"x [출처: {ID3}] y [출처: {ID1}]", "sources": [ID3], "abstained": False}, "CITATION_CONTRACT", "INLINE_NOT_IN_SOURCES"),
    ({"answer": f"x [출처: {ID3}]", "sources": [ID3, ID1], "abstained": False}, "CITATION_CONTRACT", "SOURCES_NOT_CITED_INLINE"),
    ({"answer": f"x [출처: {ID3}]", "sources": [ID3, ID3], "abstained": False}, "CITATION_CONTRACT", "DUPLICATE_SOURCES"),
])
def test_source_contract_violations_hold_the_answer(payload, reason, violation):
    r = sr.generate_structured_answer("SYS", "{}", EVIDENCE, RunnableLambda(lambda pv: AIMessage(content=j(payload))))
    assert r["abstained"] is True and r["validation"]["reason"] == reason
    assert violation in r["validation"]["violations"] and r["cited_ids"] == []


def test_model_abstention_is_replaced_by_fixed_text():
    p = {"answer": "근거 부족: 아마 3미터일 것", "sources": [], "abstained": True}
    r = sr.generate_structured_answer("SYS", "{}", EVIDENCE, RunnableLambda(lambda pv: AIMessage(content=j(p))))
    assert r["answer"] == sr.MODEL_ABSTAINED_ANSWER and "3미터" not in r["answer"]


# ---------------- model swap: same service contract for different mock models ----------------
MODELS = {
    "runnable_returns_str": RunnableLambda(lambda pv: j(GOOD)),
    "runnable_returns_dict": RunnableLambda(lambda pv: dict(GOOD)),
    "runnable_returns_fenced": RunnableLambda(lambda pv: AIMessage(content="```json\n" + j(GOOD) + "\n```")),
    "fake_chat_model": FakeListChatModel(responses=[j(GOOD)]),
    "object_with_invoke_only": type("Duck", (), {"invoke": lambda self, v: AIMessage(content=j(GOOD))})(),
}


@pytest.mark.parametrize("name", MODELS)
def test_swapping_models_keeps_the_same_contract(name):
    r = sr.generate_structured_answer("SYS", "{}", EVIDENCE, MODELS[name])
    assert (r["answer"], r["cited_ids"], r["abstained"], r["validation"]["source_ids"]) == (GOOD["answer"], [ID3], False, "PASS")


@pytest.mark.parametrize("model", [FakeListChatModel(responses=["x"]), RunnableLambda(lambda pv: "x")])
def test_native_schema_on_models_without_support_is_explicit_error(model):
    with pytest.raises(sr.UnsupportedFeatureError):
        sr.generate_structured_answer("SYS", "{}", EVIDENCE, model, strategy="native_schema")


def test_unknown_strategy_rejected():
    with pytest.raises(ValueError):
        sr.build_structured_chain(RunnableLambda(lambda pv: "x"), "auto")


def test_native_schema_with_chatopenai_sends_strict_schema_and_keeps_usage():
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "c", "object": "chat.completion", "created": 0, "model": "m",
                                         "choices": [{"index": 0, "finish_reason": "stop",
                                                      "message": {"role": "assistant", "content": j(GOOD)}}],
                                         "usage": {"prompt_tokens": 21, "completion_tokens": 9, "total_tokens": 30}})
    from langchain_openai import ChatOpenAI
    model = ChatOpenAI(model="test-chat-model", api_key="placeholder", max_retries=0,
                       http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    r = sr.generate_structured_answer("SYS", "{}", EVIDENCE, model, strategy="native_schema")
    assert len(sent) == 1
    fmt = sent[0]["response_format"]
    assert fmt["type"] == "json_schema" and fmt["json_schema"]["strict"] is True
    assert r["answer"] == GOOD["answer"] and r["usage"]["input_tokens"] == 21 and r["usage"]["output_tokens"] == 9


# ---------------- official sequential path ----------------
def seq(live, model, retrieved=EVIDENCE):
    calls = {"retrieve": 0}

    def retrieve(q):
        calls["retrieve"] += 1
        return retrieved
    out = sr.answer_sequential("발판 폭?", live=live, retrieve=retrieve, model=model, route=lambda q: "regulation",
                               build_payload=lambda q, r, ev: (poc.LEGACY_SYSTEM, j({"role": r, "question": q, "evidence": ev})))
    return out, calls


def test_sequential_mock_makes_no_retrieval_or_model_call():
    called = []
    out, calls = seq(False, RunnableLambda(lambda pv: called.append(1)))
    assert out["mode"] == "MOCK" and calls["retrieve"] == 0 and not called
    assert out["usage"] == {"embedding_calls": 0, "llm_calls": 0}


def test_sequential_live_runs_once_and_returns_contract():
    called = []
    out, calls = seq(True, RunnableLambda(lambda pv: called.append(1) or usage_msg(j(GOOD))))
    assert calls["retrieve"] == 1 and len(called) == 1
    assert {"mode", "route", "answer", "sources", "usage"} <= set(out)
    assert out["chain"] == "lcel" and out["cited_ids"] == [ID3] and out["usage"]["llm_calls"] == 1
    assert [s["id"] for s in out["sources"]] == [ID3, ID1]


def test_sequential_live_without_evidence_holds_without_model():
    called = []
    out, _ = seq(True, RunnableLambda(lambda pv: called.append(1)), retrieved=[])
    assert not called and out["chain"] == "not_invoked" and out["usage"]["llm_calls"] == 0


# ---------------- /api/query with ANSWER_FORMAT=structured (opt-in) ----------------
class JsonChat(Upstream):
    def __init__(self, content):
        super().__init__()
        self.content = content

    def handler(self, request):
        if request.url.host == "api.openai.com" and request.url.path.endswith("/chat/completions"):
            self.chat_req.append(request)
            return httpx.Response(200, json={"id": "c1", "object": "chat.completion", "created": 0, "model": "m",
                                             "choices": [{"index": 0, "finish_reason": "stop",
                                                          "message": {"role": "assistant", "content": self.content}}],
                                             "usage": {"prompt_tokens": 77, "completion_tokens": 22, "total_tokens": 99}})
        return super().handler(request)


def live():
    return TestClient(poc.app).post("/api/query", json={"question": "발판 폭은 얼마인가요?", "live": True},
                                    headers={"Authorization": "Bearer " + TOKEN})


def test_service_structured_mode_valid_answer(monkeypatch):
    up = JsonChat(j({"answer": f"발판 [출처: {ID3}]", "sources": [ID3], "abstained": False}))
    monkeypatch.setattr(poc, "_transport", lambda: httpx.MockTransport(up.handler))
    monkeypatch.setenv("ANSWER_FORMAT", "structured")
    body = live().json()
    assert set(body) == {"mode", "route", "answer", "sources", "usage"}
    u = body["usage"]
    assert body["answer"] == f"발판 [출처: {ID3}]" and u["chain"] == "lcel-structured"
    assert u["structured"]["validation"]["source_ids"] == "PASS" and u["citations"]["cited_ids"] == [ID3]
    assert (u["input_tokens"], u["output_tokens"], u["llm_calls"]) == (77, 22, 1)
    assert u["http_requests"] == {"embedding": 1, "db": 1, "llm": 1}
    system = json.loads(up.chat_req[0].content)["messages"][0]["content"]
    assert system == poc.LEGACY_SYSTEM + "\n" + sr.OUTPUT_INSTRUCTIONS


def test_service_structured_mode_non_json_output_is_held(upstream, monkeypatch):
    monkeypatch.setenv("ANSWER_FORMAT", "structured")
    body = live().json()
    assert body["answer"] == sr.INVALID_OUTPUT_ANSWER
    assert body["usage"]["structured"]["validation"]["error"] == "INVALID_JSON"
    assert body["usage"]["input_tokens"] == 1234 and len(upstream.chat_req) == 1


def test_service_bad_answer_format_fails_closed_before_any_call(upstream, monkeypatch):
    monkeypatch.setenv("ANSWER_FORMAT", "auto")
    assert live().status_code == 503
    assert not (upstream.emb_req or upstream.chat_req or upstream.rpc_req or upstream.other)


def test_service_default_answer_format_is_unchanged_text_chain(upstream):
    assert live().json()["usage"]["chain"] == "lcel"


# ---------------- structured mode runs as plain sequential Python (official Chapter 02 shape) ----------------
class GraphSpy:
    def __init__(self, real):
        self.real, self.calls = real, 0

    def invoke(self, *a, **k):
        self.calls += 1
        return self.real.invoke(*a, **k)


def test_structured_mode_uses_sequential_python_not_the_graph(monkeypatch):
    up = JsonChat(j({"answer": f"발판 [출처: {ID3}]", "sources": [ID3], "abstained": False}))
    monkeypatch.setattr(poc, "_transport", lambda: httpx.MockTransport(up.handler))
    monkeypatch.setenv("ANSWER_FORMAT", "structured")
    spy = GraphSpy(poc.graph)
    monkeypatch.setattr(poc, "graph", spy)
    body = live().json()
    assert spy.calls == 0 and body["usage"]["execution"] == "sequential-python"
    assert body["usage"]["chain"] == "lcel-structured" and body["usage"]["http_requests"] == {"embedding": 1, "db": 1, "llm": 1}
    assert [s["id"] for s in body["sources"]] == [f"{CHUNK_PREFIX}:3:0", f"{CHUNK_PREFIX}:1:0", f"{CHUNK_PREFIX}:2:0"]


def test_text_mode_and_mock_requests_still_use_the_graph(upstream, monkeypatch):
    spy = GraphSpy(poc.graph)
    monkeypatch.setattr(poc, "graph", spy)
    assert "execution" not in live().json()["usage"]
    monkeypatch.setenv("ANSWER_FORMAT", "structured")
    r = TestClient(poc.app).post("/api/query", json={"question": "발판"})
    assert r.json()["mode"] == "MOCK" and spy.calls == 2


def test_sequential_and_graph_give_the_same_state_shape(upstream, monkeypatch):
    monkeypatch.setenv("ANSWER_FORMAT", "structured")
    seq = poc.run_sequential("발판 폭은 얼마인가요?", True)
    assert {"question", "live", "route", "evidence", "answer", "usage"} <= set(seq)
    assert seq["usage"]["embedding_calls"] == 1 and seq["usage"]["llm_calls"] == 1


def test_sequential_without_evidence_holds_without_model(monkeypatch):
    class Empty(Upstream):
        def handler(self, request):
            if request.url.host == "db.test":
                self.rpc_req.append(request)
                return httpx.Response(200, json=[])
            return super().handler(request)
    up = Empty()
    monkeypatch.setattr(poc, "_transport", lambda: httpx.MockTransport(up.handler))
    monkeypatch.setenv("ANSWER_FORMAT", "structured")
    body = live().json()
    assert body["answer"] == sr.NO_EVIDENCE_ANSWER and not up.chat_req and body["usage"]["execution"] == "sequential-python"
