// Run with node tests/growth.cjs. No build, network or browser required.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const Studio=require('../web/analysis.js');
const read=file=>fs.readFileSync(__dirname+'/../'+file,'utf8');
const summary=Studio.design(5598,2320,3);
assert.equal(summary.size,4273);
assert.equal(summary.shortfall,2948);
assert.equal(Studio.design(0,0,3),null);
assert.equal(Studio.design(100,98,3),null);
assert.equal(Studio.design(100,0,3),null);
assert.equal(Studio.opportunity([100,20,10,8],1,-2),null);
assert.equal(Studio.perArm(.5,Infinity),null);
assert.equal(Studio.compare(100,50,100,50).p,1);
assert.throws(()=>Studio.compare(20,1,20,4),/few outcomes/);
const items=[{i:.5,c:.81,e:.5},{i:1,c:.8,e:1},{i:1,c:.81,e:1.5}];
assert.equal(Studio.plan(items,.5).value,.405);
assert.equal(Studio.plan(items,1.5).value,1.205);
assert.throws(()=>Studio.plan(items,.25),/half-week/);
assert.throws(()=>Studio.plan([{e:.1}],4),/half-week/);
console.log('PASS design, sample feasibility, sparse outcomes and capacity scores');

const elements={},context=vm.createContext({
 DB:{retention:JSON.parse(read('reports/retention.json'))},
 document:{getElementById:id=>elements[id]??={showModal(){},close(){}}},
 window:{addEventListener(){}},location:{hash:'#cart'}
});
const run=code=>vm.runInContext(code,context);
run(['analysis','base','cart'].map(file=>read('web/'+file+'.js')).join('\n'));
run('draw=()=>{document.getElementById("root").innerHTML=cartPage().join("")};draw()');
function page(code='draw()'){
 run(code);
 const html=elements.root.innerHTML;
 assert.doesNotMatch(html,/NaN|undefined|Infinity/);
 for(const m of html.matchAll(/on(?:click|submit|change)="([^"]+)"/g)){
  const js=m[1].replaceAll('&quot;','"').replaceAll('&#39;',"'").replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&amp;','&');
  new Function('event',js);
 }
 return html;
}
assert.match(page(),/2,948 more/);
assert.match(run("cartBrief(cartDesign('checkout'))"),/\nTest upfront/);
assert.match(page('go(1)'),/Awaiting results/);
assert.match(page('cartEvaluate({a:100,x:40,b:100,y:80})'),/sample incomplete/);
assert.match(page('cartEvaluate({a:5000,x:2000,b:5000,y:2400})'),/Review guardrails/);
assert.match(page('lift=2;draw()'),/Awaiting results/);
assert.match(page('lift=3;device=1;draw()'),/Awaiting results/);
assert.match(page('device=0;draw()'),/Review guardrails/);
assert.match(page('cartEvaluate({a:5000,x:2000,b:8000,y:4000})'),/Investigate allocation/);
assert.match(page("cartTrial='example';draw()"),/44899/);
assert.match(page('go(3)'),/Olist/);
assert.match(page("cartTrial='repeat';go(1)"),/Awaiting results/);
run("idea(-1,'repeat')");
assert.match(elements.dialog.innerHTML,/19480/);
assert.match(page("saveIdea(-1,{name:'<Reminder>',r:19480,i:2,c:70,e:1},'repeat')"),/&lt;Reminder&gt;/);
assert.match(page(),/Olist/);
assert.match(page('loadFunnel(Studio.sample);go(1)'),/Awaiting results/);
assert.throws(()=>run("loadFunnel('bad')"),/five columns/);
assert.match(page("loadFunnel('device,visitors,carts,checkouts,purchases\\nEmpty,0,0,0,0\\nOther,1,0,0,0');draw()"),/Cannot size/);
assert.doesNotMatch(page('go(1)'),/Evaluate/);
console.log('PASS separate checkout and repeat experiments, roadmap snapshots, imports and allocation checks');
