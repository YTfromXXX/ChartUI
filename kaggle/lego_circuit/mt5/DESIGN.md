# NEO rack for MetaTrader 5 — usage design (English first)

Status: **design plus an uncompiled draft.** `NeoRack_en.mq5`, `NeoRack_ko.mq5` and `NeoRack_ja.mq5` were generated and statically checked here
(inputs match the Python rack, braces balance), but they have **not been compiled or run in MetaEditor/MT5**. Treat every step below as a plan to
verify on a demo account. The indicator only draws. It places no orders and calls no trading function, and it is not connected to any other part of this repository.
Not trading advice; not affiliated with any trading platform or broker.

## 1. What the MT5 version is

A custom indicator in its own sub-window on the permanent Y axis (fixed -1.2 to +1.2, so the -1..+1 range is never rescaled).
It does not re-implement the maths: it asks MT5 for its **built-in** indicators through handles (`iMA`, `iRSI`, `iMomentum`, `iMFI`, `iBands`, `iOBV`) and
combines their votes like the Python rack. So the numbers a trader already knows from the standard indicators are the numbers the rack uses.

Two plots: **Rack score** (line, the mean vote of the loaded chambers) and **High-probability state** (histogram, 0 or 1).
Optional **lightning alert** when a close first leaves the Bollinger bands.

## 2. Install (planned, to be checked on a demo account)

1. In MT5: **File > Open Data Folder**, then go to `MQL5\Indicators`.
2. Copy one file there: `NeoRack_en.mq5` (or `_ko`, `_ja`). Keep a single language build at a time, or rename them so the names differ.
3. Open it in **MetaEditor** (double-click, or Navigator > right-click > Modify) and press **F7** to compile. Read the *Errors* tab: the goal is 0 errors; warnings are worth reporting.
4. Back in MT5 open the **Navigator** (Ctrl+N). If the indicator is missing, right-click **Indicators > Refresh**.
5. Drag **NeoRack** onto a chart (or double-click it). A sub-window opens and the **Inputs** tab appears first. Press OK.
6. Test on a **demo** account first. Nothing here needs DLL imports or "allow automated trading".

## 3. Entering the parameters

The **Inputs** tab lists, top to bottom: cylinder position, loaded chambers, combination rule, Bollinger role, alert switch, then one line per tunable number.
Each name is `Inp` plus the Python name in CamelCase, with the same default as `neo.DEFAULTS`.

| Input | Python name | Default | Meaning |
|---|---|---|---|
| `InpRotate` | `rotate(k)` | 0 | Cylinder position 0-5 |
| `InpLoaded` | `loaded` | 3 | How many chambers are loaded (1-6) |
| `InpRule` | | All | All agree, or majority |
| `InpBbRole` | | Voter | Bollinger votes, or only fires lightning |
| `InpEnterStreak` | `enter_streak` | 4 | Bars of agreement to enter the state |
| `InpExitMiss` | `exit_miss` | 1 | Bars of disagreement to leave it |
| `InpMaFast` / `InpMaSlow` | `ma_fast` / `ma_slow` | 5 / 20 | Moving-average periods |
| `InpRsiPeriod` / `InpRsiHi` / `InpRsiLo` | `rsi_*` | 14 / 60 / 40 | RSI (Wilder) |
| `InpRocPeriod` / `InpRocScale` / `InpRocEnter` | `roc_*` | 10 / 4 / 0.25 | Momentum |
| `InpMfiPeriod` / `InpMfiHi` / `InpMfiLo` | `mfi_*` | 14 / 60 / 40 | Money Flow Index |
| `InpObvWindow` / `InpObvEnter` | `obv_*` | 10 / 0.3 | On Balance Volume window and level |
| `InpBbPeriod` / `InpBbDev` | `bb_*` | 20 / 2.0 | Bollinger period and deviation |

Spin the cylinder by changing `InpRotate` (positions 0-5 wrap around) and `InpLoaded`; the Python `cylinder_report.py` shows what each position does on synthetic prices.
**Presets:** `presets/*.set` holds six starting points (`default`, `quick_hands`, `steady`, `majority_four`, `lightning_eye`, `volume_focus`); `PRESETS.md` says what each is and how long
the toy rack stayed in its state on synthetic prices. Load one with the *Load* button on the Inputs tab; keep your own with *Save*. The files are UTF-16 with a byte-order mark
and the `Name=value` layout; **we have not yet confirmed that a real terminal loads them**. If Load refuses a file, type the values in and tell us.
Plot colours are in the **Colors** tab; the fixed Y axis is set in the source and is not an input on purpose.

## 4. Where the MT5 numbers will differ from the toy, and how we will check

| Chamber | Toy rack | MT5 built-in | Plan |
|---|---|---|---|
| RSI | Wilder, matches the textbook sample within 0.1 | built-in RSI | Compare on one exported series |
| Bollinger | population standard deviation | `iBands` | Compare; we believe MT5 also divides by N, to be confirmed |
| MFI | close as the typical price, invented volume | typical price and tick volume | Expect differences; report them |
| OBV | net signed volume over total volume in a window | cumulative OBV | The rack uses the OBV change over the window divided by the window's tick volume |
| Momentum | rate of change squeezed by tanh | ratio around 100 | The rack uses (momentum - 100) / scale |

**Parity check (tools written, never run on a real export):**

1. Compile `NeoExport.mq5` the same way, then run it from the Navigator (**Scripts**, double-click, or drag it onto a chart). It writes
   `MQL5\Files\neo_export_<SYMBOL>_<PERIOD>.csv` with the bars (open, high, low, close, tick volume) and the built-in values. Keep the script's periods equal to the indicator's.
2. Run `python kaggle/lego_circuit/mt5/compare_export.py <the csv>`.
3. The table shows, per column, the largest difference against a **reference** (a plain Python version of the textbook definition, with typical price (H+L+C)/3 for MFI and cumulative OBV)
   and against the **toy rack**. A flag in the first column means MT5 does something other than the definition we assumed, or the export is wrong: that must be understood before anything else.
   Differences against the toy are expected where it simplifies (MFI above all).
4. Publish the table, whatever it shows. The tool is tested on stand-in data built from the reference definitions (identical, and a deliberately wrong column is flagged); no real export has been compared yet.

The rack's rule is now written the same in both places: **all** = every voter has the same non-zero side; **majority** = strictly more than half of the voters lean the same way (a zero vote does not lean).

Note: on many FX and CFD symbols the "volume" in MT5 is the **tick count**, not traded volume. The volume chambers (MFI, OBV) therefore mean "activity", and the labels should say so.

## 5. Languages

English first. Korean (한국어) and Japanese (日本語) are already in `i18n.json`; the design takes any further language the same way.

- **Where text appears:** the input descriptions in the dialog, plot names in the Data Window, the indicator's short name (for example `NEO 랙 0/3`) and the alert message.
  The dialog text is fixed when the file is compiled, so each language is its own build, generated by `make_mql.py` from one template. The parameter list is read from `neo.DEFAULTS`, so a language can never have a different set of inputs.
- **Add a language:** copy one block of `i18n.json`, translate every key (the generator refuses missing keys), run `python kaggle/lego_circuit/mt5/make_mql.py`, compile.
- **Quality:** the Korean and Japanese strings are drafts and need a native reader before anyone relies on them. Labels are kept short for the dialog.
- **Rendering:** Hangul and kana depend on the fonts of the user's system; check the dialog, the Data Window and the alert on a real Windows terminal.
  Right-to-left scripts are not planned. Candidates for later: Chinese, Spanish, Russian, Vietnamese, Turkish.
- Files are written as UTF-8 with a byte-order mark; confirm that MetaEditor reads them cleanly.

## 6. Open points and risks

1. Compile and fix whatever MetaEditor reports; the draft is untested.
2. The whole history is recomputed on every call (clear, slow). Optimise after the maths is agreed.
3. Whether Bollinger should vote or only fire lightning, and all-agree versus majority, are open questions for the traders (see `NEO_RACK.md`).
4. Presets and a parity export script come after the first successful compile.
5. Distribution: the source files only, with the same disclaimers as the rest. No claims of profit, no signals.
