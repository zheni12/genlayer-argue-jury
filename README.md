# ArgueJury — an Internet Court jury for argue.fun debate outcomes

A GenLayer Intelligent Contract that judges claims about the outcome of
debates on [argue.fun](https://www.argue.fun), built for the
**Internet Court: Partner Demo Lab** mission (GenLayer Builders Working
Group) and submitted as a **Projects** contribution (v1) and a
**Milestones** contribution (v2, this file).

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

## v2 "AppealsCourt" — what is NEW (Milestone, type 47)

v1 judged each claim once and forgot it: counters only, no per-record
trail, no way to challenge a verdict — a wrong verdict stayed wrong
forever. v2 adds a **two-stage appeal layer** on top of the same
adjudication primitive:

1. **On-chain record trail.** Every record is stored in a TreeMap
   (`records`, id → `"verdict,appeals,final"`) so a verdict can be
   addressed and challenged after the fact. v1 kept no per-record
   state at all.
2. **`appeal(record_id, claim, evidence_url, grounds)`** — anyone can
   appeal any record. An appeals jury re-reads the debate page, the
   original claim, the verdict under appeal, and the appellant's
   grounds, then rules with exactly one word: `UPHOLD` (verdict
   stands), `OVERTURN_SUPPORTED`, or `OVERTURN_REFUTED`. One word
   carries the fresh verdict when the original was INCONCLUSIVE.
   Consensus is `strict_eq` on the appeal word — the same primitive as
   v1. A failed appeal changes nothing; an overturn flips only the
   FINAL verdict. The ORIGINAL verdict is never rewritten.
3. **New views:** `get_record(id)` (`"verdict,appeals,final"`),
   `get_final_verdict(id)`, `get_appeal_count(id)`,
   `get_overturned_count()`.
4. **Public read-only dashboard** (`index.html` + `app.js`): live
   verdict, counters, overturned count, full record history. v1 was
   CLI-only.

How AppealsCourt differs from PanelJury (MemoryJury W2, a different
project): PanelJury is a PARALLEL panel — 3 roles vote at once inside
ONE call and the majority wins. AppealsCourt is SEQUENTIAL review with
a DIFFERENT evidential question ("was the first verdict right?") asked
in a LATER transaction, by a jury that sees the first verdict and the
appellant's grounds. A panel reduces single-call variance; an appeal
corrects a verdict after new scrutiny (including corrected evidence).

Full design, delta table and deploy notes: `DESIGN-v2.md`.

## Live deployment (Studionet, chain 61999)

### v2 AppealsCourt (this milestone)

| Item | Value |
|---|---|
| Contract | `0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a` |
| Deploy tx | `0x95fb725fd8e742328bfb911e98d555c8fc4a8559a299bf8c4878b27c0de37621` (SUCCESS, 53,5s) |
| Adjudicate tx (record 2) | `0x810232fd02ba9c98ebc84639b571a292ae98b4c5d27b3da758c870a243031372` (SUCCESS, 58,0s) |
| Appeal tx (record 2, UPHOLD) | `0x761017834991d538dfae548bf3f9c4a258327b157f8fa32c9042c38309d3a0ec` (SUCCESS, 34,3s) |
| Adjudicate tx (record 3) | `0xc8ce64212ee2223f4d2d05a7f650eb535c89e79fd6de9e02edab589430015c11` (SUCCESS, 61,4s) |
| Appeal tx (record 3, OVERTURN) | `0x3fab404a2e42e654d9692000edbde28c4a797445f6720ad882cb5605271801d6` (SUCCESS, 34,7s) |
| Explorer | https://explorer-studio.genlayer.com/address/0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a |
| Studio | https://studio.genlayer.com/?import-contract=0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a |
| Deployer (W1 "pulu") | `0x0F3BFB89038900ad0d94EAa5085664A5D0cB90fA` |

### Steward fix (Dec 4 2026) — verdict binding (submission 303ff828 ACTION NEEDED)

Steward Joaquin (reviewed Dec 4 2026): "Please bind each stored verdict
to its original claim and evidence source, and make appeal verify that
binding before changing the final verdict. Provide a pinned commit or
comparison and a test showing that an appeal using a different claim or
page cannot alter the record." Deadline: respond by Dec 18, 2026.

- **The gap:** the Nov 30 contract stored only `"verdict,appeals,final"`
  per record — no claim, no evidence URL — so `appeal()` accepted any
  claim/page and the jury re-judged that. Record #3 proved it:
  adjudicated on the wrong page (REFUTED), overturned on appeal with
  the right page.
- **The fix (this commit):** two new TreeMaps, `record_claims` /
  `record_evidence`, written at adjudication time (including the
  constructor's record #1). `appeal()` verifies the appeal repeats the
  stored claim + evidence URL exactly BEFORE calling the jury and raises
  `UserError` otherwise — the tx reverts, final verdict and
  `overturned_count` untouched. New views `get_record_claim(id)` /
  `get_record_evidence(id)`. Nothing else changed.
- **Fixed deployment (Studionet):**
  `0xB9d09910d07755fcD8e235d9684cca383D74EbA8` — deploy tx
  `0xe1ad4a9aaade712d0167c973c1583e0d6aa9fbcecff6a1630777c3b9ba52c5ee`
  (SUCCESS, ~32s), receipt `v2-appeals-binding-fix.receipt.json`.
  Explorer:
  https://explorer-studio.genlayer.com/address/0xB9d09910d07755fcD8e235d9684cca383D74EbA8
- **Test** (`test-appeal-binding.mjs`, full output
  `test-appeal-binding-2026-12-04.log`): **ALL CHECKS PASSED** on the
  fixed deployment — (1) binding stored for record #1 + fresh record #2
  (SUPPORTED); (2) appeal with a DIFFERENT claim REJECTED (tx
  `0x8838e310d686e596f44823a3e12b86d04194c7d6c65ef2dce1523722655770e7`,
  GenVM ERROR), record unchanged (`1,0,1`, final SUPPORTED, appeals 0,
  overturned 0); (3) appeal with a DIFFERENT page REJECTED (tx
  `0xcbc8006b43886c698935b00ef8b56be0dc20643dcabc9a4907f8fe93dc5282c9`,
  GenVM ERROR), record unchanged; (4) appeal with the SAME claim + page
  SUCCEEDED (tx
  `0xb5e8eeb9ea9ba5766d394e394adecee7e3a9bf95e47d880a6f1b0f6d1269a0f1`),
  appeals 0 → 1. Adjudicate #2 tx
  `0x6b668a583176d4e918b5a0f0f8eff3d741c48bf929940aa3c93972b55e77b6f4`.
- The Nov 30 contract + its records stay live as the submitted history;
  the resubmit points at this fixed deployment. The Nov 30 demo video
  documents the original milestone demo; the fix evidence is this commit
  + the test above.

### Verified live verdicts (v2)

Debate baru (bukan ZachXBT): "DAOs should protect a proposal
withdrawal window before opening binding votes."
`https://www.argue.fun/debate/0x22F5B02BFC1D54D8DB5F68FeC9eDab3E03416241`
(finalized 29 Nov 2026, winning_side 2 = "Open binding votes
immediately"; API publik argue.fun, `GET /api/debates`).

| # | What happened | Verdict | Tx |
|---|---|---|---|
| 1 | Constructor judges the default record (ZachXBT "Yes" side won — same as v1, trace preserved) | **SUPPORTED (1)** | deploy tx above |
| 2 | Adjudicate: DAO debate was won by the "Open binding votes immediately" side | **SUPPORTED (1)** | `0x810232fd02ba9c98ebc84639b571a292ae98b4c5d27b3da758c870a243031372` |
| 2 | Appeal (grounds: side 1's pool was 10,000 vs side 2's 700 — re-check which side the page declares winner) | **UPHOLD** — final stays SUPPORTED | `0x761017834991d538dfae548bf3f9c4a258327b157f8fa32c9042c38309d3a0ec` |
| 3 | Adjudicate (STAGED, disclosed): same DAO claim, but the WRONG evidence page (the ZachXBT debate) | **REFUTED (2)** — correct: that page says nothing about DAO withdrawal windows | `0xc8ce64212ee2223f4d2d05a7f650eb535c89e79fd6de9e02edab589430015c11` |
| 3 | Appeal (grounds: wrong page cited; re-judge against the correct page) | **OVERTURN_SUPPORTED** — final SUPPORTED, original REFUTED kept on record | `0x3fab404a2e42e654d9692000edbde28c4a797445f6720ad882cb5605271801d6` |

State after the appeals: `get_record_count() = 3`,
`get_supported_count() = 2`, `get_refuted_count() = 1`,
`get_last_verdict() = 1` (SUPPORTED), `is_supported() = true`,
`get_overturned_count() = 1`,
`get_record("1") = "1,0,1"`, `get_record("2") = "1,1,1"`,
`get_record("3") = "2,1,1"` (format `"verdict,appeals,final"`).
The UPHOLD and the OVERTURN are both honest jury outcomes: the
pool-imbalance objection did not survive re-reading the page, and the
wrong-page verdict was corrected once the right page was supplied.
No verdict was manufactured — the staged input (record 3's wrong
evidence URL) is disclosed here, in the video, and in the submission
packet, exactly like v1's staged false-claim demo.

### v1 (accepted, submission b507e45f — frozen)

| Item | Value |
|---|---|
| Contract | `0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D` |
| Deploy tx | `0xf3539ab6b0848bfbe4ac5016d4aed2f9e32912c9daa10eca453af97e70bba563` (SUCCESS) |
| Adjudicate tx | `0xe7d61c972608b235d04f47703a0250d48dc05404cda098289cac3fd2d16e3d88` (SUCCESS) |
| Explorer | https://explorer-studio.genlayer.com/address/0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D |
| Studio | https://studio.genlayer.com/?import-contract=0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D |
| Deployer (W1 "pulu") | `0x0F3BFB89038900ad0d94EAa5085664A5D0cB90fA` |

Both v1 records use the same evidence page:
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

## The contract — `argue_jury_v2.py` (v2), `argue_jury.py` (v1)

GenLayer v0.4.0 API (`gl.contract.Contract`, `gl.nondet.web.render`,
`gl.nondet.exec_prompt`, `gl.eq_principle.strict_eq`,
`from genlayer.storage import TreeMap`). Storage holds `gl.bigint`
scalars + one TreeMap; claim text, evidence URLs and grounds travel as
transaction calldata, so they stay visible on the explorer.

- `__init__()` — judges the default record (the "Yes" side won) at deploy.
- `adjudicate(claim: str, evidence_url: str)` — judges any new claim about
  a debate's outcome; stores `"verdict,0,verdict"` in the trail.
- `appeal(record_id: str, claim: str, evidence_url: str, grounds: str)` —
  appeals jury rules UPHOLD / OVERTURN_SUPPORTED / OVERTURN_REFUTED
  (strict_eq on the appeal word); overturn flips only the final
  verdict; raises `gl.vm.UserError` for an unknown record id.
- `get_last_verdict() -> int` — 0 PENDING, 1 SUPPORTED, 2 REFUTED,
  3 INCONCLUSIVE. In v2 it is the final verdict of the most recently
  judged/appealed record.
- `get_record_count()`, `get_supported_count()`, `get_refuted_count()`,
  `is_supported() -> bool` — supported/refuted count ORIGINAL
  adjudication verdicts (v1 semantics).
- `get_record(record_id: str) -> str` — `"verdict,appeals,final"`
  ("" for an unknown id).
- `get_final_verdict(record_id: str) -> int`,
  `get_appeal_count(record_id: str) -> int` (0 for an unknown id),
  `get_overturned_count() -> int` — records whose final verdict
  currently differs from their original verdict.

Design notes: the jury prompt forces exactly one verdict word; the
evidence page is rendered with an 8-second wait after load (see
Limitations) and truncated to 15,000 chars to keep the prompt small; a
verdict the jury cannot parse defaults to INCONCLUSIVE (3), never to a
false positive; an appeal the jury cannot parse defaults to UPHOLD,
never to a false overturn. Consensus is `strict_eq` on the verdict
code (adjudication) and on the appeal word code (appeal).

## Reproduce it — `cli.mjs`

```bash
npm install
node cli.mjs verdict                                   # read live state (no key)
node cli.mjs record                                    # record trail (no key)
node cli.mjs record 3                                  # one record: original / appeals / final
node cli.mjs adjudicate "Your claim here" "https://evidence-url" --key /path/to/key
node cli.mjs appeal 2 "Your claim here" "https://evidence-url" "Your grounds here" --key /path/to/key
node cli.mjs demo --key /path/to/key                   # re-runs the false-claim demo (record 2 of v1)
node test-appeal-binding.mjs --contract <address> --key /path/to/key  # steward-fix binding test (positive + 2 negative appeals)
```

`--contract <address>` points the CLI at your own deployment (or the v1
contract above — appeal views report as unavailable there) instead of
the v2 contract. Deploys are gasless on Studionet (the fee is
covered by the Studio fee policy — see `deploy-appeals.mjs`). Every
write saves its receipt JSON next to the CLI
(`<function>-<tx-prefix>.receipt.json`).

## Demo video

`argue-jury-v2-demo.mp4` — shows the problem (v1 verdicts are final),
the appeal flow, both live appeal outcomes (UPHOLD on record 2,
OVERTURN on record 3) with their transaction hashes, and the reproduce
commands. All three logos appear on the title and closing cards:
Internet Court, GenLayer, argue.fun (official logos). The video was
composed from the real on-chain results above (frames rendered by
`render_frames_v2.py`, assembled with ffmpeg). All numbers in the video
are real on-chain results.

## Dashboard

`index.html` + `app.js` — static read-only dashboard (no build step,
no keys). Open `index.html` in a browser (or serve the folder); it
loads live v2 state via genlayer-js from the CDN. `?contract=0x…`
points it at another deployment; the "Load v1 contract" button shows
live v1 state (appeal columns report as unavailable).

## Files

| File | What it is |
|---|---|
| `argue_jury_v2.py` | The Intelligent Contract v2 "AppealsCourt" (the live v2 deployment) |
| `argue_jury.py` | The Intelligent Contract v1 (frozen, accepted reference) |
| `test-appeal-binding.mjs` | Binding test (steward fix, Dec 4 2026): stored binding + positive appeal + 2 negative appeals, live on Studionet |
| `test-appeal-binding-2026-12-04.log` | Full test output (ALL CHECKS PASSED) |
| `v2-appeals-binding-fix.receipt.json` | Deploy receipt for the fixed contract (0xB9d09910d07755fcD8e235d9684cca383D74EbA8) |
| `cli.mjs` | Reproducible CLI (verdict / record / adjudicate / appeal / demo) |
| `deploy-appeals.mjs` | Deploy script for v2 (genlayer-js, Studionet) |
| `deploy-jury.mjs` | Deploy script for v1 (kept for reference) |
| `call-jury.mjs`, `adjudicate-jury.mjs` | Low-level deploy/verify helpers (v1) |
| `index.html`, `app.js` | Public read-only dashboard (v2) |
| `argue-jury-v2-demo.mp4` | Demo video (v2) |
| `render_frames_v2.py`, `encode_video_v2.py` | Video frame renderer + ffmpeg encoder (v2) |
| `render_frames.py`, `argue-jury-demo.mp4` | Video renderer + demo video (v1) |
| `DESIGN-v2.md` | v2 design, delta vs v1, deploy notes |
| `v2-appeals.receipt.json` | Full v2 deploy receipt |
| `package.json` | `genlayer-js` + `viem` (v2.0.0) |

## Limitations (honest)

- **The jury verifies claims about a debate's outcome, not real-world
  facts.** argue.fun verdicts reward argument quality, not factual
  truth. This contract judges whether the debate's public record says a
  given side won — it does not re-litigate what actually happened in the
  real world. This distinction is not theoretical: v1 and v2 of the v1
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
  evidence*, not ground truth. An appeal cannot fix a lying page —
  only a wrong reading of an honest page, or a wrong page cited.
- **The appeals jury is one one-word judge, not a panel.** It
  diversifies the QUESTION (was the first verdict right?), not the
  juror count. A second appeal judges the CURRENT final verdict, so
  appeals chain coherently — but a determined appellant can keep
  appealing, and each appeal costs a full adjudication.
- **One-word consensus is strict.** If validators disagree on the verdict
  word (or the appeal word), the transaction reverts (via `strict_eq`)
  and must be retried — the same boundary-revert trade-off as any
  consensus-on-AI-output design.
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
