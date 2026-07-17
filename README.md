# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI app for placing MARKET and LIMIT orders on
Binance Futures Testnet, with input validation, request/response logging,
and clean error handling.

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Signed REST API wrapper (requests + HMAC-SHA256)
    orders.py           # Order orchestration: validate -> call API -> format result
    validators.py        # Input validation, reusable and independently testable
    logging_config.py    # Rotating file + console logging setup
  cli.py                 # CLI entry point (argparse)
  test_validators.py      # Unit tests for the validation layer
  requirements.txt
  README.md
  logs/                   # Created automatically at runtime; trading_bot.log lives here
```

Design notes:
- **API layer (`client.py`)** only knows how to sign and send/receive HTTP
  requests. It raises `BinanceAPIError` (API rejected the request) or
  `BinanceNetworkError` (couldn't reach Binance) so callers can handle each
  case distinctly.
- **Orchestration layer (`orders.py`)** validates input, calls the client,
  and returns a consistent `OrderResult` object — this is what a UI, tests,
  or the CLI all consume.
- **CLI layer (`cli.py`)** is thin: parses args, prints output, exits with
  the right status code. It contains no API or validation logic itself.

## 1. Setup steps

### 1.1 Get Binance Futures Demo Trading API credentials
Binance has migrated the old standalone Futures Testnet
(`testnet.binancefuture.com`, GitHub login) into **Demo Trading**, which
now lives inside your regular Binance account:

1. Log into (or create) a regular Binance account at binance.com — no KYC
   is needed just to sign up.
2. Find **Demo Trading** (currently under the Futures menu, or via
   `demo.binance.com`).
3. Inside Demo Trading there's a **separate API Key Management page** —
   this is different from your main account's live API Management page,
   and does not require identity verification. Generate a key + secret
   there.

> If Binance's flow has changed again by the time you read this, check
> https://developers.binance.com/docs/derivatives/usds-margined-futures/general-info
> for the current Testnet/Demo base URL and confirm it matches
> `BASE_URL` in `bot/client.py`.

### 1.2 Install dependencies
Requires Python 3.9+.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 1.3 Set up your `.env` file
Credentials are loaded from a `.env` file (via `python-dotenv`) rather than
hardcoded or committed to the repo.

```bash
cp .env.example .env
```

Then edit `.env` and fill in your real values:
```
BINANCE_TESTNET_API_KEY=your_api_key_here
BINANCE_TESTNET_API_SECRET=your_api_secret_here
BINANCE_TESTNET_BASE_URL=https://demo-fapi.binance.com
```

`.env` is listed in `.gitignore` and will never be committed. Only
`.env.example` (with placeholder values) is tracked in git — this is what
graders/reviewers see, so they know which variables to set without ever
seeing your real keys.

`BINANCE_TESTNET_BASE_URL` is optional; if omitted, it defaults to
`https://demo-fapi.binance.com` (see Assumptions below on why this differs
from the older `testnet.binancefuture.com` domain).

### 1.4 Fund your testnet futures wallet
New testnet accounts usually start with test USDT balance automatically.
If not, use the **Faucet** button on the testnet dashboard to top up.

## 2. How to run — examples

**Market order (BUY):**
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Limit order (SELL):**
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

Example output:
```
--- Order Request Summary ---
  symbol    : BTCUSDT
  side      : SELL
  type      : LIMIT
  quantity  : 0.01
  price     : 60000.0
------------------------------

--- Order Response ---
  orderId     : 12345678
  status      : NEW
  executedQty : 0.000
  avgPrice    : 0.00000
-----------------------

✅ SUCCESS: LIMIT SELL order for 0.01 BTCUSDT placed.
```

On failure (bad input, rejected order, or network issue), the app prints
`❌ FAILED: <reason>` and exits with status code 1. All of these — the
raw request, the raw response/error, and the outcome — are additionally
written to `logs/trading_bot.log`.

### Running the unit tests
Validation logic is covered by tests that don't need network access or
API keys:
```bash
python -m pytest test_validators.py
# or
python test_validators.py
```

## 3. Logging

- Console: INFO-level summary of what's happening.
- `logs/trading_bot.log`: DEBUG-level, includes every outgoing request
  (params, minus the signature), every raw response, and any errors —
  rotates at 2 MB, keeps 5 backups.

## 4. Sample run (real Demo Trading output)

Actual output from this project against Binance Futures Demo Trading:

```
--- Order Request Summary ---
  symbol    : BTCUSDT
  side      : BUY
  type      : MARKET
  quantity  : 0.01
------------------------------

--- Order Response ---
  orderId     : 22264834241
  status      : NEW
  executedQty : 0.0000
  avgPrice    : None
-----------------------

✅ SUCCESS: MARKET BUY order for 0.01 BTCUSDT placed.
```

Corresponding log line:
```
2026-07-17 07:30:49 | INFO | trading_bot.client | Order placed: orderId=22264834241 status=NEW executedQty=0.0000
```

### Screenshots
Screenshots of both order runs live in `screenshots/` and are embedded
below for quick review. (Add your own PNG files here before submitting —
see naming convention.)

| Order type | Screenshot |
|---|---|
| MARKET order (terminal output) | ![Market order terminal output](screenshots/market_order_terminal.png) |
| LIMIT order (terminal output) | ![Limit order terminal output](screenshots/limit_order_terminal.png) |
| `logs/trading_bot.log` contents | ![Log file contents](screenshots/log_file.png) |
| Binance Demo Trading order history *(optional)* | ![Binance order history](screenshots/binance_order_history.png) |

> To add these: create a `screenshots/` folder in the repo root, drop your
> PNGs in with the filenames above (or update the paths here to match
> whatever you name them), then `git add screenshots/` before committing.
> The actual `logs/trading_bot.log` file should also be committed directly
> alongside these — it's the primary evidence, screenshots are supporting.

## 5. Assumptions

- **Base URL**: the assignment brief specifies `https://testnet.binancefuture.com`,
  but Binance has since migrated Futures Testnet into "Demo Trading" under
  `https://demo-fapi.binance.com`. This project uses the current domain;
  if your grader/environment expects the old one, change `BASE_URL` in
  `bot/client.py` accordingly.
- LIMIT orders are sent with `timeInForce=GTC` (Good-Til-Cancelled), since
  the assignment didn't specify a time-in-force policy.
- Only USDT-M Futures Testnet is targeted (`https://testnet.binancefuture.com`),
  not Spot Testnet.
- Credentials are supplied via environment variables rather than a config
  file or CLI flags, to avoid accidentally committing secrets.
- Symbol validation checks format only (uppercase alphanumeric,
  5–20 chars); it does not call Binance's `exchangeInfo` endpoint to
  confirm the symbol is actually tradeable, to keep the app dependency-light.
  It's still validated for real by Binance itself when the order is submitted.
- Quantity/price precision (tick size / lot size) is left to Binance to
  reject if invalid — the app does not pre-round to each symbol's filters.

## 6. Bonus ideas (not implemented by default)
The structure makes it straightforward to add:
- A `STOP` order type in `client.py`/`validators.py` (Binance Futures
  supports `STOP` and `STOP_MARKET` types the same way as MARKET/LIMIT).
- A richer CLI using `Typer`/`Click` with interactive prompts.