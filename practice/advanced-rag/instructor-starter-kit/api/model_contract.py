"""Chapter 02 (17.3 / Advanced 6-2): one contract for whatever a chat model returns.

Different models (and adapters) hand back different shapes: a plain string, an AIMessage with string or list
content, a dict that is already structured, a Pydantic object, or a message that asks for a tool instead of
answering. normalize_output() turns every shape into one ModelOutput; parse_rag_answer() turns that into the
RagAnswer contract or raises ModelContractError with a short code. Nothing here calls a model, retries, or falls
back to another model: an unsupported shape is an explicit error.

Error codes (ModelContractError.code):
  EMPTY_RESPONSE       no text, no structured value, no tool call
  INVALID_JSON         text is not one JSON object (```json fences are accepted)
  MISSING_FIELD        a required RagAnswer field is absent
  WRONG_TYPE           a field has the wrong type (strict: "false" is not a bool)
  CONTRACT_VIOLATION   other schema rules (extra field, empty answer, sources/abstained mismatch)
  UNEXPECTED_TOOL_CALL the model asked to run a tool where an answer was required
  UNSUPPORTED_OUTPUT   a shape this contract does not know (no silent str() conversion)
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator


class RagAnswer(BaseModel):
    """Structured answer contract (same rules as the official Chapter 02 completed example)."""
    model_config = ConfigDict(strict=True, extra="forbid")
    answer: str
    sources: list[str]
    abstained: bool

    @model_validator(mode="after")
    def consistency(self):
        if not self.answer.strip():
            raise ValueError("answer must not be empty")
        if self.abstained == bool(self.sources):
            raise ValueError("sources required for an answer, forbidden for abstention")
        return self


class ModelContractError(ValueError):
    """Carries a code and field locations only; never the model's raw text."""

    def __init__(self, code: str, details: list[dict] | None = None):
        super().__init__(code)
        self.code = code
        self.details = details or []


@dataclass
class ModelOutput:
    text: str = ""
    structured: dict | None = None
    tool_calls: list = field(default_factory=list)
    usage: dict | None = None            # None = the provider reported no usage (kept distinct from zeros)
    finish_reason: str | None = None
    truncated: bool = False
    source_type: str = ""

    @property
    def usage_available(self) -> bool:
        return self.usage is not None


FENCE = re.compile(r"^\s*```(?:json)?\s*\n(.*)\n\s*```\s*$", re.S)


def _message_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):  # list content: keep text blocks only (reasoning/tool blocks are not answer text)
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
                parts.append(block["text"])
        return "".join(parts)
    return ""


def _usage(msg) -> dict | None:
    meta = getattr(msg, "usage_metadata", None)
    if not meta:
        return None
    details = meta.get("output_token_details") or {}
    return {"input_tokens": meta.get("input_tokens"), "output_tokens": meta.get("output_tokens"),
            "reasoning_tokens": details.get("reasoning")}


def normalize_output(raw) -> ModelOutput:
    """Any supported model return value -> ModelOutput."""
    from langchain_core.messages import AIMessage

    if isinstance(raw, AIMessage):
        rmeta = raw.response_metadata or {}
        finish = rmeta.get("finish_reason")
        incomplete = rmeta.get("status") == "incomplete"
        return ModelOutput(text=_message_text(raw.content), tool_calls=list(raw.tool_calls or []),
                           usage=_usage(raw), finish_reason=finish if isinstance(finish, str) else None,
                           truncated=finish == "length" or incomplete, source_type="AIMessage")
    if isinstance(raw, str):
        return ModelOutput(text=raw, source_type="str")
    if isinstance(raw, BaseModel):
        return ModelOutput(structured=raw.model_dump(), source_type=type(raw).__name__)
    if isinstance(raw, dict):
        # with_structured_output(include_raw=True) shape: {"raw": AIMessage, "parsed": ..., "parsing_error": ...}
        if "raw" in raw and "parsed" in raw:
            base = normalize_output(raw["raw"])
            parsed = raw.get("parsed")
            if isinstance(parsed, BaseModel):
                parsed = parsed.model_dump()
            base.structured = parsed if isinstance(parsed, dict) else None
            base.source_type = "structured_with_raw"
            return base
        return ModelOutput(structured=raw, source_type="dict")
    raise ModelContractError("UNSUPPORTED_OUTPUT", [{"loc": "<model>", "type": type(raw).__name__}])


def _loads_object(text: str) -> dict:
    m = FENCE.match(text)
    body = m.group(1) if m else text
    try:
        value = json.loads(body)
    except json.JSONDecodeError:
        raise ModelContractError("INVALID_JSON", [{"loc": "<json>", "type": "JSONDecodeError"}]) from None
    if not isinstance(value, dict):
        raise ModelContractError("INVALID_JSON", [{"loc": "<json>", "type": type(value).__name__}])
    return value


def _code_for(errors: list[dict]) -> str:
    kinds = {e["type"] for e in errors}
    if "missing" in kinds:
        return "MISSING_FIELD"
    if any(k.endswith("_type") or k.endswith("_parsing") for k in kinds):
        return "WRONG_TYPE"
    return "CONTRACT_VIOLATION"


def parse_rag_answer(out: ModelOutput) -> RagAnswer:
    """ModelOutput -> RagAnswer. Tool calls are refused here: answering and running tools are separate steps."""
    if out.tool_calls:
        raise ModelContractError("UNEXPECTED_TOOL_CALL", [{"loc": "tool_calls", "type": str(len(out.tool_calls))}])
    if out.structured is not None:
        data = out.structured
    elif out.text.strip():
        data = _loads_object(out.text)
    else:
        raise ModelContractError("EMPTY_RESPONSE")
    try:
        return RagAnswer.model_validate(data)
    except ValidationError as exc:
        details = [{"loc": ".".join(str(x) for x in e["loc"]) or "<model>", "type": e["type"]} for e in exc.errors()]
        raise ModelContractError(_code_for(details), details) from None
