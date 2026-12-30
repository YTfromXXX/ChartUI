# nurse_station: persona e-mail aliases on your Cloudflare domains (draft, 2026-12-30)

What it does: makes addresses of the form `<prefix>g-snurse_<persona>@<domain>` (for example `ag-snurse_station@sig2.online`) and the Cloudflare Email Routing rules that send each of them to the content-blind **mail-pairing Worker**. The Worker hashes the message and posts only that hash (see `worker/`). **There is no mailbox and no person reads the mail.**

## Reading of your pattern (change `persona_mail.py` if I read it wrongly)
`任意文字列{("G")-("s")}nurse_station@…` is taken as: a free string (the **prefix**), then the fixed mark `g-s` (lower-cased), then `nurse_` and the persona (`station` is the default persona). `@mail.com` and `@mail.online` are taken as placeholders for **your two domains**: `.com` = `cure-api.com`, `.online` = `sig2.online`. A third-party domain such as `mail.com` is refused: an address there would belong to someone else's service and could not be created by a rule here.

## Rules
- Persona and prefix: lowercase letters and digits only (prefix 1-16, persona 1-24); pseudonyms, never a real person's name, never an e-mail address; reserved role names (`postmaster`, `abuse`, `admin`, `root`, ...) are refused; at most 500 addresses per run.
- Output goes to the git-ignored `chartui_local/nurse/` by default. **Do not commit generated address lists to a public repository**: published addresses collect spam and phishing. Keep `chartui_local/` in `.gitignore`.
- A recipient is not sent to the API: the Worker is content-blind (no address, subject or body). So all personas look the same to the server today. Telling them apart would need a keyed pseudonymous tag computed in the Worker (HMAC of the recipient with a key that is not the request key); not built.

## Use
```bash
python nurse_station/persona_mail.py --personas nurse_station/personas.example.json --prefixes a,b            # writes chartui_local/nurse/
python nurse_station/cloudflare_apply.py --rules chartui_local/nurse/cloudflare_rules_sig2.online.json --zone-id <ZONE_ID>            # dry run
CLOUDFLARE_API_TOKEN=... python nurse_station/cloudflare_apply.py --rules ... --zone-id <ZONE_ID> --apply                      # your machine only
python -m pytest -q nurse_station/tests && (cd nurse_station/worker && node --test test/worker.test.js)
```
The token is yours: scope it to Email Routing edit on that one zone, keep it in your environment, never paste it anywhere. The two Cloudflare accounts need separate tokens, zone ids and Worker deployments (`cure-api.com` under the YTfromXXX account, `sig2.online` under the SUPERGENESIS one). Email Routing must be enabled on `sig2.online` first (the earlier policy said no mail there; this changes it; see `docs/cloudflare-mail-policy.md` in ple-harness), and the Worker needs its secret: `wrangler secret put HANDSHAKE_HMAC_KEY` (>= 32 characters, same value as the server's).

## GitHub (SUPERGENESIS-xlv) and Cloudflare
- This folder is meant to live in the SUPERGENESIS repository. The workflow `nurse_station.yml` runs the tests with read-only permissions and **no secrets**.
- To deploy the Worker from GitHub, Cloudflare's own Git integration (Workers, "connect to Git") can build `nurse_station/worker`. Give its GitHub App access to **this one repository only**, and set `HANDSHAKE_HMAC_KEY` in Cloudflare, never in GitHub.

## Not verified
Cloudflare's current Email Routing API shape (rule bodies, per-page limits) and Worker binding name: `cloudflare_apply.py` follows my understanding; read the current API docs before the first `--apply`. Nothing here was run against Cloudflare.
