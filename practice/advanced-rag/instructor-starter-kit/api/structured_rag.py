"""Chapter 02 (17.2 / 17.3, B5): structured answer chain with PydanticOutputParser and the source contract.

Two ways to get a RagAnswer from a model, chosen explicitly (no automatic fallback between them):

  prompt_json    ChatPromptTemplate | chat model | parse step (PydanticOutputParser -> RagAnswer)
                 works with any text model; the format is requested in the prompt and checked afterwards.
  native_schema  ChatPromptTemplate | model.with_structured_output(RagAnswer, json_schema, strict, include_raw)
                 only for models that support provider-side schemas; others raise UnsupportedFeatureError.

Both keep the provider usage / finish_reason / truncation flags (the parse step reads them from the AIMessage
before parsing; native_schema uses include_raw=True), so structured output does not lose accounting.

The source contract (validate_sources) follows the official Chapter 02 completed example: one citation form
[출처: id], inline ids == sources, all ids from this request's evidence, abstention without citations.
It checks notation and id consistency only; semantic grounding is always reported as NOT_VERIFIED.

answer_sequential() is the plain-Python sequential path of the official lesson (route -> retrieve -> chain ->
validate -> response). The served /api/query keeps its LangGraph structure and uses this module only when
ANSWER_FORMAT=structured (default: unchanged text path).
"""
from __future__ import annotations

import re

from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda

from api.model_contract import ModelContractError, RagAnswer, normalize_output, parse_rag_answer
from api.rag_chain import as_runnable

ANSWER_PARSER = PydanticOutputParser(pydantic_object=RagAnswer)

# Appended to the existing system text (LEGACY_SYSTEM / HYBRID_SYSTEM stay byte-identical in front of it).
# No braces: the system text is passed as a template variable anyway.
OUTPUT_INSTRUCTIONS = (
    "응답은 설명 없이 JSON 객체 하나만 반환한다. 필드는 정확히 세 개다: "
    "answer(문자열, 한국어 답변. 각 사실 뒤에 [출처: evidence id]를 붙인다), "
    "sources(답변에 실제로 사용한 evidence id 문자열 목록), "
    "abstained(불리언, 근거가 불충분해 답변을 보류하면 true). "
    "보류할 때는 sources를 빈 목록으로 하고 answer에 보류 이유를 쓴다. "
    "evidence에 없는 id, 쪽 번호, 출처를 만들지 않는다.")

STRUCTURED_PROMPT = ChatPromptTemplate.from_messages([("system", "{system}"), ("human", "{payload}")])

NO_EVIDENCE_ANSWER = "검증된 근거가 없어 답변을 보류합니다. 교육용 파일럿입니다."
INVALID_OUTPUT_ANSWER = "모델 응답이 형식 검증을 통과하지 못해 답변을 보류합니다."
UNKNOWN_SOURCE_ANSWER = "모델이 검색되지 않은 출처를 인용해 답변을 보류합니다."
CITATION_CONTRACT_ANSWER = "모델 답변의 인용 표기가 출처 목록과 일치하지 않아 답변을 보류합니다."
MODEL_ABSTAINED_ANSWER = "제공된 근거에서 질문에 대한 답을 확인하지 못해 답변을 보류합니다."

STRATEGIES = ("prompt_json", "native_schema")

INLINE_SOURCE = re.compile(r"\[출처:([^\[\]]*)\]")
SOURCE_ID = re.compile(r"[^\s,\[\]]+")
CITATION_LIKE = re.compile(r"출처\s*[:：]|[\[(【〔]\s*출처|\[\s*sources?\b|\bsources?\s*[:：]", re.IGNORECASE)


class UnsupportedFeatureError(RuntimeError):
    """The selected model cannot do what the selected strategy needs. Never silently downgraded."""


class SourceValidationError(ValueError):
    def __init__(self, reason: str, violations: list[str]):
        super().__init__(f"{reason}: {', '.join(violations)}")
        self.reason, self.violations = reason, violations


def system_with_instructions(system_text: str) -> str:
    return system_text + "\n" + OUTPUT_INSTRUCTIONS


# ---------------- parse step (keeps usage) ----------------
def _usage_of(out) -> dict:
    u = out.usage or {}
    return {"input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
            "reasoning_tokens": u.get("reasoning_tokens"), "usage_reported": out.usage_available,
            "finish_reason": out.finish_reason, "truncated": out.truncated}


def parse_step(raw) -> dict:
    """Model output -> {"parsed": RagAnswer|None, "error": {...}|None, "usage": {...}}. Never raises on bad output."""
    try:
        out = normalize_output(raw)
    except ModelContractError as exc:
        return {"parsed": None, "error": {"code": exc.code, "details": exc.details}, "usage": {}}
    usage = _usage_of(out)
    if out.text.strip() and out.structured is None and not out.tool_calls:
        try:
            return {"parsed": ANSWER_PARSER.parse(out.text), "error": None, "usage": usage}  # official parser
        except OutputParserException:
            pass  # fall through to the contract parser only to get a precise error code
    try:
        return {"parsed": parse_rag_answer(out), "error": None, "usage": usage}
    except ModelContractError as exc:
        return {"parsed": None, "error": {"code": exc.code, "details": exc.details}, "usage": usage}


def supports_native_schema(model) -> bool:
    from langchain_core.language_models import BaseChatModel
    if not isinstance(model, BaseChatModel):
        return False
    cls = type(model)
    return (cls.with_structured_output is not BaseChatModel.with_structured_output
            or cls.bind_tools is not BaseChatModel.bind_tools)


def build_structured_chain(model, strategy: str = "prompt_json") -> Runnable:
    if strategy == "prompt_json":
        return (STRUCTURED_PROMPT | as_runnable(model) | RunnableLambda(parse_step)).with_config(
            run_name="rag_structured_chain")
    if strategy == "native_schema":
        if not supports_native_schema(model):
            raise UnsupportedFeatureError("STRUCTURED_OUTPUT_UNSUPPORTED")
        try:
            bound = model.with_structured_output(RagAnswer, method="json_schema", strict=True, include_raw=True)
        except NotImplementedError:
            raise UnsupportedFeatureError("STRUCTURED_OUTPUT_UNSUPPORTED") from None
        return (STRUCTURED_PROMPT | bound | RunnableLambda(parse_step)).with_config(run_name="rag_native_schema_chain")
    raise ValueError("strategy must be prompt_json or native_schema")


# ---------------- source contract ----------------
def parse_citations(text: str) -> tuple[list[str], bool]:
    ids, malformed = [], False
    for match in INLINE_SOURCE.finditer(text):
        for part in match.group(1).split(","):
            part = part.strip()
            if not part or not SOURCE_ID.fullmatch(part):
                malformed = True
            else:
                ids.append(part)
    if CITATION_LIKE.search(INLINE_SOURCE.sub(" ", text)):
        malformed = True
    return ids, malformed


def validate_sources(answer: RagAnswer, evidence: list[dict]) -> dict:
    candidates = {str(row["id"]) for row in evidence}
    inline, malformed = parse_citations(answer.answer)
    cited, inline_set = set(answer.sources), set(inline)
    if (cited | inline_set) - candidates:
        raise SourceValidationError("UNKNOWN_SOURCE", ["UNKNOWN_SOURCE_ID"])
    violations = []
    if malformed:
        violations.append("MALFORMED_CITATION")
    if len(answer.sources) != len(cited):
        violations.append("DUPLICATE_SOURCES")
    if any(cid in INLINE_SOURCE.sub(" ", answer.answer) for cid in candidates):
        violations.append("BARE_SOURCE_ID")
    if answer.abstained:
        if inline:
            violations.append("ABSTAINED_WITH_CITATION")
    elif not inline:
        violations.append("MISSING_INLINE_CITATION")
    else:
        if inline_set - cited:
            violations.append("INLINE_NOT_IN_SOURCES")
        if cited - inline_set:
            violations.append("SOURCES_NOT_CITED_INLINE")
    if violations:
        raise SourceValidationError("CITATION_CONTRACT", violations)
    return {"schema": "PASS", "source_ids": "PASS", "semantic_grounding": "NOT_VERIFIED"}


# ---------------- generation ----------------
def generate_structured_answer(system_text: str, payload_json: str, evidence: list[dict], model,
                               strategy: str = "prompt_json") -> dict:
    """One chain.invoke (model called at most once), then the source contract. Bad output -> hold, not error."""
    if not evidence:
        return {"answer": NO_EVIDENCE_ANSWER, "abstained": True, "cited_ids": [], "chain_invoked": False,
                "usage": {}, "validation": {"schema": "SKIPPED", "source_ids": "SKIPPED",
                                            "semantic_grounding": "NOT_VERIFIED", "reason": "NO_EVIDENCE"}}
    chain = build_structured_chain(model, strategy)
    out = chain.invoke({"system": system_with_instructions(system_text), "payload": payload_json})
    base = {"chain_invoked": True, "usage": out["usage"], "cited_ids": []}
    if out["parsed"] is None:
        return {**base, "answer": INVALID_OUTPUT_ANSWER, "abstained": True,
                "validation": {"schema": "FAIL", "source_ids": "SKIPPED", "semantic_grounding": "NOT_VERIFIED",
                               "reason": "OUTPUT_INVALID", "error": out["error"]["code"],
                               "errors": out["error"]["details"]}}
    result: RagAnswer = out["parsed"]
    try:
        validation = validate_sources(result, evidence)
    except SourceValidationError as exc:
        return {**base, "answer": UNKNOWN_SOURCE_ANSWER if exc.reason == "UNKNOWN_SOURCE" else CITATION_CONTRACT_ANSWER,
                "abstained": True, "validation": {"schema": "PASS", "source_ids": "FAIL",
                                                  "semantic_grounding": "NOT_VERIFIED", "reason": exc.reason,
                                                  "violations": exc.violations}}
    if result.abstained:
        return {**base, "answer": MODEL_ABSTAINED_ANSWER, "abstained": True, "validation": validation}
    return {**base, "answer": result.answer, "abstained": False, "cited_ids": list(result.sources),
            "validation": validation}


def answer_sequential(question: str, *, live: bool, retrieve, model, route, build_payload,
                      strategy: str = "prompt_json") -> dict:
    """Official Chapter 02 shape as plain sequential Python (no graph):
    route -> retrieve -> structured chain -> source contract -> response (mode/route/answer/sources/usage + extras).
    retrieve(question) -> list[dict]; build_payload(question, route, evidence) -> (system_text, payload_json)."""
    r = route(question)
    if not live:
        return {"mode": "MOCK", "route": r, "answer": NO_EVIDENCE_ANSWER, "sources": [],
                "usage": {"embedding_calls": 0, "llm_calls": 0}, "abstained": True, "cited_ids": [],
                "validation": {"reason": "MOCK"}, "chain": "not_invoked"}
    evidence = retrieve(question)
    system_text, payload_json = build_payload(question, r, evidence)
    result = generate_structured_answer(system_text, payload_json, evidence, model, strategy)
    return {"mode": "LIVE", "route": r, "answer": result["answer"],
            "sources": [{"id": e["id"], "source": e["source"], "page": e["page"], "similarity": e.get("similarity")}
                        for e in evidence],
            "usage": {"llm_calls": 1 if result["chain_invoked"] else 0, **result["usage"]},
            "abstained": result["abstained"], "cited_ids": result["cited_ids"], "validation": result["validation"],
            "chain": "lcel" if result["chain_invoked"] else "not_invoked"}
