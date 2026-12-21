# sig2

Email + password + server-issued sub-text authentication that returns a timestamped, HMAC-SHA512-signed
package of sensor coordinates (MAGNET / ACCEL / GYRO / GRAVITY / ATOMIC), with a skull-art receipt.

```python
import sig2
sub = sig2.register("you@example.com", "a long passphrase of your choice")   # sub-text shown once
pkg, receipt = sig2.authenticate_and_sign("you@example.com", "a long passphrase of your choice", sub)
print(receipt)
```
CLI: `sig2 register EMAIL`, `sig2 login EMAIL --out pkg.json`, `sig2 verify pkg.json`.

Notes: the default sensor source is **simulated**; pass `provider=` for real readings. Credentials and the signing key live in
`~/.config/sig2/store.json` (mode 600; override with `SIG2_HOME`). Secrets are stored only as scrypt hashes.
