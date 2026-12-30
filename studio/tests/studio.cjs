// Run the exact compiled application logic with a minimal DOM adapter.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const elements={},cache={},doc={getElementById:id=>elements[id]??=( {showModal(){},close(){}} )};
const context=vm.createContext({console,assert,document:doc,location:{hash:'#site'},window:{addEventListener(){}},localStorage:{getItem:k=>cache[k],setItem:(k,v)=>cache[k]=v},confirm:()=>true,setTimeout:()=>0,clearTimeout(){}});
let src=fs.readFileSync('Project_Studio.html','utf-8').split('<script>')[1].split('</script>')[0];
vm.runInContext(src,context);
const run=code=>vm.runInContext(code,context);
function check(code,label){try{run(code);console.log('PASS '+label)}catch(err){console.log(label);throw err}}
let pages=0;
for(let [key,count] of Object.entries({site:4,delivery:3,meter:3,cart:4,split:3,rag:2})){
 for(let i=0;i<count;i++){
 run("location.hash='#"+key+"';go("+i+");info()");
 let v=elements.root.innerHTML;
 assert(!/NaN|undefined|Infinity|\\nCart to/.test(v.replace(/onclick="[^"]*"/g,'')),key+' invalid render');
 assert(v.includes('<h1 tabindex=')&&v.includes('panel'),key);
 for(const m of v.matchAll(/on(?:click|submit|change)="([^"]+)"/g)){
 let js=m[1].replaceAll('&quot;','"').replaceAll('&#39;',"'").replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&amp;','&');
 try{new Function('event',js)}catch(err){console.error(js);throw err}
 }
 pages++;
 }
}
console.log('PASS '+pages+' views rendered with valid event syntax');
check("location.hash='#site';go(0); assert.equal(forecast(site.items).filter(t=>t.late).length,2);assert.equal(forecast(site.items).filter(t=>t.blocked).length,6); review(2);editSite(2);siteSettings();","construction board");
check("assert.throws(()=>storeItem({...site.items[0],dep:2},1),/loop/); changeSite(3,'approve');assert.equal(site.items[2].state,0);changeSite(2,'approve');changeSite(3,'approve');assert.equal(site.items[2].state,2);changeSite(2,'revise');assert.equal(site.items[2].state,0);assert.equal(site.items[1].rev,4)","cycle check, gating and revision cascade");
check("storeItem({...site.items[1],due:shift(today,10)},2);assert.equal(forecast(site.items)[2].slip,8);assert.equal(parseNotes(notes).length,2);assert.equal(parseNotes('Bob to work by 2026-02-31')[0],null);assert.equal(predictIntent('vendor deliveries'),'procurement');assert.equal(predictIntent('???'),'')","propagation, calendar checks and intent fallback");
check("assert.equal(hold.length,18603);assert.equal(hold.slice(0,1861).filter(t=>t.late).length,134);assert(hold.every(t=>Math.abs(t.score-risk(t).score)<1e-10))","18,603 browser scores agree with Python");
check("location.hash='#meter';loadMeter(DB.sampleMeter);draw();assert.equal(meterResult[0].rows.length,144);assert.throws(()=>Meter.parse(DB.sampleMeter.replace('01:00','02:00'))); for(let j=0;j<40;j++){siteIdx=j;go(0)}","meter sample, duplicate rejection, 40 buildings");
check("assert.equal(Studio.perArm(2320/5598,3),4273); assert.throws(()=>Studio.compare(1,2,3,4));assert.throws(()=>Studio.read('device,visitors,carts,checkouts,purchases\\nA,1,2,1,1'));assert(Studio.plan(backlog,4).used<=4);assert.equal(Studio.rate(1,0),null);location.hash='#cart';shop=Studio.read('device,visitors,carts,checkouts,purchases\\nA,1,0,0,0');go(0);idea(-1)","funnel, invalid counts, test design and release budget");
check("location.hash='#split';go(0);addExpense();setupSplit();let v=balances([1,2,3],[{paid:0,amt:100,who:[0,1,2]}]);assert.equal(v.join(','),'66,-33,-33');for(let i=1;i<500;i++){let p=[0,1,2,3],a=[{paid:i%4,amt:71*i,who:p},{paid:2,amt:13*i,who:[0,2,3]}],b=balances(p,a),s=settle(b);for(const t of s)a.push({paid:t.from,amt:t.amt,who:[t.to]});assert(balances(p,a).every(x=>x===0))}","499 balanced settlement cases");
check("assert.equal(DB.retrieval.docs,89);assert.equal(DB.retrieval.rows.length,30);assert.equal(DB.energy.n,64091);assert.equal(DB.retention.test,77194);assert(!e('<img>').includes('<'))","benchmark coverage and output escaping");
