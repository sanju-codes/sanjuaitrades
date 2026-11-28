"""Machine-learning signal engine for SANJU BTCUSDT Futures Demo bot.

A RandomForestClassifier is trained on recent closed 15m candles on every run.
The model predicts the 3-candle forward direction. Low-quality/uncertain models
fail closed to HOLD. This is experimental ML, not a profit guarantee.
"""
import json
import urllib.request

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import balanced_accuracy_score

BASE = "https://demo-fapi.binance.com"
SYMBOL = "BTCUSDT"
INTERVAL = "15m"
HORIZON = 3
LABEL_BAND = 0.0010
MIN_ROWS = 350
MIN_BALANCED_ACCURACY = 0.36
MIN_PROBABILITY = 0.58
MIN_PROBABILITY_GAP = 0.12

def fetch_candles():
    url = f"{BASE}/fapi/v1/klines?symbol={SYMBOL}&interval={INTERVAL}&limit=1000"
    req = urllib.request.Request(url, headers={"User-Agent": "SANJU-AI-ML-Demo/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        rows = json.loads(response.read().decode())
    # Exclude the still-forming candle.
    rows = rows[:-1]
    if len(rows) < MIN_ROWS + 40:
        raise RuntimeError(f"ML needs at least {MIN_ROWS + 40} closed candles; received {len(rows)}")
    return {
        "open": np.asarray([float(x[1]) for x in rows], dtype=float),
        "high": np.asarray([float(x[2]) for x in rows], dtype=float),
        "low": np.asarray([float(x[3]) for x in rows], dtype=float),
        "close": np.asarray([float(x[4]) for x in rows], dtype=float),
        "volume": np.asarray([float(x[5]) for x in rows], dtype=float),
        "open_time": np.asarray([int(x[0]) for x in rows], dtype=np.int64),
    }

def ema(values, period):
    alpha = 2.0 / (period + 1.0)
    out = np.empty(len(values), dtype=float)
    out[0] = values[0]
    for i in range(1, len(values)):
        out[i] = alpha * values[i] + (1.0 - alpha) * out[i - 1]
    return out

def rsi_series(close, period=14):
    delta = np.diff(close, prepend=close[0])
    gains = np.maximum(delta, 0.0)
    losses = np.maximum(-delta, 0.0)
    out = np.full(len(close), 50.0)
    for i in range(period, len(close)):
        ag = gains[i-period+1:i+1].mean()
        al = losses[i-period+1:i+1].mean()
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out

def build_features(c):
    close, high, low, opn, vol = c["close"], c["high"], c["low"], c["open"], c["volume"]
    e9, e21, e50 = ema(close, 9), ema(close, 21), ema(close, 50)
    rsi14 = rsi_series(close)
    tr = np.maximum(high - low, np.maximum(np.abs(high - np.roll(close, 1)), np.abs(low - np.roll(close, 1))))
    tr[0] = high[0] - low[0]
    atr14 = np.convolve(tr, np.ones(14) / 14.0, mode="full")[:len(tr)]
    features = []
    indexes = []
    for i in range(50, len(close)):
        v20 = vol[i-20:i].mean()
        std20 = close[i-20:i].std()
        row = [
            close[i] / close[i-1] - 1.0,
            close[i] / close[i-3] - 1.0,
            close[i] / close[i-6] - 1.0,
            close[i] / close[i-12] - 1.0,
            close[i] / close[i-24] - 1.0,
            (e9[i] / e21[i]) - 1.0,
            (e21[i] / e50[i]) - 1.0,
            (close[i] / e21[i]) - 1.0,
            (close[i] / e50[i]) - 1.0,
            rsi14[i] / 100.0,
            atr14[i] / close[i],
            (high[i] - low[i]) / close[i],
            (close[i] - opn[i]) / close[i],
            vol[i] / max(v20, 1e-12),
            std20 / close[i],
        ]
        if np.all(np.isfinite(row)):
            features.append(row)
            indexes.append(i)
    return np.asarray(features, dtype=float), np.asarray(indexes, dtype=int), {
        "ema9": float(e9[-1]), "ema21": float(e21[-1]), "rsi14": float(rsi14[-1])
    }

def train_and_predict(candles):
    X, indexes, indicators = build_features(candles)
    close = candles["close"]
    labelled = indexes <= (len(close) - HORIZON - 1)
    X_labelled = X[labelled]
    labelled_indexes = indexes[labelled]
    y = []
    for i in labelled_indexes:
        future_return = close[i + HORIZON] / close[i] - 1.0
        y.append(1 if future_return > LABEL_BAND else (-1 if future_return < -LABEL_BAND else 0))
    y = np.asarray(y, dtype=int)
    if len(X_labelled) < MIN_ROWS:
        raise RuntimeError(f"Insufficient ML training rows: {len(X_labelled)}")

    split = int(len(X_labelled) * 0.80)
    train_end = split - HORIZON  # purge overlapping forward labels at the split
    if train_end < 200 or len(X_labelled) - split < 50:
        raise RuntimeError("Not enough chronological train/test samples")
    params = dict(
        n_estimators=180, max_depth=6, min_samples_leaf=8,
        max_features="sqrt", class_weight="balanced_subsample",
        random_state=42, n_jobs=-1
    )
    validation_model = RandomForestClassifier(**params)
    validation_model.fit(X_labelled[:train_end], y[:train_end])
    validation_pred = validation_model.predict(X_labelled[split:])
    score = float(balanced_accuracy_score(y[split:], validation_pred))
    # Simple out-of-sample simulation: one position at a time, held for HORIZON candles.
    validation_probabilities = validation_model.predict_proba(X_labelled[split:])
    validation_classes = [int(x) for x in validation_model.classes_]
    holdout_trades = []
    cursor = 0
    test_indexes = indexes[labelled][split:]
    while cursor < len(test_indexes):
        pmap = {label: float(prob) for label, prob in zip(validation_classes, validation_probabilities[cursor])}
        p_down, p_up = pmap.get(-1, 0.0), pmap.get(1, 0.0)
        direction = 1 if p_up >= MIN_PROBABILITY and p_up - p_down >= MIN_PROBABILITY_GAP else (
            -1 if p_down >= MIN_PROBABILITY and p_down - p_up >= MIN_PROBABILITY_GAP else 0
        )
        if direction:
            candle_index = int(test_indexes[cursor])
            raw_return = close[candle_index + HORIZON] / close[candle_index] - 1.0
            net_return = direction * raw_return - 0.0008  # estimated round-trip taker fees only
            holdout_trades.append(net_return)
            cursor += HORIZON
        else:
            cursor += 1
    bt_wins = sum(1 for value in holdout_trades if value > 0)
    bt_compound = float(np.prod([1.0 + value for value in holdout_trades])) if holdout_trades else 1.0
    # Refit only after the chronological holdout has been measured.
    model = RandomForestClassifier(**params)
    model.fit(X_labelled, y)
    probabilities = model.predict_proba(X[-1:].reshape(1, -1))[0]
    probs = {int(label): float(prob) for label, prob in zip(model.classes_, probabilities)}
    p_down, p_hold, p_up = probs.get(-1, 0.0), probs.get(0, 0.0), probs.get(1, 0.0)

    signal = "HOLD"
    reason = "Model confidence or chronological validation below safety threshold"
    if score >= MIN_BALANCED_ACCURACY:
        if p_up >= MIN_PROBABILITY and p_up - p_down >= MIN_PROBABILITY_GAP:
            signal, reason = "LONG", "ML up probability passed confidence and margin thresholds"
        elif p_down >= MIN_PROBABILITY and p_down - p_up >= MIN_PROBABILITY_GAP:
            signal, reason = "SHORT", "ML down probability passed confidence and margin thresholds"

    details = {
        "model": "RandomForestClassifier",
        "model_type": "supervised_machine_learning",
        "forecast_horizon_candles": HORIZON,
        "training_samples": int(len(X_labelled)),
        "validation_samples": int(len(X_labelled) - split),
        "validation_balanced_accuracy": round(score, 4),
        "holdout_backtest_trades": len(holdout_trades),
        "holdout_backtest_win_rate": round(bt_wins / len(holdout_trades), 4) if holdout_trades else None,
        "holdout_backtest_compounded_return_percent": round((bt_compound - 1.0) * 100.0, 4),
        "holdout_backtest_avg_net_return_percent": round(float(np.mean(holdout_trades)) * 100.0, 4) if holdout_trades else None,
        "probability_down": round(p_down, 4),
        "probability_hold": round(p_hold, 4),
        "probability_up": round(p_up, 4),
        "decision_reason": reason,
        "model_status": "VALIDATED" if score >= MIN_BALANCED_ACCURACY else "LOW_VALIDATION_SCORE",
    }
    return signal, float(close[-1]), indicators, details

def get_ai_signal():
    candles = fetch_candles()
    signal, price, indicators, details = train_and_predict(candles)
    return signal, price, indicators["ema9"], indicators["ema21"], indicators["rsi14"], details
