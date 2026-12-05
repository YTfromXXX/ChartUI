# White papers

One folder per paper: `WP-NN_<slug>/`.

| File | Contents |
|---|---|
| `source.md` | The draft as received. Account names are masked. Do not edit it. |
| `paper.md` | The edited paper. |
| `figures/` | Figures. Each one says which data and which script produced it. |

Rules:
- **Numbers.** Every measured number in a paper comes from a real run whose
  output is kept in `kaggle_runs/<date>_<kernel>/`. Model outputs (simulations,
  ideal-string physics) are allowed only when committed as generated files with
  the command that produced them, and must be labelled as model outputs. Never
  estimate or fill in a number.
- **Secrets.** No keys, IBM CRN or email addresses. Mask account names, as in
  `[アカウントA]`.
- **Quotes from real people.** Give a source for every one. A quote without a
  source is marked `要出典` and is not used as a claim.
- **Metaphors.** The dodgeball, dice and folding-fan images are for teaching
  only. They are not a physical description of quantum computation, and the
  paper must not present them as one.

## Index

| ID | Title (provisional) | Status | Kaggle output |
|---|---|---|---|
| WP-01 | 量子経済ドッジボール ── 家庭科モデルによる古典回路→重ね合わせの授業設計 | Source received | not yet (see below) |
| WP-02 | ハープとピッキングハーモニクスで読む量子暗号 ── 比喩の設計と、その限界 | Draft (`paper.md`) | none: model outputs only (`numbers.json`, `python -m ppc_sdk harmonics numbers`) |

## Kaggle outputs (`kaggle_runs/`)
- `chartui/ple-key-check` v1 (2026-12-04 06:53 UTC): no secrets attached,
  both checks skipped. That run is not kept here, because it measured nothing.
