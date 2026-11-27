# ArgueJury — an Internet Court jury for argue.fun debate outcomes

A GenLayer Intelligent Contract that judges claims about the outcome of
debates on [argue.fun](https://www.argue.fun), built for the
**Internet Court: Partner Demo Lab** mission (GenLayer Builders Working
Group) and submitted as a **Projects** contribution.

**Partner: argue.fun** — a platform where debates are resolved by a
multi-LLM jury via GenLayer. Each debate has a stable public page
(`https://www.argue.fun/debate/<debate-contract-address>`) stating its
factual outcome and its resolution. This contract is the GenLayer jury
for that layer: anyone submits a claim about a debate's outcome (which
side won) plus the debate's public page URL, and a panel of GenLayer
validators renders the page, judges whether it supports the claim, and
records the verdict on-chain.

This is Internet Court's own published live use case, "Resolving debates
on argue.fun" (internetcourt.org/blog/internet-court-use-cases): a panel
of independent AI validators weighs the conflicting arguments and
produces a neutral, auditable ruling.

## Why GenLayer is essential, not decorative

Judging whether evidence supports a claim is subjective — no plain smart
contract can do it. The verdict comes from LLM validators reaching
consensus through the equivalence principle. Exact LLM prose can never
reach consensus, so — like a price band — the verdict is coarse-grained:
one word (`SUPPORTED` / `REFUTED` / `INCONCLUSIVE`) mapped to a small
integer code. Validators must agree on the code, not on the wording.

## Live deployment (Studionet, chain 61999)

| Item | Value |
|---|---|
| Contract | `0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D` |
| Deploy tx | `0xf3539ab6b0848bfbe4ac5016d4aed2f9e32912c9daa10eca453af97e70bba563` (SUCCESS) |
| Adjudicate tx | `0xe7d61c972608b235d04f47703a0250d48dc05404cda098289cac3fd2d16e3d88` (SUCCESS) |
| Explorer | https://explorer-studio.genlayer.com/address/0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D |
| Studio | https://studio.genlayer.com/?import-contract=0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D |
| Deployer (W1 "pulu") | `0x0F3BFB89038900ad0d94EAa5085664A5D0cB90fA` |

### Verified live verdicts

Both records use the same evidence page:
`https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc`
(the debate "Is ZachXBT's upcoming Feb 26 investigation about
Pump.fun?").

| # | Claim | Verdict | Tx |
|---|---|---|---|
| 1 | "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'Yes, it's about Pump.fun' side." | **SUPPORTED (1)** | deploy tx above (constructor judges the default record) |
| 2 | "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'No, it's a different company' side." | **REFUTED (2)** | `0xe7d61c972608b235d04f47703a0250d48dc05404cda098289cac3fd2d16e3d88` (SUCCESS) |

State after record 2: `get_record_count() = 2`,
`get_supported_count() = 1`, `get_refuted_count() = 1`,
`get_last_verdict() = 2` (REFUTED), `is_supported() = false`.

## The contract — `argue_jury.py`

GenLayer v0.4.0 API (`gl.contract.Contract`, `gl.nondet.web.render`,
`gl.nondet.exec_prompt`, `gl.eq_principle.strict_eq`). Storage holds only
`gl.bigint` scalars (verdict codes + counters); claim text and evidence
URLs travel as transaction calldata, so they stay visible on the explorer.

- `__init__()` — judges the default record (the "Yes" side won) at deploy.
- `adjudicate(claim: str, evidence_url: str)` — judges any new claim about
  a debate's outcome.
- `get_last_verdict() -> int` — 0 PENDING, 1 SUPPORTED, 2 REFUTED,
  3 INCONCLUSIVE.
- `get_record_count()`, `get_supported_count()`, `get_refuted_count()`,
  `is_supported() -> bool`.

Design notes: the jury prompt forces exactly one verdict word; the
evidence page is rendered with an 8-second wait after load (see
Limitations) and truncated to 15,000 chars to keep the prompt small; a
verdict the jury cannot parse defaults to INCONCLUSIVE (3), never to a
false positive. Consensus is `strict_eq` on the verdict code.

## Reproduce it — `cli.mjs`

```bash
npm install
node cli.mjs verdict                                   # read live state (no key)
node cli.mjs adjudicate "Your claim here" "https://evidence-url" --key /path/to/key
node cli.mjs demo --key /path/to/key                   # re-runs the false-claim demo (record 2)
```

`--contract <address>` points the CLI at your own deployment instead of
the W1 contract above. Deploys are gasless on Studionet (the fee is
covered by the Studio fee policy — see `deploy-jury.mjs`).

## Demo video

`argue-jury-demo.mp4` — shows the problem, the three-step flow, both live
verdicts with their transaction hashes, and the reproduce commands. All
three logos appear on the title and closing cards: Internet Court,
GenLayer, argue.fun (official logos from internetcourt.org and
genlayer.com). The video was composed from the real on-chain results
above (frames rendered by `render_frames.py`, assembled with ffmpeg).

## Files

| File | What it is |
|---|---|
| `argue_jury.py` | The Intelligent Contract (v3, the live deployment) |
| `cli.mjs` | Reproducible CLI (verdict / adjudicate / demo) |
| `deploy-jury.mjs` | Deploy script (genlayer-js, Studionet) |
| `call-jury.mjs`, `adjudicate-jury.mjs` | Low-level deploy/verify helpers |
| `argue-jury-demo.mp4` | Demo video |
| `render_frames.py` | Video frame renderer (PIL) |
| `argue-jury-v3.receipt.json`, `argue-jury-v3-adjudicate2.receipt.json` | Full deploy/call receipts |
| `package.json` | `genlayer-js` + `viem` |

## Limitations (honest)

- **The jury verifies claims about a debate's outcome, not real-world
  facts.** argue.fun verdicts reward argument quality, not factual
  truth. This contract judges whether the debate's public record says a
  given side won — it does not re-litigate what actually happened in the
  real world. This distinction is not theoretical: v1 and v2 of this
  contract asked factual claims ("the investigation was about Axiom, not
  Pump.fun") and both returned INCONCLUSIVE, because the debate's
  official winning side was "Yes, it's about Pump.fun" while the
  real-world fact was Axiom — the evidence page was genuinely mixed for
  a factual claim (official verdict says YES, one late argument says
  NO/Axiom), and the jury correctly hedged (the v2 vote was 3 agree /
  2 disagree). v1 and v2 are abandoned; v3 judges outcome claims only,
  for which winning *is* the fact.
- **The jury trusts the cited evidence page.** A page that itself states
  a falsehood can mislead the verdict. It judges *support by the cited
  evidence*, not ground truth.
- **One-word consensus is strict.** If validators disagree on the verdict
  word, the transaction reverts (via `strict_eq`) and must be retried —
  the same boundary-revert trade-off as any consensus-on-AI-output
  design.
- **The evidence page is a JS-rendered SPA.** The debate page is a
  Next.js app, so the contract waits 8 seconds after load before reading
  the page and reads only the first 15,000 characters. Without the wait
  the jury would only see the page shell; content beyond the 15,000-char
  window is invisible to it.
- No staking/slashing in this demo: it is the adjudication primitive, not
  a full dispute-resolution layer.
- Studionet only (testnet). No mainnet, no real funds.

## Links

- Internet Court: https://www.internetcourt.org/
- Internet Court use cases (this integration = "Resolving debates on
  argue.fun"): https://www.internetcourt.org/blog/internet-court-use-cases
- argue.fun: https://www.argue.fun/
- GenLayer docs: https://docs.genlayer.com/
- GenLayer portal (W1: pulu, GitHub zheni12): https://portal.genlayer.foundation/
