# Handoff: SOLITAIRE CODE 200 to the next workplace

Everything here is in the NurseStation repository, branch `claude/nurse-station-departments`, folder `nurse_station/solitaire200/`.

## On your Mac (the GSNurseStationLibrary folder)
```bash
git clone --branch claude/nurse-station-departments https://github.com/SUPERGENESIS-xlv/ChartUI-G-s-_NurseStation.git GSNurseStationLibrary
```
```bash
cd GSNurseStationLibrary && python3 -m pytest -q nurse_station/tests
```
```bash
python3 -m http.server --bind 127.0.0.1 -d nurse_station/gui 8300
```
Then open http://127.0.0.1:8300/ . If the folder already exists, run `git pull` inside it instead of cloning.

## What is ready
- `spec.json`: 200 empty cards in 8 canals x 25, title "ソリティア・コード 200" / "SOLITAIRE CODE 200", the rule that a card is laid only when its provenance record is USE.
- `solitaire200.py`: the checker and `lay()` (refuses unknown, unlicensed or unreviewed material).
- `logo.svg`: the English logo (a card with a bridge arch above "200"; deep aqua, ivory, thin gold rule; tagline "Lay only what you can name.").
- `provider_trial_plan.json`: five hand-run cases for comparing two providers on the 碧 backstory; no keys, no accounts, nothing is called from this repository.

## What the next worker does
1. Write or collect cards (your own words, or licensed/consented material) and give each a provenance record; lay them with `lay()`.
2. Run the trial plan by hand with your own keys typed into the page's memory field; record results locally.
3. Open the historical sources in the ledger (allow the hosts or paste the passages you read).
