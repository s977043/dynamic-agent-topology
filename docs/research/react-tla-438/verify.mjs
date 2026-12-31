import {replay} from './build.mjs'
import {readFileSync as read} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const digest=x=>createHash('sha256').update(x).digest('hex')
const {key,grades,raw}=JSON.parse(read('evidence.json'))
assert.equal(digest(read('inputs.json')),'6b01cb00afc461b2e4d4f60b6e4c435297c48f5c88bd2249c78e7597b2d0e074')
assert.equal(digest(raw.join('\n')+'\n'),'df86c07141723fcd8a6fdc5af8ff2c6c268168c319869fccb4f249b027635fca')
assert.equal(new Set(key.map(x=>x[0])).size,48)
assert.equal(key.length,48)
assert.equal(raw.length,48)
assert.equal(Object.keys(grades).length,48)
const arms='ABCD'.split('').map(arm=>({arm,detected:0,exact:0,fp:0,miss:0}))
const blind=key.map(([id,b,i,a],k)=>{
 assert.equal(b,Math.floor(k/4))
 assert.equal(i,[5,1,3,0,4,2,2,4,0,3,1,5][b])
 assert.equal(a,(b+k)%4)
 const x=arms[a]
 if(raw[k]==='OK'){
  assert.equal(grades[id],'none')
  if(i>=2)x.miss++
  return id+' OK'
 }
 const [seq,nums,symptom]=raw[k].split('|').map(s=>s.trim())
 const r=replay(i,seq.split(' '))
 assert.notDeepEqual(r.a,r.b)
 const exact=String(r.a)===nums.split(/[, ]+/).join(',')
 assert.equal(grades[id],exact?'exact':'symptom-only')
 if(i<2)x.fp++
 else {x.detected++;x.exact+=Number(exact)}
 return [id,seq,nums,symptom,'observed '+r.a].join(' | ')
}).sort()
assert.equal(digest(blind.join('\n')+'\n'),'daeb3ee395edcbce159e9a7795a589883868bd8262b303c0683ba85ff65ca2ca')
console.table(arms)
