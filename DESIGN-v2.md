# ArgueJury v2 "AppealsCourt" — design + delta vs accepted v1

Milestone (type 47) on ArgueJury W1, submission `b507e45f`
(type 41 Projects, ACCEPTED 29 Nov 2026, portal shows the v1 contract
`0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D`).

## Accepted v1 — what it is (frozen, do not touch)

- Contract (Studionet 61999): `0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D`
- One LLM call + `gl.eq_principle.strict_eq` per adjudication; claims
  judge a debate's OUTCOME (which side won), not the real-world fact.
- Live state (verified 30 Nov): 2 records judged (1 SUPPORTED, 1 REFUTED)
  on the ZachXBT / Pump.fun debate.
- Admitted limitation (README): a verdict is final the moment it lands.
  There is no per-record trail (counters only) and no way to challenge
  a verdict — a wrong verdict stays wrong forever.
- Repo: https://github.com/zheni12/genlayer-argue-jury (main)
- CLI-only interface (no web frontend).

## v2 delta — what is NEW (this milestone)

### 1. On-chain record trail (prerequisite for appeals, real state)

- `records: TreeMap[str, str]` — every adjudication stored as
  `"verdict,appeals,final"` under its record id (original verdict code,
  appeal count, current final verdict code). Readable via
  `get_record(record_id)`; `.get(key, "")` pattern (documented TreeMap
  pattern, same as MemoryJury v2) so an unknown id returns `""`
  instead of a KeyError view failure.
- v1 kept no per-record state at all — this alone makes every verdict
  addressable after the fact.

### 2. AppealsCourt: a two-stage appeal layer (major contract functionality)

- NEW: `appeal(record_id, claim, evidence_url, grounds)` — anyone can
  appeal any record. The appeals jury re-reads the debate page, the
  original claim, the verdict under appeal, and the appellant's grounds,
  then rules with EXACTLY ONE WORD:
  `UPHOLD` (verdict stands), `OVERTURN_SUPPORTED`, `OVERTURN_REFUTED`.
- One word carries the fresh verdict when the original was
  INCONCLUSIVE — an overturn of an INCONCLUSIVE record lands directly
  on SUPPORTED or REFUTED, no second call needed.
- Consensus is `strict_eq` on the appeal word (appeal outcome codes
  1/2/3) — the SAME consensus primitive as v1, so the design language
  of this project stays consistent. If validators disagree on the
  appeal word, the tx reverts and the standing verdict stays in force:
  a failed appeal changes nothing. Unparseable jury output defaults to
  UPHOLD — the safe direction; a standing verdict is never overturned
  on a garbled answer.
- The ORIGINAL verdict is never rewritten: an overturn flips only the
  FINAL verdict. The audit trail shows both what was first decided and
  what finally stands. `overturned_count` counts records whose final
  verdict currently differs from their original verdict (maintained
  incrementally, so a second appeal that restores the original verdict
  decrements it again).
- **Binding (steward fix, Dec 4 2026 — supersedes the paragraph below
  in the original v2 design):** every record now BINDS its verdict to
  the claim + evidence URL it was judged on (`record_claims` /
  `record_evidence` TreeMaps, written at adjudication). `appeal()`
  verifies the appeal repeats the stored claim + evidence URL exactly
  BEFORE calling the jury; a mismatch raises `UserError` and changes
  nothing (final verdict + `overturned_count` untouched). The original
  v2 design let an appeal supply CORRECTED evidence — a verdict built
  on the wrong page could be fixed that way (demonstrated live,
  record #3) — but that also let ANY appeal re-judge a different claim
  or page and flip a verdict on it, which steward Joaquin flagged
  (submission 303ff828, ACTION NEEDED, Dec 4 2026). A wrong page cited
  at adjudication is now a wrong verdict that stands; the fix is a NEW
  adjudication with the right page, not an appeal. See "Steward review
  fix (Dec 4 2026)" below.
- A second appeal judges the CURRENT final verdict, not the original —
  so appeals chain coherently: UPHOLD on an already-overturned record
  leaves its final verdict alone.

### 3. New views

- `get_record(id) -> str` — `"verdict,appeals,final"`, e.g. `"2,1,1"`.
- `get_final_verdict(id) -> int` — the verdict that stands now
  (0 PENDING for an unknown id).
- `get_appeal_count(id) -> int` (0 for an unknown id).
- `get_overturned_count() -> int`.
- `get_record_claim(id) -> str` / `get_record_evidence(id) -> str` —
  the claim + evidence URL the record was judged on (binding, steward
  fix Dec 4 2026; "" for an unknown id).
- v1 views unchanged: `get_last_verdict` (now the final verdict of the
  most recently judged/appealed record), `get_record_count`,
  `get_supported_count`, `get_refuted_count`, `is_supported`.
  Note: `supported_count` / `refuted_count` still count ORIGINAL
  adjudication verdicts (v1 semantics); appeal outcomes are tracked
  separately by `overturned_count` + the per-record trail.

### 4. Real web frontend (closes the CLI-only gap)

- Static dashboard (`index.html` + `app.js`, no build step) wired to
  the v2 contract via genlayer-js: live verdict + counters, overturned
  count, full record history from the TreeMap (original vs final,
  OVERTURNED vs stands).
- Read-only (no private keys anywhere); writes go through the CLI.

### 5. CLI extended

- `node cli.mjs record [id]` — record trail + last 5 records.
- `node cli.mjs appeal <id> "<claim>" "<evidence_url>" "<grounds>"`.
- `verdict` now also shows `overturned records`.
- v1 contract stays readable: `node cli.mjs verdict --contract
  0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D` (appeal views report
  "not available" — v1 stores no per-record trail).

### 6. New deployment (v1 is frozen)

- v1 registered no upgrader in `__init__`, so it is frozen. v2 = NEW
  contract address on Studionet, counters restart at 0. State is NOT
  migrated. v1 stays live as the accepted reference deployment.

## How AppealsCourt differs from PanelJury (MemoryJury W2)

PanelJury (a different project, W2) is a PARALLEL panel: 3 roles vote
at once inside ONE call and the 2-of-3 majority wins. AppealsCourt is
SEQUENTIAL review with a DIFFERENT evidential question ("was the first
verdict right?") asked in a LATER transaction, by a jury that sees the
first verdict and the appellant's grounds. A panel reduces single-call
variance; an appeal corrects a verdict after new scrutiny (including
corrected evidence). Different mechanism, different failure fixed.

## Steward review fix (Dec 4 2026) — verdict binding

Submission 303ff828 came back ACTION NEEDED (steward Joaquin, reviewed
Dec 4 2026; respond by Dec 18, 2026 or auto-rejected): "Please bind
each stored verdict to its original claim and evidence source, and make
appeal verify that binding before changing the final verdict. Provide a
pinned commit or comparison and a test showing that an appeal using a
different claim or page cannot alter the record."

- **Gap:** records stored only `"verdict,appeals,final"`; `appeal()`
  took claim/evidence as fresh arguments and never compared them to
  the original adjudication. The submission's own demo exhibited it:
  record #3 adjudicated on the wrong page (REFUTED), overturned on
  appeal with the right page (OVERTURN_SUPPORTED, overturned_count 1).
- **Fix:** `record_claims` / `record_evidence` TreeMaps (written at
  adjudication, incl. constructor record #1); `appeal()` checks exact
  equality BEFORE the jury call and raises `UserError` on mismatch —
  tx reverts, no state change. New views `get_record_claim(id)` /
  `get_record_evidence(id)`. Nothing else changed.
- **Fixed deployment (Studionet):**
  `0xB9d09910d07755fcD8e235d9684cca383D74EbA8`, deploy tx
  `0xe1ad4a9aaade712d0167c973c1583e0d6aa9fbcecff6a1630777c3b9ba52c5ee`
  (SUCCESS, ~32s). Receipt: `v2-appeals-binding-fix.receipt.json`.
- **Test:** `test-appeal-binding.mjs` (+ log
  `test-appeal-binding-2026-12-04.log`) — ALL CHECKS PASSED live:
  binding stored for records #1/#2; different-claim appeal REJECTED
  (tx `0x8838e310…5770e7`, GenVM ERROR), record unchanged; different-page
  appeal REJECTED (tx `0xcbc8006b…5282c9`, GenVM ERROR), record
  unchanged; same claim+page appeal SUCCEEDED (tx `0xb5e8eeb9…269a0f1`),
  appeals 0 → 1. The pinned commit for the resubmit is the HEAD of
  `appeals-v2` after this push (compare
  `cd73f12...<new-head>`); the Nov 30 contract stays live as submitted
  history.

## What v2 does NOT claim (honest limits)

- The appeals jury is ONE one-word judge with strict_eq, exactly like
  the v1 jury — it is NOT a 3-role panel. It diversifies the QUESTION,
  not the juror count.
- The jury still trusts the cited evidence page (support by the cited
  evidence, not ground truth). An appeal cannot fix a lying page —
  only a wrong reading of an honest page. (Changed Dec 4 2026: an
  appeal can NO LONGER fix a wrong page cited — the binding rejects a
  different page before the jury is called. A wrong page at
  adjudication is a wrong verdict that stands; re-adjudicate with the
  right page instead.)
- An appeal costs a full second adjudication (page render + LLM call
  per node); measured wall-time live: adjudicate 58–61s, appeal
  34–35s (deploy 53,5s).
- `strict_eq` on the appeal word is strict by design: validator
  disagreement reverts the appeal (safe, but the appellant must retry).

## Files (staging: ~/workspace/genlayer/milestone-arguejury-w1/)

- `argue_jury_v2.py` — v2 contract (this milestone)
- `argue_jury.py` — v1 contract, kept unchanged (frozen reference)
- `test-appeal-binding.mjs` — binding test (steward fix, Dec 4 2026)
- `test-appeal-binding-2026-12-04.log` — full test output (ALL CHECKS PASSED)
- `v2-appeals-binding-fix.receipt.json` — deploy receipt, fixed contract
- `deploy-appeals.mjs` — deploy script for the v2 contract
- `cli.mjs` — extended CLI (verdict / record / adjudicate / appeal / demo)
- `index.html`, `app.js` — dashboard frontend
- `README.md` — v1 history preserved + v2 section
- `package.json` — version 2.0.0
- `render_frames_v2.py`, `encode_video_v2.py` — demo video pipeline

## Deploy notes

- Runner pinned v0.4.0 (same Depends hash as v1). `TreeMap` only via
  `from genlayer.storage import TreeMap` (W2 lesson: bare and
  `gl.TreeMap` both fail); `gl.eq_principle.strict_eq` for both the
  verdict word and the appeal word; `gl.vm.UserError` for an appeal on
  a missing record (exists on v0.4.0 per the W2 probe, flags = 1021).
- Deploy attempt 1 failed in ~2s: `studio.genlayer.com/api` returned
  Cloudflare 503 ("Service Temporarily Unavailable") at the fee-estimate
  step — the Studio RPC itself was down, not the contract. Retried
  after ~2 minutes: RPC answered JSON again, deploy succeeded first
  try (53,5s, gasless). No funds lost; nothing was deployed twice.
- Constructor judges the same default record as v1 (ZachXBT "Yes" side
  won) so the v1 trace is preserved: record #1 → SUPPORTED, as in v1.

## Deployment + demo plan (status)

1. Deploy v2 to Studionet (gasless, W1 key). Constructor judges the
   default record (ZachXBT, expect SUPPORTED). — DONE (see packet).
2. Live adjudication on a NEW debate (not ZachXBT): DAO withdrawal
   window, side 2 "Open binding votes immediately" won → expect
   SUPPORTED. — DONE (record #2, SUPPORTED).
3. Live appeal of record #2 on a genuine objection (pool imbalance:
   side 1 had 10,000 vs side 2's 700) → appeals jury re-checks the
   page. — DONE: UPHOLD, final stands SUPPORTED.
4. Live overturn demonstration (staged input, disclosed as such):
   record #3 adjudicated the same DAO claim against the WRONG evidence
   page (ZachXBT debate) → REFUTED (correct: that page says nothing
   about DAO withdrawal windows); appealed with the CORRECT page →
   OVERTURN_SUPPORTED, final SUPPORTED, overturned_count 1. — DONE.
5. Video demo (<=45s, PIL frames + ffmpeg, v1 recipe). — DONE (see packet).
6. Push `appeals-v2` branch to zheni12/genlayer-argue-jury + open PR
   (parent/browser step) — the PR diff is the milestone's "what
   changed" evidence.
7. Write submission packet
   (~/workspace/genlayer/submission-packet-w1-milestone-arguejury.md)
   + report to parent (submit via portal = parent/browser step).
8. Steward review fix (Dec 4 2026) — binding (see "Steward review fix"
   above): fix contract + deploy fixed contract + binding test (ALL
   CHECKS PASSED) + push to `appeals-v2` (this commit). Resubmit via
   portal = parent/browser step, before Dec 18, 2026.
