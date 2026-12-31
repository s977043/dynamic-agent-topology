import {withScratch,stageProfile,checkModule} from '@0no-co/react-tla'
import {writeFileSync as save} from 'node:fs'
import assert from 'node:assert/strict'
const spec='A UI reducer starts at [current,paused,pending,shown,count]=[0,0,0,0,0]. S1/S2 start distinct requests once each in order, including while paused. F1/F2 finish the corresponding started request once, in either order. P pauses, R resumes (alternate starting P), X invalid completion, V redraw. Only latest valid completion publishes its id once; while paused defer it until R unless superseded. Keep previous display until publication. Count publications. V and X must be inert. Up to 6 events.'
const table='Invariant table: S clears pending; old F and X preserve all; current F paused buffers only, active publishes; R consumes pending once and clears, otherwise no publish; P,V preserve shown and count.'
const code=`([c,p,q,v,n],e)=>{
let id=Number(e[1]||0)
if(e[0]=='S')return [id,p,0,v,n]
if(e=='P')p=1
if(e=='R'){p=0;if(q){v=q;n++;q=0}}
if(e[0]=='F'&&id==c){if(p)q=id;else{v=id;n++}}
return [c,p,q,v,n]}`
const variants=[code,code.replace("if(e=='P')","if(e=='V')return [c,p,q,v,n];if(e=='P')"),code.replace("n++;q=0","n++;q=v"),code.replace('p,0,v','p,0,v').replace('if(p)q=id','if(p)q=v'),code.replace("if(e[0]=='F'", "if(e=='X'&&p&&c)q=c;if(e[0]=='F'"),code.replace('[id,p,0','[id,p,q')]
const zero=[0,0,0,0,0]
function ref([c,p,q,v,n],e){
 if(e.startsWith('S'))return [+e[1],p,0,v,n]
 if(e==='P')return [c,1,q,v,n]
 if(e==='R')return [c,0,0,q||v,n+Number(!!q)]
 if(e==='F'+c)return p?[c,p,c,v,n]:[c,p,0,c,n+1]
 return [c,p,q,v,n]
}
const actions='S1 S2 F1 F2 P R X V'.split(' ')
function legal(t,e){
 if(e==='P'||e==='R')return t.filter(x=>'PR'.includes(x)).length%2===Number(e==='R')
 if(e==='X'||e==='V')return true
 return !t.includes(e)&&(e==='S1'||t.includes(e==='S2'?'S1':'S'+e[1]))
}
const same=(a,b)=>String(a)===String(b)
export function replay(i,t){
 let a=zero,b=zero,h=[]
 const step=eval(variants[i])
 for(const e of t){assert(legal(h,e)&&h.length<6);h.push(e);a=step(a,e);b=ref(b,e)}
 return {a,b}
}
const data=[]
for(const [i,src] of variants.entries()){
 const step=eval(src), nodes=[{t:[],a:zero,b:zero}], edges=[], seen=new Map()
 let witness=null
 for(const [j,{t,a,b}] of nodes.entries()){
 if(!same(a,b)&&!witness)witness={t,a,b}
 if(t.length===6)continue
 for(const e of actions)if(legal(t,e)){
 let z={t:t.concat(e),a:step(a,e),b:ref(b,e)}
 let k=JSON.stringify([z.t.length,z.t.filter(x=>x.length===2).sort(),z.a,z.b])
 if(!seen.has(k)){seen.set(k,nodes.length);nodes.push(z)}
 edges.push([j,seen.get(k)])
 }}
 const bad=nodes.flatMap(({a,b},j)=>same(a,b)?[]:[j])
 const tla='---- MODULE UI ----\nVARIABLE s\nInit == s=0\nNext == '+nodes.map((_,k)=>" (s="+k+" /\\ s' \\in {"+edges.filter(([x])=>x===k).map(x=>x[1]).join(',')+"})").join(' \\/ ')+'\nSpec == Init /\\ [][Next]_s\nSafe == s \\notin {'+bad.join(',')+'}\n====\n'
 const cfg='SPECIFICATION Spec\nCHECK_DEADLOCK FALSE\nINVARIANT Safe\n'
 withScratch('dat-',dir=>{
 stageProfile(dir,'UI',tla,cfg)
 const res=checkModule('UI.tla','UI.cfg',dir,1,[])
 console.log(i,nodes.length,res.status,witness)
 if(res.status!== (i<2?0:12))throw Error(res.output.slice(-500))
 if(i>=2)assert(res.output.includes('Invariant Safe is violated'))
 save('check'+i+'.txt',res.output)
 })
 const tests=['S1 F1','S1 S2 F2 F1','S1 V F1 V','P S1 R F1','S1 X F1'].map(s=>{let {a,b}=replay(i,s.split(' '));assert(same(a,b));return s+'='+a}).join('; ')
 const levels=[spec+'\n'+src,'QA '+tests,table,'Finite graph check: '+nodes.length+' states. '+(witness?JSON.stringify(witness):'no mismatch within bounds')]
 data.push(levels.map((_,k)=>levels.slice(0,k+1).join('\n')))
}
save('inputs.json',JSON.stringify(data))
