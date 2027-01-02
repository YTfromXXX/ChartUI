#!/usr/bin/env python3
"""Plan for 4 January: get reading B ready, and hand a checked search dataset to the iOS app through the owner's own Cloudflare domains, Apollo server and Google Cloud project.
Checklists and arithmetic only. Claude has no access to Google Cloud, Cloudflare, Apollo, AWS or Apple and has run nothing there. Facts about those services are reported from memory or the owner's message and are NOT verified: check each on its own console page.
  python deck/b_gcp_plan.py   # writes play/b_gcp_plan.json"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def build():
    sch = json.loads((ROOT / "play/b_schedule.json").read_text(encoding="utf-8"))
    ds = json.loads((ROOT / "play/search_dataset_sample.json").read_text(encoding="utf-8"))
    return {
        "format": "b-gcp-plan/1", "isProvisional": True,
        "note": "Checklists and arithmetic only. Claude has no access to Google Cloud, Cloudflare, Apollo, AWS or Apple and has run nothing there. Service facts are unverified: check each on its own console page. Not advice.",
        "owner_request_as_told": "prepare B by 4 January for the 'Market Sphere 22-screen' case A, using the Cloudflare domains cure-api.com and sig2.online, the Apollo graph server and the Google Cloud project sonnet-browser (300 USD credit); hand an Android-APK-based dataset that combines Google app-store search and Google AI search to the iOS group in the Python environment; AWS shot check by tomorrow night JST",
        "readings": {"B": "100 shots split over 22 independent 12-qubit tasks on IonQ Forte; %.2f USD (reported rates); suggested --max-usd %.2f" % (sch["estimate_usd"], sch["suggested_max_usd_per_run"]),
                     "market_sphere_22": "read as the 22 tiles only (22 screens = 22 tasks). Nothing here shows, ranks or recommends securities or prices, and the in-game points stay points (R9, P6)"},
        "b_ready_by_4_january": {"schedule": "play/b_schedule.json (22 tasks, shots 5x12 + 4x10, 256 qubits counted)", "result_template": "play/b_results_template.json", "checker": "python deck/b_schedule.py check <file>",
                                 "steps": ["1. (owner) AWS account, spending limit on IonQ Forte, region and availability window checked (see play/jan_plan.json)", "2. (owner) run each card on the local simulator first", "3. (owner) from 15 January: submit the 22 tasks from your own session with --max-usd at the suggested value", "4. fill the counts and elapsed seconds into a copy of the template and run the checker", "5. the holder signs the file; verify with the public key published on the other domain"]},
        "what_was_not_built": [
            {"asked": "a dataset that combines Google Play search results and Google's AI search answers", "why_not": "there is no public API for Play store search results or for AI-overview answers, and collecting them by scraping is against those terms; it is also not built for you to do by a script of mine",
             "instead": "the official routes, with your own key held in Google Secret Manager and never in a repository: the Programmable Search JSON API (web results, quota-limited) and the Gemini API with grounding (answers with sources). Records keep their source URL, short snippets only (search-dataset/1)"},
            {"asked": "ANDROID_APK_File groups handed or distributed to iOS", "why_not": "an APK cannot run on iOS, and gathering other makers' APKs and re-distributing them infringes their rights and the store's terms",
             "instead": "iOS receives DATA (the signed dataset bundle), not programs. An Android build of your OWN app, if you ever want one, goes through the Play Console with your own developer account (owner-only, not started)"}],
        "dataset_handover_to_ios": {
            "format": "search-dataset/1 (deck/search_dataset.py): permitted sources only, https link or none, snippets at most 200 characters, no binary or APK or store-page link, unknown fields refused",
            "sample": {"file": "play/search_dataset_sample.json", "records": ds["manifest"]["count"], "sha256_of_records": ds["manifest"]["sha256_of_records"], "content": "owner-curated sample text written by Claude; no third-party content"},
            "flow": ["1. the owner fills records from permitted sources on the owner's own accounts", "2. python deck/search_dataset.py builds the bundle and its manifest (hash, count, bytes)", "3. the holder signs bundle.json with deck/sign_measured_file.py", "4. the bundle and its .sig.json are put on cure-api.com as static files (Cloudflare caches them)", "5. the holder's PUBLIC key is published on sig2.online, a separate domain, as the other channel", "6. the iOS app downloads the bundle, checks the SHA-256, checks the Ed25519 signature against the public key built into the app, and only then shows it"],
            "python_environment": "the same Python tools run on the owner's machine and in the Python VM folder; the iOS app needs no Python: it only checks a hash and a signature"},
        "google_cloud_project_sonnet_browser": {
            "who": "the owner only (Claude cannot create a project or enter a billing account)",
            "steps": ["1. Create the project named sonnet-browser (the project ID must be globally unique, so Google may add a suffix; the name can stay)", "2. Link your billing account and check what the 300 USD credit covers and until when (reported: a new-customer credit with an expiry; verify on the billing page)", "3. Set a budget with alerts at low amounts before anything else",
                      "4. Enable only the APIs you use (Programmable Search, Vertex AI or Gemini); do not enable a service you do not use", "5. Keep keys in Secret Manager; restrict each key to one API; never put a key in this repository, the app or a chat", "6. Use a service account with the smallest role and no downloaded key file where possible"]},
        "cloudflare_domains": {
            "domains": ["cure-api.com", "sig2.online"], "who": "the owner only (DNS and tokens are yours; no token is ever written here)",
            "suggested_roles": {"cure-api.com": "the API name (the Cure-API front-end page, later the GraphQL endpoint) and the dataset files", "sig2.online": "the holder's PUBLIC key and the signature policy text only; no private key and no data"},
            "steps": ["1. Check both zones are active and DNS only has records you made", "2. Turn on the always-HTTPS redirect and HSTS after testing", "3. Serve the dataset as static files with a short cache time so a new version is picked up", "4. Keep the GraphQL server (python_vm_api) loopback-only for now; exposing it is a separate decision with its own review (rate limits, auth, CORS)"]},
        "apollo_server": {"who": "the owner only", "status": "not verified: this repository runs the schema in-process (python_vm_api/graphql_runtime.py, no port opened). Any Apollo GraphOS setup, its plan and the credit terms are unverified and are not changed here", "bcrn_subgraph": "schema/bcrn_rack.graphql is a read-only subgraph (P1) that can be composed later if you want"},
        "aws_shot_check": {"when": "by midnight tomorrow night, Japan time (as told)", "what_to_bring_back": "the 22 counts and elapsed seconds, or for the first test just the 2 lenia_OS tasks (play/jan_plan.json), in the result template; run the checker first", "who_signs": "the holder; Claude does not"},
        "order": ["2 Jan: this plan, the schedule and the dataset format (done)", "3 Jan night (JST): your AWS shot check", "4 Jan: B ready: account, limits, simulator run, schedule and checker in hand", "by 4 Jan: the sonnet-browser project and budget alert, the public key on sig2.online", "from 15 Jan: reading B on IonQ Forte, if you still want it after seeing the lenia_OS result"],
        "rules": ["R1 simulator first", "R2 spending limit first", "R4 no key, token, account number or address anywhere", "R5 the holder signs; Claude never signs", "R6 no promise of a shot duration", "R7 256 is a task count", "R9 publishing is the owner's decision", "no scraping; official APIs only", "iOS receives data, never programs"],
        "statuses": {"plan": "done", "schedule_and_checker": "done, tested", "dataset_format_and_validator": "done, tested", "gcp_project": "not started, owner only", "cloudflare_records": "not started, owner only", "aws_run": "not started, owner only", "signing": "not started, holder only"}}


def main():
    (ROOT / "play/b_gcp_plan.json").write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote play/b_gcp_plan.json")


if __name__ == "__main__":
    main()
