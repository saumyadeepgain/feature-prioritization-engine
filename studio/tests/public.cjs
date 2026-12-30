// No browser or network required. Validate both navigation and the aggregate data boundary.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const el={},page=fs.readFileSync('Studio_Public.html','utf8');
const ctx=vm.createContext({assert,document:{getElementById:id=>el[id]??={close(){},showModal(){}}},location:{hash:''},window:{addEventListener(){}},localStorage:{getItem(){}}});
const run=s=>vm.runInContext(s,ctx);
run(page.split('<script>')[1].split('</script>')[0]);
assert.equal((el.root.innerHTML.match(/class="case"/g)||[]).length,6);
run('assert(!DB.hold);assert.equal(DB.queue.length,100);assert.equal(DB.queue[9].hits,134);assert.equal(DB.queue[99].hits,672)');
for (const [k,v] of Object.entries({site:4,delivery:3,meter:3,cart:4,split:3,rag:2})){
 for(let i=0;i<v;i++){
  run("location.hash='#"+k+"';go("+i+");info()");
  assert(el.root.innerHTML.includes('<h1 tabindex='));
  for(const m of el.root.innerHTML.matchAll(/on(?:click|submit|change)="([^"]+)"/g)){
   const code=m[1].replaceAll('&quot;','"').replaceAll('&#39;',"'").replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&amp;','&');
   new Function('event',code);
  }
 }
}
run("location.hash='#delivery';for(let p=1;p<=100;p++){capacity=p;go(0);assert(!/NaN|undefined/.test($('root').innerHTML));go(1);assert(!/NaN|undefined/.test($('root').innerHTML))}");
console.log('PASS Public overview, 19 views, 100 capacity levels and aggregate-only order data');
