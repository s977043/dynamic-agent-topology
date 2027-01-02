// Cross-project synthetic artifact binding, after independently re-running both source-pin smoke runners.
// No claim that these are actual production approval/host/clock attestations.
import { readFileSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { audit, digest, initializeLedger } from './stage3.mjs';
import { keyFixture } from './fixtures.mjs';
const pgBytes=readFileSync(new URL('./integration/pg_rr/pg-rr-results.json',import.meta.url));
const evBytes=readFileSync(new URL('./integration/evdat/integration-results.json',import.meta.url));
const pg=JSON.parse(pgBytes),ev=JSON.parse(evBytes);
assert.equal(pg.PG.valid,true);assert.equal(pg.PG.mayExecute,false);
assert.equal(pg.RR.decision,null);assert.equal(pg.RR.requiresHumanApproval,true);
assert.equal(pg.RR.autoPromotion,false);assert.deepEqual(pg.RR.writeEffects,[]);
assert.equal(ev.DAT.matched.eligible,false);assert.equal(ev.EvoHatch.productionAuthority,'NOT_VERIFIED');
assert.ok(Object.values(ev.AAT).every(x=>x.mayExecute===false&&x.authorization==='NOT_VERIFIED'));
const sha=b=>createHash('sha256').update(b).digest('hex');
function ctxFor(p,e){
  const approval=JSON.parse(p).PG;
  // These fields represent the isolated synthetic artifact scope, not a Git commit or actual permission.
  return {run:'cross-project-shadow',attempt:'attempt1',revision:digest({pgAndRr:sha(p),datEvoAat:sha(e)}),
    policyDigest:digest({approvalArtifact:approval.approvalArtifactDigest,planPackage:approval.planPackageDigest})};
}
const context=ctxFor(pgBytes,evBytes),k=keyFixture(),now=100,nonce='bridge-nonce';
const contract={context,allow:[],requests:[]};
const contractDigest=digest(contract);
const approval=k.sign('approval',{context,contractDigest,nonce,issued:90,expires:120,approved:true});
const receipt=k.sign('host',{context,contractDigest,nonce,approvalDigest:digest(approval),receiptId:'bridge-receipt',
                            finished:99,outcome:'completed',events:[]});
const clock=k.sign('clock',{context,contractDigest,nonce,at:100});
const input={contract,approval,receipt,clock};
const root=mkdtempSync(join(tmpdir(),'dat545-bridge-'));
try {
  const db=join(root,'ledger.db');initializeLedger(db);
  const changedApproval=structuredClone(pg);
  changedApproval.PG.approvalArtifactDigest='sha256:'+'0'.repeat(64);
  const changedEvidence=structuredClone(ev);
  changedEvidence.DAT.matched.verification='passed';
  const variants={
    changedApproval:ctxFor(Buffer.from(JSON.stringify(changedApproval)),evBytes),
    changedEvidence:ctxFor(pgBytes,Buffer.from(JSON.stringify(changedEvidence))),
    matched:context,
  };
  const result=Object.fromEntries(Object.entries(variants).map(([name,expected])=>
    [name,audit(input,expected,k.entries,now,db)]));
  assert.equal(result.changedApproval.reason,'contract-context');
  assert.equal(result.changedEvidence.reason,'contract-context');
  assert.equal(result.matched.verdict,'CONSISTENT');
  assert.ok(Object.values(result).every(r=>!r.mayExecute&&!r.maySkip));
  console.log(JSON.stringify({pgRrArtifactDigest:sha(pgBytes),datEvoAatArtifactDigest:sha(evBytes),
    productionAuthority:'NOT_VERIFIED',actualProductionEvidence:false,results:result},null,2));
}finally{rmSync(root,{recursive:true,force:true});}
