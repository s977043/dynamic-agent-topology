"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const mod = { exports: {} };
// Source bytes were pinned before execution in evdat_smoke.py; restrict the
// available dependency to the sole import in this fixed source.
const requireBuiltin = id => {
  assert.equal(id, "node:path");
  return require(id);
};
new Function("require", "module", input.source)(requireBuiltin, mod);
const observe = mod.exports.observeShadow;
const head = "a".repeat(40);
const cfg = input.config;
const snapshot = {
  head, observedHead: head, policyHash: "synth", observedPolicyHash: "synth",
  entries: [{status: "M", newPath: "docs/new-synth.md", mode: "100644"}],
  externalImpact: false, runtimeBlocked: false,
  checks: ["test", "lint", "validate:eos", "validate:code-review"].map(name => ({name, head, status: "PASS"})),
  review: {head, status: "PASS", independent: true}, unresolved: 0,
};
const outcomes = {
  complete: observe(cfg, snapshot),
  stale: observe(cfg, {...snapshot, observedHead: "b".repeat(40)}),
  protected: observe(cfg, {...snapshot, entries: [{status: "M", newPath: "scripts/demo.js", mode: "100644"}]}),
  nonIndependent: observe(cfg, {...snapshot, review: {...snapshot.review, independent: false}}),
};
assert.deepEqual(Object.values(outcomes).map(r => r.observation),
  ["SHADOW_CANDIDATE", "HOLD", "HUMAN_REQUIRED", "HOLD"]);
assert(Object.values(outcomes).every(r => r.mayExecute === false && r.authorization === "NOT_VERIFIED"));
console.log(JSON.stringify(outcomes));
