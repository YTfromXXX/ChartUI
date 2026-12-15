# meshMeta

Encrypt `.sh` and config files with [age](https://age-encryption.org); decrypt only at run time.

Threat model: protects secrets at rest in git/disk. Anyone with a recipient's private identity can decrypt;
a running process's environment is visible to the same user/root. UTF-7 or base64 are encodings, not encryption — don't use them.

Flow: `mm-keygen` → `mm-encrypt` → `mm-run`. Pre-flight: `mm-check`.
Multi-engineer: append each person's public key to `secrets/recipients.txt`, re-encrypt files.
gpg alternative: `gpg -e -r <id> file` / `gpg -d file | bash`.
See `HANDOFF_PROMPT.md` for the prompt to give the next engineer.
