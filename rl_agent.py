"""Small, dependency-light tabular RL policy for the SANJU Demo engine.

The policy can only choose HOLD/LONG/SHORT. It cannot set leverage, sizing,
stops, symbols, endpoints, or risk limits. Promotion is gated by a frozen
chronological holdout; a failed candidate never replaces the champion.
"""
import json
import math
from pathlib import Path

ACTIONS = ("HOLD", "LONG", "SHORT")
HORIZON = 3
ROUND_TRIP_COST = 0.0008
MIN_TRADES = 10
MIN_NET_RETURN = 0.002
MAX_DRAWDOWN = 0.05
MIN_EDGE = 0.0008


def _state(c, i):
    close, high, low, volume = c["close"], c["high"], c["low"], c["volume"]
    ret3 = close[i] / close[i - 3] - 1.0
    ret12 = close[i] / close[i - 12] - 1.0
    ema_fast = sum(close[max(0, i - 8):i + 1]) / len(close[max(0, i - 8):i + 1])
    ema_slow = sum(close[max(0, i - 20):i + 1]) / len(close[max(0, i - 20):i + 1])
    spread = ema_fast / ema_slow - 1.0
    candle_range = (high[i] - low[i]) / close[i]
    avg_range = sum((high[j] - low[j]) / close[j] for j in range(max(0, i - 13), i + 1)) / min(14, i + 1)
    avg_volume = sum(volume[max(0, i - 19):i + 1]) / len(volume[max(0, i - 19):i + 1])
    volume_ratio = volume[i] / max(avg_volume, 1e-12)

    def bucket(value, cuts):
        for n, edge in enumerate(cuts):
            if value < edge:
                return n
        return len(cuts)

    return "|".join(map(str, (
        bucket(ret3, [-0.003, -0.001, 0.001, 0.003]),
        bucket(ret12, [-0.008, -0.002, 0.002, 0.008]),
        bucket(spread, [-0.002, -0.0005, 0.0005, 0.002]),
        bucket(avg_range, [0.001, 0.002, 0.004]),
        bucket(volume_ratio, [0.7, 1.3, 2.0]),
    )))


def _evaluate(c, q_table, start, end):
    close = c["close"]
    equity, peak, max_dd = 1.0, 1.0, 0.0
    trade_returns = []
    i = start
    while i + HORIZON < end:
        state = _state(c, i)
        q = q_table.get(state, [0.0, 0.0, 0.0])
        action = max(range(3), key=lambda a: q[a])
        if action == 0 or q[action] < MIN_EDGE:
            i += 1
            continue
        direction = 1.0 if action == 1 else -1.0
        gross = direction * (close[i + HORIZON] / close[i] - 1.0)
        net = gross - ROUND_TRIP_COST
        trade_returns.append(net)
        equity *= max(0.0, 1.0 + net)
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak if peak else 1.0)
        i += HORIZON
    return {
        "trades": len(trade_returns),
        "win_rate": sum(x > 0 for x in trade_returns) / len(trade_returns) if trade_returns else 0.0,
        "net_return": equity - 1.0,
        "max_drawdown": max_dd,
        "avg_trade_return": sum(trade_returns) / len(trade_returns) if trade_returns else 0.0,
    }


def train_candidate(candles, champion=None, seed=20261128):
    """Train on the first 70%, evaluate once on the untouched final 30%."""
    import random
    close = candles["close"]
    first = 50
    last = len(close) - HORIZON - 1
    if last - first < 500:
        raise RuntimeError("RL needs at least 500 usable closed candles")
    split = first + int((last - first) * 0.70)
    states = {i: _state(candles, i) for i in range(first, last + 1)}
    q = {}
    rng = random.Random(seed)
    alpha, gamma = 0.12, 0.85
    for _ in range(18):
        epsilon = 0.25
        for i in range(first, split):
            state = states[i]
            values = q.setdefault(state, [0.0, 0.0, 0.0])
            if rng.random() < epsilon:
                action = rng.randrange(3)
            else:
                best = max(values)
                choices = [a for a, value in enumerate(values) if value == best]
                action = rng.choice(choices)
            direction = 1.0 if action == 1 else (-1.0 if action == 2 else 0.0)
            reward = direction * (close[i + HORIZON] / close[i] - 1.0) - (ROUND_TRIP_COST if action else 0.0)
            next_values = q.setdefault(states[min(i + HORIZON, split - 1)], [0.0, 0.0, 0.0])
            target = reward + gamma * max(next_values)
            values[action] += alpha * (target - values[action])
    metrics = _evaluate(candles, q, split, last)
    baseline = _evaluate(candles, {}, split, last)
    champion_metrics = None
    if champion and isinstance(champion.get("q_table"), dict):
        champion_metrics = _evaluate(candles, champion["q_table"], split, last)

    gates = {
        "minimum_trades": metrics["trades"] >= MIN_TRADES,
        "positive_net_return": metrics["net_return"] >= MIN_NET_RETURN,
        "drawdown_limit": metrics["max_drawdown"] <= MAX_DRAWDOWN,
        "beats_champion": champion_metrics is None or metrics["net_return"] > champion_metrics["net_return"],
    }
    approved = all(gates.values())
    report = {
        "algorithm": "Tabular Q-learning",
        "training_candles": split - first,
        "validation_candles": last - split,
        "validation": metrics,
        "baseline": baseline,
        "champion_validation": champion_metrics,
        "promotion_mode": "AUTO",
        "promotion_gates": gates,
        "candidate_approved": approved,
        "decision": "PROMOTED" if approved else "REJECTED_KEEP_CHAMPION",
    }
    candidate = {"version": 1, "algorithm": "tabular_q_learning", "q_table": q}
    return candidate, report


def choose_action(model, candles):
    if not model or not isinstance(model.get("q_table"), dict):
        return "HOLD", {"rl_status": "NO_APPROVED_MODEL", "rl_action": "HOLD"}
    state = _state(candles, len(candles["close"]) - 1)
    values = model["q_table"].get(state, [0.0, 0.0, 0.0])
    action = max(range(3), key=lambda a: values[a])
    if action == 0 or values[action] < MIN_EDGE:
        action = 0
    result = ACTIONS[action]
    return result, {"rl_status": "APPROVED_MODEL", "rl_action": result, "rl_state": state,
                    "rl_q_values": [round(float(x), 6) for x in values]}
