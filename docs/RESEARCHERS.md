# ChartUI for researchers and educators

Everything here runs on your machine. Nothing is uploaded. Data in the demos is toy data (seeded), not market data, not a signal, not advice.

## Getting the commands

The package is **not published to npm yet**, so `npm install chartui` does not work today. From a clone of this repository:

```bash
npm install
node bin/chartui.mjs help
```

Once the package is published, the same commands will be available as `npx chartui <command>`. (`package.json` already declares the `chartui` bin.)

## Commands

| Command | What it does |
|---|---|
| `chartui mesh <kind> --out file.stl` | Writes an exact, closed knot tube as binary STL. Kinds: `trefoil`, `figure_eight`, `torus_knot`. Options: `--samples` (16..4096), `--sides` (3..128), `--radius` (0..1), `--turns`. Prints triangle count, volume, the tube's **self-clearance** and whether it **passes through itself** (`selfIntersects`), plus `maxSafeRadius`. |
| `chartui equal '<A>' '<B>' --rule <name>` | Asks whether two shapes are "equal" under a **named** rule. Exit code 0 equal, 1 not equal, 2 error. |
| `chartui slots` | Prints the slot policy: the first slot of each kind is free, later ones are paid. |
| `chartui verify-log <file.jsonl> [--head <hex>]` | Audits a digest log's hash chain. `--head` also catches entries cut off the end. |

The STL feeds the repo's own tool: `mesh_meta.py` builds a signed **`.meshmeta`** from it (the existing STL-pointer format; `meshmeta_v2.py` adds the Merkle tree).

### Shapes and the "equality" rules

A point can "be" a triangle or a car only under a definition. ChartUI never decides that silently: you name the rule and the answer says which rule decided.

| Rule | Meaning |
|---|---|
| `strict` | Same kind and same coordinates. |
| `degenerate` | A point equals a triangle only if all three vertices collapsed onto it. |
| `location` | Two shapes are equal if their centres coincide. |
| `anchor` | Two shapes are equal if their reference points coincide (a car's reference point is on the ground under it). |

```bash
node bin/chartui.mjs equal '{"kind":"point","at":[0,0,0]}' '{"kind":"car","anchor":[0,0,0],"size":[4,2,1.5]}' --rule anchor    # equal
node bin/chartui.mjs equal '{"kind":"point","at":[0,0,0]}' '{"kind":"car","anchor":[0,0,0],"size":[4,2,1.5]}' --rule location  # not equal: the car's centre is half its height up
```

From code, `lib/chartuiGeometry.mjs` exports `defineRule(name, fn)` so you can register your own definition (new, lowercase, 2-32 characters; built-in names cannot be replaced).

## The glass-tube viewer

In the Animal chart, the **Glass Tube** button opens the studio (English UI):

- **Golden relay** (1 : 1.618): a phone-shaped frame with golden guide lines, and a local preview of the canvas stream. **No phone link is built**; nothing is sent to a phone or a server.
- **Yamato flip-book** (1 : 1.414): records 12 frames into a contact sheet and lets you download it as a PNG. The file is saved only when you press Download.

Status: type-checked, and the layout maths is checked (page ratio, tiles inside the page and not overlapping, crops never stretch). **The 3D rendering itself has not been seen on a GPU browser yet.**

## Security design in one page (for reviewers)

- Players keep their own API keys. The operator sells and verifies signed **slots** bound to a non-secret **key handle**; it never holds a player's real key.
- First slot of each kind (indicator, benchmark) is free; the second and later are paid. `gemini-flash` is aimed at gamers and benchmark users, `sonnet-score-api` at education and research. This is a stated intent, not a verified identity check.
- Anything that leaves the machine is chosen field by field, previewed (dry run), approved by two steps (signed ticket + key proof) and logged by digest only. Two APIs can run in parallel: both are fully checked before either sends, each has its own proof and payload, and a failing arm cannot stop or leak into the other.
- Crypto choices (measured on one development machine, microseconds per operation; compare, do not quote): HMAC-SHA-256 rolling code 2.0, rolling-code check (3 ticks) 5.7, key handle 4.5, Ed25519 sign 31, Ed25519 verify 90, AES-256-GCM seal of 2 KB 0.6, ChaCha20-Poly1305 2 KB 1.9. Per-tick work uses HMAC (a few microseconds); the heavier Ed25519 runs only at approval boundaries. Run `python kaggle/lego_circuit/bench_crypto.py` on your hardware.
- All cryptography is classical (Ed25519, AES-GCM, HMAC). It is **not** claimed to be quantum-secure. This is a prototype; get an independent review before relying on it.
