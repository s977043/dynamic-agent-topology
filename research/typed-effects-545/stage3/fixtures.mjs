// New synthetic fixtures only. Public keys and ephemeral private keys are generated in memory.
import { generateKeyPairSync } from 'node:crypto';
import { mkdtempSync, rmSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { digest, envelope, manifest, audit, reuse, initializeLedger } from './stage3.mjs';
import assert from 'node:assert/strict';

export function keyFixture(){
  const entries=[],keys=new Map(),active=new Map();
  function add(role,kid,overrides={}){
    const {publicKey,privateKey}=generateKeyPairSync('ed25519');
    entries.push({kid,role,publicKey:publicKey.export({format:'pem',type:'spki'}),notBefore:1,notAfter:1000,revoked:false,...overrides});
    keys.set(kid,privateKey);active.set(role,kid);
  }
  for(const role of ['approval','host','clock','source','inventory','trace','qa','anchor'])add(role,role+'-v1');
  return {entries,add,sign:(role,payload,kid=active.get(role))=>envelope(role,kid,payload,keys.get(kid))};
}
export function authFixture(k,{attempt='attempt1',nonce='nonce1',receiptId='receipt1',now=100,noEffect=false,mutation='valid'}={}){
  const ctx={run:'run1',attempt,revision:digest('revision1'),policyDigest:digest('policy1')};
  const op={kind:'write',resource:mutation==='invalid-scope'?'synthetic/../outside':'synthetic/file'};
  const contract={context:structuredClone(ctx),allow:noEffect?[]:[op],requests:noEffect?[]:[{id:'event1',op}]};
  const ap={context:structuredClone(ctx),contractDigest:digest(contract),nonce,issued:now-10,expires:mutation==='expired'?now:now+20,approved:true};
  let approval=k.sign('approval',ap);
  if(mutation==='unknown-kid')approval.kid='unknown';
  if(mutation==='wrong-role')approval=k.sign('host',ap);
  const cp={context:structuredClone(ctx),contractDigest:digest(contract),nonce,at:now};
  if(mutation==='stale-clock')cp.at=now-3;
  if(mutation==='future-clock')cp.at=now+1;
  if(mutation==='clock-challenge')cp.nonce='other-nonce';
  const clock=k.sign('clock',cp);
  if(mutation==='clock-signature')clock.signature=Buffer.alloc(64).toString('base64');
  const rp={context:structuredClone(ctx),contractDigest:digest(contract),approvalDigest:digest(approval),nonce,
    receiptId,finished:now-1,outcome:'completed',events:contract.requests.map(row=>({...row,status:'completed'}))};
  if(mutation==='wrong-approval')rp.approvalDigest=digest('other approval');
  if(mutation==='wrong-attempt')rp.context.attempt='attempt2';
  if(mutation==='unknown-outcome')rp.outcome='unknown';
  if(mutation==='event-missing')rp.events=[];
  const receipt=k.sign('host',rp);
  if(mutation==='tampered-signature')receipt.signature=Buffer.alloc(64).toString('base64');
  if(mutation==='receipt-changed')receipt.payload.outcome='failed';
  if(mutation==='contract-change'){
    const other={kind:'write',resource:'synthetic/other'};
    contract.allow=[other];contract.requests=[{id:'event1',op:other}];
  }
  if(mutation==='revision-changed')ctx.revision=digest('revision2');
  return {input:{contract,approval,receipt,clock},ctx,now};
}
export function runAuth(mutation,path){
  const k=keyFixture();
  initializeLedger(path);
  if(mutation==='rotated'){
    k.entries.find(x=>x.role==='approval').revoked=true;
    k.add('approval','approval-v2',{notBefore:90});
  }
  if(mutation==='revoked-approval')k.entries.find(x=>x.role==='approval').revoked=true;
  if(mutation==='revoked-host')k.entries.find(x=>x.role==='host').revoked=true;
  if(mutation==='expired-key')k.entries.find(x=>x.role==='host').notAfter=100;
  if(mutation==='duplicate-key')k.entries.find(x=>x.role==='host').publicKey=k.entries.find(x=>x.role==='approval').publicKey;
  const dispatch=spec=>audit(spec.input,spec.ctx,k.entries,spec.now,path);
  const first=authFixture(k,{mutation,noEffect:mutation==='no-effect'});
  if(['replay-restart','same-attempt','same-nonce','rollback','later-fresh'].includes(mutation)){
    assert.equal(dispatch(first).verdict,'CONSISTENT','first observation must be accepted');
    // audit opens and closes its own DB connection, so the second submission reopens durable state.
    if(mutation==='replay-restart')return dispatch(first);
    if(mutation==='same-attempt')return dispatch(authFixture(k,{nonce:'nonce2',receiptId:'receipt2'}));
    if(mutation==='same-nonce')return dispatch(authFixture(k,{attempt:'attempt2',receiptId:'receipt2'}));
    if(mutation==='rollback')return dispatch(authFixture(k,{attempt:'attempt2',nonce:'nonce2',receiptId:'receipt2',now:90}));
    return dispatch(authFixture(k,{attempt:'attempt2',nonce:'nonce2',receiptId:'receipt2',now:105}));
  }
  return dispatch(first);
}
const baseFiles={test:'dep fn\nbody test',fn:'dep helper\nbody function',helper:'body helper',other:'body unrelated'};
const baseEdges={test:['fn'],fn:['helper'],helper:[],other:[]};
const baseTrace={test:['fn'],fn:['helper'],helper:[]};
export function graphFixture(mutation){
  const k=keyFixture(),ctx={policy:digest('policy'),tool:digest('tool'),input:digest('input'),authority:digest('authority')};
  // Inventory and trace fixtures are authored separately from the parser; not run-derived actual traces.
  function signed(id,files,edges,observed){
    const source=k.sign('source',{id,context:ctx,digests:manifest(files)});
    const sourceDigest=digest(source);
    return {id,context:structuredClone(ctx),files:structuredClone(files),source,
      inventory:k.sign('inventory',{id,sourceDigest,edges}),
      trace:k.sign('trace',{id,sourceDigest,target:'test',observedEdges:observed})};
  }
  let old=signed('old',baseFiles,baseEdges,baseTrace),next=signed('new',baseFiles,baseEdges,baseTrace);
  if(mutation==='unrelated')next=signed('new',{...baseFiles,other:'body changed'},baseEdges,baseTrace);
  if(mutation==='transitive')next=signed('new',{...baseFiles,helper:'body changed'},baseEdges,baseTrace);
  if(mutation==='common-omission'||mutation==='signed-common-omission'){
    const missing={...baseEdges,fn:[]};
    const trace=mutation==='signed-common-omission'?{test:['fn'],fn:[]}:baseTrace;
    old=signed('old',baseFiles,missing,trace);next=signed('new',baseFiles,missing,trace);
  }
  if(mutation==='missing-source')delete next.files.helper;
  if(mutation==='source-tamper')next.files.helper='body changed';
  if(mutation==='trace-extra')next=signed('new',baseFiles,baseEdges,{...baseTrace,other:[]});
  if(mutation==='trace-missing')next=signed('new',baseFiles,baseEdges,{test:['fn'],fn:[]});
  if(mutation==='context')next.context.authority=digest('different');
  if(mutation==='cycle'){
    next=signed('new',{...baseFiles,helper:'dep test\nbody helper'},{...baseEdges,helper:['test']},baseTrace);
  }
  const proof=k.sign('qa',{id:mutation==='qa-mismatch'?'different':'old',target:'test',
    sourceDigest:digest(old.source),inventoryDigest:digest(old.inventory),traceDigest:digest(old.trace),verified:true});
  return {k,ctx,old,next,proof};
}
export function runCases(cases){
  assert.equal(new Set(cases.map(c=>c[0])).size,cases.length);
  return cases.map(([id,kind,mutation,expected,expectedReason])=>{
    const d=mkdtempSync(join(tmpdir(),'dat545-stage3-'));
    try {
      let r;
      if(kind==='auth')r=runAuth(mutation,join(d,'ledger.sqlite'));
      else if(kind==='graph'){
        const {k,ctx,old,next,proof}=graphFixture(mutation);
        r=reuse(old,next,proof,'old','new',ctx,'test',k.entries,100);
      }else throw new Error('unknown case kind');
      return {id,kind,expected,expectedReason,actual:r.verdict,reason:r.reason,mayExecute:r.mayExecute,maySkip:r.maySkip};
    } finally {rmSync(d,{recursive:true,force:true});}
  });
}
export async function concurrentReplay(path){
  initializeLedger(path);
  const k=keyFixture(),f=authFixture(k);
  const data={input:f.input,ctx:f.ctx,keys:k.entries,now:f.now,path};
  const once=()=>new Promise((resolve,reject)=>{
    const w=new Worker(new URL(import.meta.url),{workerData:data});
    w.on('message',resolve);w.on('error',reject);w.on('exit',code=>{if(code!==0)reject(new Error('worker exit '+code));});
  });
  const rows=await Promise.all([once(),once()]);
  assert.ok(rows.every(r=>r.mayExecute===false&&r.maySkip===false));
  assert.equal(rows.find(r=>r.verdict==='HOLD')?.reason,'replay');
  return rows.map(r=>r.verdict).sort();
}
if(!isMainThread&&workerData){
  const d=workerData;
  parentPort.postMessage(audit(d.input,d.ctx,d.keys,d.now,d.path));
}
