"""Nhật ký chạy trên bộ trace: mỗi ca một TraceRecord (docs/02-data-contracts.md), chỉ nối thêm, không ghi đè.

Mỗi lần chạy có run_id riêng, nên so được các lần chạy với nhau (đổi luật, đổi model, chạy lại GPT).
"""

import json
from datetime import datetime, timezone


def new_run_id(tool, rule_version, now=None):
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return f"{moment:%Y%m%dT%H%M%SZ}-{tool}-{rule_version}"


def record(run_id, dataset_version, result, latency_ms, model_version=None, usage=None):
    return {
        "run_id": run_id,
        "dataset_version": dataset_version,
        "rule_version": result["rule_version"],
        "model_version": model_version,
        "sample_id": result["sample_id"],
        "result": result,
        "latency_ms": round(latency_ms, 1),
        "usage": usage,
        "error": result.get("note") if result["status"] == "error" else None,
    }


def append(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in records)


def read(path, run_id=None):
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if run_id is None or r["run_id"] == run_id]
