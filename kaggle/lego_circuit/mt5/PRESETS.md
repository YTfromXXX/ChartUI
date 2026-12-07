# NEO rack presets for MT5

Starting points to spin, not recommendations. "Time in state" is the share of bars the toy rack spent in its high-probability state on 8 seeded synthetic price series (120 bars each); it says nothing about any real market and is not advice.

| Preset | What it is | Loaded (position / count) | Rule | Bollinger | Time in state |
|---|---|---|---|---|---|
| `default` | The shipped numbers. | ma_cross + mt5_rsi_side + roc_side (0/3) | all | voter | 36% |
| `quick_hands` | Short periods and a short streak: reacts sooner. | ma_cross + mt5_rsi_side + roc_side (0/3) | all | voter | 27% |
| `steady` | Long periods and a longer streak: slower to react. | ma_cross + mt5_rsi_side + roc_side (0/3) | all | voter | 38% |
| `majority_four` | Four chambers (RSI, momentum, MFI, Bollinger); more than half (3 of 4) must lean the same way. | mt5_rsi_side + roc_side + mfi_side + bollinger_side (1/4) | majority | voter | 33% |
| `lightning_eye` | Bollinger only fires lightning (and the alert); OBV and the MA cross vote. | bollinger_side + obv_side + ma_cross (4/3) | all | lightning | 33% |
| `volume_focus` | MFI and OBV vote; Bollinger is the lightning trigger. | mfi_side + bollinger_side + obv_side (3/3) | all | lightning | 31% |

## Using a preset

In MT5, open the indicator's **Inputs** tab, press **Load**, and pick `presets/<name>.set`. The files are UTF-16 with a byte-order mark; the format is **not yet confirmed on a real terminal**. If Load refuses a file, open it in a text editor and type the values in. Please report which it was.

Regenerate with `python kaggle/lego_circuit/mt5/presets.py`.
