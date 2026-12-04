// ArgueJury CLI v2 — the reproducible interface for the Internet Court x
// argue.fun demo integration (GenLayer Studionet, chain 61999).
//
// v2 "AppealsCourt" (Milestone, type 47): every record is stored on-chain
// (records TreeMap, "verdict,appeals,final") and anyone can appeal a
// record: an appeals jury re-reads the debate page + original claim +
// verdict under appeal + grounds, and rules UPHOLD / OVERTURN_SUPPORTED /
// OVERTURN_REFUTED. An overturn flips the FINAL verdict; the ORIGINAL
// verdict is never rewritten. The v1 views (get_last_verdict,
// get_record_count, get_supported_count, get_refuted_count, is_supported)
// still work.
//
// Steward fix (Dec 4 2026): each record also BINDS its claim + evidence
// URL (record_claims / record_evidence TreeMaps); appeal() rejects a
// different claim/page before the jury is called, with no state change.
// `record` shows the binding; `appeal` must repeat it exactly.
// Test: node test-appeal-binding.mjs --contract <address> --key <path>
//
// Setup: npm install   (installs genlayer-js + viem)
// Key:   set ARGUE_JURY_KEY to a file holding your deployer private key,
//        or pass --key <path>. The key is never printed.
//
// Usage:
//   node cli.mjs verdict [--contract <address>]        (counters + appeal stats)
//   node cli.mjs record [id] [--contract <address>]    (record trail; default: last record)
//   node cli.mjs adjudicate "<claim>" "<evidence_url>" [--contract <address>] [--key <path>]
//   node cli.mjs appeal <id> "<claim>" "<evidence_url>" "<grounds>" [--contract <address>] [--key <path>]
//   node cli.mjs demo [--key <path>]                    (adjudicates the false Pump.fun claim, like v1)
//
// Default contract is the v2 AppealsCourt deployment on Studionet.
// Anyone can point --contract at their own deployment (or the v1
// contract below for read-only checks; appeal views report as
// unavailable on v1 — it stores no per-record trail).
import { createClient, createAccount, chains } from "genlayer-js";
import { TransactionStatus } from "genlayer-js/types";
import { readFileSync, writeFileSync } from "fs";

// v2 AppealsCourt contract — STEWARD FIX deployment (Dec 4 2026).
// The original v2 deployment (30 Nov 2026, 0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a)
// is still live and readable via --contract. The fixed deployment binds
// each verdict to its original claim + evidence URL (appeal verifies the
// binding; a different claim/page is rejected with no state change).
// See README.md "Steward fix (Dec 4 2026)" + test-appeal-binding.mjs.
const DEFAULT_CONTRACT = "0xB9d09910d07755fcD8e235d9684cca383D74EbA8";
const V2_ORIGINAL_CONTRACT = "0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a";
const V1_CONTRACT = "0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D";
const VERDICTS = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"];
const APPEALS = ["?", "UPHOLD", "OVERTURN_SUPPORTED", "OVERTURN_REFUTED"];

function arg(name, fallback = null) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

function accountFromKey() {
  const keyPath = arg("--key") || process.env.ARGUE_JURY_KEY;
  if (!keyPath) {
    console.error("No key: pass --key <path> or set ARGUE_JURY_KEY.");
    process.exit(2);
  }
  const hex = readFileSync(keyPath, "utf8").trim().replace(/^0x/, "");
  return createAccount("0x" + hex);
}

// A read that fails (e.g. a v2-only view called on the v1 contract)
// returns null instead of crashing the whole command.
async function tryRead(client, contract, functionName, args = []) {
  try {
    return await client.readContract({ address: contract, functionName, args });
  } catch {
    return null;
  }
}

function fmtRecord(raw) {
  if (raw === null || raw === "") return null;
  const [v, a, f] = raw.split(",").map((x) => Number(x));
  return { verdict: v, appeals: a, final: f };
}

async function verdict(contract) {
  const client = createClient({ chain: chains.studionet });
  const v = Number(await client.readContract({ address: contract, functionName: "get_last_verdict", args: [] }));
  const n = Number(await client.readContract({ address: contract, functionName: "get_record_count", args: [] }));
  const s = Number(await client.readContract({ address: contract, functionName: "get_supported_count", args: [] }));
  const r = Number(await client.readContract({ address: contract, functionName: "get_refuted_count", args: [] }));
  const ok = await client.readContract({ address: contract, functionName: "is_supported", args: [] });
  console.log(`contract: ${contract}`);
  console.log(`records judged: ${n} | supported: ${s} | refuted: ${r}`);
  console.log(`last verdict: ${v} (${VERDICTS[v] ?? "?"}) | is_supported: ${ok}`);
  const overturned = await tryRead(client, contract, "get_overturned_count");
  if (overturned === null) {
    console.log("overturned: (not available on this contract — v1 has no appeals)");
  } else {
    console.log(`overturned records: ${Number(overturned)}`);
  }
  return { client, n };
}

async function record(contract, id) {
  const { client, n } = await verdict(contract);
  if (n === 0) {
    console.log("no records yet.");
    return;
  }
  const rid = id || String(n);
  const raw = await tryRead(client, contract, "get_record", [rid]);
  const rec = fmtRecord(raw);
  if (!rec) {
    console.log(`record #${rid}: (record view not available on this contract — v1 stores no per-record trail)`);
    return;
  }
  const final = await tryRead(client, contract, "get_final_verdict", [rid]);
  const appeals = await tryRead(client, contract, "get_appeal_count", [rid]);
  console.log(`record #${rid}: original ${rec.verdict} (${VERDICTS[rec.verdict]}) | appeals: ${appeals === null ? rec.appeals : Number(appeals)} | final: ${final === null ? rec.final : Number(final)} (${VERDICTS[final === null ? rec.final : Number(final)]})`);
  const boundClaim = await tryRead(client, contract, "get_record_claim", [rid]);
  const boundEvidence = await tryRead(client, contract, "get_record_evidence", [rid]);
  if (boundClaim === null || boundEvidence === null) {
    console.log("  bound claim/evidence: (not available on this contract — pre-fix deployment stores no binding)");
  } else {
    console.log(`  bound claim: ${boundClaim}`);
    console.log(`  bound evidence: ${boundEvidence}`);
  }
  if (rec.final !== rec.verdict) console.log(`  -> OVERTURNED (original ${VERDICTS[rec.verdict]} -> final ${VERDICTS[rec.final]})`);
  // Print the last 5 records too, newest first.
  const from = Math.max(1, n - 4);
  console.log(`last ${n - from + 1} record(s) (id: original,appeals,final):`);
  for (let i = n; i >= from; i--) {
    const r2 = fmtRecord(await tryRead(client, contract, "get_record", [String(i)]));
    if (!r2) { console.log(`  #${i}: (unavailable)`); continue; }
    const mark = r2.final !== r2.verdict ? "OVERTURNED" : "stands";
    console.log(`  #${i}: ${VERDICTS[r2.verdict]} | appeals: ${r2.appeals} | final: ${VERDICTS[r2.final]} (${mark})`);
  }
}

async function writeTx(contract, functionName, args) {
  const account = accountFromKey();
  const client = createClient({ chain: chains.studionet, account });
  console.log(`caller: ${account.address}`);
  const est = await client.estimateTransactionFees();
  const hash = await client.writeContract({
    address: contract, functionName, args,
    fees: { distribution: est.distribution, feeValue: est.feeValue },
  });
  console.log("tx hash:", hash);
  const receipt = await client.waitForTransactionReceipt({ hash, status: TransactionStatus.ACCEPTED, retries: 300 });
  const exec = receipt?.consensus_data?.leader_receipt?.[0]?.execution_result;
  console.log("execution_result:", exec);
  const receiptFile = `${functionName}-${hash.slice(2, 10)}.receipt.json`;
  writeFileSync(receiptFile, JSON.stringify(receipt, (k, v) => typeof v === "bigint" ? v.toString() : v, 2));
  console.log("receipt saved to:", receiptFile);
  if (exec !== "SUCCESS") process.exit(1);
  return hash;
}

async function adjudicate(contract, claim, url) {
  console.log(`claim: ${claim}`);
  console.log(`evidence: ${url}`);
  await writeTx(contract, "adjudicate", [claim, url]);
  await verdict(contract);
}

async function appeal(contract, id, claim, url, grounds) {
  console.log(`appealing record #${id}`);
  console.log(`claim: ${claim}`);
  console.log(`evidence: ${url}`);
  console.log(`grounds: ${grounds}`);
  await writeTx(contract, "appeal", [id, claim, url, grounds]);
  await record(contract, id);
}

const cmd = process.argv[2];
const contract = arg("--contract") || DEFAULT_CONTRACT;
if (cmd === "verdict") await verdict(contract);
else if (cmd === "record") {
  const [id] = process.argv.slice(3).filter((a) => !a.startsWith("--"));
  await record(contract, id || null);
} else if (cmd === "adjudicate") {
  const [claim, url] = process.argv.slice(3).filter((a) => !a.startsWith("--"));
  if (!claim || !url) { console.error('Usage: node cli.mjs adjudicate "<claim>" "<evidence_url>"'); process.exit(2); }
  await adjudicate(contract, claim, url);
} else if (cmd === "appeal") {
  const [id, claim, url, grounds] = process.argv.slice(3).filter((a) => !a.startsWith("--"));
  if (!id || !claim || !url || !grounds) { console.error('Usage: node cli.mjs appeal <record_id> "<claim>" "<evidence_url>" "<grounds>"'); process.exit(2); }
  await appeal(contract, id, claim, url, grounds);
} else if (cmd === "demo") {
  await adjudicate(contract, "On argue.fun, the debate 'Is ZachXBT's upcoming Feb 26 investigation about Pump.fun?' was won by the 'No, it's a different company' side.", "https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc");
} else {
  console.error("Usage: node cli.mjs <verdict|record|adjudicate|appeal|demo> [--contract <address>] [--key <path>]");
  process.exit(2);
}
