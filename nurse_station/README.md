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


## Departments: the address says who answers (added 2026-12-30)
Instead of a free prefix, `--registry departments.json` builds the address from three parts, `area-department-function`: `cloud-flare-nurse-station`, `cloud-hot_info-access`, `study-labs-forms`. Each department carries a persona record next to it: which **engine** answers (`luna-6` offline, `candy` optional provider route with luna-6 fallback, or `external` = a model you run, with a plain label), what it **remembers** (`none`, `session-only`, `local-hash-chain`; whether it stores text), what it **understands** (tags) and **traits you have observed** (always marked unverified). Nothing in the registry states what any vendor model can or cannot do: fill `traits` only from your own measurements. Output: `persona_directory.json` (address -> persona record; git-ignored, do not publish) plus the routing rules. `.com` and `.online` are still read as your two domains.
Not built: telling departments apart on the server (see "Rules" above: the Worker never forwards an address).

## Comparing personas on a questionnaire (`assessment.py`)
Offline harness: you collect each persona's answers yourself, it scores them as per-scale **ratios** and lines them up (spread per scale, never a ranking). Item types: `likert` (1-5, reverse-keyed items supported) and `keyed` (a right answer; that scale is quiz accuracy, **not IQ**). Reworded twin items (`pair`) give a consistency figure. Unanswered items lower coverage, not the ratio.
```bash
python nurse_station/assessment.py check   --bank nurse_station/items.demo.json
python nurse_station/assessment.py compare --bank items.local.json --responses nurse_station/responses/ --out chartui_local/comparison.json
```
- Only a small **original DEMO bank** ships. **The 200-question questionnaire mailed to you is not included and not reproduced**: it belongs to the organisation that sends it, and its scoring and norms are theirs. If you type in your own copy, keep it in the git-ignored `items.local.json`, respect its licence, and remember that ratios computed here are **not** that organisation's results.
- These ratios describe what a language-model session *said* to self-report questions under a given prompt. They are not a diagnosis and not a "personality" of the model; the same model gives different ratios under different prompts. "Exotic", IQ and psychology scales are whatever scales you define in your bank; a quiz cannot measure IQ.
- Answers from real people (including your own mailed test) are personal data: do not put them in this repository.


## Nurse characters, the command layer, the purr fairy (added 2026-12-30)
Three nurse characters per department (watcher / dispatcher / scribe, highest level L1, never able to execute), `command_layer.py` (an L2/L3 emergency REVIEW layer with Ed25519 signatures; it never executes) and `purr_fairy.py` (portrait phone screens for a cat-purr fairy). Design and limits: `docs/assistants_design.md`. Departments `cloud-vultr-server-ops` and `cloud-apollo-graph-server` have runbooks in `departments/`.
Test the layer: `python -m pytest -q nurse_station/tests` (the command-layer tests need the `cryptography` package; CI installs it).

Left-side mail assistant, iframe monitor and Unity humanoid design: `docs/humanoid_and_monitor_design.md` (`unity/humanoid_spec.json`, `monitor/monitor_bridge.js`). The `/handshake` receiver they report on is `python_vm_api/handshake_server.py` in ChartUI.

Care departments (皮膚科 / 精神科): `care-derma-guide` and `care-psych-guide`, general information only, nothing stored, with a keyword safety router (`care_safety.py`), the transcribed image reading (`derma_reference.json`) and the limits: `docs/care_departments.md`. The wording needs review by clinicians before real use.

Provenance gate for persona material (`provenance_record.py`: unknown origin is quarantined) and the "Fabrica for personas" concept: `docs/persona_research_fabrica.md`.

Fairy travelogue play (fictional characters), the console GUI (`gui/`, run with `python -m http.server`) and the model classes for luna-6 (`llm_taxonomy.json`): `docs/travelogue_play_and_console.md`.

Map of the folder (what is where, what is generated): `INDEX.md`. The 200-click deck plan and its storyboard: `deck/`.
