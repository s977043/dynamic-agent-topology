import {readFileSync} from 'node:fs'
import {runInNewContext} from 'node:vm'
const source=readFileSync(new URL('./build.mjs',import.meta.url),'utf8')
const reducers=runInNewContext(source.slice(source.indexOf('const code='),source.indexOf('const zero='))+';variants.map(v=>eval(v))')
const counts=Array(7).fill(0)
const results=Array.from(reducers,()=>({state:0,visible:0,shown:0,count:0}))
function visit(t,states){
 counts[t.length]++
 const last=t.findLastIndex(x=>x.startsWith('S'))
 const id=last<0?0:+t[last][1]
 const paused=t.lastIndexOf('P')>t.lastIndexOf('R')
 const publications=[]
 let pending=0
 for(let i=1;i<=id;i++){
  const finish=t.indexOf('F'+i)
  if(finish<0)continue
  const supersede=t.indexOf('S'+(i+1))
  if(supersede>=0&&supersede<finish)continue
  const wait=t.lastIndexOf('P',finish)>t.lastIndexOf('R',finish)
  const publish=wait?t.indexOf('R',finish):finish
  if(publish<0){if(i===id)pending=i}
  else if(supersede<0||publish<supersede)publications.push(i)
 }
 const ref=[id,+paused,pending,publications.at(-1)??0,publications.length]
 states.forEach((s,i)=>{
 const r=results[i]
 const shown=s[3]!==ref[3],count=s[4]!==ref[4]
 for(const [k,bad] of Object.entries({state:s.some((x,j)=>x!==ref[j]),visible:shown||count,shown,count})){
 if(bad){r[k]++;const key=k+'Witness';if(!r[key]||r[key].t.length>t.length)r[key]={t,s,ref}}
 }
 })
 if(t.length===6)return
 const options=['X','V',paused?'R':'P']
 if(id<2)options.push('S'+(id+1))
 for(let i=1;i<=id;i++)if(!t.includes('F'+i))options.push('F'+i)
 for(const e of options)visit([...t,e],states.map((s,i)=>reducers[i](s,e)))
}
visit([],Array.from(reducers,()=>[0,0,0,0,0]))
console.log(JSON.stringify({counts,total:counts.reduce((a,b)=>a+b),results}))
