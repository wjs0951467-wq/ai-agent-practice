"""Chapter 02 Advanced 6-5: Tool Calling contract (offline, synthetic data).

The model only REQUESTS a tool (AIMessage.tool_calls). The application decides whether to run it:
  1. name must be registered and allowed for this run        -> UNKNOWN_TOOL / TOOL_NOT_ALLOWED
  2. write-capable tools are refused unless explicitly granted -> PERMISSION_DENIED
  3. arguments are validated strictly (Pydantic)              -> MISSING_ARGUMENT / WRONG_ARGUMENT_TYPE / ARGUMENT_OUT_OF_RANGE
  4. at most max_calls executions per run                     -> CALL_LIMIT_EXCEEDED
  5. the tool runs; a failure is returned as an error result  -> TOOL_FAILED (never raised to the model loop)
  6. each result goes back as a ToolMessage with the same tool_call_id and a JSON body
No real DB or external service is touched: the only executable tool reads a synthetic in-memory table.

  python tool_calling_lab.py fixture        run the cases below with a fake model (0 API calls)
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import Callable

from langchain_core.messages import AIMessage, ToolMessage
from pydantic import BaseModel, ConfigDict, Field, ValidationError

SYNTHETIC_STOCK = {"안전대": 8, "안전모": 12, "안전화": 5}   # synthetic, not real inventory


class CheckEquipmentArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    item: str = Field(min_length=1, max_length=20)
    quantity: int = Field(ge=0, le=1000)


class UpdateStockArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    item: str
    delta: int


def check_safety_equipment(args: CheckEquipmentArgs) -> dict:
    if args.item not in SYNTHETIC_STOCK:
        raise LookupError("unknown item")
    actual = SYNTHETIC_STOCK[args.item]
    return {"item": args.item, "required": args.quantity, "actual": actual, "enough": actual >= args.quantity}


def update_stock(args: UpdateStockArgs) -> dict:  # pragma: no cover - must never run without a grant
    raise AssertionError("write tool executed")


@dataclass(frozen=True)
class Tool:
    name: str
    args_model: type[BaseModel]
    fn: Callable
    writes: bool = False


REGISTRY = {
    "check_safety_equipment": Tool("check_safety_equipment", CheckEquipmentArgs, check_safety_equipment),
    "update_stock": Tool("update_stock", UpdateStockArgs, update_stock, writes=True),
}


@dataclass
class Policy:
    allowed: frozenset = frozenset({"check_safety_equipment"})
    write_granted: bool = False
    max_calls: int = 2


@dataclass
class Outcome:
    executed: int = 0
    messages: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def _arg_error(exc: ValidationError) -> str:
    kinds = {e["type"] for e in exc.errors()}
    if "missing" in kinds:
        return "MISSING_ARGUMENT"
    if kinds & {"greater_than_equal", "less_than_equal", "string_too_short", "string_too_long"}:
        return "ARGUMENT_OUT_OF_RANGE"
    return "WRONG_ARGUMENT_TYPE"


def handle_tool_calls(msg: AIMessage, policy: Policy | None = None) -> Outcome:
    """Validate and (maybe) run each requested tool. Returns ToolMessages for the next model turn."""
    policy = policy or Policy()
    out = Outcome()
    for call in msg.tool_calls:
        cid, name = call.get("id") or "", call.get("name")

        def reply(body: dict, status: str = "success"):
            out.messages.append(ToolMessage(content=json.dumps(body, ensure_ascii=False), tool_call_id=cid,
                                            name=name or "unknown", status=status))

        def refuse(code: str):
            out.errors.append({"tool_call_id": cid, "code": code})
            reply({"error": code}, "error")

        tool = REGISTRY.get(name)
        if tool is None:
            refuse("UNKNOWN_TOOL")
            continue
        if name not in policy.allowed:
            refuse("TOOL_NOT_ALLOWED")
            continue
        if tool.writes and not policy.write_granted:
            refuse("PERMISSION_DENIED")
            continue
        try:
            args = tool.args_model.model_validate(call.get("args") or {})
        except ValidationError as exc:
            refuse(_arg_error(exc))
            continue
        if out.executed >= policy.max_calls:
            refuse("CALL_LIMIT_EXCEEDED")
            continue
        out.executed += 1
        try:
            reply({"result": tool.fn(args)})
        except Exception as exc:  # noqa: BLE001 - failure is data for the model, not a crash
            refuse("TOOL_FAILED")
            out.errors[-1]["error_type"] = type(exc).__name__
    return out


def tool_call(name, args, cid="call_1"):
    return {"name": name, "args": args, "id": cid, "type": "tool_call"}


CASES = {
    "valid": [tool_call("check_safety_equipment", {"item": "안전대", "quantity": 8})],
    "unknown_tool": [tool_call("delete_all", {})],
    "not_allowed_write": [tool_call("update_stock", {"item": "안전대", "delta": -1})],
    "missing_argument": [tool_call("check_safety_equipment", {"item": "안전대"})],
    "wrong_type": [tool_call("check_safety_equipment", {"item": "안전대", "quantity": "8"})],
    "out_of_range": [tool_call("check_safety_equipment", {"item": "안전대", "quantity": -1})],
    "tool_failure": [tool_call("check_safety_equipment", {"item": "없는장비", "quantity": 1})],
    "call_limit": [tool_call("check_safety_equipment", {"item": "안전대", "quantity": 1}, f"c{i}") for i in range(3)],
}


def run_fixture() -> dict:
    results = {}
    for name, calls in CASES.items():
        o = handle_tool_calls(AIMessage(content="", tool_calls=calls))
        results[name] = {"executed": o.executed, "errors": [e["code"] for e in o.errors],
                         "tool_messages": len(o.messages)}
    return {"mode": "FIXTURE", "model_api_calls": 0, "db_writes": 0, "cases": results}


if __name__ == "__main__":
    if (sys.argv[1:] or ["fixture"])[0] != "fixture":
        sys.exit("only the offline fixture mode exists here; the recorded LIVE tool request is in validation.md section 6")
    print(json.dumps(run_fixture(), ensure_ascii=False, indent=2))
    print("mode=FIXTURE model_api_calls=0")
