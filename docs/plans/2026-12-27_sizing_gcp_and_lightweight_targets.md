# Sizing for the PLE dev-set run, Google Cloud expansion, and a light target for in-car / low-resource screens (draft, 2026-12-27)

Checked on COMMUNICATE (Codespace): clone, `transfer.tgz` (328 files), `bash FOLD/src/am.sh` -> exit code 0, 156 passed, 2 skipped. The stack here is small; the sizing problem below is only the PLE benchmark.

## 1. What the PLE dev-set run needs (from `ple/eval/README.md`; facts, not estimates)
- Docker, about 10 GB free disk for base images, plus the world images: 12 rubric tasks use images of about 17 GB each, pre-built once, at least an hour each to build.
- The largest dev task: 6 CPUs and 16.25 GB memory (an 8-CPU machine runs one task at a time). Task containers 2-4 CPUs / 4-12 GB, plus 2 CPUs / 4.25 GB for serve and egress containers.
- Timed verifiers score lower under CPU contention or amd64 emulation.
- Also: `uv`, `harbor==0.20.0`, a model proxy (`MODEL_PROXY_URL/KEY`), a judge, a Hugging Face read token and dataset access.

## 2. Verdict
- A default Codespace (small CPU, tens of GB disk; check the machine types your account offers) is **not enough** for the full 29-task run, and the 17 GB images alone can fill its disk. It is enough for `kit validate` and for editing, committing and the cheap checks (`kit check --no-smoke` where Docker is not needed).
- Options, cheapest first: (a) run only the tasks you need, a few at a time (`eval/run.py` takes task selection; see its README); (b) a larger Codespace machine type for the run only, stopped right after (billed to the owner of the repository's Codespaces); (c) one Compute Engine VM of at least 8 vCPU / 32 GB / 200 GB disk, started for the run and stopped after; disk is billed while it exists, so snapshot or delete. (d) do not use Cloud Run for this: it does not run Docker-in-Docker.
- Decide by measurement: run one small task first, read the time and disk use, then scale. Nothing here was run for the PLE tasks.

## 3. Google Cloud, expanded (nothing run from this session; project id stays in your shell as `GCP_PROJECT`)
| Item | Use | Guard |
|---|---|---|
| Budget alert + per-API quota | before anything else | an alert does not stop spending; add quotas or a billing cap you can enforce |
| Secret Manager | provider keys | read at run time; no key in images or the repo |
| Compute Engine VM (spot allowed) | PLE runs | auto-stop after N hours (`--max-run-duration` or a shutdown command in the startup script); delete the disk when done |
| Artifact Registry | the `am` image, if you build it | private; no key in layers |
| Cloud Storage | Unity WebGL build, archives | CORS and content types as in `2026-12-26_gcp_and_unity_bridge.md`; private + signed URLs for anything not meant to be public |
| BigQuery / DuckDB | evidence files | DuckDB is enough at this size |
| Cloud Run | a read-only GraphQL endpoint for phone tests | require authentication; min instances 0; no write operations; luna-6 offline mode only unless a key is mounted from Secret Manager |
IAM: give the VM and Cloud Run each their own service account with only the roles they need (Secret Accessor on the one secret; Storage Object Viewer on the one bucket). Never create a key file for a service account when attached identity works.

## 4. Lightweight target (car-navigation-like screens, "Sonnet-browser" idea)
What is real in this repo: the logic that must run on a small device is small and deterministic: luna-6 (offline answers), the hash-chained memory, Ed25519 verify, the channel/door rules. They need no network and no model.
Design principles for a light client (design only; not built):
1. **Thin client, local core**: ship the verify + door-state + luna-6 logic as a native module (Go for Android via gomobile, Swift for iOS), checked against `docs/mobile/conformance_vectors.json`. Heavy things (3D, provider models) stay optional.
2. **Degrade by capability, not by OS name**: detect GPU/WebGL, memory and network; fall back 3D scene -> 2D door dock -> text list. Every level offers the same channels and door states.
3. **No keys on the device**: a provider key never lives in the app; a phone/head unit talks to a server the owner runs (auth required), or stays offline.
4. **Driving safety**: a car screen must not show dense text or take free-form input while the vehicle moves; use glanceable door states and read-aloud only where the platform's driver-distraction rules allow it, and follow each platform's automotive app guidelines and certification (not reviewed here; check the current Android for Cars / CarPlay requirements before any design is fixed).
5. **Mock values are labelled DEMO** on every screen (rule kept from the whole project).
Open: which head-unit OS families you actually target (Android Automotive, CarPlay, QNX/Linux-based units differ a lot); this needs your decision before a design is written.

## 5. Next steps (owner)
1. Run one PLE task on a Codespace/VM and report time + disk (`df -h`, `docker system df`).
2. Set the budget alert and quotas; then create the VM with auto-stop.
3. Revoke the Hugging Face token that was pasted earlier; create a fresh read token; keep it in `local.env` (git-ignored) in ple-harness.
4. Tell me which head-unit OSes matter; then I write the mobile/car client design against the conformance vectors.
