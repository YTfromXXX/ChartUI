# meshMeta × gambling theory: MR territory game loop

Not a reflex game: the core decision is **how much risk to take**. Numbers below come from `sim.py`
(run `python3 meshmeta/game/sim.py`; tests in `meshmeta/tests/test_game_sim.py`).

| Element | In-game mechanic | Theory / retention role |
|---|---|---|
| Clock-over bet | Keeping an object in sync longer raises the score multiplier exponentially, m(t)=e^{rt}. Past the sync limit (0.5 min buffer) the mesh array bursts and the round scores 0. | Chicken race + expected value. With safe window W=60 s, r=0.06/s: EV-optimal stop ≈ W + 30 − 1/r ≈ **73 s** (EV ≈ 4525 vs 3660 at W, 1309 at W+28). Closed form: stop at W + buffer − 1/r; if r·buffer ≤ 1, never take the risk. |
| +ABCD / −ABCD flip | vs. an opponent's mesh: **+ABCD** banks points safely; **−ABCD** is a low-probability reversal that captures their region into yours. | Asymmetric payoff. Defaults: safe p=0.90 (+10/−10), reverse p=0.12 (+90/−5). Reverse EV (6.4, 80 % of safe) < safe EV (8.0), yet prospect-theory utility is higher (4.3 vs 2.2) because small probabilities are overweighted: that is the "fun" pull. Kelly stake for reverse ≈ **7.1 %** of bankroll — use it as the suggested/max bet and the bot's policy. |
| Flash streak | Launching the MR space daily at the same place / NFC tag "ferments" past data. | Sunk cost → asset. Base multiplier 1 + 0.5·ln(1+days), capped at ×3 (day 1: 1.35, day 7: 2.04, day 30: 2.72). Unlocks richer shader assets. |

## Design guardrails
- Score and territory only. No real-money stakes or purchasable bursts-retries; the odds are visible to the player.
- Hidden burst point must be fair: uniform over the buffer, server-authoritative timestamps (client clock is not trusted).
- Streak should forgive: one "freeze" per week, and the cap stops runaway leaders. Loss-aversion (λ≈2.25) means resets feel worse than gains feel good, so don't punish a missed day with a full reset.
- Tune with `sim.py`: raise/lower `r`, buffer, reverse `p` and payoff; keep EV(reverse) ≤ EV(safe) so the house of the game stays balanced.

## Where meshMeta plugs in
Round results, streak state and territory deeds are written as signed records; secrets (QPU tokens, backend config such as
`ibm_kingston`) stay in `secrets/*.age` and are decrypted only at run time (`bin/mm-run`). A QPU job may supply the random
burst point / flip outcome; log the job id with the round so it is auditable.

## Tuning the −ABCD flip
`sim.tune_reverse()` lists every (p, gain, loss) that keeps: EV(reverse) at 60–95 % of EV(safe), prospect-theory utility above
safe, Kelly stake 3–10 %, hit rate ≥ 10 %. Picked **p=0.12, +90 / −5**: win about every 8 flips, 18× payoff-to-loss, EV at 80 % of safe,
Kelly 7.1 %. Chance of a 20-flip drought is 7.8 % (p=0.10 would be 12 %), so the pull stays visible without making flips a coin-toss.
Trade-off: higher p / lower gain = steadier but flatter; lower p / higher gain = jackpot feel but longer droughts and a bigger swing for the defender.
