// Run after python build.py, from the project folder.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const elements = {};
const context = vm.createContext({
  assert, location:{hash:'#delivery'}, window:{addEventListener(){}},
  document:{getElementById:id => elements[id] ??= {close(){}}},
  localStorage:{getItem:()=>null}
});
const source = fs.readFileSync('Project_Studio.html','utf8').split('<script>')[1].split('</script>')[0];
vm.runInContext(source,context);
vm.runInContext(`
const mixed = hold.filter(t=>t.origin===t.destination && !t.local);
assert(mixed.length);
for(const t of mixed){
 const {local,...order}=t;
 scoreTrial({...order,multi_state:'multiple'});
 assert(Math.abs(risk(orderTrial).score-t.score)<1e-10);
 assert.notEqual(risk({...orderTrial,multi_state:false}).score,t.score);
}
assert.throws(()=>scoreTrial({items:1,merchants:1,multi_state:'multiple'}),/two sellers/);
assert.equal(breakEven(134,1861,60,2),'46.29%');
assert.equal(breakEven(134,1861,0,0),'0%');
assert.equal(breakEven(134,1861,0,2),'Unreachable');
reviewPage=186;
const endPage=queueTable(hold.slice(0,1861));
assert(endPage.includes('#'+hold[1860].id+'</td>'));
assert(!endPage.includes('#'+hold[1861].id+'</td>'));

location.hash='#meter';
siteIdx=1;
for(const key of methods){
 method=key;
 go(0);
 const html=$('root').innerHTML;
 assert(html.includes(DB.energy.metrics[key].mae.toFixed(3)));
 assert(html.includes('No peaks on matched hours'));
}
let saved;
csv=(name,rows)=>{ saved=rows; };
loadMeter(DB.sampleMeter);
exportErrors();
assert.equal(saved.length,145);
assert.equal(saved[0].length,8);
for(const row of saved.slice(1)){
 for(const i of [2,4,6])assert.equal(row[i+1],row[1]-row[i]);
}

location.hash='#rag';
for(const r of DB.retrieval.rows){
 for(const model of ragModels){
  let previous=0;
  for(const k of cutoffs){
   const a=ragAudit(r,model,k);
   assert(a.recall>=previous);
   assert(a.missing.every(id=>r.gold.includes(id)&&!a.found.includes(id)));
   previous=a.recall;
  }
 }
}
domain='legal';
auditFilter='Missing sources';
go(1);
exportAudit();
assert.equal(saved.length,1+ragVisible().length);
assert(saved.slice(1).every(row=>row[0].startsWith('legal-')&&row[5]&&row[6]<1));
auditFilter='No matches';
assert(ragVisible().every(r=>r.recall===0));
`,context);
console.log('PASS multi-state orders, review cutoff, break-even, meter errors and retrieval audits');
