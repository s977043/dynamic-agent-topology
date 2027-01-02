// Offline research only. No production credentials, authority, effect execution or CI skipping.
import { createHash, createPublicKey, sign, verify as cryptoVerify } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { lstatSync } from 'node:fs';

const roles=['approval','host','clock','source','inventory','trace','qa','anchor'];
const hex=/^[0-9a-f]{64}$/;
const token=/^[a-z0-9][a-z0-9_-]{0,63}$/;
const resource=/^synthetic\/[a-z0-9_-]+(?:\/[a-z0-9_-]+)*$/;
class Invalid extends Error {}
const req=(v,reason)=>{if(!v)throw new Invalid(reason)};
const plain=v=>v!==null && typeof v==='object' && Object.getPrototypeOf(v)===Object.prototype;
const equal=(a,b)=>canonical(a)===canonical(b);
function ownDataKeys(v,reason){
  req(plain(v),reason);
  const keys=Reflect.ownKeys(v);
  req(keys.every(k=>typeof k==='string'&&(()=>{
    const d=Object.getOwnPropertyDescriptor(v,k);
    return d?.enumerable===true&&Object.hasOwn(d,'value');
  })()),reason);
  return keys;
}
const exact=(v,keys,reason)=>req(equal(ownDataKeys(v,reason).sort(),[...keys].sort()),reason);
const isToken=v=>typeof v==='string'&&token.test(v);
const isHex=v=>typeof v==='string'&&hex.test(v);
const int=v=>Number.isSafeInteger(v)&&v>=0;
function canonical(v){
  if(v===null||typeof v==='string'||typeof v==='boolean')return JSON.stringify(v);
  if(typeof v==='number'){req(Number.isSafeInteger(v),'invalid-json');return JSON.stringify(v);}
  if(Array.isArray(v)){
    req(Object.getPrototypeOf(v)===Array.prototype&&Reflect.ownKeys(v).length===v.length+1,'invalid-json');
    const items=[];
    for(let i=0;i<v.length;i++){
      const d=Object.getOwnPropertyDescriptor(v,String(i));
      req(d?.enumerable===true&&Object.hasOwn(d,'value'),'invalid-json');
      items.push(canonical(d.value));
    }
    return '['+items.join(',')+']';
  }
  return '{'+ownDataKeys(v,'invalid-json').sort().map(k=>JSON.stringify(k)+':'+canonical(Object.getOwnPropertyDescriptor(v,k).value)).join(',')+'}';
}
export const digest=v=>createHash('sha256').update(canonical(v)).digest('hex');
const contentDigest=v=>createHash('sha256').update(v,'utf8').digest('hex');
const signedBytes=(role,kid,payload)=>Buffer.from(canonical({domain:'DAT545-stage3-fixture-v1',role,kid,payload}),'utf8');

// Used only by in-memory ephemeral fixture signers (private keys never persisted).
export function envelope(role,kid,payload,privateKey){
  return {role,kid,payload:structuredClone(payload),signature:sign(null,signedBytes(role,kid,payload),privateKey).toString('base64')};
}
function trust(entries,now){
  req(Array.isArray(entries)&&entries.length>=roles.length&&int(now),'trust-shape');
  canonical(entries);
  const byId=new Map(),fingerprints=new Set();
  for(const entry of entries){
    exact(entry,['kid','role','publicKey','notBefore','notAfter','revoked'],'trust-shape');
    req(isToken(entry.kid)&&roles.includes(entry.role)&&!byId.has(entry.kid)&&
      typeof entry.publicKey==='string'&&int(entry.notBefore)&&int(entry.notAfter)&&entry.notBefore<entry.notAfter&&
      typeof entry.revoked==='boolean','trust-shape');
    const key=createPublicKey(entry.publicKey);
    req(key.asymmetricKeyType==='ed25519'&&key.export({type:'spki',format:'pem'})===entry.publicKey,'key-type');
    const fingerprint=createHash('sha256').update(key.export({type:'spki',format:'der'})).digest('hex');
    req(!fingerprints.has(fingerprint),'key-separation');
    fingerprints.add(fingerprint);byId.set(entry.kid,{...entry,key});
  }
  req(roles.every(r=>[...byId.values()].some(k=>k.role===r)),'trust-roles');
  return {byId,now};
}
function verify(env,role,t){
  exact(env,['role','kid','payload','signature'],'envelope-shape');
  const k=t.byId.get(env.kid);
  req(env.role===role&&k?.role===role,'key-role');
  req(!k.revoked&&k.notBefore<=t.now&&t.now<k.notAfter,'key-inactive');
  req(typeof env.signature==='string','signature');
  const bytes=Buffer.from(env.signature,'base64');
  req(bytes.length===64&&bytes.toString('base64')===env.signature&&
    cryptoVerify(null,signedBytes(role,env.kid,env.payload),k.key,bytes),'signature');
  return env.payload;
}
function keyAt(env,at,t){
  const key=t.byId.get(env.kid);
  req(key&&int(at)&&key.notBefore<=at&&at<key.notAfter,'key-event-time');
}
const answer=(verdict,reason)=>({verdict,reason,mayExecute:false,maySkip:false});
const failure=e=>answer('HOLD',e instanceof Invalid?e.message:'invalid-input');
function context(ctx){
  exact(ctx,['run','attempt','revision','policyDigest'],'context-shape');
  req(isToken(ctx.run)&&isToken(ctx.attempt)&&isHex(ctx.revision)&&isHex(ctx.policyDigest),'context-shape');
}
function operation(op){
  exact(op,['kind','resource'],'operation');
  req(['read','write'].includes(op.kind)&&typeof op.resource==='string'&&resource.test(op.resource),'operation');
}
function contractCheck(c,ctx){
  exact(c,['context','allow','requests'],'contract-shape');
  req(equal(c.context,ctx),'contract-context');
  req(Array.isArray(c.allow)&&Array.isArray(c.requests),'contract-shape');
  for(const op of c.allow)operation(op);
  const allowed=new Set(c.allow.map(canonical));req(allowed.size===c.allow.length,'operation-duplicate');
  const ids=new Set();
  for(const row of c.requests){
    exact(row,['id','op'],'request-shape');operation(row.op);
    req(isToken(row.id)&&!ids.has(row.id)&&allowed.has(canonical(row.op)),'request-scope');
    ids.add(row.id);
  }
}
// Ledger is created explicitly by the fixture runner; audit fails closed if the file/schema is absent.
// This only records an observation in a disposable SQLite DB; not a production execution ledger.
export function initializeLedger(path){
  const db=new DatabaseSync(path);
  try {db.exec('PRAGMA busy_timeout=3000; CREATE TABLE IF NOT EXISTS consumed(run TEXT NOT NULL,attempt TEXT NOT NULL,nonce TEXT NOT NULL UNIQUE,receipt TEXT NOT NULL UNIQUE,PRIMARY KEY(run,attempt)); CREATE TABLE IF NOT EXISTS clock_state(id INTEGER PRIMARY KEY CHECK(id=1), high INTEGER NOT NULL); INSERT OR IGNORE INTO clock_state VALUES(1,0);');}
  finally {db.close();}
}
function ledgerState(db){
  req(db.prepare("SELECT count(*) AS n FROM sqlite_schema WHERE type='trigger'").get().n===0,'ledger-schema');
  const row=db.prepare('SELECT high FROM clock_state WHERE id=1').get();
  req(row&&int(row.high),'ledger-error');
  const entries=db.prepare('SELECT run,attempt,nonce,receipt FROM consumed ORDER BY run,attempt').all().map(r=>({...r}));
  req(entries.every(r=>Object.values(r).every(isToken)),'ledger-error');
  return {high:row.high,entries};
}
function stateDigest(state){return digest(state);}
function anchorCheck(db,anchor,t){
  exact(anchor,['checkpoint','expectedLedgerId','expectedSequence'],'anchor-shape');
  req(isToken(anchor.expectedLedgerId)&&int(anchor.expectedSequence),'anchor-shape');
  const p=verify(anchor.checkpoint,'anchor',t),s=ledgerState(db);
  req(equal(p,{ledgerId:anchor.expectedLedgerId,sequence:anchor.expectedSequence,stateDigest:stateDigest(s)})
    &&s.entries.length===anchor.expectedSequence,'anchor-mismatch');
}
// Read-only snapshot for an independently controlled fixture signer, not an external anchor service.
export function ledgerCheckpoint(path,ledgerId){
  req(isToken(ledgerId)&&lstatSync(path).isFile(),'ledger-error');
  const db=new DatabaseSync(path,{readOnly:true});
  try{
    db.exec('BEGIN');
    const state=ledgerState(db);
    return {ledgerId,sequence:state.entries.length,stateDigest:stateDigest(state)};
  }finally{db.close();}
}
function consume(path,ctx,nonce,receipt,now,t,anchor){
  let db,active=false;
  try{
    // DatabaseSync would create a missing file; explicitly require existing ledger.
    req(lstatSync(path).isFile(),'ledger-error');
    db=new DatabaseSync(path,{readOnly:false});
    db.exec('PRAGMA busy_timeout=3000; BEGIN IMMEDIATE');active=true;
    const state=ledgerState(db);
    if(anchor!==undefined)anchorCheck(db,anchor,t);
    req(now>=state.high,'clock-rollback');
    const existing=db.prepare('SELECT 1 FROM consumed WHERE (run=? AND attempt=?) OR nonce=? OR receipt=?').get(ctx.run,ctx.attempt,nonce,receipt);
    req(!existing,'replay');
    db.prepare('INSERT INTO consumed VALUES(?,?,?,?)').run(ctx.run,ctx.attempt,nonce,receipt);
    db.prepare('UPDATE clock_state SET high=? WHERE id=1').run(now);
    const inserted=db.prepare('SELECT nonce,receipt FROM consumed WHERE run=? AND attempt=?').get(ctx.run,ctx.attempt);
    req(inserted&&inserted.nonce===nonce&&inserted.receipt===receipt&&
      db.prepare('SELECT high FROM clock_state WHERE id=1').get()?.high===now,'ledger-postcondition');
    db.exec('COMMIT');active=false;
  }catch(e){
    if(active)try{db.exec('ROLLBACK')}catch{}
    if(e instanceof Invalid)throw e;
    throw new Invalid('ledger-error');
  }finally{if(db)db.close();}
}
function auditInternal(input,expectedContext,trustedKeys,trustedNow,ledgerPath,anchor){
  try{
    const t=trust(trustedKeys,trustedNow);
    context(expectedContext);
    exact(input,['contract','approval','receipt','clock'],'input-shape');
    const c=input.contract,cd=digest(c);contractCheck(c,expectedContext);
    const a=verify(input.approval,'approval',t);
    exact(a,['context','contractDigest','nonce','issued','expires','approved'],'approval-shape');
    req(equal(a.context,expectedContext)&&a.contractDigest===cd&&isToken(a.nonce)&&a.approved===true,'approval-binding');
    const clock=verify(input.clock,'clock',t);
    exact(clock,['context','contractDigest','nonce','at'],'clock-shape');
    req(equal(clock.context,expectedContext)&&clock.contractDigest===cd&&clock.nonce===a.nonce,'clock-binding');
    req(int(clock.at)&&clock.at<=trustedNow&&trustedNow-clock.at<=2,'clock-freshness');
    req(int(a.issued)&&int(a.expires)&&a.issued<=clock.at&&trustedNow<a.expires,'approval-time');
    const r=verify(input.receipt,'host',t);
    exact(r,['context','contractDigest','approvalDigest','nonce','receiptId','finished','outcome','events'],'receipt-shape');
    req(equal(r.context,expectedContext)&&r.contractDigest===cd&&r.approvalDigest===digest(input.approval)&&
        r.nonce===a.nonce&&isToken(r.receiptId),'receipt-binding');
    req(int(r.finished)&&a.issued<=r.finished&&r.finished<=clock.at&&r.outcome==='completed','receipt-outcome');
    req(equal(r.events,c.requests.map(row=>({...row,status:'completed'}))),'receipt-events');
    // A key active at verification time may not yet have been valid at signing/observation time.
    keyAt(input.approval,a.issued,t);
    keyAt(input.receipt,r.finished,t);
    keyAt(input.clock,clock.at,t);
    consume(ledgerPath,expectedContext,a.nonce,r.receiptId,trustedNow,t,anchor);
    return answer('CONSISTENT','verified-synthetic');
  }catch(e){return failure(e);}
}

export function audit(input,expectedContext,trustedKeys,trustedNow,ledgerPath){
  return auditInternal(input,expectedContext,trustedKeys,trustedNow,ledgerPath,undefined);
}
// Simulated out-of-band current checkpoint required; not a production authority or automatic checkpoint writer.
export function auditAnchored(input,expectedContext,trustedKeys,trustedNow,ledgerPath,anchor){
  if(anchor===undefined)return answer('HOLD','anchor-missing');
  return auditInternal(input,expectedContext,trustedKeys,trustedNow,ledgerPath,anchor);
}
function graphContext(ctx){
  exact(ctx,['policy','tool','input','authority'],'graph-context');
  req(Object.values(ctx).every(isHex),'graph-context');
}
// Independent extractor for a deliberately tiny synthetic grammar; not a language/dependency analyzer.
export function extract(files){
  req(ownDataKeys(files,'source-shape').length>0,'source-shape');
  const edges={};
  for(const [name,body] of Object.entries(files)){
    req(isToken(name)&&typeof body==='string'&&body.length>0,'source-shape');
    const deps=[];let bodies=0;
    for(const line of body.split('\n')){
      if(/^dep [a-z0-9][a-z0-9_-]{0,63}$/.test(line))deps.push(line.slice(4));
      else if(/^body [a-zA-Z0-9 _-]+$/.test(line))bodies++;
      else throw new Invalid('source-grammar');
    }
    req(bodies>0&&new Set(deps).size===deps.length&&deps.every(d=>Object.hasOwn(files,d)),'source-grammar');
    // Avoid prototype-affecting keys (token allows "constructor").
    Object.defineProperty(edges,name,{value:deps.sort(),enumerable:true,configurable:true,writable:true});
  }
  const active=new Set(),visited=new Set();
  function visit(n){
    req(!active.has(n),'cycle');if(visited.has(n))return;
    active.add(n);for(const d of edges[n])visit(d);active.delete(n);visited.add(n);
  }
  Object.keys(edges).forEach(visit);
  return edges;
}
export function manifest(files){
  req(ownDataKeys(files,'source-shape').length>0,'source-shape');
  return Object.fromEntries(Object.entries(files).map(([k,v])=>{
    req(isToken(k)&&typeof v==='string','source-shape');return [k,contentDigest(v)];
  }));
}
export function closure(edges,target){
  req(isToken(target)&&Object.hasOwn(edges,target),'target');
  const found=new Set();
  function visit(n){if(found.has(n))return;found.add(n);for(const d of edges[n])visit(d);}
  visit(target);
  return Object.fromEntries([...found].sort().map(n=>[n,edges[n]]));
}
function verifiedGraph(s,id,ctx,target,t){
  exact(s,['id','context','files','source','inventory','trace'],'snapshot-shape');
  req(s.id===id&&equal(s.context,ctx),'snapshot-context');
  const src=verify(s.source,'source',t),m=manifest(s.files);
  req(equal(src,{id,context:ctx,digests:m}),'source-manifest');
  const edges=extract(s.files),sd=digest(s.source);
  const inv=verify(s.inventory,'inventory',t);
  req(equal(inv,{id,sourceDigest:sd,edges}),'inventory-extraction');
  const cl=closure(edges,target);
  const tr=verify(s.trace,'trace',t);
  req(equal(tr,{id,sourceDigest:sd,target,observedEdges:cl}),'trace-coverage');
  return Object.fromEntries(Object.entries(cl).map(([n,deps])=>[n,{deps,digest:m[n]}]));
}
export function reuse(old,next,proof,oldId,newId,expectedContext,target,trustedKeys,trustedNow){
  try{
    const t=trust(trustedKeys,trustedNow);graphContext(expectedContext);
    req(isToken(oldId)&&isToken(newId)&&oldId!==newId,'snapshot-id');
    const a=verifiedGraph(old,oldId,expectedContext,target,t),b=verifiedGraph(next,newId,expectedContext,target,t);
    const p=verify(proof,'qa',t);
    req(equal(p,{id:oldId,target,sourceDigest:digest(old.source),inventoryDigest:digest(old.inventory),
      traceDigest:digest(old.trace),verified:true}),'qa-binding');
    req(equal(a,b),'dependency-delta');
    return answer('CANDIDATE','independent-synthetic-closure');
  }catch(e){return failure(e);}
}
