"""Chapter 02 (7-2): deterministic grounding checks (report-only, not wired into /api/query). Synthetic data."""
from api.grounding import check_grounding, cited_ids

A, B, C = "docaaaaaaaa:3:0", "docaaaaaaaa:1:0", "docbbbbbbbb:2:0"
EV = [{"id": A, "source": "D18.pdf", "page": 3, "content": "안전대 착용 전 죔줄의 재봉상태와 로프 마모를 확인한다. 죔줄은 2m 이내로 사용한다."},
      {"id": B, "source": "D18.pdf", "page": 1, "content": "작업자 추락 시 구조 장치 안내와 교육 일정 공지"},
      {"id": C, "source": "D20.pdf", "page": 2, "content": "사다리 발판 폭은 30센티미터 이상이어야 한다."}]
Q = "안전대 착용 전 점검사항은 무엇인가요?"


def codes(r):
    return [f["code"] for f in r["flags"]]


def test_supported_answer_has_no_flags():
    r = check_grounding(f"착용 전 죔줄의 재봉상태와 로프 마모를 확인합니다 [출처: {A}]. 죔줄은 2m 이내로 사용합니다 [출처: {A}].", EV, Q)
    assert codes(r) == [] and r["cited_ids"] == [A] and r["semantic_grounding"] == "NOT_VERIFIED"


def test_missing_citation_and_hold_is_not_flagged():
    assert codes(check_grounding("죔줄을 확인합니다.", EV, Q)) == ["MISSING_CITATION"]
    r = check_grounding("근거가 부족해 답변을 보류합니다.", EV, Q)
    assert r["abstained"] is True and codes(r) == []


def test_unknown_id():
    assert "UNKNOWN_SOURCE" in codes(check_grounding("x [출처: zzzzzzzz:9:9]", EV, Q))


def test_existing_but_irrelevant_source():
    r = check_grounding(f"추락 시 구조 장치 안내가 있습니다 [출처: {B}]", EV, Q)
    assert "LOW_RELEVANCE" in codes(r) and r["relevance"][B] < 0.15


def test_wrong_page_and_wrong_document_named_in_answer():
    r = check_grounding(f"D20.pdf p.5에 따르면 죔줄의 재봉상태를 확인합니다 [출처: {A}]", EV, Q)
    assert "PAGE_MISMATCH" in codes(r) and "DOCUMENT_MISMATCH" in codes(r)
    assert check_grounding(f"D18.pdf 3쪽: 죔줄의 재봉상태를 확인합니다 [출처: {A}]", EV, Q)["flags"] == []


def test_number_not_in_cited_source_is_flagged():
    r = check_grounding(f"죔줄은 3m 이내로 사용합니다 [출처: {A}]", EV, Q)
    assert {"code": "NUMBER_NOT_IN_SOURCE", "value": "3m"} in r["flags"]
    assert "NUMBER_NOT_IN_SOURCE" not in codes(check_grounding(f"죔줄은 2미터 이내 [출처: {A}]", EV, Q))


def test_sentence_without_lexical_support_is_flagged():
    r = check_grounding(f"헬멧 턱끈을 단단히 조이고 보안경을 반드시 착용하십시오 [출처: {A}]", EV, Q)
    assert "LOW_LEXICAL_SUPPORT" in codes(r)


def test_multi_evidence_question_requires_all_sources():
    r = check_grounding(f"죔줄 재봉상태 확인 [출처: {A}]", EV, Q, required_ids=(A, C))
    assert {"code": "REQUIRED_SOURCE_MISSING", "id": C} in r["flags"]


def test_bare_chunk_ids_are_also_collected():
    assert cited_ids(f"출처: D18.pdf, ID {A}") == [A]


def test_chunk_id_inside_a_labelled_citation_is_the_source():
    # real V1 output format (2026-12-13): file name and page are labels, not ids
    r = check_grounding(f"죔줄의 재봉상태 확인 **[출처: D18.pdf p.3, ID `{A}`]**", EV, Q)
    assert r["cited_ids"] == [A] and "UNKNOWN_SOURCE" not in codes(r) and "PAGE_MISMATCH" not in codes(r)
