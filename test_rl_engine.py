"""Offline smoke test for the RL training and gated promotion path."""
import numpy as np
from rl_agent import train_candidate, choose_action

def main():
    rng = np.random.default_rng(20261128)
    n = 1400
    # Synthetic candles exercise training/validation without exchange access.
    returns = rng.normal(0.00003, 0.0018, n)
    close = 60000.0 * np.exp(np.cumsum(returns))
    opn = np.concatenate(([close[0]], close[:-1]))
    spread = rng.uniform(0.0003, 0.0020, n)
    high = np.maximum(opn, close) * (1 + spread)
    low = np.minimum(opn, close) * (1 - spread)
    volume = rng.uniform(10, 100, n)
    candles = {"open": opn, "high": high, "low": low, "close": close, "volume": volume}
    model, report = train_candidate(candles)
    assert model["algorithm"] == "tabular_q_learning"
    assert report["promotion_mode"] == "AUTO"
    assert set(report["promotion_gates"]) == {
        "minimum_trades", "positive_net_return", "drawdown_limit", "beats_champion"
    }
    action, details = choose_action(model, candles)
    assert action in ("LONG", "SHORT", "HOLD")
    assert details["rl_action"] == action
    print("RL engine smoke test passed")
    print({"validation": report["validation"], "candidate_approved": report["candidate_approved"]})

if __name__ == "__main__":
    main()
