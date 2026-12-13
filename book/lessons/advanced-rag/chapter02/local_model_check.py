"""Chapter 02 optional 6-6: local model readiness and adapter (no download, no install, no remote call).

  python local_model_check.py preflight      what is installed / reachable on THIS machine (loopback only)
  python local_model_check.py run --approved --model <name>
                                             one structured request to a model ALREADY served on 127.0.0.1
                                             (OpenAI-compatible endpoint, e.g. Ollama /v1); refuses otherwise

The adapter uses the existing langchain-openai package against a loopback OpenAI-compatible endpoint, so no new
Python package is needed. Answers go through the same RagAnswer contract as the cloud model (api/structured_rag.py).
Downloading a model or installing a runtime is outside this script and needs separate approval.
"""
from __future__ import annotations

import ctypes
import importlib.util
import json
import os
import platform
import shutil
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

KIT = Path(__file__).resolve().parents[4] / "practice" / "advanced-rag" / "instructor-starter-kit"
if str(KIT) not in sys.path:
    sys.path.insert(0, str(KIT))

LOOPBACK = {"127.0.0.1", "localhost", "::1"}
DEFAULT_BASE = "http://127.0.0.1:11434/v1"


def _ram_gb() -> float | None:
    if platform.system() != "Windows":
        return None

    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return round(m.ullTotalPhys / 1024 ** 3, 1)


def _port_open(host: str, port: int) -> bool:
    if host not in LOOPBACK:
        raise ValueError("loopback only")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        return s.connect_ex((host, port)) == 0
    finally:
        s.close()


def preflight() -> dict:
    local_app = os.environ.get("LOCALAPPDATA", "")
    return {
        "python": platform.python_version(),
        "ollama_on_path": shutil.which("ollama") is not None,
        "ollama_default_dir": bool(local_app) and (Path(local_app) / "Programs" / "Ollama").exists(),
        "port_11434_listening": _port_open("127.0.0.1", 11434),
        "langchain_ollama_installed": importlib.util.find_spec("langchain_ollama") is not None,
        "langchain_openai_installed": importlib.util.find_spec("langchain_openai") is not None,
        "ram_gb": _ram_gb(),
        "network_calls": 0,
    }


def check_base_url(base_url: str) -> str:
    u = urlparse(base_url)
    if u.scheme not in ("http", "https") or u.hostname not in LOOPBACK:
        raise ValueError("local model base_url must be a loopback address")
    return base_url


def local_chat_model(model: str, base_url: str = DEFAULT_BASE, http_client=None, max_tokens: int = 800):
    """OpenAI-compatible chat model on loopback. No retries; no fallback to a cloud model."""
    from langchain_openai import ChatOpenAI
    if not model.strip():
        raise ValueError("model name required")
    return ChatOpenAI(model=model, base_url=check_base_url(base_url), api_key="local-endpoint-no-key",
                      timeout=60, max_retries=0, max_tokens=max_tokens, http_client=http_client)


SYNTHETIC_EVIDENCE = [{"id": "FALL-01", "source": "synthetic", "page": 1, "content": "합성 자료: 안전대 실제 수량은 8개이다."}]


def run(model_name: str, base_url: str = DEFAULT_BASE) -> dict:
    from api.structured_rag import generate_structured_answer
    pre = preflight()
    if not pre["port_11434_listening"] and base_url == DEFAULT_BASE:
        return {"status": "HOLD", "reason": "no local model server on 127.0.0.1:11434", "model_api_calls": 0}
    payload = json.dumps({"role": "prevention", "question": "안전대 실제 수량", "evidence": SYNTHETIC_EVIDENCE},
                         ensure_ascii=False)
    res = generate_structured_answer("합성 자료만 사용한다. 불충분하면 보류한다.", payload, SYNTHETIC_EVIDENCE,
                                     local_chat_model(model_name, base_url))
    return {"status": "RUN", "answer": res["answer"], "validation": res["validation"], "usage": res["usage"]}


if __name__ == "__main__":
    args = sys.argv[1:] or ["preflight"]
    if args[0] == "preflight":
        print(json.dumps(preflight(), ensure_ascii=False, indent=2))
    elif args[0] == "run" and "--approved" in args and "--model" in args:
        print(json.dumps(run(args[args.index("--model") + 1]), ensure_ascii=False, indent=2))
    else:
        sys.exit("RUN: HOLD (needs: run --approved --model <name>); no call made")
