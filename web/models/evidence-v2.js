'use strict';
// Shared by training, held-out benchmarks and the browser. No remote inference.
const EvidenceV2=(()=>{
 const engine=typeof module==='undefined'?EvidenceReader:require('./rag-engine.js')
 const tokens=t=>t.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]
 const overlap=(arr,set)=>arr.length?arr.filter(x=>set.has(x)).length/arr.length:0
 const rel=(a,b)=>a/Math.max(1,b)
 function extra(index,q){
  const pack=engine.candidates(index,q),rows=pack.rows
  if(!rows.length)return pack
  const original=tokens(q)
  const key=original.filter(w=>w.length>2&&!/^(where|how|what|when|who|why|did|does|which|that|were|the|was|has|many|and|from|are|for|can|would|could|was|this|with|about|whose|whom|have|had|will|during|been|name|into|one)$/.test(w))
  const qnums=key.filter(w=>/\d/.test(w))
  const names=(q.slice(1).match(/\b[A-Z][\p{L}\d-]*/gu)||[]).map(w=>w.toLowerCase())
  const variants=key.filter(w=>w.length>=4).map(w=>w.slice(0,4))
  const neg=/\b(no|not|never|without|except|neither|least|failed|cannot|none)\b/i
  const qset=new Set(original)
  const questionTypes=[/^(who|whose|whom)/i,/^(where|in what city)/i,/^when/i,/^why/i,/^how/i,/^what/i,/^which/i,/\b(how many|what year|when|how much|percentage|how long)\b/i]
  let max2=rows[1]?.lexical||0
  const summaries=new Map()
  for(let i=0;i<rows.length;i++){
   const r=rows[i],words=tokens(r.text),set=new Set(words)
   const d=index.documents.entries[r.doc]
   if(!summaries.has(r.doc)){
    let doc=new Set(d.words),stm=new Set([...doc].map(t=>t.slice(0,4)))
    summaries.set(r.doc,[overlap(variants,stm),overlap(qnums,doc),overlap(names,doc),rel(original.length,d.words.length),rows.filter(v=>v.doc===r.doc).length/12])
   }
   let size=words.length,count=0,longest=0,run=0,newNames=0
   for(const t of words){if(qset.has(t)){run++;count++;longest=Math.max(run,longest)}else run=0}
   for(const t of r.text.match(/\b[A-Z][\p{L}\d-]*/gu)||[])if(!qset.has(t.toLowerCase()))newNames++
   const unique=words.filter(w=>!qset.has(w))
   const gaps=key.filter(t=>!set.has(t))
   const n=words.filter(t=>/\d/.test(t)&&!qset.has(t)).length
   const next=rows[i+1]
   r.x=[...r.features,...summaries.get(r.doc),...questionTypes.map(t=>+t.test(q)),
     overlap(key,set),overlap(qnums,set),overlap(names,set),overlap(variants,new Set(words.map(t=>t.slice(0,4)))),
     rel(longest,original.length),rel(count,size),rel(size,original.length+size),
     rel(gaps.length,key.length),Math.min(1,gaps.length/4),Math.min(1,unique.length/10),
     Math.min(n,3)/3,Math.min(newNames,4)/4,+neg.test(q),+neg.test(r.text),+/\b(by|because|due to|since|as a result)\b/i.test(r.text),
     +/\b(in|from|at|near|located)\s+[A-Z]/.test(r.text),+/\b(he|they|she|it|this|these)\b/i.test(r.text.slice(0,12)),
     +/\b(19|20)\d{2}\b/.test(r.text),+/\b(before|after|between|during|later|earlier)\b/i.test(q),
     +/\b(most|first|last|second|largest|smallest|highest|lowest)\b/i.test(q),
     Math.min(1,names.length/3),Math.min(1,qnums.length/2),rel(key.length,original.length),
     Math.min(1,original.length/16),Math.min(1,r.start/400),+!r.start,Math.log1p(r.lexical)/4,
     1/(i+1),i===0?1-max2/rows[0].lexical:0,r.lexical/rows[0].lexical-(next?.lexical||0)/rows[0].lexical]
  }
  return pack
 }
 function search(index,q,model,mode='balanced'){
  let pack=extra(index,q)
  for(const r of pack.rows)r.score=engine.predict(r.x,model.layers)
  pack.rows.sort((a,b)=>b.score-a.score)
  const top=pack.rows[0]
  if(top){
    const other=Math.log(1+pack.rows.slice(1).reduce((s,v)=>s+Math.exp(v.score),0))
    pack.confidence=top.score-other
    pack.answer=pack.confidence>=model.thresholds[mode]?top:null
  }else{pack.answer=null;pack.confidence=-Infinity}
  return pack
 }
 return {extra,search}
})()
if(typeof module!=='undefined')module.exports=EvidenceV2
