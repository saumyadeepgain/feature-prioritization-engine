'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert')
const root=path.join(__dirname,'../../web/models/')
const reader=require(root+'rag-engine.js'),v2=require(root+'evidence-v2.js')
const run=require('../models/rag_upgrade/prepare.js')
const load=name=>JSON.parse(fs.readFileSync(root+name+'.js','utf8').split('=')[1].trim().slice(0,-1))
const model=load('evidence-net'),old=load('rag-weights')
const names=['previous','previousStrict','balanced','coverage','strict','recall','forced']
const modes=Object.fromEntries(names.map(k=>[k,{hit:0,accepted:0,rejected:0}]))
function ask(idx,q){
 const p=reader.search(idx,q,old),b=v2.search(idx,q,model)
 return {previous:p.answer,previousStrict:p.rows[0]?.score>=old.strict?p.rows[0]:null,
    ...Object.fromEntries(Object.entries(model.thresholds).map(([k,t])=>[k,b.confidence>=t?b.rows[0]:null])),forced:b.rows[0]}
}
let supported=0,unsupported=0
run(process.argv[2],'dev',(idx,qa,hit)=>{
 qa.is_impossible?unsupported++:supported++
 for(const [name,row] of Object.entries(ask(idx,qa.question))){
  const m=modes[name]
  if(qa.is_impossible)m.rejected+=+!row
  else {m.hit+=+!!hit(row);m.accepted+=+!!row}
 }
})
assert.equal(supported,5928);assert.equal(unsupported,5945)
for(const m of Object.values(modes)){
 m.evidenceRecall=m.hit/supported
 m.rejectionRate=m.rejected/unsupported
 m.precision=m.hit/Math.max(1,m.accepted+unsupported-m.rejected)
 m.combined=(m.hit+m.rejected)/(supported+unsupported)
}
const words=s=>s.toLowerCase().match(/[a-z0-9]+/g)||[]
function score(a,b){
 let x=words(a),y=words(b),n=x.length+y.length,k=0
 for(let token of x){let i=y.indexOf(token);if(i>=0){k++;y.splice(i,1)}}
 return 2*k/Math.max(1,n)
}
const all=['finance','legal','biomedical'].flatMap(d=>JSON.parse(fs.readFileSync(path.join(process.argv[3],d+'_10.json'))))
const docs=all.flatMap(d=>d.documents),index=reader.prepare(docs)
const domain=Object.fromEntries(names.map(k=>[k,{answered:0,paired:0,tokenF1:0}]))
for(const d of all){
 for(const [k,row] of Object.entries(ask(index,d.question))){
  domain[k].answered+=+!!row
  domain[k].paired+=+(!!row&&d.documents.includes(docs[row.doc]))
  domain[k].tokenF1+=score(row?.text||'',d.ground_truth)/all.length
 }
}
const {train,val,thresholds,epoch}=model
const result={supported,unsupported,train,val,thresholds,epoch,modes,domain,questions:all.length}
console.log(result)
fs.writeFileSync(root+'rag-v2.json',JSON.stringify(result,null,2)+'\n')
