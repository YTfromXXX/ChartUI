# Botanical units: warm staged acceleration plan, morning of 2026-12-20

Planning only. Code: `kaggle/lego_circuit/accel_plan.py` (test `test_accel_plan_fits_the_cap_and_gates`). Nothing here runs a job, holds a credential or calls a service.

## What is fixed and what is not
- Units: "18 or more composite botanical units". The names and their circuits were not given to me, so the plan treats them as `unit01..unit18`; send the list and each unit's circuit or shape name.
- Backend: `ibm_fes` is not a name I can find in this repo (`campaign_config.json` says `ibmq_tokyo`; `qpu_router.py` lists `ibm_marrakesh`). Confirm the exact device name; I will not guess one.
- Budget: the cap comes from `docs/qpu_campaign/campaign_config.json`: 10 minutes a day (600 s). 20% is kept unspent, so at most 480 s are planned.
- Seconds per 1,000 shots on that device is unknown to me. The plan assumes a pessimistic 30 s and replaces it with the number measured by the canary job (W1).
- Credentials stay with you: token and instance go in environment variables on your own machine, the run needs the `confirm` argument of `VirtualAccelerator.run`, and none of it enters the repo or a commit.

## Stages (a stage starts only if the previous gate passed)
| Stage | What | Jobs | Shots (assumed 30 s per 1k) | Est. time | Gate to continue |
|---|---|---|---|---|---|
| W0 | local simulation of all units (no hardware time) | 18 | n/a | 0 | all units run; none refused |
| W1 | canary: one unit | 1 | 256 | 7.7 s | mean q ≥ 0.25; measure s per 1k shots and re-plan |
| W2 | first units | 3 | 1024 | 92 s | mean q ≥ 0.5 |
| W3 | every unit that passed W2 | 18 | 512 | 277 s | mean q ≥ 0.5 |
| W4 | synthesised set (MENTE slots, sig-receipt) | 1 | 2048 | 61 s | all four slots present, or report which are missing |
Total about 438 s of the 480 s usable. With a faster measured rate (for example 8 s per 1k) the same cap buys 1024 shots in W3 and 4096 in W4 (about 207 s). If the measured rate is too slow for a stage, that stage and every later one drop to zero rather than overspend.

## Morning run order (2026-12-20)
1. W0 locally; check that every unit gives a result and a q in 0..1. (Existing `VirtualAccelerator` tests have known failures from before this work, so W0 is checked by running it, not by its test file.)
2. You export the token on your own machine and run W1 only. Send me the measured seconds and q.
3. I re-plan with `rescale(plan, measured)` and we decide W2 to W4 together; each next step needs your go.
4. Stop rules: any job error, q below its gate, or the next stage needing the reserved 20%.

## Not decided
- Whether "warm" also means something specific in your notes (for example a warm-up schedule per species); I used it as "ramp up in steps".
- How the 18 units combine in W4 (all together as one set, or grouped); the plan treats the synthesised set as one job.

## 400-year calendar (added 2026-12-19)
Code: `kaggle/lego_circuit/accel_schedule.py` (`python3 accel_schedule.py 400`), test `test_accel_schedule_400_years_is_calendar_exact_and_within_the_cap`. It is a plan: `due(date)` says what is due that day; nothing is started, no timer is set, no credential is held.
Range 2026-12-20 to 2426-12-19: 146,097 days (97 leap days; 2100, 2200 and 2300 are not leap years, 2400 is).

| Lane (parallel, independent) | When | What |
|---|---|---|
| os | every day | PinkPop-OS health check, local, 0 s |
| os | first Monday | grid nonce-file compaction (needs the operator's own token) |
| accel | every day | W0 local simulation, 0 hardware seconds |
| accel | every Monday | W1 canary, measures seconds per 1k shots |
| accel | first Monday | W2 to W4 after W1, re-planned from the measurement, inside the daily cap |
| accel | 1 January | local review; in century years also a policy and device review |
| kit | every Monday | "IBM bike kit status check", MANUAL, no target: nothing says what the kit is |

Counts over 400 years: W1 and kit checks 20,871 each (each weekday occurs exactly that often), W2/W3/W4 and compactions 4,800 each, 400 yearly reviews, 4 century reviews. Busiest day 437.8 s of the 480 s usable; total about 2.2 million hardware seconds (about 26 days of device time) at the assumed 30 s per 1k shots, replaced by the first W1 measurement.
Limits: the 600 s cap comes from the December 2026 campaign config and no later campaign exists, so 2027 onward is a template. `ibmq_tokyo` is only a recorded name, and I cannot confirm it is offered. Nothing guarantees any device, account, service or this repository exists for 400 years; the century reviews are there to re-check that. I created no scheduled task on your account, because the kit check has no defined action and an unattended hardware run needs your own token and go-ahead.
