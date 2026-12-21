# PLE harness competition: how to get an entry submitted (plan and schedule, 2026-12-21)

Sources: ple-bench.com (home and competition pages), `google-research/ple` (README, `docs/rules.md`, `docs/models.md`, `eval/README.md`, `kit/README.md`), `physical-engineerings-last-exam/submission-template` (`AGENTS.md`). The Kaggle page itself is behind a bot check and was not read. Dates and limits are the organisers'; anything not stated there is marked as my estimate.

## 1. Facts that fix the plan
- Competition runs 2026-11-09 to **2027-01-05** (time zone not stated). Today is 2026-12-21: 15 days.
- Entry = one commit of a GitHub repository: `submission.yaml`, `serve.py` (a WebSocket harness), and `artifacts/` = what that same harness produced on the **29 public dev tasks**, exported by `eval/run.py`. Hidden test set: 56 tasks.
- The harness must call a Google-sponsored `google-cloud/<id>` model and the entry contains **no API keys** (so a public repository is fine). `rules.md` is stricter than `AGENTS.md` here; follow `rules.md`.
- **3 scored submissions per participant in total, one in the queue at a time; an evaluation takes about a day** once it starts.
- At evaluation the harness container can reach only its model endpoint (no web, no other API, 2 CPUs, 4 GB RAM, no GPU). So **the ChartUI back end and SAM 3 cannot be called at run time**. Only code vendored into the repository (pure Python or Node, small) can run inside the harness.
- Fair play: no hard-coded answers, no branching on a specific task (dev tasks included), never read the graders or your own `artifacts/`, no bypassing the egress proxy, no storing test-task content. `artifacts/` must come from `eval/run.py` with the submitted harness and model; hand-edited artifacts are disqualifying.
- Local dev run: Docker (about 10 GB plus world images, 12 rubric tasks use roughly 17 GB images), `uv`, Harbor 0.20.0, a Hugging Face read token for the gated dataset, a proxy to the `google-cloud` models (`kit/model_proxy/start.sh`, billed to **your** Google Cloud project), and a judge (the same proxy by default). One slot is sized 6 CPUs and 16.25 GB, so an 8-CPU machine runs one task at a time; a task may run up to 6 hours (174 hours if all 29 ran one by one).
- This session cannot run any of it: it has a Docker client but no daemon, 4 CPUs and 15 GB RAM, no Google Cloud login, and its Hugging Face token is refused (HTTP 401) for the gated files.

## 2. Your design words, and what can be real at run time
- "GENESIS MESH ℵ₀℘φ" and the "dynamic honeycomb [1/18]": read as the harness's **internal architecture**: up to 18 hexagonal cells (roles of the harness), each cell with up to six neighbours that hand state to each other; cell **[1/18] = intake**: read the whole instruction, inventory the task files, classify the deliverables, write a first deliverable early, keep the time budget. Interpretation to confirm.
- "ChartUI back end" and "SAM 3": at run time only as **vendored, generic modules**, for example a general annealing optimiser the model can use for design-objective tasks. Not task-specific, nothing that looks up a task, nothing that needs the network or a GPU. Whether the extra modules help can only be measured by running the dev set.

## 3. Repository decision
`YTfromXXX/ple-harness` (public, currently the Next.js starter plus the open pull request #1 for `sonnet-browser/`). The entry needs `submission.yaml`, `serve.py` and Pi's `package.json` at the **repository root**, which clash with the Next.js starter. Proposal: build the entry on its **own branch** (for example `ple-entry`), starting from the template, with the starter files removed on that branch only; keep `main` and PR #1 for the Sonnet browser. The submit form takes a repository and a branch. No `.env` is needed, so public is fine.

## 4. Schedule (15 days; end by 2027-01-02 to keep a day in hand)
| When | Task | Owner | Notes |
|---|---|---|---|
| 12-21 to 22 | **Decisions** (section 7); open the three accounts below | you | blocks everything after |
| 12-21 to 22 | Hugging Face: sign in, open the dataset page, accept its terms, create a **read** token | you | item 2 |
| 12-21 to 22 | Google Cloud: a project with billing, Vertex AI enabled, access to the models you pick; `gcloud auth application-default login` on the run machine | you | item 1; cost is yours |
| 12-22 | Run machine: Docker and `uv`, Harbor 0.20.0, clone `google-research/ple`; start the model proxy | you (I give the script) | needs about 24 CPUs and 128 GB RAM or more to run several tasks at once; a cloud VM is the practical way |
| 12-22 to 23 | Entry branch with the template, the honeycomb intake cell, the annealing helper, tests with a fake evaluator, a fair-play check script | me | no Docker needed for my tests |
| 12-23 | `kit check` on the new entry; baseline: the template unchanged on 3 dev tasks to learn time and cost per task | you run, I read the logs | tells whether a full run is affordable |
| 12-24 to 27 | Improve on the results of 5 to 8 tasks; each change is judged by the dev score, not by belief | both | rerun single tasks with `--tasks` |
| 12-27 to 29 | **Full dev run** (29 tasks) with the final harness and the model you submit; `kit artifacts`, `eval/run.py --artifacts` | you run | item 1; commit `artifacts/` together with the harness (`git add -A`) |
| 12-29 to 30 | Push the entry branch; submit **#1** on the portal's submit page | you | items 3 and 4 |
| 12-31 to 01-02 | Read the result (dev score, reproduction verdict); fix what failed (rerun only affected tasks); submit **#2** | both | the evaluation takes about a day |
| 01-03 to 01-04 | Buffer. A third submission only if #2 has scored and there is still a full day before the deadline | you | do not queue one that cannot finish |

## 5. Items 1 to 4: how each gets solved
1. **Dev-set run.** You: machine (see section 4), `uv tool install harbor==0.20.0 --with websockets`, `local.env` outside the repository with `MODEL_PROXY_URL`, `MODEL_PROXY_KEY`, `HF_TOKEN`; `uv run python eval/run.py ../ple-entry --env-file local.env`. Me: the entry, the helper scripts and a results reader (per-task score, time, tokens). Cost control: run a 3-task baseline first, set a spending alert in Google Cloud, and stop with Ctrl-C if the pace is too high (finished tasks are kept).
2. **Hugging Face terms.** Only you can accept them (your account). Then `HF_TOKEN` on the run machine. This session's saved token is refused for the gated files.
3. **Portal login and submission.** Only you (GitHub sign-in on ple-bench.com, `/competition/submit`, repository and branch, review the checks, send). I will give the commit SHA, the checklist and the expected `kit check` output.
4. **GitHub App.** Only needed for a **private** repository (install the competition's PLE-submission app on it, read-only). With the public `ple-harness` it is not needed.

## 6. Risks
- Time: a slow run (one task at a time) does not fit in 15 days. Mitigation: a big VM, or run on a subset of models... no: all 29 dev tasks need artifacts (a task without them scores 0 on the dev score).
- Cost: Opus 5.5 at maximum reasoning for 29 long tasks can be expensive; I cannot estimate it. A cheaper sponsored model costs less and scores lower on the public leaderboard (Opus 5.5 about 0.48, Gemini 3.8 Flash about 0.28 with their own harnesses).
- Changing anything after a run (even `name`) means the artifacts must be regenerated; plan code freeze before the full run.
- The scoring of a changed harness is uncertain: extra modules may lower the score. Keep the template's baseline as the fallback entry.
- The time zone of the deadline and the exact submission opening are not stated in what I could read; check the portal.

## 7. Decisions I need from you
1. Repository: `ple-harness` with an entry branch (my proposal), or a new repository.
2. Model: `google-cloud/claude-opus-5-5` (best public score, highest cost) or a cheaper one.
3. Where the dev run will happen (your machine's CPUs and RAM, or a cloud VM in your project) and a cost ceiling.
4. Whether my reading of "honeycomb [1/18]" (an intake cell of an 18-cell harness) is what you meant.
