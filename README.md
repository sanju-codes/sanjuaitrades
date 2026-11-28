# SANJU AI Futures Bot

<p align="center">
  <strong>Free GitHub Actions · Binance Futures Market Data · Paper Trading</strong>
</p>

A GitHub Actions-based BTCUSDT Futures project with two separate modes: a legacy EMA/RSI paper simulator and a supervised machine-learning trader pinned to Binance USD-M Futures Demo Trading. No APK or paid VPS is required.

> **Safety:** The automatic exchange executor is hard-pinned to Binance Demo Trading. It is not configured for live Binance trading. Demo API credentials are stored only as GitHub Actions Secrets.

## Features

- **Market:** BTCUSDT
- **Timeframe:** 15-minute candles
- **Signal logic:** EMA 9 / EMA 21 crossover with RSI 14 filter
- **Signals:** LONG, SHORT, or HOLD
- **Virtual starting balance:** 1,000 USDT
- **Execution:** simulated positions and estimated trading fees
- **Automation:** manual run or scheduled GitHub Actions run every 15 minutes
- **Reports:** saves the latest status to `latest_report.md`
- **State:** stores the virtual balance and open position in `state.json`

## Live web dashboard\n\nThe repository includes a dark dashboard at `index.html`. It reads the latest public paper-trading state from `state.json` and refreshes the page data every 60 seconds. The dashboard does not place orders and is not a tick-by-tick live trading terminal; the strategy still runs on the GitHub Actions schedule.\n\nAfter enabling GitHub Pages with **Settings → Pages → Build and deployment → Source: GitHub Actions**, the site is published at:\n\n`https://sanju-codes.github.io/sanjuaitrades/`\n\nThe `Deploy SANJU AI Futures Dashboard` workflow publishes the site. The first successful paper-bot run populates the dashboard with price and indicator values.\n\n## Run the bot

1. Open the repository's **Actions** tab.
2. Select **SANJU AI Futures Bot (Paper Trading)**.
3. Select **Run workflow** and confirm.
4. Open the completed workflow run to check its logs.
5. Open [latest_report.md](latest_report.md) to see the latest signal and paper-trading status.

GitHub scheduled workflows are not guaranteed to start at the exact minute. The first run can also take a short time to appear.

## Project structure

```text
.
├── .github/
│   └── workflows/
│       ├── paper-bot.yml   # Scheduled and manual workflow\n│       └── pages.yml       # Dashboard deployment
├── bot.py                 # Market data, indicators and simulation\n├── index.html             # Live web dashboard
├── state.json             # Virtual account state
├── latest_report.md       # Latest generated report
└── README.md
```

## Strategy overview

The bot downloads public Futures candles and calculates:

- **EMA 9:** faster trend average
- **EMA 21:** slower trend average
- **RSI 14:** momentum filter

A bullish EMA crossover may generate a LONG signal when RSI is below 70. A bearish crossover may generate a SHORT signal when RSI is above 30. Otherwise, the signal is HOLD.

This is a basic example strategy, not a predictive AI model and not a guarantee of profitable trading.

## Configuration

The script supports these environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `SYMBOL` | `BTCUSDT` | Futures market symbol |
| `INTERVAL` | `15m` | Candle interval |

The scheduled workflow uses the defaults unless you edit the workflow to provide other values.

## Files and reports

- `state.json` keeps the virtual balance, open paper position, trade count, and win count between workflow runs.
- `latest_report.md` is regenerated after each successful run.
- The workflow commits updated state and report files back to the repository.

## Limitations

This is a learning and testing project. The simulation is simplified and does not fully model funding payments, slippage, liquidation, exchange order execution, or all exchange fees. Historical or simulated performance does not predict future results.

GitHub Actions is a scheduled automation service, not an always-on trading server. Runs can be delayed or fail if the external market-data endpoint is unavailable.

## Security

- No Binance API key or secret is needed for this paper-trading version.
- Never paste API keys, passwords, or recovery codes into source files or commit them to GitHub.
- Do not enable real-money trading without a separate, carefully reviewed implementation and appropriate risk controls.

## License

No license has been specified yet. All rights remain with the repository owner unless a license is added.


## Binance Futures Demo Auto Trading (safe test mode)

The separate `demo_bot.py` and `.github/workflows/demo-futures.yml` files add automatic **Binance USD-M Futures Demo Trading**. This does not change or replace the original paper simulator.

### Fixed safety configuration

- Environment: Binance Demo Trading API only (`https://demo-fapi.binance.com` is hard-coded)
- Symbol / timeframe: BTCUSDT / 15m
- Leverage: 3x
- Risk sizing: 2% of available USDT balance per trade
- Stop-loss sizing assumption: 1% price distance
- Take-profit: 2R (2% price distance)
- Schedule: GitHub Actions every 15 minutes, plus manual run
- One-way position mode required; existing open position blocks new entries
- If protective stop/target installation fails after entry, the bot attempts to close the demo position immediately
- No live Binance endpoint or live-trading switch is provided in this demo executor

**Important risk note:** the 2% figure is a sizing target based on a 1% stop distance, not a guaranteed maximum loss. Gaps, slippage, fees, execution delays, and exchange behavior can change the realized result. Demo trading is not proof of future profitability.

### Connect Binance Demo API

1. Sign in to Binance **Demo Trading** and create an API key from the Demo Trading API Management page. Do not use a live API key.
2. In this GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Add these two secrets:
   - `BINANCE_DEMO_API_KEY`
   - `BINANCE_DEMO_API_SECRET`
4. Confirm Binance Demo Futures is in **One-way Mode**.
5. Open **Actions → SANJU Binance Futures Demo Auto Trader → Run workflow**.
6. Check the run logs and `demo_report.md`. Once configured, the workflow also runs every 15 minutes.

Never put API credentials in source code, README, issues, or commits. Use a Demo Trading API key with Futures trading access only; disable withdrawals and any unrelated permissions. If credentials are missing, the bot stops without placing an order.

The dashboard and original paper bot remain separate from this demo executor. The demo workflow updates `demo_state.json` and `demo_report.md`.


## Supervised ML AI Engine (Demo only)

The Demo executor now uses a real supervised machine-learning pipeline instead of the old EMA crossover rule as its entry signal.

- Model: `RandomForestClassifier` (scikit-learn)
- Inputs: 15m OHLCV-derived returns, EMA relationships, RSI, ATR/range, candle body, volume ratio and volatility
- Target: BTCUSDT direction over the next 3 closed candles (45 minutes), with a neutral-return band
- Training: recent closed Demo Futures candles; the model is retrained on each scheduled run
- Validation: chronological 80/20 holdout with a 3-candle purge to reduce label leakage
- Backtest: simple out-of-sample 3-candle holding simulation with estimated round-trip fees; funding, spread, slippage, stop execution and market impact are not fully modeled
- Safety: the model returns HOLD if validation score is weak or prediction confidence/margin is insufficient
- Reports: `demo_report.md` includes model type, probabilities, validation score and holdout simulation metrics

The ML model is experimental. A holdout score or simulated return does not establish a profitable edge and does not guarantee future performance. It is retrained from a limited recent data window and may overfit or fail under changing market conditions. Continue Demo-only testing and review the reports before considering any other deployment.

### AI files

- `ai_engine.py` — features, supervised training, chronological validation, holdout simulation and prediction
- `requirements-ai.txt` — NumPy and scikit-learn dependencies
- `test_ai_engine.py` — offline synthetic-data smoke test run by GitHub Actions

The Demo workflow installs dependencies and runs the offline AI smoke test before it checks API secrets. If Demo API secrets are absent, it skips exchange trading and places no order.


## Hybrid ML + Reinforcement Learning Engine

The Demo workflow now has a hybrid decision path:

1. **Supervised ML:** the existing RandomForest model estimates the next 3 closed 15-minute candle direction.
2. **Reinforcement Learning:** a lightweight tabular Q-learning policy selects HOLD, LONG or SHORT using market-state buckets.
3. **Agreement gate:** a new Demo entry is allowed only when the approved RL policy and supervised ML model agree on LONG or SHORT. Disagreement, missing policy or weak ML confidence means HOLD.
4. **Independent risk guard:** the RL policy cannot change the fixed BTCUSDT symbol, 15m timeframe, 3x leverage, 2% risk sizing target, 1% stop-distance assumption or 2R take-profit.

### Continuous training and automatic promotion

- `continuous_trainer.py` collects closed Demo Futures candles every 15-minute workflow run and merges them into `rl_training_data.json` (up to 5,000 candles).
- `rl_agent.py` trains a candidate Q-learning policy on the first 70% of the usable chronological sample and evaluates it on the final 30%.
- Automatic promotion requires at least 10 holdout trades, at least +0.2% compounded holdout return, no more than 5% holdout drawdown, and performance better than the current champion when one exists.
- A rejected candidate never replaces `rl_model.json`; the last approved champion remains. If no approved model exists, RL returns HOLD and no Demo entry is allowed.
- `test_rl_engine.py` runs an offline synthetic-data smoke test.

The RL holdout is a simplified candle-based simulation. It estimates round-trip fees but does not fully simulate funding, spread, slippage, order-book liquidity, stop execution, liquidation or exchange outages. Automatic promotion is an experimental model-selection gate, not proof of a durable trading edge. Keep the engine in Demo mode.

### Hybrid engine files

- `rl_agent.py` — Q-learning policy, evaluation and promotion gates
- `continuous_trainer.py` — persistent candle collection and scheduled training
- `rl_training_data.json` — accumulated closed-candle data
- `rl_model.json` — last approved RL policy (created only after promotion)
- `rl_training_report.json` — candidate validation and promotion decision
- `test_rl_engine.py` — offline RL smoke test

The 15-minute schedule uses GitHub Actions, which is not an always-on service and may be delayed. No live Binance API endpoint is included.
