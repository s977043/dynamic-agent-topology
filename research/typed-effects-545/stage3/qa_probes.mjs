// Reproduce independent findings and characterize remaining trust boundaries.
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, copyFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { audit, auditAnchored, initializeLedger, ledgerCheckpoint, digest, manifest, reuse } from './stage3.mjs';
import { authFixture, keyFixture, graphFixture, concurrentReplay } from './fixtures.mjs';

const root=mkdtempSync(join(tmpdir(),'dat545-stage3-probes-'));
const outcome={};
function checked(res,verdict,reason){
  assert.equal(res.verdict,verdict);
  if(reason)assert.equal(res.reason,reason);
  assert.equal(res.mayExecute,false);assert.equal(res.maySkip,false);
  return res;
}
try {
  for(const role of ['approval','host','clock']){
    const k=keyFixture(),f=authFixture(k,{mutation:role==='clock'?'valid':'valid'});
    // Signing event predates key validity, but the key is active at verifier time.
    if(role==='clock'){
      const payload={...f.input.clock.payload,at:99};
      f.input.clock=k.sign('clock',payload);
    }
    k.entries.find(e=>e.role===role).notBefore=100;
    const db=join(root,'key-'+role+'.db');initializeLedger(db);
    outcome['preValidity_'+role]=checked(audit(f.input,f.ctx,k.entries,f.now,db),'HOLD','key-event-time');
  }
  {
    const k=keyFixture(),f=authFixture(k,{noEffect:true}),db=join(root,'canonical.db');
    initializeLedger(db);
    const bad=Array(1);bad.any='x';f.input.receipt.payload.events=bad;
    outcome.sparseArray=checked(audit(f.input,f.ctx,k.entries,f.now,db),'HOLD','invalid-json');
    const g=authFixture(k,{noEffect:true});
    Object.defineProperty(g.input.receipt.payload,'hidden',{value:'extra',enumerable:false});
    outcome.hiddenProperty=checked(audit(g.input,g.ctx,k.entries,g.now,db),'HOLD','invalid-json');
    const h=authFixture(k,{noEffect:true});
    Object.defineProperty(h.input.receipt.payload,'outcome',{get(){throw new Error('getter executed')},enumerable:true});
    outcome.accessor=checked(audit(h.input,h.ctx,k.entries,h.now,db),'HOLD','invalid-json');
  }
  {
    const k=keyFixture(),f=authFixture(k),db=join(root,'trigger.db');initializeLedger(db);
    const conn=new DatabaseSync(db);
    conn.exec('CREATE TRIGGER erase AFTER INSERT ON consumed BEGIN DELETE FROM consumed; END;');conn.close();
    outcome.trigger=checked(audit(f.input,f.ctx,k.entries,f.now,db),'HOLD','ledger-schema');
    const missing=join(root,'missing.db');
    outcome.missingLedger=checked(audit(f.input,f.ctx,k.entries,f.now,missing),'HOLD','ledger-error');
    assert.equal(existsSync(missing),false);
  }
  {
    const k=keyFixture(),f=authFixture(k),db=join(root,'rollback.db'),snapshot=join(root,'old.db');
    initializeLedger(db);copyFileSync(db,snapshot);
    const checkpoint=()=>{const payload=ledgerCheckpoint(db,'ledger1');return {
      checkpoint:k.sign('anchor',payload),expectedLedgerId:'ledger1',expectedSequence:payload.sequence};};
    const at0=checkpoint();
    outcome.anchoredInitial=checked(auditAnchored(f.input,f.ctx,k.entries,f.now,db,at0),'CONSISTENT','verified-synthetic');
    const current=checkpoint();
    const next=authFixture(k,{attempt:'attempt2',nonce:'nonce2',receiptId:'receipt2',now:105});
    outcome.staleAnchor=checked(auditAnchored(next.input,next.ctx,k.entries,next.now,db,at0),'HOLD','anchor-mismatch');
    outcome.anchoredNext=checked(auditAnchored(next.input,next.ctx,k.entries,next.now,db,current),'CONSISTENT','verified-synthetic');
    const latest=checkpoint();
    copyFileSync(snapshot,db);
    outcome.rollbackWithCurrentAnchor=checked(auditAnchored(f.input,f.ctx,k.entries,f.now,db,latest),'HOLD','anchor-mismatch');
    outcome.missingAnchor=checked(auditAnchored(f.input,f.ctx,k.entries,f.now,db),'HOLD','anchor-missing');
    // The local verifier cannot recognize a globally stale checkpoint if the caller itself supplies stale trusted state.
    outcome.rollbackWithStaleExternalState=checked(auditAnchored(f.input,f.ctx,k.entries,f.now,db,at0),'CONSISTENT','verified-synthetic');
  }
  {
    const {k,ctx,old,next}=graphFixture('unchanged');
    for(const [s,changed] of [[old,false],[next,true]]){
      // The synthetic DSL only recognizes explicit "dep" lines; body semantics are opaque.
      s.files.fn='body implicit helper usage';
      if(changed)s.files.helper='body changed';
      s.source=k.sign('source',{id:s.id,context:ctx,digests:manifest(s.files)});
      const sd=digest(s.source);
      s.inventory=k.sign('inventory',{id:s.id,sourceDigest:sd,edges:{test:['fn'],fn:[],helper:[],other:[]}});
      s.trace=k.sign('trace',{id:s.id,sourceDigest:sd,target:'test',observedEdges:{test:['fn'],fn:[]}});
    }
    const proof=k.sign('qa',{id:'old',target:'test',sourceDigest:digest(old.source),
      inventoryDigest:digest(old.inventory),traceDigest:digest(old.trace),verified:true});
    outcome.implicitDependency=checked(reuse(old,next,proof,'old','new',ctx,'test',k.entries,100),'CANDIDATE','independent-synthetic-closure');
  }
  outcome.concurrent=await concurrentReplay(join(root,'race.db'));
  console.log(JSON.stringify(outcome,null,2));
}finally{rmSync(root,{recursive:true,force:true});}
