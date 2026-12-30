# Department cloud-vultr-server-ops: the Vultr server(s) (draft, 2026-12-30; nothing is provisioned)

Address: `cloud-vultr-server-ops@<your domain>`. Persona engine: luna-6 (offline) by default; change it in the registry if you want another engine. Charge: Vultr servers, firewall, backups, TLS proxy.

## What this department would run
One small Linux VPS that hosts the API behind a TLS reverse proxy: the local GraphQL endpoint (`python_vm_api/local_graphql_server.py`, loopback only) and, once built, the `/handshake` POST endpoint that checks the Worker's HMAC, the contract and the SQLite nonce store (`cure_bridge.handle_worker_request`). The `/handshake` endpoint now exists as code (`python_vm_api/handshake_server.py`, tested, not deployed); **the VPS and the proxy do not exist yet.**

## Checklist before it goes public (to be confirmed against Vultr's current docs and your plan)
1. Create the instance with an **SSH key only**; no root password login; a non-root sudo user; disable password authentication in `sshd`.
2. **Firewall** (Vultr firewall group and the host's own): allow 443 (and 80 only if the proxy needs it for certificates), allow 22 only from your own IP, deny the rest. Keep the app ports (8000, 3000) on loopback.
3. **TLS**: a reverse proxy (Caddy or nginx) in front, certificate for `cure-api.com`, HSTS; the origin answers only for that host name. A Cloudflare proxy in front is optional; if used, restrict the origin to Cloudflare's address ranges.
4. **Secrets**: `HANDSHAKE_HMAC_KEY` and `NURSE_TAG_KEY` in a root-only file or the service's environment, never in the repository, never in a Vultr startup script (scripts are stored in the account). The Vultr API key, if you create one, is restricted by IP and kept on your machine.
5. **Updates and backups**: unattended security updates; Vultr snapshots or backups on a schedule; the nonce SQLite file and the hash-chained memory are the only state worth backing up.
6. **Limits**: request body cap (16 KB, already in the code), rate limit at the proxy, service runs as an unprivileged user with a read-only code directory.
7. **Cost**: check Vultr's billing alert options and set one; stop or destroy the instance when unused (a stopped instance may still be billed).
Not verified here: Vultr's current firewall, backup and billing features; nothing was run against Vultr.

## Templates
Systemd unit, Caddy and nginx proxy configs, ufw script and a first-run smoke request are in `../deploy/vultr/` (README there). They passed `systemd-analyze verify`, `nginx -t` and `caddy validate` in a scratch environment; nothing has been run on Vultr.
