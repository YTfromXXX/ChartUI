# meshMeta handoff prompt (paste into the next engineer's Claude session)

You are taking over a QPU launch for target backend **ibm_kingston**. Secrets are managed by the
`meshmeta/` toolkit: scripts and env files are stored **age-encrypted** and only decrypted at run time.

Rules
1. Never print, log, commit, or paste the IBM token, CRN, or any `AGE-SECRET-KEY-` line.
2. Only `*.age` files in `meshmeta/secrets/` and `recipients.txt` (public) belong in git.
3. Run order:
   - `meshmeta/bin/mm-check`                      # pre-flight, must be all `ok`
   - `meshmeta/bin/mm-keygen`                     # once per engineer; send me only the PUBLIC recipient
   - `cp meshmeta/examples/qpu.env.example qpu.env`, edit, `meshmeta/bin/mm-encrypt qpu.env`, `shred -u qpu.env`
   - `meshmeta/bin/mm-encrypt meshmeta/examples/run_qpu.sh.example meshmeta/secrets/run_qpu.sh.age`
   - `meshmeta/bin/mm-run --env meshmeta/secrets/qpu.env.age -- meshmeta/bin/mm-run meshmeta/secrets/run_qpu.sh.age`
4. Before submitting, confirm in the IBM Quantum dashboard that the instance has `ibm_kingston` access and
   remaining usage budget (the dashboard in the earlier screenshot showed only ibm_fez / ibm_marrakesh jobs, ~0.03 RUs each).
5. Start with a 2-qubit Bell circuit, 1024 shots; report job id and counts. Escalate only after that succeeds.
6. If a teammate needs access, add their public age recipient and re-encrypt; never share a private identity.

Definition of done: job id returned, no plaintext secret on disk (`mm-check` still green), changes limited to `*.age` + docs.
