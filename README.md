# SANJU AI Futures Bot (GitHub Actions)

Free GitHub Actions-based **paper-trading** bot for BTCUSDT Futures market data.

## What it does
- Reads public Binance Futures Testnet candle data (no login or API key).
- Uses EMA 9/21 crossover with RSI 14 as a simple example strategy.
- Simulates LONG/SHORT/HOLD decisions with a virtual 1,000 USDT balance.
- Stores state in `state.json` and writes `latest_report.md`.
- Runs manually or on a 15-minute GitHub Actions schedule.

## Start
1. Open the **Actions** tab in this repository.
2. Select **SANJU AI Futures Bot (Paper Trading)**.
3. Choose **Run workflow**.
4. Open `latest_report.md` to view the latest report.

Scheduled runs can be delayed by GitHub. GitHub Actions is not an always-on server.

## Safety
This project is paper trading only. It does not place real orders, connect to a Binance account, or require API keys. Do not add exchange secrets for this version. Futures trading involves substantial risk. The simulation is simplified and does not model funding, slippage, liquidation, or actual execution.
