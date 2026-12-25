# Querying the evidence files, and serving a Unity WebGL build to the .next front end (2026-12-26)

The project id is never written into the repository: set `export GCP_PROJECT="<your project id>"` in your shell. Money and keys are your decisions; nothing here is executed for you.

## 1. Which tool for which size
`mass_evidence.json` has 15 rows and `conformance_vectors.json` is one small document. **DuckDB in-process is enough and needs no cloud account.** BigQuery adds a dataset, a load step and a cost for no speed gain at this size; use it when the corpora grow to many thousands of rows or when others query them. There is nothing to "tune" at this size (no partitions or clusters needed).

## 2. DuckDB (tested: these blocks are executed by `tests/backend/test_gcp_unity_doc.py` against the real files)
Total mass per speaker:
```sql duckdb
SELECT r.speaker AS speaker, count(*) AS lines, round(sum(r.mass), 4) AS total_mass
FROM (SELECT unnest(rows) AS r FROM read_json_auto('datasets/teaching_corpus/ledger/mass_evidence.json'))
GROUP BY 1 ORDER BY total_mass DESC, speaker
```
Bigrams that add the most mass:
```sql duckdb
WITH r AS (SELECT unnest(rows) AS r FROM read_json_auto('datasets/teaching_corpus/ledger/mass_evidence.json')),
t AS (SELECT r.speaker AS speaker, unnest(r.top_terms) AS t FROM r)
SELECT t.term AS term, count(*) AS rows_using, round(sum(t.mass_contribution), 4) AS contribution
FROM t GROUP BY 1 ORDER BY contribution DESC, term LIMIT 5
```
The three luna-6 chain lines in the conformance vectors:
```sql duckdb
SELECT e.entry.seq AS seq, e.entry.mode AS mode, e.entry.hash AS hash, length(e.file_line) AS line_chars
FROM (SELECT unnest(luna6_chain.entries) AS e FROM read_json_auto('docs/mobile/conformance_vectors.json')) ORDER BY seq
```
Run: `python -m pip install duckdb` then `python -c "import duckdb; print(duckdb.sql(open('q.sql').read()))"` or the `duckdb` CLI.

## 3. BigQuery (not run here: no Google Cloud credentials in this session)
BigQuery loads newline-delimited JSON, so flatten the rows first:
```bash
python -c "import json; [print(json.dumps(r, ensure_ascii=False)) for r in json.load(open('datasets/teaching_corpus/ledger/mass_evidence.json'))['rows']]" > mass_rows.jsonl
bq --project_id="$GCP_PROJECT" mk --dataset chartui
bq --project_id="$GCP_PROJECT" load --source_format=NEWLINE_DELIMITED_JSON --autodetect chartui.mass_rows mass_rows.jsonl
```
```sql
SELECT speaker, COUNT(*) AS lines, ROUND(SUM(mass), 4) AS total_mass
FROM `chartui.mass_rows` GROUP BY speaker ORDER BY total_mass DESC;

SELECT t.term, COUNT(*) AS rows_using, ROUND(SUM(t.mass_contribution), 4) AS contribution
FROM `chartui.mass_rows`, UNNEST(top_terms) AS t GROUP BY t.term ORDER BY contribution DESC LIMIT 5;
```
Budget alert (an alert only, it does not stop spending; the amount must be in the billing account's currency):
```bash
gcloud billing budgets create --billing-account="<BILLING_ACCOUNT_ID>" --display-name="chartui" --budget-amount=5000JPY \
  --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 --threshold-rule=percent=1.0
```

## 4. Unity WebGL build from Cloud Storage into the .next front end
Files of a build: `Build/<name>.loader.js`, `<name>.framework.js`, `<name>.data`, `<name>.wasm` (the extensions may carry `.gz` or `.br` when compression is on).
- **Simplest and safest**: copy the build into the Next.js app's `public/unity/` and load `/unity/Build/<name>.loader.js`. Same origin, no CORS.
- **From a bucket** (cross-origin): set CORS on the bucket for the front end's origins:
```json
[{"origin": ["http://localhost:3000", "http://127.0.0.1:3000"], "method": ["GET", "HEAD"],
  "responseHeader": ["Content-Type", "Content-Length", "Content-Encoding", "Range"], "maxAgeSeconds": 3600}]
```
```bash
gcloud storage buckets update gs://<your-bucket> --cors-file=cors.json
```
  In a browser Codespace add its forwarded origin `https://<CODESPACE_NAME>-3000.<domain>` to `origin`.
- Content types and encodings must be right or the browser refuses to run the build: `.wasm` as `application/wasm`; `.js` as `application/javascript`; `.data` as `application/octet-stream`; a `.gz` file uploaded under its compressed name needs `Content-Encoding: gzip` (and `br` for brotli) in the object metadata, with the type of the uncompressed file.
- Public or private: a publicly readable bucket serves your build to anyone; for a private build use signed URLs.
- In the page: keep the base URL in a public env var, for example `NEXT_PUBLIC_UNITY_BASE_URL=/unity` (or the bucket URL), and build the four file URLs from it. The scene data the build reads is `datasets/teaching_corpus/unity_webgl_coords.json` (or the same content through the `fikuBeat` query).
- Not verified: none of the bucket steps were run, and no Unity build exists in this repository.
