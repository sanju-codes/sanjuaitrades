# SANJU AI Futures Bot

<p align="center">
  <strong>Free GitHub Actions · Binance Futures Market Data · Paper Trading</strong>
</p>

A lightweight Python bot that reads public BTCUSDT Futures candlestick data and simulates trades using an EMA crossover + RSI strategy. It runs through GitHub Actions, so you do not need an APK, VPS, or paid hosting.

> **Important:** This repository currently runs in **paper-trading mode only**. It does not connect to your Binance account and cannot place real orders.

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
