# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import genlayer as gl

# ArgueJury — an Internet Court jury for argue.fun debates.
#
# v3: claims now judge the DEBATE'S OUTCOME, not the underlying
# real-world fact. v1 and v2 both deployed successfully on Studionet
# but their constructor juries returned INCONCLUSIVE (3): the claims
# were about the real-world fact ("the investigation was about Axiom,
# not Pump.fun"), while the debate's own official outcome is
# winning_side "1" = "Yes, it's about Pump.fun" — argue.fun verdicts
# reward ARGUMENT QUALITY, not factual truth, so the evidence page was
# genuinely mixed for a factual claim (official verdict says YES, one
# late argument says NO/Axiom) and the jury correctly hedged (v2 vote
# was 3 agree / 2 disagree). The render works fine; the CLAIM was
# wrong. v1 (0x476bab2B448CE69ddc0B2E7eB307D97bE1e4eB83) and v2
# (0x6b6E14720a49bd1d8323eb2Cc6Ffe58cD65CE0eC) are ABANDONED.
# v3 judges claims about which side won the debate against the
# debate's public record — that is what the page states
# unambiguously, verified against the debate's own winning_side
# record. For outcome claims, winning IS the fact, so the old
# "winning does NOT by itself settle the factual claim" caution is
# dropped from the prompt.
#
# Use case (Internet Court live use case: "Resolving debates on
# argue.fun"): argue.fun is a platform where debates are resolved by a
# multi-LLM jury via GenLayer. Each debate has a stable public page
# (https://www.argue.fun/debate/<debate-contract-address>) stating the
# factual outcome and its resolution. This contract is the GenLayer
# jury for that layer: anyone submits a claim about a debate's outcome
# plus the debate's public page URL, and a panel of GenLayer
# validators renders the page, judges whether it supports the claim,
# and records the verdict on-chain.
#
# Why GenLayer is essential, not decorative: judging whether evidence
# supports a claim is subjective — no plain smart contract can do it.
# The verdict comes from LLM validators reaching consensus through the
# equivalence principle. Exact LLM prose can never reach consensus, so
# like a price band, the verdict is coarse-grained: one word
# (SUPPORTED / REFUTED / INCONCLUSIVE) mapped to a small integer code.
# Validators must agree on the code, not on the wording.
#
# The debate page is a Next.js SPA, so the render call passes
# wait_after_loaded="8s" to let JS emit the dynamic content; without
# it the jury would only see the page shell.
#
# Verdict codes: 0 = PENDING (no record judged yet), 1 = SUPPORTED,
# 2 = REFUTED, 3 = INCONCLUSIVE.
#
# Storage holds only small integers (the runner forbids plain int and
# this contract keeps no strings on-chain). The claim text and evidence
# URL travel as transaction calldata, so they stay visible on the
# explorer; the demo CLI prints them next to each verdict.

DEFAULT_CLAIM = "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'Yes, it's about Pump.fun' side."
DEFAULT_EVIDENCE = "https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc"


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


class Contract(gl.contract.Contract):
    last_verdict: gl.bigint
    record_count: gl.bigint
    supported_count: gl.bigint
    refuted_count: gl.bigint

    def __init__(self):
        def judge_default():
            return _judge(DEFAULT_CLAIM, DEFAULT_EVIDENCE)
        verdict = gl.eq_principle.strict_eq(judge_default)
        self.last_verdict = verdict
        self.record_count = 1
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
        if verdict == 1:
            self.supported_count += 1
        elif verdict == 2:
            self.refuted_count += 1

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
