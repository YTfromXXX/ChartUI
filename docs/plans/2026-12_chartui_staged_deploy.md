# ChartUI staged deployment on a cloud VM, then re-test with OpenClaw-type devices

Status: plan (2026-12-22). Nothing is deployed. Facts below come from this repository (`README.md`, `packaging/pinkpop/`); items marked ASSUME need your confirmation.

## 0. What is deployed
| Piece | Entry | Port | Notes |
|---|---|---|---|
| cure-oracle / PinkPop API (the "virtual back end": MENTE, `/api/v1/pass`, `/api/v1/sonnet-exercise`, `/api/v1/grid`) | `python -m pinkpop.service` | 127.0.0.1:8739 | needs `CURE_API_TOKENS` (viewer/operator, 32+ chars); a non-loopback bind is refused unless configured; state in `/var/lib/cure-oracle` |
| Market FastAPI | `uvicorn main:app` | 8000 | MT5 optional (`USE_MT5=false` uses the cached fallback); do NOT put MT5 credentials on a shared VM |
| Next.js front (ChartUI) | `npm run build && npm start` | 3000 | Vercel test deployment already described in `README.md` |
| Sonnet browser (front end, canonical) | ple-harness `sonnet-browser/` | static | calls the 8739 API through the contract snapshot |

Separation rule: this VM is **not** the PLE dev-run VM. The PLE run needs Docker with many CPUs and Google Cloud billing; ChartUI needs small and quiet. Keep keys of the two apart.

## 1. Stages (each stage has an exit check; do not start the next before it passes)
**S0 Baseline, local/this repo**: `python -m pytest` (backend suite; about 149 failures in other modules are known and pre-existing; record the exact count), plus the `sonnet-browser` contract tests with `CHARTUI_PATH` set. Exit: counts equal the recorded baseline.

**S1 One VM, one service, loopback only**: Ubuntu 22.04 VM (2 vCPU, 4 GB is enough), no public IP for the API. Install with `packaging/pinkpop/build_deb.sh` + `apt install ./dist/*.deb` (creates user, venv, tokens, systemd unit) or, if the VM is not Debian-like, a venv with the same `requirements-pinkpop.txt`. Exit: `systemctl status cure-oracle` active; `curl 127.0.0.1:8739/api/v1/pinkpop/status` returns status; a wrong token gets 401.

**S2 Reachable, authenticated**: put TLS in front (Caddy or nginx; certificate by the provider or Let's Encrypt) and allow only the test devices' addresses in the VM firewall. Never set `PINKPOP_HOST` to 0.0.0.0 without the explicit override the service requires. Tokens are generated on the VM; viewer token for read-only devices, operator token only for you. Exit: from a device on the allow-list: status OK over HTTPS; from any other address: no connection.

**S3 Contract re-test from outside**: run the contract tests against the VM (`CHARTUI_PATH` is a local checkout; add a `CHARTUI_BASE_URL` mode if missing: ASSUME needs a small change). Check `pass-openapi.json` paths, Pop Pass login/keys, sonnet-exercise and grid claims verify (σ2 signatures), audit chain grows and verifies. Exit: all contract tests green; audit chain verification passes.

**S4 Device re-test (OpenClaw-type devices)**: each device is a client of the public API only (no shared files), holds its own token/keys, and runs the same fixed scripted scenario: login, sonnet-exercise claim, grid claim, FIKU cell lookup, a read of the status endpoint. Compare results across devices: same input, same signed claim content (determinism). Log per device: version, latency, any 4xx/5xx. Exit: results identical across devices; failures explained.

**S5 Parallel containers (later, with the FIKU rack)**: one container = one AI slot (quoAI or sigAI) + one botanical CRN file + 2-8 APIs, per `fikurack/1`. Containers differ on purpose; verify each manifest with `rack/manifest.py` before start, and that each container's egress equals the manifest's derived host list.

## 2. Safety and rollback
- No keys in the repository or image: tokens only in `/etc/pinkpop/cure-oracle.env` (0640). Players keep their own keys. Camera images are never stored or sent.
- Rollback per stage: S1/S2 `apt remove` (or stop the unit) and restore `/var/lib/cure-oracle` from the pre-stage copy; take that copy (state directory tarball + env file, kept off the VM) before every stage.
- Updates: install the new package only after S0 passes on the same commit; keep the previous `.deb` for a downgrade.
- Logs: audit chain is append-only evidence; do not delete it to "reset" a test, start a new data root instead.
- Cost: one small VM; set a budget alert; stop the VM when tests are idle.
- Not claimed: "quantum-secure". All crypto is classical.

## 3. Schedule (parallel to PLE; PLE has priority when they collide)
| Day | Work |
|---|---|
| 12-22 to 23 | S0 baseline recorded; VM choice and firewall allow-list from you |
| 12-24 | S1 install and check (you create the VM; I give the exact commands) |
| 12-25 to 26 | S2 TLS + allow-list; S3 contract run |
| 12-28 to 30 | S4 devices (while PLE full run is going, it needs no attention from you) |
| January | S5 with the rack |

## 4. Decisions needed
1. Cloud provider and region for the small VM (ASSUME the same Google Cloud project is acceptable, but a separate project keeps cost and keys apart).
2. Which devices count as "OpenClaw-type" and how many; their fixed IP addresses.
3. Whether S3 needs a `CHARTUI_BASE_URL` option added to the contract tests (I can add it).
