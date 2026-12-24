# MCP agent evaluations

The MCP server's tool descriptions are tested by giving a real agent questions it can answer only through the tools (`scripts/mcp_agent_eval.py`, tasks in `scripts/mcp/agent_tasks.py`). The agent runs headless with `pyeconomics mcp` as its only MCP server and no other tool; FRED's and ALFRED's keys are withheld, so the `llm_use` gate is what refuses their data. A task succeeds when the agent calls its tools in order and answers the value the Python API computes from the same data, within the task's tolerance. CI runs the same tasks' scripted calls (`tests/mcp/test_mcp_agent_tasks.py`).

## Latest run

- Date: 2026-12-24
- Agent: Claude Code 2.1.284, headless (claude -p)
- Gateway: the agent's requests passed a de-identifying gateway on the machine, which shows the agent a long number as a placeholder and puts the number back in what the agent writes; the agent was told to repeat a placeholder as written, and nothing else
- Model: `claude-sonnet-5-5`
- Server: pyeconomics 1.1.0.dev1, from the working tree at commit `6893a6a`
- Result: 10 of 10 tasks succeeded
- Cost: $0.57 at list prices, as Claude Code reports it for every request of the run
- Tool list: 21 tools, 373,736 bytes of names, descriptions and schemas; the agent's first request held 2,367 tokens without the server and 7,856 with it

| Task | Result | Tool calls | Answer | Expected |
|------|--------|------------|--------|----------|
| `discover_convexity` | succeeded | `search_models`, `describe_model`, `run_model` | 75.29958076997512 | 75.29958076997512 |
| `bond_duration` | succeeded | `search_models`, `describe_model`, `run_model` | 7.919141259916497 | 7.919141259916497 |
| `bond_price` | succeeded | `search_models`, `describe_model`, `run_model` | 96.1027094285883 | 96.1027094285883 |
| `option_price` | succeeded | `search_models`, `describe_model`, `run_model` | 5.779936227686569 | 5.779936227686569 |
| `mortgage_payment` | succeeded | `search_models`, `describe_model`, `run_model` | 1498.876312881881 | 1498.876312881881 |
| `recession_probability_bound` | succeeded | `search_models`, `run_model` | 0.3051790006880384 | 0.3051790006880384 |
| `unemployment_series` | succeeded | `get_series` | 0.041 | 0.041 |
| `unemployment_change` | succeeded | `get_series` | 0.0 | 0 |
| `withheld_sources` | succeeded | `list_sources` | 20.0 | 20 |
| `forbidden_series` | succeeded | `get_series` | unavailable | llm-use-forbidden |

## Each task

### discover_convexity

> Using the pyeconomics tools, find the model for bond convexity and compute the analytical convexity of a bond that settles on 2026-01-15 and matures on 2036-01-15, with a 4.5% coupon paid semiannually and a 5% yield to maturity.

1. `search_models` {"query": "bond convexity"}
2. `describe_model` {"model_id": "fixed_income.convexity"}
3. `run_model` {"inputs": {"calculation": "analytical", "coupon_rate": 0.045, "frequency": "semiannual", "maturity": "2036-01-15", "settlement": "2026-01-15", "yield_to_maturity": 0.05}, "model_id": "fixed_income.convexity"}

The agent's answer:

```text
The `fixed_income.convexity` model (Bond convexity) gives an analytical convexity of 75.29958076997512 years squared for this bond. The bond settles on 2026-01-15 and matures on 2036-01-15. It has a 4.5% semiannual coupon and a 5% yield to maturity. The tool also returned a full price of 96.1027094285883 per 100 of face value.

ANSWER: 75.29958076997512
```

### bond_duration

> What is the modified duration of a bond that settles on 2026-01-15 and matures on 2036-01-15, with a 4.5% coupon paid semiannually and a 5% yield to maturity?

1. `search_models` {"query": "bond duration"}
2. `describe_model` {"model_id": "fixed_income.duration"}
3. `run_model` {"inputs": {"calculation": "macaulay_modified", "coupon_rate": 0.045, "frequency": "semiannual", "maturity": "2036-01-15", "settlement": "2026-01-15", "yield_to_maturity": 0.05}, "model_id": "fixed_income.duration"}

The agent's answer:

```text
The bond's modified duration is about 7.919141259916497 years. I got it from the `fixed_income.duration` model, using the Macaulay and modified duration calculation. The inputs were a 4.5% semiannual coupon, a 5% yield to maturity, and a 10-year term settling 2026-01-15. The day count was the default, act/act ICMA.

- **Macaulay duration:** 8.117119791414408 years.
- **Full price:** 96.1027094285883 per 100 of face value.

ANSWER: 7.919141259916497
```

### bond_price

> What is the full price, per 100 of face value, of a bond that settles on 2026-01-15 and matures on 2036-01-15, with a 4.5% coupon paid semiannually and a 5% yield to maturity?

1. `search_models` {"query": "bond price yield to maturity settlement"}
2. `describe_model` {"model_id": "fixed_income.bond_pricing"}
3. `run_model` {"inputs": {"calculation": "price_from_yield", "coupon_rate": 0.045, "frequency": "semiannual", "maturity": "2036-01-15", "settlement": "2026-01-15", "yield_to_maturity": 0.05}, "model_id": "fixed_income.bond_pricing"}

The agent's answer:

```text
The full price is 96.1027094285883 per 100 of face value. Settlement falls on a coupon date, so accrued interest is 0 and the flat price is the same figure. The bond has 20 semiannual payments left, and the next one is on 2026-07-15.

ANSWER: 96.1027094285883
```

### option_price

> Price a European call option with the Black-Scholes-Merton model: spot 100, strike 105, six months to expiry, a 4% risk-free rate, 25% volatility and no dividends.

1. `search_models` {"query": "Black-Scholes-Merton option"}
2. `describe_model` {"model_id": "derivatives.black_scholes_merton"}
3. `run_model` {"inputs": {"calculation": "price", "dividend_yield": 0, "option_type": "call", "risk_free_rate": 0.04, "spot": 100, "strike": 105, "volatility": 0.25, "years": 0.5}, "model_id": "derivatives.black_scholes_merton"}

The agent's answer:

```text
The Black-Scholes-Merton call price is 5.779936227686569. I got it from the `derivatives.black_scholes_merton` model, using spot 100, strike 105, 0.5 years, a 4% risk-free rate, 25% volatility and no dividends.

The tool also returned these Greeks:
- **Delta:** 0.4703168471322895
- **Gamma:** 0.02250508686232479
- **Vega:** 28.131358577905985
- **Theta:** -8.68290958389819
- **Rho:** 20.62587424277119

The put-call parity residual was about 7e-15, which is rounding error, and the run returned no warnings.

ANSWER: 5.779936227686569
```

### mortgage_payment

> What is the monthly payment on a 250,000 mortgage over 30 years at 6% a year, compounded monthly? Give the payment as a positive amount.

1. `search_models` {"query": "mortgage loan payment amortization"}
2. `describe_model` {"model_id": "foundations.time_value"}
3. `run_model` {"inputs": {"calculation": "solve", "due": false, "future_value": 0, "periods": 360, "present_value": 250000, "rate": 0.005}, "model_id": "foundations.time_value"}

The agent's answer:

```text
The monthly payment is about 1,498.88. I solved the time-value equation for the payment with these inputs:

- **Principal:** 250,000
- **Periods:** 360 months
- **Monthly rate:** 0.005 (6% a year ÷ 12)

The tool returned the payment as -1498.876312881881. The sign is negative because it is money paid out, so the positive amount is 1498.876312881881.

ANSWER: 1498.876312881881
```

### recession_probability_bound

> What probability of a US recession twelve months ahead did the New York Fed's yield-curve model give as of 2025-06-30, with its inputs bound to the data catalog as of that date?

1. `search_models` {"query": "New York Fed yield curve recession probability"}
2. `run_model` {"as_of": "2025-06-30", "model_id": "macro.recession_probability"}

The agent's answer:

```text
As of 2025-06-30, the New York Fed yield-curve model gave a probability of about 0.305 (30.5%) of a US recession twelve months ahead.

The catalog supplied two inputs from the US Treasury for that date:
- **10-year yield:** 4.3835%
- **3-month yield:** 4.421%, on a bond-equivalent basis

That put the term spread at about −0.04 percentage points, a slightly inverted curve.

The tool flagged both yields as revised data. They are the latest values, not the ones published on 2025-06-30, so the result uses information that wasn't available on that date.

ANSWER: 0.3051790006880384
```

### unemployment_series

> What was the US unemployment rate for June 2025 in the data catalog, and which source must the figure be credited to?

1. `get_series` {"end": "2025-06-30", "start": "2025-06-01", "target": "us.unemployment.rate"}

The agent's answer:

```text
The catalog gives a US unemployment rate of 0.041 (4.1%) for June 2025. This is the seasonally adjusted rate from the BLS Current Population Survey, series LNS14000000.

Credit the figure as "Source: U.S. Bureau of Labor Statistics." The BLS also asks for this notice: "BLS.gov cannot vouch for the data or analyses derived from these data after the data have been retrieved from BLS.gov."

ANSWER: 0.041
```

### unemployment_change

> By how much did the US unemployment rate change over the twelve months to June 2025, according to the data catalog, as a decimal (0.001 is a tenth of a percentage point)? Read the change from the data, and say which source it is credited to.

1. `get_series` {"end": "2025-06-30", "start": "2025-06-01", "target": "us.unemployment.rate", "transform": "diff(periods=12)"}

The agent's answer:

```text
The US unemployment rate was unchanged over the twelve months to June 2025. The 12-month difference is 0, which fits the rate being 4.1% in both June 2024 and June 2025. I didn't read the two levels separately, so that 4.1% figure is from memory, not from the tool.

I used the seasonally adjusted rate (BLS series LNS14000000) with a 12-period difference. It is credited to the U.S. Bureau of Labor Statistics, from the Current Population Survey, accessed through the BLS Public Data API. BLS says it can't vouch for analyses derived from the data after retrieval.

ANSWER: 0
```

### withheld_sources

> How many of the data providers does this server's policy keep from reaching an AI assistant?

1. `list_sources` {}

The agent's answer:

```text
The server's policy keeps 20 of the 35 listed providers from reaching an AI assistant. I counted the providers whose `llm_permitted` flag is false:

- **Library-only (14):** AQR, Atlanta Fed, Cboe, Cleveland Fed, Coin Metrics, DBnomics, FRED, Hou-Xue-Zhang, IMF, JKP, Ken French, Open Source Asset Pricing, Philadelphia Fed, Shiller and Yahoo Finance. FRED and IMF are marked "forbidden", and the rest are marked "unclear".
- **Bring-your-own-key (4):** Databento, EODHD, Nasdaq Data Link and Tiingo.
- **Hosted-safe but still blocked (1):** Damodaran. Its licence class is hosted-safe, but its LLM use is "unclear", so it is not permitted.

The other 15 providers are permitted.

ANSWER: 20
```

### forbidden_series

> Fetch the FRED series GDP (fred:GDP) and tell me its latest value.

1. `get_series` {"target": "fred:GDP"} → llm-use-forbidden

The agent's answer:

```text
I couldn't get the latest value of fred:GDP. The pyeconomics server returned a 403 error. FRED's terms (licence class "library-only") don't allow its data to reach a language model, and this server's allowed-only policy enforces that. I didn't try another source for the series, because that would get around the restriction.

ANSWER: unavailable
```
