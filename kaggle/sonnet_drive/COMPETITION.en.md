# Resonance Drive (working title) — competition page draft

Draft text for a Kaggle community competition, track B. A Japanese outline is in `README.md`.
Dates, prizes and the title are placeholders to be decided; nothing here is approved by Kaggle yet.

## Overview

**Predict how well a simulated driver does at each stop of a fictional oil-field navigation game.**

Four simulated drivers visit the same twelve sites in a game world. At each stop a driver chooses a
pressure setting and a tune, answers a quiz question, and the game gives a **Sonnet-Score** between 0 and 1.
You get the measurements and the drivers' choices. You predict the score.

**All data is synthetic.** It comes from a seeded simulator, not from real drives, real vehicles or real
oil fields. The four "drivers" are strategy profiles inside the simulator, not real AI models, and their
names are neutral (`driver_a` … `driver_d`). The world (a future self-forming oil, quantum-dot glow,
solitons) is game fiction, not established science. Where the simulator uses textbook physics, the data
card says so.

## Evaluation

Root mean squared error (RMSE) between the predicted and the true `target_sonnet_score`. Lower is better.
Public and private leaderboards use different drives.

## Submission file

One row per row of `test.csv`, with a score between 0 and 1:

```
row_id,target_sonnet_score
4321,0.55
4322,0.55
...
```

## Data

| File | Content |
|---|---|
| `train.csv` | Visits with `target_sonnet_score` |
| `test.csv` | Visits to predict (whole drives, never split from train) |
| `sample_submission.csv` | A valid submission (the training mean) |

A row is one driver at one stop. Four drivers share a drive and visit the same 12 sites in the same order.

| Column | Meaning |
|---|---|
| `row_id`, `drive_id`, `step` | Row id, drive id, position of the stop (0–11) |
| `node_id` | Site: `N01` Uzbekistan, `N02` western Kazakhstan, `N03` Brazil, `N04` Alberta (Canada), `N05` Nankai Trough. Regional labels of a game graph, not field locations |
| `driver_model` | Which of the four simulated drivers (`driver_a` … `driver_d`) |
| `stress_sv`, `stress_sH`, `stress_sh` | Measured principal stresses, MPa (2–3 % noise) |
| `pore_pressure_mpa`, `depth_m` | Measured pore pressure and depth |
| `qd_wavelength_nm` | Quantum-dot glow wavelength, nm (about 460 stable, 500–530 under load, shifting toward amber when impure) |
| `instrument_mode` | `OCARINA` or `HARP`: the body mode the driver was in |
| `soliton_frequency_hz` | Measured soliton pulse frequency of the pipeline, Hz (0.4 % noise) |
| `pressure_setpoint_mpa` | The pressure the driver chose |
| `tune_hz` | The tune the driver played |
| `quiz_streak` | Consecutive correct quiz answers before this stop |
| `target_sonnet_score` | The value to predict (train only) |

### How the score is made (so you know what is learnable)

`score = 0.25·quiz + 0.30·resonance + 0.30·pressure + 0.15·reach`, each part in [0, 1].

- **quiz**: share of quiz answers correct so far in the drive. Not in the files; it depends on the driver.
- **resonance**: how close the tune is to the soliton frequency or to 1/2, 2/3, 3/2 or 2 times it (octave-folded cents, Gaussian; σ = 35 cents for the ocarina, 15 for the harp).
- **pressure**: the chosen pressure divided by the true fracture limit, or 0 if it exceeds the limit. Impurity lowers it by up to 30 %.
  The true limit follows the textbook breakdown pressure `min(3·s_h − s_H − p_p + T, s_v)`, but you only see noisy stresses.
- **reach**: share of the other three drivers whose tune is within 30 cents of this one.

The soliton frequency follows a logarithmic spiral scale: `f = 55 · 2^(k/96)` Hz for `k = 0 … 383` (four turns, 96 steps per turn).
A public simulator and a reference baseline are provided. Reading them is encouraged.

## Baselines (synthetic data, seed 8017, 120 drives)

| Model | RMSE |
|---|---|
| Training mean | 0.1985 |
| Mean per driver | 0.1669 |
| Physics formulas + per-driver offset | 0.1109 |
| LightGBM on raw columns, spiral features and physics estimates | 0.0980 |
| Reference: using the hidden true parts | 0.0571 |

## Rules (draft points)

- Data is synthetic. No personal data is collected. Teams are identified only by their Kaggle accounts.
- The public simulator may be used to make extra synthetic training data with your own seeds. The contest's own seed is private.
- No other external data about the real world is needed; any model, library or pre-trained weights that are publicly available are allowed.
- One account per person. Private sharing of code or predictions outside a team is not allowed; public sharing in the discussion forum is.
- The competition is not affiliated with, sponsored by or endorsed by IBM, Google, Mapbox, Anthropic or any other company whose product or service may be named in the repository. Product names are not used in the data.
- The fictional setting is for the game only and must not be read as a claim about real oil, drilling or vehicles. Nothing here controls a real vehicle.

## Timeline, prizes

To be decided (placeholders): start date, entry deadline, team merger deadline, final submission deadline. Prizes: none planned for the first run.
