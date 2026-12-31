import {stageProfile,checkModule,withScratch} from '@0no-co/react-tla'
import assert from 'node:assert/strict'
// A starts before the trace. X cancels it, B retries, C supersedes B.
// a/b/c are late callbacks. U/M detach and reattach subscriber 2.
// P/R buffer and flush publications to subscriber 1. Each event once.
const alphabet='XBCabcUMPR'
const before={B:'X',C:'B',b:'B',c:'C',M:'U',R:'P'}
const cases=['clean','late','lost','duplicate','detached']
function simulate(t,fault){
 let current='a',mounted=true,paused=false,pending='',cache='',one='',two=''
 for(const e of t){
  if(e==='X'){current='';pending=''}
  if(e==='B'||e==='C'){current=e.toLowerCase();pending=''}
  if(e==='U')mounted=false
  if(e==='M')mounted=true
  if(e==='P')paused=true
  if(e==='R'){
   paused=false
   if(!(fault==='lost'&&!mounted&&pending==='c'))one+=pending
   if(fault==='duplicate'&&mounted&&pending==='c'&&t.indexOf('M')<t.indexOf('R')&&t.includes('M'))one+=pending
   pending=''
  }
  if('abc'.includes(e)&&(e===current||(fault==='late'&&e==='a'&&current==='c'&&cache==='c'))){
   cache=e
   if(paused)pending=e
   else one+=e
   if(mounted||(fault==='detached'&&paused&&e==='c'))two+=e
  }
 }
 return [cache,one,two].join('/')
}
// Independent history oracle: outputs are callback IDs in publication order.
function expected(t){
 const pos=e=>t.indexOf(e),active=(i,start,end)=>pos(start)>=0&&pos(start)<i&&(pos(end)<0||i<pos(end))
 let cache='',one='',two=''
 for(const [i,e] of [...t].entries()){
  if(e==='R'){
   const latest=pos('C')>=0&&pos('C')<i?'c':pos('B')>=0&&pos('B')<i?'b':pos('X')>i?'a':''
   if(latest&&pos(latest)>pos('P')&&pos(latest)<i)one+=latest
  }
  if((e==='a'&&(pos('X')<0||i<pos('X')))||(e==='b'&&active(i,'B','C'))||e==='c'){
   cache=e
   if(!active(i,'P','R'))one+=e
   if(!active(i,'U','M'))two+=e
  }
 }
 return [cache,one,two].join('/')
}
let total=0
const hits=cases.map(()=>({count:0}))
function visit(t){
 if(t.length===10){
  total++
  const want=expected(t)
  cases.forEach((f,i)=>{
   const actual=simulate(t,f)
   if(actual!==want){if(!hits[i].count)Object.assign(hits[i],{t,want,actual});hits[i].count++}
  })
  return
 }
 for(const e of alphabet)if(!t.includes(e)&&(!before[e]||t.includes(before[e])))visit(t+e)
}
visit('')
console.log(total,hits)
assert.equal(total,22680)
assert.deepEqual(hits.map(h=>h.count),[0,5040,1460,4760,2400])
// Independent TLA+ reachability of the four activation conditions.
// This checks feasibility, not equivalence of the JS outputs.
const source=String.raw`---- MODULE Schedule ----
VARIABLES done, buffered
Events == {"X","B","C","a","b","c","U","M","P","R"}
Seen(e) == e \in done
Enabled(e) == /\ ~Seen(e)
              /\ (e="B" => Seen("X"))
              /\ (e="C" => Seen("B"))
              /\ (e="b" => Seen("B"))
              /\ (e="c" => Seen("C"))
              /\ (e="M" => Seen("U"))
              /\ (e="R" => Seen("P"))
Init == done = {} /\ buffered = FALSE
Next == \E e \in Events : Enabled(e) /\ done' = done \cup {e} /\ buffered' = (IF e="c" THEN Seen("P") /\ ~Seen("R") ELSE IF e="R" THEN FALSE ELSE buffered)
Spec == Init /\ [][Next]_<<done,buffered>>
clean == Seen("c") => Seen("C")
lost == ~(Enabled("R") /\ buffered /\ Seen("U") /\ ~Seen("M"))
duplicate == ~(Enabled("R") /\ buffered /\ Seen("M"))
late == ~(Enabled("a") /\ Seen("c"))
detached == ~(Enabled("c") /\ Seen("P") /\ ~Seen("R") /\ Seen("U") /\ ~Seen("M"))
====
`
for(const name of cases){
 withScratch('schedule-',dir=>{
 stageProfile(dir,'Schedule',source,'SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\nINVARIANT '+name+'\n')
 const r=checkModule('Schedule.tla','Schedule.cfg',dir,1,[])
 console.log(name,r.status)
 if(name==='clean')assert.equal(r.status,0,r.output)
 else assert(r.status===12&&r.output.includes('Invariant '+name+' is violated'),r.output)
 })
}
