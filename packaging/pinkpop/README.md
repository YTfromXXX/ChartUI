# PinkPop OS — cure-oracle system service

PinkPop OS is a game-install OS layer on Pop!_OS 22.04 LTS / COSMIC. Step 1
puts the cure-oracle QPU backend (MENTE score API) on the system as a
hardened systemd service. Panel widgets and the tray applet come next and
will read the status endpoint below.

## What gets installed

| Path | Contents |
| --- | --- |
| `/opt/pinkpop/app/` | `cure_oracle/`, `pinkpop/`, seed `docs/qpu_campaign/` |
| `/opt/pinkpop/venv/` | private virtualenv (fastapi, uvicorn, pydantic), built by postinst |
| `/lib/systemd/system/cure-oracle.service` | the unit |
| `/usr/lib/sysusers.d/pinkpop-cure-oracle.conf` | `cure-oracle` system user |
| `/etc/pinkpop/cure-oracle.env` | tokens + bind address, generated on first install (0640 root:cure-oracle) |
| `/var/lib/cure-oracle/` | state: campaign log, certs, audit chain |

## Build and install

```bash
packaging/pinkpop/build_deb.sh
```

```bash
sudo apt install ./dist/pinkpop-cure-oracle_0.1.0+cure.s1.r57_all.deb
```

postinst creates the user, builds the venv (needs PyPI access), writes
`/etc/pinkpop/cure-oracle.env` with two random 43-character tokens
(viewer, operator), seeds the campaign data and starts the service.

## Check it

```bash
systemctl status cure-oracle
```

```bash
curl -s http://127.0.0.1:8739/api/v1/pinkpop/status
```

## Endpoints

| Method | Path | Role | Use |
| --- | --- | --- | --- |
| GET | `/api/v1/pinkpop/health` | none | liveness |
| GET | `/api/v1/pinkpop/status` | viewer (no token needed) | MENTE progress, AMAGI bonus, IBM session usage, campaign — for widgets |
| * | `/api/v1/qpu/*` | per endpoint | the existing cure-oracle QPU API |

## Security

- Binds to `127.0.0.1:8739`. A non-loopback `PINKPOP_HOST` is refused unless
  `PINKPOP_ALLOW_REMOTE=1`.
- Fails closed: `ExecStartPre` runs `python -m pinkpop.service --check`, which
  rejects a missing or malformed `CURE_API_TOKENS` (tokens must be ≥ 32
  characters with a known role). Without it, `cure_oracle.security` would
  treat any bearer token as OPERATOR.
- Runs as the unprivileged `cure-oracle` user with no capabilities,
  `ProtectSystem=strict`, `ProtectHome`, private `/tmp` and devices, and a
  `@system-service` syscall filter. Only `/var/lib/cure-oracle` is writable.
- `/docs` and `/openapi.json` are off unless `PINKPOP_ENABLE_DOCS=1`.
- `IBM_QUANTUM_TOKEN` is not written by the installer; add it to the env
  file by hand only when real-QPU (`qpu_admin`) runs are needed.

## Remove

```bash
sudo apt remove pinkpop-cure-oracle
```

`apt purge` also deletes `/etc/pinkpop` and `/var/lib/cure-oracle`.
