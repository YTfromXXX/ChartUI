# key_check — the doorman

Runs as a private Kaggle script. For each secret you attached (Add-ons, Secrets) it reports **whether it is present and whether the service answers**.
It never prints a key, and a placeholder value is reported as a placeholder without any call.

- Secrets it can read are listed at the top of `key_check.py`.
- The Candy Flash key is a placeholder for now: that lane runs on synthetic data.
- Never use a personal refresh token or an account password here.
