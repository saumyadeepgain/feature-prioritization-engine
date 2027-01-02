const fs=require('fs'),engine=require('../../web/models/evidence-v2.js')
const run=require('../models/rag_upgrade/prepare.js')
const resume=process.env.RESUME==='1'
const cached=resume?Math.floor(fs.statSync('train-v2.bin').size/(4*784)):0
if(resume)fs.truncateSync('train-v2.bin',cached*4*784)
const dest=fs.openSync('train-v2.bin',resume?'a':'w')
console.log('resuming',cached)
let width=cached ? 65 : undefined,seen=0
run(process.argv[2],'train',(idx,qa,hit,article)=>{
 if(seen<cached){if(require('../../web/models/rag-engine.js').candidates(idx,qa.question).rows.length)seen++;return}
 let {rows}=engine.extra(idx,qa.question)
 if(!width&&rows.length){width=rows[0].x.length;console.log(width)}
 if(!rows.length)return
 let z=new Float32Array(4+width*12)
 z.set([article,+qa.is_impossible,rows.length,rows.findIndex(hit)])
 rows.forEach((v,i)=>{if(!v.x.every(Number.isFinite)||v.x.length!==width)throw Error('features');z.set(v.x,4+width*i)})
 fs.writeSync(dest,z)
 if(++seen%10000===0)console.log(seen)
})
fs.closeSync(dest)
fs.writeFileSync('shape.json',JSON.stringify({width,seen}))
