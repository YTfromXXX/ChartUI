# Vultr: systemd unit and reverse proxy for the /handshake receiver (templates, 2026-12-30)

**Nothing here was applied to a server.** The templates were checked with the real tools in a scratch environment (see "Checked"), not on Vultr. Replace every `<PLACEHOLDER>`; no key, certificate or address belongs in the repository.

| File | Goes to | What it is |
|---|---|---|
| `handshake.service` | `/etc/systemd/system/` | the receiver as a hardened service (dynamic user, read-only system, loopback network only) |
| `handshake.env.example` | `/etc/handshake/handshake.env` (0600, root) | the one secret: `HANDSHAKE_HMAC_KEY` |
| `Caddyfile` | `/etc/caddy/Caddyfile` | TLS + only `POST /handshake`, 16 KB body cap (no rate limiter in stock Caddy) |
| `nginx-handshake.conf` | `/etc/nginx/conf.d/handshake.conf` | the same with rate limits (`limit_req`, `limit_conn`); pick ONE of Caddy or nginx |
| `firewall.sh` | run on the server | ufw rules; dry run unless `--apply`; refuses an empty or too-wide `ADMIN_IP` |
| `smoke_request.py` | run anywhere | one signed test request; prints the status and reason codes only |

## Steps (as root on the server, after the Vultr instance is hardened: SSH key only, no root password; see `../../departments/vultr.md`)
1. Code and Python: put ChartUI (a tag or the transfer archive) in `/opt/handshake`, then `python3 -m venv /opt/handshake/venv && /opt/handshake/venv/bin/pip install -r /opt/handshake/requirements-ci.txt`. Make `/opt/handshake` root-owned and not writable by others.
2. Secret: `install -d -m 0700 /etc/handshake`, copy `handshake.env.example` to `/etc/handshake/handshake.env`, fill in a random value (`python3 -c "import secrets; print(secrets.token_urlsafe(48))"`), `chmod 0600`. Set the **same value** as the Worker secret `HANDSHAKE_HMAC_KEY` with `wrangler secret put`.
3. Departments: copy `dept_tags.json` (made on your machine by `persona_mail.py` with `NURSE_TAG_KEY`) to `/etc/handshake/dept_tags.json` (0600). It names departments, not people; the tag key itself is not on the server.
4. Service: copy `handshake.service`, `systemctl daemon-reload && systemctl enable --now handshake`, `journalctl -u handshake -n 20` (you should see `listening on 127.0.0.1:8100`). If it fails to start, read the journal before loosening any hardening line.
5. Proxy: install Caddy **or** nginx, put the matching template in place, fill the certificate paths (nginx) or let Caddy obtain the certificate, reload. Keep 8100 on loopback.
6. Firewall: `ADMIN_IP=<your ip> bash firewall.sh` (dry run), then `--apply` from a second terminal that stays logged in; mirror the rules in a Vultr firewall group.
7. Test: `HANDSHAKE_HMAC_KEY=... python nurse_station/deploy/vultr/smoke_request.py --url https://cure-api.com/handshake` should print `status=200 accepted=True`. Then send the three test mails described in `ple-harness/docs/cloudflare-mail-policy.md`.

## Decisions and caveats
- Behind a proxy the receiver sees the proxy's address, so its per-client rate limit is weak; the proxy's limit (nginx) or Cloudflare's rate-limiting rules do the real work. The nginx template blanks `X-Forwarded-For`; the receiver does not trust forwarded headers anyway.
- Neither proxy writes an access log (client addresses); errors only. Decide separately whether you need logs for abuse handling.
- If Cloudflare proxies `cure-api.com`, the origin sees Cloudflare's addresses: allow only Cloudflare's published ranges at the firewall for 443 (take the list from Cloudflare, not from here) and use a Cloudflare Origin Certificate. The mail Worker calls the origin through the same URL.
- `MemoryDenyWriteExecute` is deliberately not set (native Python extensions may need it off); add it after a first successful run and re-test.
- The nonce database is the only state: `/var/lib/handshake/nonce_store.sqlite3` (back it up only if you must keep replay protection across a rebuild; otherwise a fresh file is fine after the 400 s TTL).

## Checked (scratch environment, 2026-12-30)
`systemd-analyze verify` on the unit: no findings; `systemd-analyze security --offline`: exposure 0.9 SAFE (the remaining marks are AF_UNIX/INET sockets, which the service needs, and no `MemoryDenyWriteExecute`). `nginx -t` (1.24) on the nginx template with a self-signed test certificate: successful. `caddy validate` (2.6) on the Caddyfile: valid. Not checked: a real boot of the service, a real certificate, Vultr's own firewall, the Cloudflare path.
