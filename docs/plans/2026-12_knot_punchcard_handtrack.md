# Knot punch cards, hand tracking and the BTCUSD crossing — first confirmation (draft)

Status: ideas confirmed from the images, one small tested piece (`kaggle/lego_circuit/quipu.py`), the rest is design. No hand-tracking code exists yet.

## 1. What the four images show (idea sources only; nothing is copied)

1. **Knot-rope figure (Japanese, five panels).** (1) two loops tied side by side on a main cord; (2) overhand knots with growing numbers of turns, labelled 1 to 9, with a note that 1 also has a "two-pass" form (the figure-eight idea);
   (3) pendant cords hitched to a main cord; (4) pendant cords with clusters of knots drawn as pink dots (counts per cord); (5) shorter **auxiliary cords** on a main cord.
2. **Knot-writing sheet (from the captions, sources named on the sheet).** Figure 1: the quipu way of writing 1 to 9 (figure-eight for 1, long knots with 2 to 9 turns).
   Figure 2: Okinawan straw counting: (a) grain amounts, each unit (俵, 斗, 升, 合, 勺, 才) a different cord with its own count; (b) a head-count at a meeting, cords named in **iroha order** (イ ロ ハ ニ ホ ヘ ト), a loop marking a road.
   Figure 3: a pawnshop's straw record (counts 1 to 3, the month, a bundle tied up with the same knots).
3. **Knot sequence.** 1 as a figure-eight that tightens into a short knot, then 2 to 9 as long knots with more and more turns; on the right a marker labelled "100/10" that I cannot read with certainty (a place marker?).
4. **Hand alphabet chart.** Line drawings of one-hand letters A to Z and the numbers 1 to 10 (a stock image, so the drawings are not to be reused).

## 2. What these give us

- **Number arrays:** the quipu rule is a positional decimal system. Units place: figure-eight = 1, one long knot with n turns = n (2-9). Tens and above: a cluster of n single knots. Zero is no knot. Implemented and tested in `quipu.py` (round trip for 0-2999 and large values; invalid knots rejected).
- **Alphabet writing:** the iroha cord names are the idea we reuse: a **card** is a set of cords named by letters (A, B, C...), each cord holding one number (`quipu.card`). Letters name *where*, knots say *how much*.
- **Hand input:** the chart suggests 36 symbols: 26 letters plus 1-10. Numbers and letters could name the cord and its knots, so one hand can "write" a card.
  Two letters (J and Z) move; a still frame cannot tell them apart, so they need a motion rule. Whether a camera can read all 36 reliably is **unknown** until tested.

## 3. Proposed mapping to the NEO rack and BTCUSD (design, not built)

| Knot card | Rack / chart |
|---|---|
| Cord A to F | The six chambers (`neo.CHAMBERS`) |
| Number on a cord | The chamber's reading on the permanent Y axis, scaled to an integer (for example (value + 1) x 50, 0 to 100) |
| Main cord | The time axis (one tie-in per bar) |
| Crossing | The moment the close leaves the Bollinger bands (the existing lightning event), or the Z-plane crossing gate of `cure_oracle/punchcard.py` |
| "Cut the bow loop, re-tie each diffused rope" | At a crossing the old card is closed (read out and stored), the loop is drawn cut, and every cord is re-tied with the new bar's values; a new card starts |
| Punch card | The card is also punched into the existing 8-track x 16-step grid (`cure_oracle/punchcard.py`), one punch per knot |

Rules to keep: the card is a *display and logging* format. It does not decide trades, it uses the same permanent Y axis, and it is computed from past bars only.

## 4. Hand-tracking side (plan)

1. Input device: the repository already depends on `@react-three/xr`, which can expose hand joints on a headset or phone. Camera-only tracking would need a separate library; not chosen yet.
2. A recogniser maps joint positions to a symbol and a confidence; below a threshold it outputs nothing. A two-step "confirm" gesture avoids stray symbols.
3. Commands: letter = select cord, digit = tie a knot value on it, a held fist = close the card, a swipe = cut the loop. All to be tested with real users; accessibility alternatives (keyboard, touch) stay available.
4. Safety: no automatic orders from hand input. Hand tracking only edits the card.

## 5. Open questions for you

1. Which "punch card item for the car navigation" do you mean? The closest existing code is `cure_oracle/punchcard.py` (skewered octahedra, 8 x 16 grids) and `cure_oracle/punch_card_os_engine.py` (.hdna cards). `docs/plans/2026-12_sonnet_browser_carnav.md` has no punch-card item; point me to it if it is elsewhere.
2. What does "100/10" on the third image mean to you?
3. Should the card values be per chamber (six cords) or per indicator reading including shapes (more cords)?
4. Which device first: headset hand tracking, phone camera, or a mouse/keyboard stand-in?
