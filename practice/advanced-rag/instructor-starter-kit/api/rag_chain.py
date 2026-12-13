"""LCEL answer-generation step of the /api/query service path (Chapter 02 / B5).

The LangGraph route -> retrieve -> specialist structure of api/index.py is unchanged. Only the generation inside
`specialist` is a LangChain Expression Language chain:

    ChatPromptTemplate  |  chat model  |  RunnableLambda(parse_message)   ->  {"answer", "usage"}
    then, outside the chain:  check_citations(answer, evidence)           ->  citation check / hold

* The prompt renders the SAME two messages as before: build_messages() produces the system text and the human JSON,
  which enter the template as variables (so braces inside evidence are never parsed as template syntax).
* The output parser keeps the provider metadata (token usage, finish reason). A plain StrOutputParser would drop it.
* Citation check: any chunk-id shaped token (<id>:<page>:<n>) in the answer must belong to this request's retrieved
  evidence. This detects fabricated chunk IDs; it does NOT verify that the cited text supports the statement.
"""

import re

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda

ANSWER_PROMPT = ChatPromptTemplate.from_messages([("system", "{system}"), ("human", "{payload}")])

CITATION_HOLD_ANSWER = "답변에 포함된 출처가 검색된 근거와 일치하지 않아 답변을 보류합니다. 교육용 파일럿입니다."

# chunk ids look like <document hash or id>:<page>:<chunk index>
CHUNK_ID_TOKEN = re.compile(r"[A-Za-z0-9._@\-]{8,}:\d+:\d+")


def message_text(msg) -> str:
    """Answer text only. List-style content (reasoning models / Responses API) is joined from its text parts;
    str() of such a list would leak block reprs, including reasoning blocks."""
    content = getattr(msg, "content", "")
    if isinstance(content, str):
        return content
    text = getattr(msg, "text", None)
    if not isinstance(text, str) and callable(text):  # older langchain-core: text() method
        text = text()
    return str(text) if isinstance(text, str) else ""


def parse_message(msg) -> dict:
    """Output parser: model message -> {"answer": text, "usage": provider metadata}. Nothing is dropped."""
    meta = getattr(msg, "usage_metadata", None) or {}
    rmeta = getattr(msg, "response_metadata", None) or {}
    finish = rmeta.get("finish_reason")
    # Chat Completions reports a cut-off answer as finish_reason "length"; the Responses API as status "incomplete".
    incomplete = rmeta.get("status") == "incomplete"
    reason = (rmeta.get("incomplete_details") or {}).get("reason") if incomplete else None
    details = meta.get("output_token_details") or {}
    answer = message_text(msg)
    return {
        "answer": answer,
        "usage": {
            "input_tokens": meta.get("input_tokens"),
            "output_tokens": meta.get("output_tokens"),
            "reasoning_tokens": details.get("reasoning"),
            "finish_reason": finish if isinstance(finish, str) else None,
            "incomplete_reason": reason if isinstance(reason, str) else None,
            "truncated": finish == "length" or incomplete,
            "empty_answer": not answer.strip(),
        },
    }


def as_runnable(model) -> Runnable:
    """Chat models are Runnables. A duck-typed object that only has .invoke() is adapted so it can join the chain."""
    return model if isinstance(model, Runnable) else RunnableLambda(lambda value: model.invoke(value))


def build_answer_chain(model) -> Runnable:
    """prompt | model | output parser. Invoke with {"system": str, "payload": str}."""
    return (ANSWER_PROMPT | as_runnable(model) | RunnableLambda(parse_message)).with_config(run_name="rag_answer_chain")


def check_citations(answer: str, evidence: list) -> dict:
    """Source check after the chain. cited_ids: retrieved ids that appear in the answer.
    violations: ["UNKNOWN_SOURCE"] if the answer names a chunk-id shaped token that is not in the evidence."""
    known = [str(e["id"]) for e in evidence]
    cited = [k for k in known if k in answer]
    unknown = sorted({t for t in CHUNK_ID_TOKEN.findall(answer) if not any(t == k or t in k for k in known)})
    return {"cited_ids": cited, "violations": ["UNKNOWN_SOURCE"] if unknown else []}
