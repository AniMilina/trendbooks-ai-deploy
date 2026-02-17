from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

from .schemas import RunMetadata

# Always write run logs to the project root, regardless of CWD.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUN_LOG_PATH = PROJECT_ROOT / "logs" / "runs.jsonl"


def _model_dump(meta: RunMetadata) -> dict:
    try:
        return meta.model_dump()
    except AttributeError:
        return meta.dict()

def _json_default(obj):
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")


def append_run_log(meta: RunMetadata) -> None:
    RUN_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = _model_dump(meta)
    with RUN_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=True, default=_json_default))
        f.write("\n")
