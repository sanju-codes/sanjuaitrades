"""15-minute continuous data collection, RL training and gated auto-promotion."""
import json
import os
from pathlib import Path
from ai_engine import fetch_candles
from rl_agent import train_candidate

DATA_PATH = Path("rl_training_data.json")
MODEL_PATH = Path("rl_model.json")
REPORT_PATH = Path("rl_training_report.json")
MAX_CANDLES = 5000


def _load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(path, value):
    path.write_text(json.dumps(value, separators=(",", ":")), encoding="utf-8")


def collect_and_train():
    fresh = fetch_candles()
    if "open_time" not in fresh:
        raise RuntimeError("Candle timestamps missing; continuous dataset cannot be safely merged")
    old = _load(DATA_PATH, [])
    merged = {int(row[0]): row for row in old}
    for i, ts in enumerate(fresh["open_time"]):
        row = [int(ts), float(fresh["open"][i]), float(fresh["high"][i]),
               float(fresh["low"][i]), float(fresh["close"][i]), float(fresh["volume"][i])]
        merged[int(ts)] = row
    rows = [merged[k] for k in sorted(merged)][-MAX_CANDLES:]
    _save(DATA_PATH, rows)
    candles = {
        "open": [r[1] for r in rows], "high": [r[2] for r in rows],
        "low": [r[3] for r in rows], "close": [r[4] for r in rows],
        "volume": [r[5] for r in rows],
    }
    if len(rows) < 600:
        report = {"status": "COLLECTING_DATA", "candles": len(rows),
                  "required": 600, "promotion_mode": "AUTO", "decision": "NO_MODEL_CHANGE"}
        _save(REPORT_PATH, report)
        return candles, report

    champion = _load(MODEL_PATH, None)
    candidate, report = train_candidate(candles, champion=champion)
    if report["candidate_approved"]:
        candidate["version"] = int(champion.get("version", 0)) + 1 if champion else 1
        _save(MODEL_PATH, candidate)
    report["model_version"] = candidate["version"] if report["candidate_approved"] else (champion.get("version") if champion else None)
    report["status"] = "PROMOTED" if report["candidate_approved"] else ("KEEP_EXISTING_CHAMPION" if champion else "NO_APPROVED_MODEL")
    report["candles_stored"] = len(rows)
    report["training_schedule"] = "15m"
    report["symbol"] = "BTCUSDT"
    _save(REPORT_PATH, report)
    return candles, report


if __name__ == "__main__":
    data, result = collect_and_train()
    print(json.dumps(result, indent=2))
