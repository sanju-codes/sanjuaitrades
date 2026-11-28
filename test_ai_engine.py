"""Offline smoke test for the supervised ML signal pipeline."""
import numpy as np
from ai_engine import train_and_predict

def main():
    rng = np.random.default_rng(20261128)
    count = 900
    # Synthetic candles only: validates feature, training, holdout and prediction paths.
    returns = rng.normal(0.00002, 0.0015, count)
    close = 60000.0 * np.exp(np.cumsum(returns))
    open_price = np.concatenate(([close[0]], close[:-1]))
    spread = rng.uniform(0.0003, 0.0020, count)
    high = np.maximum(open_price, close) * (1.0 + spread)
    low = np.minimum(open_price, close) * (1.0 - spread)
    volume = rng.uniform(10.0, 100.0, count)
    candles = {"open": open_price, "high": high, "low": low, "close": close, "volume": volume}
    signal, price, indicators, details = train_and_predict(candles)
    assert signal in ("LONG", "SHORT", "HOLD")
    assert price > 0
    assert details["training_samples"] >= 350
    assert 0.0 <= details["validation_balanced_accuracy"] <= 1.0
    assert "holdout_backtest_trades" in details
    print("AI engine smoke test passed")
    print({"signal": signal, "price": price, "validation": details["validation_balanced_accuracy"]})

if __name__ == "__main__":
    main()
