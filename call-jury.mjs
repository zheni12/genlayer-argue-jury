// Read-only calls on the ArgueJury contract.
// Usage: node argue-call-jury.mjs <studionet|studioDevnet> <contract-address>
import { createClient, chains } from "genlayer-js";
const [chainName, address] = process.argv.slice(2);
const client = createClient({ chain: chains[chainName] });
console.log("get_last_verdict:", await client.readContract({ address, functionName: "get_last_verdict", args: [] }));
console.log("get_record_count:", await client.readContract({ address, functionName: "get_record_count", args: [] }));
console.log("get_supported_count:", await client.readContract({ address, functionName: "get_supported_count", args: [] }));
console.log("get_refuted_count:", await client.readContract({ address, functionName: "get_refuted_count", args: [] }));
console.log("is_supported:", await client.readContract({ address, functionName: "is_supported", args: [] }));
