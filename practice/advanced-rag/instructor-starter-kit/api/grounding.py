"""Chapter 02 (7-2): deterministic source checks beyond "is the cited id in the retrieved set".

Report-only helper for evaluation and review. It is NOT wired into /api/query and never changes an answer.
Every check is deterministic (regex, character bigrams, number matching); no model is called.

What it can flag
  MISSING_CITATION     a non-abstaining answer cites nothing
  UNKNOWN_SOURCE       a cited id is not in this request's evidence
  PAGE_MISMATCH        the answer names a page (p.3 / 3쪽 / 3페이지) that no cited chunk is on
  DOCUMENT_MISMATCH    the answer names a document file that no cited chunk comes from
  LOW_RELEVANCE        a cited chunk shares few character bigrams with the question
  NUMBER_NOT_IN_SOURCE a number+unit in the answer (2m, 40센티미터, 30분) appears in no cited chunk
  LOW_LEXICAL_SUPPORT  a sentence shares few character bigrams with the cited chunks
  REQUIRED_SOURCE_MISSING  an expected id (multi-evidence questions) is not cited

What it cannot do
  Decide whether a sentence is *semantically* supported. Lexical overlap is a weak proxy: a paraphrase can score
  low and a contradiction can score high. semantic_grounding is therefore always "NOT_VERIFIED".
"""
from __future__ import annotations

import re

CHUNK_ID = re.compile(r"[A-Za-z0-9._@\-]{8,}:\d+:\d+")
INLINE = re.compile(r"\[출처:\s*([^\[\]]*)\]")
PAGE_REF = re.compile(r"(?:\bp\.?\s*(\d+)|(\d+)\s*(?:쪽|페이지))", re.I)
DOC_REF = re.compile(r"[\w\-.]+\.pdf", re.I)
NUMBER_UNIT = re.compile(r"(\d+(?:\.\d+)?)\s*(m|미터|cm|센티미터|mm|밀리미터|kg|킬로그램|분|초|시간|개|%|퍼센트)", re.I)
UNIT_ALIASES = {"미터": "m", "센티미터": "cm", "밀리미터": "mm", "킬로그램": "kg", "퍼센트": "%"}
SENTENCE_SPLIT = re.compile(r"(?<=[.!?。])\s+|\n+")
HANGUL_ALNUM = re.compile(r"[가-힣A-Za-z0-9]")

HOLD_MARKERS = ("보류",)


def _bigrams(text: str) -> set[str]:
    chars = "".join(HANGUL_ALNUM.findall(text.lower()))
    return {chars[i:i + 2] for i in range(len(chars) - 1)}


def _overlap(part: str, whole: str) -> float:
    a = _bigrams(part)
    return len(a & _bigrams(whole)) / len(a) if a else 1.0


def _numbers(text: str) -> set[tuple[str, str]]:
    return {(n, UNIT_ALIASES.get(u.lower(), u.lower())) for n, u in NUMBER_UNIT.findall(text)}


def cited_ids(answer: str) -> list[str]:
    ids = []
    for m in INLINE.finditer(answer):
        inner = m.group(1)
        chunk_ids = CHUNK_ID.findall(inner)
        # "[출처: D18.pdf p.3, ID `<chunk id>`]": the chunk id is the source; file name/page are labels, not ids
        ids += chunk_ids if chunk_ids else [p.strip() for p in inner.split(",") if p.strip()]
    ids += CHUNK_ID.findall(INLINE.sub(" ", answer))
    return list(dict.fromkeys(ids))


def check_grounding(answer: str, evidence: list[dict], question: str = "", *, required_ids=(),
                    relevance_min: float = 0.15, support_min: float = 0.35) -> dict:
    by_id = {str(e["id"]): e for e in evidence}
    ids = cited_ids(answer)
    known = [i for i in ids if i in by_id]
    flags: list[dict] = []
    abstained = any(m in answer for m in HOLD_MARKERS) and not ids

    if not ids and not abstained:
        flags.append({"code": "MISSING_CITATION"})
    for i in ids:
        if i not in by_id:
            flags.append({"code": "UNKNOWN_SOURCE", "id": i})
    cited = [by_id[i] for i in known]
    cited_text = "\n".join(str(e.get("content", "")) for e in cited)

    pages = {int(a or b) for a, b in PAGE_REF.findall(CHUNK_ID.sub(" ", answer))}
    cited_pages = {int(e["page"]) for e in cited if str(e.get("page", "")).isdigit() or isinstance(e.get("page"), int)}
    for p in sorted(pages - cited_pages):
        if cited:
            flags.append({"code": "PAGE_MISMATCH", "page": p})
    docs = {d.lower() for d in DOC_REF.findall(answer)}
    cited_docs = {str(e.get("source", "")).lower() for e in cited}
    for d in sorted(docs - cited_docs):
        if cited:
            flags.append({"code": "DOCUMENT_MISMATCH", "document": d})

    relevance = {}
    if question:
        for e in cited:
            relevance[str(e["id"])] = round(_overlap(question, str(e.get("content", ""))), 3)
            if relevance[str(e["id"])] < relevance_min:
                flags.append({"code": "LOW_RELEVANCE", "id": str(e["id"])})

    for n, u in sorted(_numbers(CHUNK_ID.sub(" ", INLINE.sub(" ", answer))) - _numbers(cited_text)):
        if cited:
            flags.append({"code": "NUMBER_NOT_IN_SOURCE", "value": f"{n}{u}"})

    weak = []
    if cited:
        body = CHUNK_ID.sub(" ", INLINE.sub(" ", answer))
        # citation lines ("출처: D18.pdf p.3 ...") are checked above, not as statements
        statements = [s for s in SENTENCE_SPLIT.split(body) if len(_bigrams(s)) >= 6 and "출처" not in s]
        for idx, sent in enumerate(statements):
            score = _overlap(sent, cited_text)
            if score < support_min:
                weak.append(idx)
        if weak:
            flags.append({"code": "LOW_LEXICAL_SUPPORT", "sentences": weak})

    for r in required_ids:
        if r not in ids:
            flags.append({"code": "REQUIRED_SOURCE_MISSING", "id": r})

    return {"cited_ids": ids, "abstained": abstained, "flags": flags, "relevance": relevance,
            "method": "deterministic-lexical", "semantic_grounding": "NOT_VERIFIED"}
