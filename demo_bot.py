#!/usr/bin/env python3
"""SANJU Futures Demo executor. Hard-pinned to Binance USD-M Demo Trading."""
import hashlib, hmac, json, os, sys, time
from decimal import Decimal, ROUND_DOWN
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from ai_engine import get_ai_signal

BASE = "https://demo-fapi.binance.com"
SYMBOL = "BTCUSDT"
INTERVAL = "15m"
LEVERAGE = 3
RISK_FRACTION = Decimal("0.02")
STOP_FRACTION = Decimal("0.01")   # 1% price stop => 2% equity risk sizing
REWARD_RISK = Decimal("2.0")      # take profit at 2R
API_KEY = os.getenv("BINANCE_DEMO_API_KEY", "")
API_SECRET = os.getenv("BINANCE_DEMO_API_SECRET", "")

def request(method, path, params=None, signed=False):
    params = dict(params or {})
    headers = {"User-Agent": "SANJU-Demo-Futures-Bot/1.0"}
    if signed:
        if not API_KEY or not API_SECRET:
            raise RuntimeError("Missing BINANCE_DEMO_API_KEY / BINANCE_DEMO_API_SECRET GitHub Secrets")
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = 5000
        query = urlencode(params)
        params["signature"] = hmac.new(API_SECRET.encode(), query.encode(), hashlib.sha256).hexdigest()
        headers["X-MBX-APIKEY"] = API_KEY
    query = urlencode(params)
    url = BASE + path + (("?" + query) if query else "")
    data = None
    if method in ("POST", "DELETE"):
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        data = query.encode()
        url = BASE + path
    req = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=20) as response:
            return json.loads(response.read().decode())
    except HTTPError as exc:
        body = exc.read().decode(errors="replace")
        raise RuntimeError(f"Binance API HTTP {exc.code}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"Binance connection error: {exc}") from exc

def ema(values, period):
    alpha = 2.0 / (period + 1)
    result = values[0]
    for value in values[1:]:
        result = alpha * value + (1 - alpha) * result
    return result

def rsi(values, period=14):
    changes = [values[i] - values[i-1] for i in range(1, len(values))]
    recent = changes[-period:]
    gain = sum(max(x, 0) for x in recent) / period
    loss = sum(max(-x, 0) for x in recent) / period
    if loss == 0:
        return 100.0
    ratio = gain / loss
    return 100 - (100 / (1 + ratio))

def get_signal():
    # Supervised ML model trains on recent closed 15m candles and predicts the next 3.
    return get_ai_signal()

def floor_step(value, step):
    value, step = Decimal(str(value)), Decimal(str(step))
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step

def main():
    if os.getenv("DEMO_MODE", "").lower() != "true":
        raise RuntimeError("Safety lock: DEMO_MODE must be exactly true")
    if not API_KEY or not API_SECRET:
        raise RuntimeError("Add BINANCE_DEMO_API_KEY and BINANCE_DEMO_API_SECRET in GitHub Actions Secrets")
    signal, price, fast, slow, momentum, ai_details = get_signal()

    # Refuse hedge mode: this bot deliberately supports one-way positions only.
    mode = request("GET", "/fapi/v1/positionSide/dual", signed=True)
    if mode.get("dualSidePosition") is True:
        raise RuntimeError("Set Binance Demo Futures to One-way Mode before running this bot")

    positions = request("GET", "/fapi/v2/positionRisk", {"symbol": SYMBOL}, signed=True)
    current = next((p for p in positions if p.get("symbol") == SYMBOL), None)
    position_amt = Decimal(current["positionAmt"]) if current else Decimal("0")
    if position_amt != 0:
        note = f"Existing {position_amt} BTC position detected; no new entry. Protective orders remain exchange-side."
        write_report(signal, price, fast, slow, momentum, note, "POSITION_OPEN", ai_details)
        return

    if signal not in ("LONG", "SHORT"):
        write_report(signal, price, fast, slow, momentum, "AI model did not produce a sufficiently confident signal; no order placed.", "NO_TRADE", ai_details)
        return

    balances = request("GET", "/fapi/v2/balance", signed=True)
    usdt = next((b for b in balances if b.get("asset") == "USDT"), None)
    if not usdt:
        raise RuntimeError("USDT Futures Demo balance not found")
    equity = Decimal(usdt["availableBalance"])
    if equity <= 0:
        raise RuntimeError("Available demo USDT balance is zero")
    risk_amount = equity * RISK_FRACTION
    stop_distance = price * STOP_FRACTION
    raw_qty = risk_amount / stop_distance
    max_qty_by_leverage = (equity * Decimal(LEVERAGE)) / price
    raw_qty = min(raw_qty, max_qty_by_leverage)

    info = request("GET", "/fapi/v1/exchangeInfo")
    item = next((s for s in info["symbols"] if s["symbol"] == SYMBOL), None)
    if not item or item.get("status") != "TRADING":
        raise RuntimeError("BTCUSDT is not currently tradable on Demo Futures")
    lot = next(f for f in item["filters"] if f["filterType"] == "LOT_SIZE")
    price_filter = next(f for f in item["filters"] if f["filterType"] == "PRICE_FILTER")
    qty = floor_step(raw_qty, lot["stepSize"])
    if qty < Decimal(lot["minQty"]):
        raise RuntimeError(f"Calculated quantity {qty} is below exchange minimum {lot['minQty']}")
    if qty * price < Decimal("100"):
        raise RuntimeError("Calculated order is below conservative 100 USDT notional minimum")

    request("POST", "/fapi/v1/leverage", {"symbol": SYMBOL, "leverage": LEVERAGE}, signed=True)
    side = "BUY" if signal == "LONG" else "SELL"
    close_side = "SELL" if signal == "LONG" else "BUY"
    entry = request("POST", "/fapi/v1/order", {
        "symbol": SYMBOL, "side": side, "type": "MARKET",
        "quantity": format(qty, "f"), "newOrderRespType": "RESULT"
    }, signed=True)
    if entry.get("status") != "FILLED":
        # A partially filled market order must never be left without protection.
        executed = Decimal(entry.get("executedQty", "0"))
        if executed > 0:
            request("POST", "/fapi/v1/order", {
                "symbol": SYMBOL, "side": close_side, "type": "MARKET",
                "quantity": format(executed, "f"), "reduceOnly": "true"
            }, signed=True)
        raise RuntimeError(f"Entry was not fully filled; any partial fill was flattened: {entry}")
    avg_price = Decimal(entry.get("avgPrice") or "0")
    fill = avg_price if avg_price > 0 else price
    sl = fill * (Decimal("1") - STOP_FRACTION if signal == "LONG" else Decimal("1") + STOP_FRACTION)
    tp = fill * (Decimal("1") + STOP_FRACTION * REWARD_RISK if signal == "LONG" else Decimal("1") - STOP_FRACTION * REWARD_RISK)
    tick = Decimal(price_filter["tickSize"])
    sl, tp = floor_step(sl, tick), floor_step(tp, tick)
    stop_order = None
    take_order = None
    try:
        stop_order = request("POST", "/fapi/v1/algoOrder", {
            "algoType": "CONDITIONAL", "symbol": SYMBOL, "side": close_side,
            "type": "STOP_MARKET", "triggerPrice": format(sl, "f"),
            "workingType": "MARK_PRICE", "closePosition": "true"
        }, signed=True)
        take_order = request("POST", "/fapi/v1/algoOrder", {
            "algoType": "CONDITIONAL", "symbol": SYMBOL, "side": close_side,
            "type": "TAKE_PROFIT_MARKET", "triggerPrice": format(tp, "f"),
            "workingType": "MARK_PRICE", "closePosition": "true"
        }, signed=True)
    except Exception:
        # Remove any protection already installed before flattening the demo position.
        for protective in (stop_order, take_order):
            if protective and protective.get("algoId") is not None:
                try:
                    request("DELETE", "/fapi/v1/algoOrder", {
                        "symbol": SYMBOL, "algoId": protective["algoId"]
                    }, signed=True)
                except Exception as cancel_error:
                    print(f"WARNING: could not cancel protective algo order: {cancel_error}", file=sys.stderr)
        request("POST", "/fapi/v1/order", {
            "symbol": SYMBOL, "side": close_side, "type": "MARKET",
            "quantity": format(qty, "f"), "reduceOnly": "true"
        }, signed=True)
        raise
    note = (f"DEMO {signal} MARKET filled: {qty} BTC at ~{fill}. "
            f"Risk target 2% equity; 1% stop at {sl}; 2R take-profit at {tp}; "
            f"leverage {LEVERAGE}x. SL algoId={stop_order.get('algoId')}; TP algoId={take_order.get('algoId')}.")
    write_report(signal, price, fast, slow, momentum, note, "ORDER_FILLED", ai_details)

def write_report(signal, price, fast, slow, momentum, note, status, ai_details):
    report = {
        "mode": "BINANCE_FUTURES_DEMO_ONLY", "symbol": SYMBOL, "interval": INTERVAL,
        "leverage": LEVERAGE, "risk_percent": 2, "stop_loss_percent": 1,
        "take_profit_r": 2, "signal": signal, "last_price": str(price),
        "ema9": fast, "ema21": slow, "rsi14": momentum,
        "ai_model": ai_details,
        "status": status, "activity": note, "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    }
    with open("demo_state.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    with open("demo_report.md", "w", encoding="utf-8") as f:
        f.write("# SANJU Binance Futures Demo Report\n\n")
        for key, value in report.items():
            f.write(f"- **{key}:** {value}\n")
        f.write("\n> Demo environment only. Simulated funds; no live account orders are possible from this code. "
                "The 2% risk target assumes a 1% stop distance; gaps, slippage and fees can change realized loss.\n")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"DEMO BOT ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
