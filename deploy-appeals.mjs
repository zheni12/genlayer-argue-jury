// Deploy ArgueJury v2 (AppealsCourt) via genlayer-js.
// Usage: node deploy-appeals.mjs <keyfile> <studionet|studioDevnet> <expected-address> <out-prefix>
// - Never prints keys. Writes receipt JSON to <out-prefix>.receipt.json
// - Exits 0 only when the finalized receipt shows execution_result SUCCESS.
import { createClient, createAccount, chains } from "genlayer-js";
import { TransactionStatus } from "genlayer-js/types";
import { readFileSync, writeFileSync } from "fs";

const [keyPath, chainName, expected, outPrefix] = process.argv.slice(2);
const hex = readFileSync(keyPath, "utf8").trim().replace(/^0x/, "");
const account = createAccount("0x" + hex);
if (account.address.toLowerCase() !== expected.toLowerCase()) {
  console.error("ADDRESS MISMATCH — abort. derived:", account.address);
  process.exit(2);
}
const chain = chains[chainName];
if (!chain) { console.error("unknown chain:", chainName); process.exit(2); }
console.log("deployer:", account.address);
console.log("chain:", chain.name, "id:", chain.id, "rpc:", chain.rpcUrls.default.http[0]);

const client = createClient({ chain, account });
const code = new Uint8Array(readFileSync(new URL("./argue_jury_v2.py", import.meta.url)));

console.log("estimating fees (required on Studio v0.123+)...");
const est = await client.estimateTransactionFees();
console.log("fee estimate: feeValue:", est.feeValue.toString(), "wei; policy enabled:", est.policy.enabled);
console.log("deploying contract (constructor runs the jury judgment on-chain)...");
const hash = await client.deployContract({
  code,
  args: [],
  fees: { distribution: est.distribution, feeValue: est.feeValue },
});
console.log("tx hash:", hash);

const receipt = await client.waitForTransactionReceipt({
  hash,
  status: TransactionStatus.ACCEPTED,
  retries: 300,
});
const execResult = receipt?.consensus_data?.leader_receipt?.[0]?.execution_result;
const contractAddress = receipt?.data?.contract_address;
console.log("receipt status:", receipt?.status);
console.log("execution_result:", execResult);
console.log("contract address:", contractAddress);
writeFileSync(`${outPrefix}.receipt.json`, JSON.stringify(receipt, (k, v) => typeof v === "bigint" ? v.toString() : v, 2));
console.log("receipt saved to:", `${outPrefix}.receipt.json`);
if (execResult !== "SUCCESS" || !contractAddress) {
  console.error("DEPLOY NOT SUCCESSFUL");
  process.exit(1);
}
console.log("DEPLOY SUCCESS");
