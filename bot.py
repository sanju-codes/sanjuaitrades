#!/usr/bin/env python3
"""SANJU AI Futures Bot — Binance Futures Testnet market data, paper trading only."""
import json, os, urllib.request
from datetime import datetime, timezone

SYMBOL = os.getenv("SYMBOL", "BTCUSDT")
INTERVAL = os.getenv("INTERVAL", "15m")
START_BALANCE = 1000.0
FEE_RATE = 0.0004

def fetch_closes():
    url = f"https://testnet.binancefuture.com/fapi/v1/klines?symbol={SYMBOL}&interval={INTERVAL}&limit=100"
    req = urllib.request.Request(url, headers={"User-Agent": "SANJU-AI-Futures-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        rows = json.loads(response.read().decode())
    return [float(row[4]) for row in rows]

def ema(values, period):
    alpha = 2 / (period + 1)
    result = values[0]
    for value in values[1:]:
        result = alpha * value + (1 - alpha) * result
    return result

def rsi(values, period=14):
    changes = [values[i] - values[i-1] for i in range(1, len(values))]
    gains = [max(x, 0) for x in changes[-period:]]
    losses = [max(-x, 0) for x in changes[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def load_state():
    try:
        with open("state.json", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"balance": START_BALANCE, "position": None, "trades": 0, "wins": 0, "last_signal": "NONE"}

def save_state(state):
    with open("state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def main():
    closes = fetch_closes()
    if len(closes) < 30:
        raise RuntimeError("Not enough candle data")
    # Ignore the still-forming candle.
    closes = closes[:-1]
    fast, slow = ema(closes[-40:], 9), ema(closes[-60:], 21)
    prev_fast, prev_slow = ema(closes[-41:-1], 9), ema(closes[-61:-1], 21)
    momentum = rsi(closes)
    price = closes[-1]
    signal = "HOLD"
    if prev_fast <= prev_slow and fast > slow and momentum < 70:
        signal = "LONG"
    elif prev_fast >= prev_slow and fast < slow and momentum > 30:
        signal = "SHORT"

    state = load_state()
    events = []
    pos = state.get("position")
    if pos and ((pos["side"] == "LONG" and signal == "SHORT") or (pos["side"] == "SHORT" and signal == "LONG")):
        gross = (price - pos["entry"]) * pos["qty"] if pos["side"] == "LONG" else (pos["entry"] - price) * pos["qty"]
        fees = (pos["entry"] + price) * pos["qty"] * FEE_RATE
        pnl = gross - fees
        state["balance"] += pnl
        state["trades"] += 1
        state["wins"] += int(pnl > 0)
        events.append(f"Closed {pos['side']} at {price:.2f}; realized paper PnL {pnl:.2f} USDT")
        state["position"] = None
        pos = None

    if not pos and signal in ("LONG", "SHORT"):
        notional = state["balance"] * 0.10
        qty = notional / price
        state["position"] = {"side": signal, "entry": price, "qty": qty}
        events.append(f"Opened paper {signal} at {price:.2f}; notional {notional:.2f} USDT")
    state["last_signal"] = signal
    state["last_price"] = price
    history = state.get("price_history", [])
    history.append({"time": datetime.now(timezone.utc).isoformat(), "price": price})
    state["price_history"] = history[-200:]
    state["ema9"] = fast
    state["ema21"] = slow
    state["rsi14"] = momentum
    state["symbol"] = SYMBOL
    state["interval"] = INTERVAL
    state["last_activity"] = "; ".join(events) if events else "No position change in the latest run."
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    save_state(state)

    pos = state.get("position")
    activity = [f"- {e}" for e in events] if events else ["- No position change this run"]
    report = [
        "# SANJU AI Futures Bot — Paper Trading Report", "",
        f"- Updated (UTC): {state['updated_at']}",
        f"- Market: Binance Futures Testnet public candles / {SYMBOL} / {INTERVAL}",
        f"- Last closed candle: {price:.2f} USDT",
        f"- Strategy signal: **{signal}**",
        f"- EMA 9: {fast:.2f} | EMA 21: {slow:.2f} | RSI 14: {momentum:.2f}",
        f"- Virtual balance: {state['balance']:.2f} USDT",
        f"- Closed trades: {state['trades']} | Wins: {state['wins']}",
        f"- Open paper position: {pos if pos else 'None'}", "",
        "## Activity", *activity, "",
        "> Simulation only. No Binance account, API key, or real order is used. Results exclude funding, slippage, liquidation, and exact exchange execution effects."
    ]
    with open("latest_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report))

if __name__ == "__main__":
    main()
