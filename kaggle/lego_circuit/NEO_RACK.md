# NEO rack — spin the cylinder, tell us what to change

A six-chamber rack of indicators on **synthetic prices**. You load a few chambers, spin the cylinder, and see how the rack's
"high-probability state", handle mass and density change. We want your parameters and your ideas for the next chambers.

**What this is not.** It is a toy on seeded, invented prices. It is not a backtest, not a signal and not advice, and its numbers say
nothing about any real market. It is not affiliated with any trading platform or company. The formulas are written here from public
definitions; no third-party indicator code is copied.

## The six first chambers

| # | Chamber | Family | Closest MT5 built-in | Default parameters | Signal (+1 / 0 / -1) |
|---|---|---|---|---|---|
| 0 | `ma_cross` | trend | Moving Average | fast 5, slow 20 | +1 if fast > slow, else -1 |
| 1 | `mt5_rsi_side` | momentum | Relative Strength Index | period 14 (Wilder), hi 60, lo 40 | +1 above hi, -1 below lo |
| 2 | `roc_side` | momentum | Momentum | period 10, scale 4, enter 0.25 | +1 / -1 beyond the enter level |
| 3 | `mfi_side` | volume | Money Flow Index | period 14, hi 60, lo 40 | +1 above hi, -1 below lo |
| 4 | `bollinger_side` | volatility | Bollinger Bands | period 20, deviation 2.0 | +1 above the upper band, -1 below the lower |
| 5 | `obv_side` | volume | On Balance Volume | window 10, enter 0.3 | +1 / -1 beyond the enter level |

Where we differ from the MT5 original, on purpose: the toy has only a close, so MFI uses the close as the typical price; volume is
invented (larger when the price moves more); OBV is normalised by a fixed rule (net signed volume over total volume) so it fits the
permanent Y axis (-1 to +1); `roc_side` is a rate of change squeezed by `tanh`, where MT5's Momentum is a ratio.
Please tell us if a difference matters to you.

## How the rack decides

The high-probability state starts after `enter_streak` bars (default 4) in which **all loaded chambers agree** on a non-zero side, and ends after
`exit_miss` bars (default 1) of disagreement. Handle k has mass 1 + k; density = total mass / octagon area. These are rules of the game.

## Spin the cylinder

```bash
python kaggle/lego_circuit/cylinder_report.py --loaded 3 --seeds 1-8
python kaggle/lego_circuit/cylinder_report.py --loaded 2 --set rsi_period=9 --set bb_dev=2.5
```

`--loaded` is how many chambers sit under the hammer (1 to 6); the report tries all six cylinder positions. Parameters you can set with `--set`:
`enter_streak exit_miss ma_fast ma_slow rsi_period rsi_hi rsi_lo roc_period roc_scale roc_enter mfi_period mfi_hi mfi_lo obv_window obv_enter bb_period bb_dev`.
In Python: `with neo.with_params(rsi_period=9): neo.run(5, 120, neo.rotate(0, 3))`.
To see the shapes, open `carpet.html` (curves, spring, engine) and `mesh.html` (Bollinger cloud, barbed wire, lightning).

## What we already see (default parameters, 8 seeds, 3 loaded)

| Loaded chambers | Time in state |
|---|---|
| `ma_cross` + `mt5_rsi_side` + `roc_side` | 36 % |
| `mt5_rsi_side` + `roc_side` + `mfi_side` | 32 % |
| `roc_side` + `mfi_side` + `bollinger_side` | 2 % |
| `mfi_side` + `bollinger_side` + `obv_side` | 1 % |
| `bollinger_side` + `obv_side` + `ma_cross` | 1 % |
| `obv_side` + `ma_cross` + `mt5_rsi_side` | 27 % |

The pattern: **`bollinger_side` is an event, not a trend.** It speaks only when the close is outside the bands, so under "all must agree" it almost silences
the rack. Likewise all chambers read one price series, so trend and momentum chambers move together and add little new information.
These are properties of the toy, and they are the questions we want you to answer below.

## Feedback we would like (copy, fill, send)

```
Setup:        loaded chambers: ...        cylinder position: ...
Parameters:   changed from default: ... (name = value)
What I saw:   ...   (state share, shapes, anything odd)
What I expected, and why: ...
Wanted chamber (name, family, MT5 indicator it is based on, the parameters you would tune): ...
Combination rule: all agree / majority / weighted / Bollinger as lightning only / other: ...
Anything that looks wrong or misleading: ...
```

Questions we would love a view on:

1. Should Bollinger be a voter, or only the lightning trigger?
2. All-agree, majority or weighted voting?
3. Which chamber would you load first, and which parameter would you spin first?
4. Which chambers are missing: stochastic, ATR, MACD, ADX, Ichimoku? (Order them.)
5. Is the permanent Y axis (fixed -1 to +1, clipped at the edges) helpful or hiding something for you?

How to send it: open an issue using the "NEO rack feedback" template in this repository, or use the contact the maintainers publish. Please do not post account data,
keys, or any real trade information.

## Extending the rack (for developers)

One function per chamber, `f(prices, i, volumes) -> -1 | 0 | 1`, plus a curve function returning a value in -1..+1 (clip it; never rescale).
Register both in `neo.INDICATORS` and `neo.CURVES`, add its numbers to `neo.DEFAULTS` so they can be spun, and add a test (edge cases, bounds, no look-ahead).
Write the formula yourself from a public definition. The rack holds up to eight handles (one per octagon vertex).
