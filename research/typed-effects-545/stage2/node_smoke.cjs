"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");
async function main() {
  const refs = path.resolve(process.argv[2]);
  const data = JSON.parse(fs.readFileSync(0, "utf8"));
  assert.equal(data.datEligible, false);
  assert.equal(data.syntheticMayExecute, false);
  const rr = await import(pathToFileURL(path.join(refs, "rr.mjs")).href);
  const projection = rr.projectQaEvidence({projection:{total:1,verified:0,unverified:1}});
  assert.deepEqual(projection,{acceptanceCriteria:{total:1,verified:0,unverified:1},
                              reasonCodes:["ACCEPTANCE_CRITERION_UNVERIFIED"]});
  assert.equal(rr.projectQaEvidence({projection:null}),null);
  const {observeShadow} = require(path.join(refs,"aat.js"));
  const cfg = JSON.parse(fs.readFileSync(path.join(refs,"aat.json"),"utf8"));
  const head = "a".repeat(40);
  // All fields are fixtures, including checks and independent review; never actual CI.
  const base = {entries:[{status:"M",newPath:"docs/synthetic.md",mode:"100644",srcMode:"100644"}],
                externalImpact:false,runtimeBlocked:false,head,observedHead:head,
                policyHash:data.contractDigest,observedPolicyHash:data.contractDigest,
                checks:["test","lint","validate:eos","validate:code-review"].map(name=>({name,head,status:"PASS"})),
                review:{head,status:"PASS",independent:true},unresolved:0};
  const variants = {
    synthetic_complete:[base,"SHADOW_CANDIDATE"],
    stale_head:[{...base,observedHead:"b".repeat(40)},"HOLD"],
    missing_checks:[{...base,checks:base.checks.slice(1)},"HOLD"],
    outside_path:[{...base,entries:[{...base.entries[0],newPath:"../synthetic.md"}]},"HOLD"],
    protected_script:[{...base,entries:[{...base.entries[0],newPath:"scripts/x.js"}]},"HUMAN_REQUIRED"],
    actual_ineligible:[{...base,review:{...base.review,independent:false}},"HOLD"],
  };
  const aat = {};
  for (const [name,[snapshot,expected]] of Object.entries(variants)) {
    const got = observeShadow(cfg,snapshot);
    assert.equal(got.observation,expected);
    assert.equal(got.mayExecute,false);
    assert.equal(got.authorization,"NOT_VERIFIED");
    aat[name]=got;
  }
  console.log(JSON.stringify({rr:{projection,unknownPopulation:null},aat}));
}
main().catch(err=>{console.error(err);process.exitCode=1;});
