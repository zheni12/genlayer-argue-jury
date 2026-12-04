# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import genlayer as gl
from genlayer.storage import TreeMap

# ArgueJury v2 — "AppealsCourt". Milestone (type 47) on the ACCEPTED v1
# (submission b507e45f, type 41 Projects, ACCEPTED 29 Nov 2026,
# contract 0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D).
#
# WHAT CHANGED vs v1, and why it is new work, not a repackage:
# v1 judged each claim once and forgot it: counters only, no per-record
# trail, no way to challenge a verdict. A verdict that is wrong stays
# wrong forever — there is no court above the jury. v2 adds a TWO-STAGE
# APPEAL LAYER on top of the same adjudication primitive:
#   1. Every record is now stored on-chain (records TreeMap, id ->
#      "verdict,appeals,final") so a verdict can be ADDRESSED and
#      challenged after the fact. v1 kept no per-record state at all.
#   2. NEW: appeal(record_id, claim, evidence_url, grounds) — anyone
#      can appeal any record. An appeals jury re-reads the debate page,
#      the original claim, the verdict under appeal, and the grounds,
#      then rules UPHOLD or OVERTURN. An overturn flips the FINAL
#      verdict (SUPPORTED<->REFUTED); the ORIGINAL verdict is never
#      rewritten, so the audit trail shows both what was first decided
#      and what finally stands. appeal() first verifies the appeal
#      repeats the record's ORIGINAL claim + evidence URL (binding,
#      steward fix Dec 4 2026); a mismatch is rejected before the jury
#      is called and changes nothing.
#   3. NEW views: get_record(id), get_final_verdict(id),
#      get_appeal_count(id), get_overturned_count().
#   4. NEW interface: CLI appeal/record commands + a public read-only
#      dashboard (index.html + app.js). v1 was CLI-only.
#
# HOW AppealsCourt DIFFERS from PanelJury (MemoryJury W2, a different
# project): PanelJury is a PARALLEL panel — 3 roles vote at once inside
# ONE call and the majority wins. AppealsCourt is SEQUENTIAL review
# with a DIFFERENT evidential question ("was the first verdict right?")
# asked in a LATER transaction, by a jury that sees the first verdict
# and the appellant's grounds. A panel reduces single-call variance;
# an appeal corrects a verdict after new scrutiny. Different mechanism,
# different failure it fixes.
#
# APPEAL VERDICT WORDS (one word, strict_eq — the same consensus
# primitive as v1, so the design language of this project is consistent):
# the appeals jury answers with EXACTLY ONE WORD:
#   UPHOLD             — the verdict under appeal stands (no change).
#   OVERTURN_SUPPORTED — the verdict is wrong; the claim is SUPPORTED.
#   OVERTURN_REFUTED   — the verdict is wrong; the claim is REFUTED.
# One word carries the fresh verdict when the original was INCONCLUSIVE
# (an overturn of an INCONCLUSIVE record lands on SUPPORTED or REFUTED
# directly — there is no separate "fresh verdict" call). Unparseable
# jury output defaults to UPHOLD: the safe direction — the standing
# verdict is never overturned on a garbled answer. If validators
# disagree on the appeal word, strict_eq reverts the tx and the
# standing verdict stays in force — the appeal simply did not happen.
# overturned_count counts records whose FINAL verdict currently differs
# from their ORIGINAL verdict (maintained incrementally on every
# appeal; an appeal that lands on the same verdict as before changes
# nothing in the count).
#
# Verdict codes: 0 = PENDING (no record judged yet), 1 = SUPPORTED,
# 2 = REFUTED, 3 = INCONCLUSIVE.
# Appeal outcome codes (internal): 1 = UPHOLD, 2 = OVERTURN_SUPPORTED,
# 3 = OVERTURN_REFUTED.
#
# Storage holds small integers + the records TreeMap audit trail.
# STEWARD FIX (Dec 4 2026, submission 303ff828 ACTION NEEDED): every
# record now BINDS its verdict to the claim + evidence URL it was
# judged on (record_claims / record_evidence TreeMaps, written at
# adjudication time, including the constructor's record #1). appeal()
# verifies the appeal's claim + evidence URL match the stored binding
# BEFORE calling the appeals jury; a mismatch raises UserError and
# changes NOTHING (final verdict and overturned_count stay untouched).
# The claim/evidence still travel as transaction calldata (visible on
# the explorer); the binding is what stops an appeal from re-judging a
# DIFFERENT claim or page and flipping a verdict on it. Before this
# fix, an appeal could pass any claim/page: record #3 was adjudicated
# on the wrong page (REFUTED) and overturned on appeal with the right
# page — the appeal changed the evidence, not just the reading of it.
# New views get_record_claim(id) / get_record_evidence(id) expose the
# binding so callers (CLI, dashboard, steward) pass back exactly what
# the record was judged on.
#
# Honest limits (same as v1, plus appeal-specific ones):
# - The appeals jury is ONE one-word judge with strict_eq, exactly like
#   the v1 jury — it is NOT a 3-role panel. It diversifies the QUESTION,
#   not the juror count.
# - The jury trusts the cited evidence page (support by the cited
#   evidence, not ground truth). An appeal cannot fix a lying page.
# - BINDING (steward fix, Dec 4 2026): an appeal must repeat the
#   record's original claim + evidence URL exactly; a different claim
#   or page is rejected before the jury is called. This stops an
#   appeal from flipping a verdict by changing the evidence — but it
#   does NOT verify the page tells the truth (see the limit above).
# - v1 is FROZEN (no upgrader was registered in its __init__), so v2 is
#   a NEW deployment with a new address and counters starting at 0.
#   State is NOT migrated; the milestone documents the v1 -> v2 delta.
# - An appeal costs a full second adjudication (page render + LLM call
#   per node); wall-time is comparable to adjudicate.

DEFAULT_CLAIM = "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'Yes, it's about Pump.fun' side."
DEFAULT_EVIDENCE = "https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc"

VERDICT_NAMES = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"]


def _verdict_code(raw):
    text = raw.strip().upper()
    for ch in ".,!?:;\"'()[]":
        text = text.replace(ch, " ")
    words = text.split()
    if len(words) == 0:
        return 3
    first = words[0]
    if first == "SUPPORTED":
        return 1
    if first == "REFUTED":
        return 2
    return 3


def _appeal_code(raw):
    # One word from the appeals jury. Anything unparseable -> UPHOLD (1),
    # the safe direction: never overturn on a garbled answer.
    text = raw.strip().upper()
    for ch in ".,!?:;\"'()[]":
        text = text.replace(ch, " ")
    words = text.split()
    if len(words) == 0:
        return 1
    first = words[0]
    if first == "OVERTURN_SUPPORTED":
        return 2
    if first == "OVERTURN_REFUTED":
        return 3
    return 1


def _judge(claim, evidence_url):
    page = gl.nondet.web.render(evidence_url, wait_after_loaded="8s")
    evidence = page[:15000]
    prompt = (
        "You are a strict, impartial jury member of the Internet Court. "
        "An argue.fun debate makes a claim about a debate's outcome. An evidence page (the debate's public page on argue.fun) was fetched. "
        "Decide whether the evidence page supports the claim about which side won the debate. "
        "CLAIM: " + claim + " "
        "EVIDENCE: " + evidence + " "
        "Respond with EXACTLY ONE WORD and nothing else: "
        "SUPPORTED if the evidence clearly supports the claim, "
        "REFUTED if the evidence clearly contradicts the claim, "
        "INCONCLUSIVE if the evidence is missing, unclear, or does not settle it."
    )
    raw = gl.nondet.exec_prompt(prompt)
    return _verdict_code(raw)


def _judge_appeal(claim, evidence_url, verdict_under_appeal, grounds):
    page = gl.nondet.web.render(evidence_url, wait_after_loaded="8s")
    evidence = page[:15000]
    prompt = (
        "You are a strict, impartial appeals judge of the Internet Court. "
        "A first jury already ruled on a claim about an argue.fun debate's outcome, "
        "and that verdict is now appealed. Re-read the evidence page, the original claim, "
        "the verdict under appeal, and the appellant's grounds, then decide whether the "
        "first verdict was right. "
        "CLAIM: " + claim + " "
        "EVIDENCE: " + evidence + " "
        "VERDICT UNDER APPEAL: " + VERDICT_NAMES[verdict_under_appeal] + " "
        "GROUNDS FOR APPEAL: " + grounds + " "
        "Respond with EXACTLY ONE WORD and nothing else: "
        "UPHOLD if the verdict under appeal was correct and should stand, "
        "OVERTURN_SUPPORTED if the verdict was wrong and the claim is actually SUPPORTED, "
        "OVERTURN_REFUTED if the verdict was wrong and the claim is actually REFUTED."
    )
    raw = gl.nondet.exec_prompt(prompt)
    return _appeal_code(raw)


def _parse_record(raw):
    # "verdict,appeals,final" -> (original, appeals, final). Returns None
    # for a missing/empty record.
    if raw is None or raw == "":
        return None
    parts = raw.split(",")
    if len(parts) != 3:
        return None
    try:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except Exception:
        return None


def _format_record(original, appeals, final):
    return str(original) + "," + str(appeals) + "," + str(final)


class Contract(gl.contract.Contract):
    last_verdict: gl.bigint
    record_count: gl.bigint
    supported_count: gl.bigint
    refuted_count: gl.bigint
    overturned_count: gl.bigint
    records: TreeMap[str, str]
    # Binding (steward fix, Dec 4 2026): the claim + evidence URL each
    # record was judged on, keyed by record id. appeal() must match
    # these exactly or it is rejected with no state change.
    record_claims: TreeMap[str, str]
    record_evidence: TreeMap[str, str]

    def __init__(self):
        def judge_default():
            return _judge(DEFAULT_CLAIM, DEFAULT_EVIDENCE)
        verdict = gl.eq_principle.strict_eq(judge_default)
        self.last_verdict = verdict
        self.record_count = 1
        self.overturned_count = 0
        # Record 1: original verdict, 0 appeals, final == original.
        self.records["1"] = _format_record(verdict, 0, verdict)
        # Bind record 1 to the claim + evidence it was judged on.
        self.record_claims["1"] = DEFAULT_CLAIM
        self.record_evidence["1"] = DEFAULT_EVIDENCE
        if verdict == 1:
            self.supported_count = 1
            self.refuted_count = 0
        elif verdict == 2:
            self.supported_count = 0
            self.refuted_count = 1
        else:
            self.supported_count = 0
            self.refuted_count = 0

    @gl.public.write
    def adjudicate(self, claim: str, evidence_url: str) -> None:
        def judge_this():
            return _judge(claim, evidence_url)
        verdict = gl.eq_principle.strict_eq(judge_this)
        self.last_verdict = verdict
        self.record_count += 1
        self.records[str(self.record_count)] = _format_record(verdict, 0, verdict)
        # Bind this record to the claim + evidence it was judged on,
        # so a later appeal must repeat exactly these (see appeal()).
        self.record_claims[str(self.record_count)] = claim
        self.record_evidence[str(self.record_count)] = evidence_url
        if verdict == 1:
            self.supported_count += 1
        elif verdict == 2:
            self.refuted_count += 1

    @gl.public.write
    def appeal(self, record_id: str, claim: str, evidence_url: str, grounds: str) -> None:
        parsed = _parse_record(self.records.get(record_id, ""))
        if parsed is None:
            raise gl.vm.UserError("record not found: " + record_id)
        original, appeals, final = parsed

        # BINDING CHECK (steward fix, Dec 4 2026): the appeal must
        # repeat the EXACT claim + evidence URL this record was judged
        # on. Anything else is a different case, not an appeal of this
        # verdict — reject BEFORE the jury is called, so a mismatched
        # appeal can never flip the final verdict or touch
        # overturned_count. Raising here reverts the whole tx: no state
        # changes at all.
        if claim != self.record_claims.get(record_id, "") or evidence_url != self.record_evidence.get(record_id, ""):
            raise gl.vm.UserError("appeal claim/evidence does not match the record's original claim and evidence")

        def judge_this_appeal():
            return _judge_appeal(claim, evidence_url, final, grounds)
        outcome = gl.eq_principle.strict_eq(judge_this_appeal)
        if outcome == 2:
            new_final = 1
        elif outcome == 3:
            new_final = 2
        else:
            new_final = final
        # overturned_count tracks records whose final != original.
        was_overturned = 1 if final != original else 0
        is_overturned = 1 if new_final != original else 0
        self.overturned_count += is_overturned - was_overturned
        self.records[record_id] = _format_record(original, appeals + 1, new_final)
        self.last_verdict = new_final

    @gl.public.view
    def get_last_verdict(self) -> gl.bigint:
        return self.last_verdict

    @gl.public.view
    def get_record_count(self) -> gl.bigint:
        return self.record_count

    @gl.public.view
    def get_supported_count(self) -> gl.bigint:
        return self.supported_count

    @gl.public.view
    def get_refuted_count(self) -> gl.bigint:
        return self.refuted_count

    @gl.public.view
    def is_supported(self) -> bool:
        return self.last_verdict == 1

    @gl.public.view
    def get_overturned_count(self) -> gl.bigint:
        return self.overturned_count

    @gl.public.view
    def get_record(self, record_id: str) -> str:
        # .get(key, "") is the documented TreeMap pattern: "" for an
        # unknown id instead of a KeyError view failure. Format:
        # "verdict,appeals,final" — original verdict code, appeal count,
        # current final verdict code (1 SUPPORTED / 2 REFUTED /
        # 3 INCONCLUSIVE, 0 PENDING).
        return self.records.get(record_id, "")

    @gl.public.view
    def get_final_verdict(self, record_id: str) -> gl.bigint:
        parsed = _parse_record(self.records.get(record_id, ""))
        if parsed is None:
            return 0
        return parsed[2]

    @gl.public.view
    def get_appeal_count(self, record_id: str) -> gl.bigint:
        parsed = _parse_record(self.records.get(record_id, ""))
        if parsed is None:
            return 0
        return parsed[1]

    @gl.public.view
    def get_record_claim(self, record_id: str) -> str:
        # The claim this record was judged on (binding, steward fix
        # Dec 4 2026). "" for an unknown id. An appeal must repeat
        # this exact claim or it is rejected.
        return self.record_claims.get(record_id, "")

    @gl.public.view
    def get_record_evidence(self, record_id: str) -> str:
        # The evidence URL this record was judged on (binding, steward
        # fix Dec 4 2026). "" for an unknown id. An appeal must repeat
        # this exact URL or it is rejected.
        return self.record_evidence.get(record_id, "")
