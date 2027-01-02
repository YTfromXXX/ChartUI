# BcrnStore

A small Swift package that stores AWS shot-result files on the device **write-once**, with a SHA-356 container (and SHA-256 where CryptoKit exists) recorded next to each file, checks results against the schedule (`play/b_schedule.json`), and verifies the holder's Ed25519 signature (`signed-file/1`, made by `deck/sign_measured_file.py`).

- No network, no keys, no third-party packages. It never signs: the private key stays with the holder.
- `SHA-(n)`, `SHA-350` and `SHA-356` are project-only names, not standards and not a security claim. Use the signature, not the container, to vouch for content.
- Tests: `swift test` (11 tests; run on Linux with Swift 6.0.3 in this session, all passing; values match Python's hashlib and `python_vm_api/bcrn_file.py`).
- **Not compiled here**: the CryptoKit branch of `SignedFile.swift` (Apple platforms only). Run `swift test` once on the Mac; its test for that branch expects a "changed file" failure.
- Usage sketch: `let store = ResultStore(directory: appSupportURL.appendingPathComponent("bcrn"))`; `try store.saveResults(name: "run1.json", results: r, schedule: s)`; `try store.load(name: "run1.json")` throws `.tampered` if the file changed.
- Single writer at a time: write-once is enforced by checking before writing.
