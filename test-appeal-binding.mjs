// Appeal-binding test — steward fix (Dec 4 2026, submission 303ff828).
//
// Proves, against a LIVE AppealsCourt deployment on Studionet:
//   (1) the binding is stored: get_record_claim/evidence return the exact
//       claim + evidence URL the record was judged on;
//   (2) NEGATIVE — an appeal with a DIFFERENT claim is REJECTED and the
//       record is unchanged (final verdict + overturned_count identical
//       before/after);
//   (3) NEGATIVE — an appeal with a DIFFERENT evidence page is REJECTED
//       and the record is unchanged;
//   (4) POSITIVE — an appeal with the SAME claim + SAME page proceeds
//       normally (tx SUCCESS, appeals count +1).
//
// Usage: node test-appeal-binding.mjs --contract <address> --key <path>
//   (or set ARGUE_JURY_KEY to the key file path). The key is never printed.
// Exit 0 only if every check passes; prints PASS/FAIL per check.
import { createClient, createAccount, chains } from "genlayer-js";
import { TransactionStatus } from "genlayer-js/types";
import { readFileSync } from "fs";

function arg(name, fallback = null) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}
const contract = arg("--contract");
if (!contract) { console.error("Usage: node test-appeal-binding.mjs --contract <address> [--key <path>]"); process.exit(2); }
const keyPath = arg("--key") || process.env.ARGUE_JURY_KEY;
if (!keyPath) { console.error("No key: pass --key <path> or set ARGUE_JURY_KEY."); process.exit(2); }

const TRUE_CLAIM = "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'Yes, it's about Pump.fun' side.";
const FALSE_CLAIM = "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'No, it's a different company' side.";
const EVIDENCE = "https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc";
const WRONG_PAGE = "https://www.argue.fun/debate/0x22F5B02BFC1D54D8DB5F68FeC9eDab3E03416241";
const DEFAULT_CLAIM = TRUE_CLAIM; // constructor's record #1 uses this claim
const DEFAULT_EVIDENCE = EVIDENCE;

const VERDICTS = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"];
let failures = 0;
function check(name, ok, detail = "") {
  console.log(`${ok ? "PASS" : "FAIL"} — ${name}${detail ? " — " + detail : ""}`);
  if (!ok) failures++;
}

const account = createAccount("0x" + readFileSync(keyPath, "utf8").trim().replace(/^0x/, ""));
const client = createClient({ chain: chains.studionet, account });
const readClient = createClient({ chain: chains.studionet });
console.log(`contract: ${contract}`);
console.log(`caller: ${account.address}`);

async function read(fn, args = []) {
  return await readClient.readContract({ address: contract, functionName: fn, args });
}
async function snapshot(id) {
  const rec = await read("get_record", [id]);
  const final = Number(await read("get_final_verdict", [id]));
  const appeals = Number(await read("get_appeal_count", [id]));
  const overturned = Number(await read("get_overturned_count"));
  return { rec: String(rec), final, appeals, overturned };
}
// Attempt a write; returns {ok, hash, exec} — ok=false when the tx is
// rejected (thrown error, non-ACCEPTED receipt, or non-SUCCESS result).
async function tryWrite(fn, args) {
  try {
    const est = await client.estimateTransactionFees();
    const hash = await client.writeContract({
      address: contract, functionName: fn, args,
      fees: { distribution: est.distribution, feeValue: est.feeValue },
    });
    const receipt = await client.waitForTransactionReceipt({ hash, status: TransactionStatus.ACCEPTED, retries: 300 });
    const exec = receipt?.consensus_data?.leader_receipt?.[0]?.execution_result;
    return { ok: exec === "SUCCESS", hash, exec: exec ?? "(no execution_result)" };
  } catch (e) {
    return { ok: false, hash: null, exec: "THREW: " + String(e?.message ?? e).slice(0, 200) };
  }
}

// --- (1) Binding stored at deploy: constructor record #1 -------------
console.log("\n--- (1) binding stored for constructor record #1 ---");
const claim1 = await read("get_record_claim", ["1"]);
const ev1 = await read("get_record_evidence", ["1"]);
check("record #1 claim bound", claim1 === DEFAULT_CLAIM, `stored=${JSON.stringify(String(claim1).slice(0, 60))}...`);
check("record #1 evidence bound", ev1 === DEFAULT_EVIDENCE, `stored=${ev1}`);

// --- Fresh record #2 -------------------------------------------------
console.log("\n--- adjudicate fresh record (TRUE claim + ZachXBT page) ---");
const n0 = Number(await read("get_record_count"));
console.log(`record_count before: ${n0}`);
const adj = await tryWrite("adjudicate", [TRUE_CLAIM, EVIDENCE]);
console.log(`adjudicate tx: ${adj.hash ?? "(none)"} exec=${adj.exec}`);
check("adjudicate succeeded", adj.ok);
const rid = String(n0 + 1);
const n1 = Number(await read("get_record_count"));
check("record_count +1", n1 === n0 + 1, `now ${n1}`);
const recVerdict = Number(await read("get_final_verdict", [rid]));
console.log(`record #${rid} final verdict: ${recVerdict} (${VERDICTS[recVerdict]})`);
const claim2 = await read("get_record_claim", [rid]);
const ev2 = await read("get_record_evidence", [rid]);
check(`record #${rid} claim bound`, claim2 === TRUE_CLAIM);
check(`record #${rid} evidence bound`, ev2 === EVIDENCE);

// --- (2) NEGATIVE: different claim -----------------------------------
console.log(`\n--- (2) NEGATIVE: appeal #${rid} with a DIFFERENT claim ---`);
const beforeA = await snapshot(rid);
console.log(`before: record=${beforeA.rec} final=${beforeA.final} (${VERDICTS[beforeA.final]}) appeals=${beforeA.appeals} overturned=${beforeA.overturned}`);
const negA = await tryWrite("appeal", [rid, FALSE_CLAIM, EVIDENCE, "test: different claim"]);
console.log(`appeal tx: ${negA.hash ?? "(none)"} exec=${negA.exec}`);
check("different-claim appeal REJECTED", !negA.ok, `exec=${negA.exec}`);
const afterA = await snapshot(rid);
console.log(`after:  record=${afterA.rec} final=${afterA.final} (${VERDICTS[afterA.final]}) appeals=${afterA.appeals} overturned=${afterA.overturned}`);
check("record unchanged after different-claim appeal",
  afterA.rec === beforeA.rec && afterA.final === beforeA.final &&
  afterA.appeals === beforeA.appeals && afterA.overturned === beforeA.overturned);

// --- (3) NEGATIVE: different page ------------------------------------
console.log(`\n--- (3) NEGATIVE: appeal #${rid} with a DIFFERENT page ---`);
const beforeB = await snapshot(rid);
const negB = await tryWrite("appeal", [rid, TRUE_CLAIM, WRONG_PAGE, "test: different evidence page"]);
console.log(`appeal tx: ${negB.hash ?? "(none)"} exec=${negB.exec}`);
check("different-page appeal REJECTED", !negB.ok, `exec=${negB.exec}`);
const afterB = await snapshot(rid);
console.log(`after:  record=${afterB.rec} final=${afterB.final} (${VERDICTS[afterB.final]}) appeals=${afterB.appeals} overturned=${afterB.overturned}`);
check("record unchanged after different-page appeal",
  afterB.rec === beforeB.rec && afterB.final === beforeB.final &&
  afterB.appeals === beforeB.appeals && afterB.overturned === beforeB.overturned);

// --- (4) POSITIVE: same claim + same page -----------------------------
console.log(`\n--- (4) POSITIVE: appeal #${rid} with SAME claim + SAME page ---`);
const beforeC = await snapshot(rid);
const pos = await tryWrite("appeal", [rid, TRUE_CLAIM, EVIDENCE, "test: same claim and page, binding matches"]);
console.log(`appeal tx: ${pos.hash ?? "(none)"} exec=${pos.exec}`);
check("same claim+page appeal SUCCEEDED", pos.ok, `exec=${pos.exec}`);
const afterC = await snapshot(rid);
console.log(`after:  record=${afterC.rec} final=${afterC.final} (${VERDICTS[afterC.final]}) appeals=${afterC.appeals} overturned=${afterC.overturned}`);
check("appeals count +1 after positive appeal", afterC.appeals === beforeC.appeals + 1,
  `appeals ${beforeC.appeals} -> ${afterC.appeals}`);

console.log(`\n=== RESULT: ${failures === 0 ? "ALL CHECKS PASSED" : failures + " CHECK(S) FAILED"} ===`);
process.exit(failures === 0 ? 0 : 1);
