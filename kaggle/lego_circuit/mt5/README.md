# NEO rack for MetaTrader 5 — trader README (English)

**Status: draft files that have not been compiled or run in MetaEditor/MT5 yet.** Please try them on a **demo** account and tell us what happens.
The indicator only draws; the export script only reads data and writes a file. Neither places an order.
This is a teaching toy on a few built-in indicators. It is not a signal service, not advice, and not affiliated with any trading platform or broker.

## What you get

| File | What it is |
|---|---|
| `NeoRack_en.mq5` (also `_ko`, `_ja`) | The indicator: a sub-window on a fixed Y axis (-1.2 to +1.2) with a **Rack score** line and a **High-probability state** histogram, plus an optional lightning alert |
| `presets/*.set` and `PRESETS.md` | Six starting settings and what each does on synthetic prices |
| `NeoExport.mq5` | A script that writes bars and built-in indicator values to a CSV, so the numbers can be checked |
| `compare_export.py` | Compares that CSV with a Python reference and with the toy rack |
| `DESIGN.md` | The longer plan, the differences from the toy, the open points |

## Install

1. MT5: **File > Open Data Folder > MQL5 > Indicators**. Copy `NeoRack_en.mq5` (one language build at a time) there.
2. Open it in **MetaEditor**, press **F7**, read the *Errors* tab. Zero errors is the goal; please send us whatever it says if not.
3. **Navigator** (Ctrl+N) > Indicators > right-click **Refresh**, then drag **NeoRack** onto a chart.
4. On the **Inputs** tab press **Load** and pick a preset from `presets/`, or type your own values. If Load refuses the file, type the values from the file instead and tell us.

## Spin the cylinder

`InpRotate` (0-5) picks which chamber sits first and `InpLoaded` (1-6) how many are loaded:
MA cross, RSI, Momentum, MFI, Bollinger, OBV, wrapping around. `InpRule` is **All** (every voter has the same non-zero side) or **Majority** (more than half lean the same way).
`InpBbRole` makes Bollinger either a voter or only the trigger for the optional lightning alert (`InpAlert`).
The state starts after `InpEnterStreak` bars of agreement and ends after `InpExitMiss` bars of disagreement. Every other input is a period or a level of one chamber.

## Check the numbers

1. Compile and run `NeoExport.mq5` (Navigator > Scripts). Use the same periods as the indicator. It writes `MQL5\Files\neo_export_<SYMBOL>_<PERIOD>.csv`.
2. `python kaggle/lego_circuit/mt5/compare_export.py <that csv>` prints, per column, the largest difference against a reference definition and against the toy.
   A flag in the first column means MT5 differs from the textbook definition we assumed, or the export is off. Please send us the table either way.

On many FX and CFD symbols MT5's "volume" is the **tick count**, not traded volume, so MFI and OBV mean *activity* there.

## What we would like back

Use the form in `../NEO_RACK.md` (or the "NEO rack feedback" issue template): which setup you tried, what you saw, which chamber or parameter you want next, and whether Bollinger should vote.
Do not send account numbers, keys or real trades.

## Limits you should know

- Untested source: expect compile errors on the first try.
- The whole history is recomputed on every call, so it is slow on long charts.
- The Korean and Japanese texts are drafts that need a native reader.
- Past behaviour on any chart says nothing about the future. Nothing here is a recommendation.
