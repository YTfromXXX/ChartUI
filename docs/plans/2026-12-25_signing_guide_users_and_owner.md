# Double signature (Sig2): what each person does, and what the two-account owner does (2026-12-25)

An Ed25519 key proves only that the holder of that key vouched for these exact bytes. It does not prove who the holder is. Nothing below uses an email address or an API key as a signing key.

## A. Any user (Codespace or own machine)
1. Make your key; the private file stays in `keys/` (git-ignored, mode 0600). The command prints only the PUBLIC key and its id.
```bash
mkdir -p keys && python tools/whitepaper_cli.py keygen --out keys/mykey.sigkey
```
2. Sign the bundle with a **pseudonymous** label. The label is written into the public bundle: never an email address, never a name you want private.
```bash
python tools/whitepaper_cli.py sign --bundle docs/papers/genesis_mesh_whitepaper_draft.bundle.json --key keys/mykey.sigkey --label userA_free_tier
```
3. Check it. `verify` exits 0 only with two distinct valid signers.
```bash
python tools/whitepaper_cli.py verify --bundle docs/papers/genesis_mesh_whitepaper_draft.bundle.json
```
4. Share only the public key and the `verify` output. The text of the bundle must not change between the first and second signature.

## B. Using a free-tier API key (optional, separate from signing)
- Create the key in your own provider account. Never paste it into chat, a file, a commit or an issue.
- Codespaces: store it as the secret `PAID_CHAIR_API_KEY`. In the page: type it into the free-tier field; it stays in memory until you reload.
- If the key's quota runs out, the chair switches to luna-6; nothing breaks.

## C. Owner who manages both accounts (SUPERGENESIS-xlv and YTfromXXX)
1. Both accounts hold their own repositories; do not copy a private key between them. Make Key_A in the one environment and Key_B in the other (for example one in the Codespace, one on your Mac).
2. Sign in this order, on a bundle that is committed first: sign with Key_A, push, pull in the other environment, sign with Key_B. Any edit between the two signatures voids the first one.
3. Label them honestly: `owner_keyA_same_person` and `owner_keyB_same_person`. The bundle then reads as two keys held by one person; it does not claim two independent parties. For an independent second signer, a different person makes Key_B.
4. Gmail addresses stay in your account settings. They are not put in labels, commits or files.
5. After `verify` exits 0: the Sig2 badge reads DUAL_SIGNED, channel 17 opens, and the `signerKeyIds` field shows both key ids.

## D. Moving files to COMMUNICATE / Sig2
Follow `docs/plans/2026-12-25_repo_transfer_checklist.md`. The Python dependencies are in `requirements-ci.txt` (the old `requirements.txt` lists MetaTrader5, which does not install on Linux; an earlier version of the setup script used it and would have failed in a Codespace).
