// ArgueJury v2 "AppealsCourt" dashboard — read-only frontend (no build step).
//
// Reads live contract state via genlayer-js from the jsDelivr +esm CDN
// bundle (genlayer-js 2.1.0, same version as package.json). The +esm
// endpoint rewrites the package's bare "viem" imports to CDN URLs, which
// is what makes the browser import work — a plain
// cdn.jsdelivr.net/npm/genlayer-js@2.1.0/dist/index.js import would fail
// on the bare specifier.
//
// Read-only: there is NO private-key input anywhere in this frontend.
// Writing (adjudicate / appeal) is done from the CLI — see the "Try it"
// section on the page. This file never signs anything.
import { createClient, chains } from "https://cdn.jsdelivr.net/npm/genlayer-js@2.1.0/+esm";

export const V1_CONTRACT = "0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D";
// v2 AppealsCourt contract — STEWARD FIX deployment (Dec 4 2026).
// Original v2 deployment (30 Nov 2026): 0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a
// (still live; use ?contract=0xBD6c… to view it).
export const V2_CONTRACT = "0xB9d09910d07755fcD8e235d9684cca383D74EbA8";
export const VERDICTS = ["PENDING", "SUPPORTED", "REFUTED", "INCONCLUSIVE"];
export const EXPLORER = "https://explorer-studio.genlayer.com/address/";

const client = createClient({ chain: chains.studionet });

// A read that fails (e.g. a v2-only view called on the v1 contract)
// returns null instead of rejecting the whole dashboard load.
export async function tryRead(contract, functionName, args = []) {
  try {
    return await client.readContract({ address: contract, functionName, args });
  } catch (e) {
    console.warn(`read ${functionName} failed:`, e?.message ?? e);
    return null;
  }
}

// Full live state for one contract. Appeal fields are null on v1.
export async function loadState(contract) {
  const verdict = await tryRead(contract, "get_last_verdict");
  const count = await tryRead(contract, "get_record_count");
  const supported = await tryRead(contract, "get_supported_count");
  const refuted = await tryRead(contract, "get_refuted_count");
  const isSupported = await tryRead(contract, "is_supported");
  const overturned = await tryRead(contract, "get_overturned_count");

  const appeals = overturned === null ? null : { overturned: Number(overturned) };

  // History: loop get_record 1..record_count, newest first, capped at 50.
  // Format per record: "verdict,appeals,final".
  const records = [];
  const n = count === null ? 0 : Number(count);
  for (let id = Math.min(n, 50); id >= 1; id--) {
    const raw = await tryRead(contract, "get_record", [String(id)]);
    if (raw === null || raw === "") continue;
    const [v, a, f] = raw.split(",").map((x) => Number(x));
    records.push({ id, verdict: v, appeals: a, final: f });
  }

  return {
    contract,
    verdict: verdict === null ? null : Number(verdict),
    count: n,
    supported: supported === null ? null : Number(supported),
    refuted: refuted === null ? null : Number(refuted),
    isSupported: isSupported === null ? null : Boolean(isSupported),
    appeals,
    records,
  };
}

export function verdictName(code) {
  return VERDICTS[code] ?? "?";
}

// ---- DOM wiring (only runs when loaded in a browser page) ----
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);

  function render(state) {
    $("contract-address").textContent = state.contract;
    $("contract-link").href = EXPLORER + state.contract;

    const v = state.verdict;
    $("last-verdict").textContent = v === null ? "—" : `${v} · ${verdictName(v)}`;
    $("is-supported").textContent = state.isSupported === null ? "—" : String(state.isSupported);

    if (state.appeals) {
      $("overturned-count").textContent = String(state.appeals.overturned);
      $("appeals-note").textContent = state.appeals.overturned > 0
        ? `${state.appeals.overturned} record(s) currently stand overturned (final verdict differs from the original).`
        : "No record has been overturned yet — every appealed verdict so far was upheld, or no appeal has landed.";
    } else {
      $("overturned-count").textContent = "—";
      $("appeals-note").textContent = "Appeal views are not available on this contract — it is the v1 deployment, which stores no per-record trail. Point the dashboard at the v2 AppealsCourt contract to see appeals.";
    }

    $("record-count").textContent = String(state.count);
    $("supported-count").textContent = state.supported === null ? "—" : String(state.supported);
    $("refuted-count").textContent = state.refuted === null ? "—" : String(state.refuted);

    const tbody = $("history-body");
    tbody.innerHTML = "";
    if (state.records.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="muted">${state.appeals === null ? "No record trail on this contract (v1 stores no per-record verdicts)." : "No records yet."}</td></tr>`;
    } else {
      for (const rec of state.records) {
        const tr = document.createElement("tr");
        const overturned = rec.final !== rec.verdict;
        tr.innerHTML = `<td>#${rec.id}</td><td>${rec.verdict} · ${verdictName(rec.verdict)}</td><td>${rec.appeals}</td><td>${rec.final} · ${verdictName(rec.final)}</td><td>${overturned ? "OVERTURNED" : "stands"}</td>`;
        tbody.appendChild(tr);
      }
    }
    $("status").textContent = `Loaded live from Studionet (chain 61999) at ${new Date().toLocaleTimeString()}.`;
  }

  function showError(msg) {
    $("status").textContent = `Error: ${msg}`;
    $("last-verdict").textContent = "—";
  }

  async function load(contract) {
    $("status").textContent = "Loading live state from Studionet…";
    try {
      const state = await loadState(contract);
      if (state.verdict === null && state.count === 0) {
        showError("no readable state at this address — is it an ArgueJury contract on Studionet?");
        return;
      }
      render(state);
    } catch (e) {
      showError(e?.message ?? String(e));
    }
  }

  function currentContract() {
    const params = new URLSearchParams(location.search);
    const q = params.get("contract");
    if (q) return q.trim();
    return V2_CONTRACT;
  }

  $("load-btn").addEventListener("click", () => {
    const addr = $("contract-input").value.trim();
    if (!/^0x[0-9a-fA-F]{40}$/.test(addr)) {
      showError("not a valid 0x address (40 hex chars).");
      return;
    }
    history.replaceState(null, "", `?contract=${addr}`);
    load(addr);
  });
  $("load-v1-btn").addEventListener("click", () => {
    $("contract-input").value = V1_CONTRACT;
    history.replaceState(null, "", `?contract=${V1_CONTRACT}`);
    load(V1_CONTRACT);
  });
  $("refresh-btn").addEventListener("click", () => load($("contract-input").value.trim()));

  const initial = currentContract();
  $("contract-input").value = initial;
  load(initial);
}
