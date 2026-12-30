// Run with node tests/product.cjs from the project, or pass the absolute filename.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const elements = {}, saved = new Map();
const context = vm.createContext({
  assert, location: { hash: '#site' }, window: { addEventListener() {} },
  document: { getElementById: id => elements[id] ??= { showModal() {}, close() {} } },
  localStorage: { getItem: k => saved.get(k), setItem: (k, v) => saved.set(k, v) },
  FormData: class {
    constructor(form) { this.form = form; }
    getAll(name) { return this.form[name] || []; }
    get(name) { return this.form[name]; }
  },
  confirm: () => true, setTimeout: () => 0, clearTimeout() {}
});
const run = source => vm.runInContext(source, context);
for (const name of ['base', 'site', 'split']) {
  run(fs.readFileSync(path.join(__dirname, '..', 'web', name + '.js'), 'utf8'));
}
// The shared router references all page functions whenever it draws.
run('function deliveryPage(){} function meterPage(){} function cartPage(){} function ragPage(){}');
function check(label, source) {
  run('{\n' + source + '\n}');
  console.log('PASS ' + label);
}

check('Sitefold prevents approval bypass and explains downstream effects', `
  changeSite(4,'approve');
  assert.equal(site.items[3].state,1);
  changeSite(2,'approve'); changeSite(3,'approve'); changeSite(10,'approve');
  const before=JSON.stringify(site);
  assert.throws(()=>storeItem({...site.items[1],title:'New plan'},2),/revision/);
  assert.throws(()=>storeItem({...site.items[1],dep:10},2),/loop/);
  assert.equal(JSON.stringify(site),before);
  review(2);
  assert.match($('dialog').innerHTML,/Ground floor setting out/);
  assert.match($('dialog').innerHTML,/Glazing delivery, Window installation/);
  changeSite(2,'revise');
  assert.equal(site.log.filter(x=>x.msg.startsWith('Reopened')).length,2);
  assert.equal(site.items[9].state,0);
  assert.equal(site.items[0].state,2);
`);

check('Sitefold rejects invalid dates and filters drawings by discipline', `
  assert.throws(()=>storeItem({...site.items[1],due:'2025-02-29'},2),/date/);
  assert.equal(parseNotes('Alex to review by 1999-02-28')[0],null);
  assert.equal(parseNotes('Alex to review by 2024-02-29')[0].owner,'Alex');
  for(const [label,phrases] of Object.entries(examples)){
    for(const phrase of phrases)assert.equal(predictIntent(phrase),label,phrase);
  }
  assert.equal(predictIntent('show me the weather'),'');
  storeItem({...site.items[2],due:shift(today,-1)},3);
  go(2);askSite('Which drawings are overdue?');
  assert.match($('root').innerHTML,/2 drawings/);
  assert.doesNotMatch($('root').innerHTML,/Glazing delivery/);
  askSite('Show overdue work');
  assert.match($('root').innerHTML,/Glazing delivery/);
`);

check('Hisaab rejects malformed amounts, duplicate participants and invalid transfers', `
  assert.equal(paise('123.45'),12345);
  for(const v of ['0','-.50','1.001','1e3','NaN','10000000.01'])assert.throws(()=>paise(v));
  for(const who of [[],[0,0],[3],[-1]]){
    assert.throws(()=>balances(['A','B'],[{amt:100,who,paid:0}]));
  }
  assert.throws(()=>settle([-9,8]));
  assert.throws(()=>settle([.5,-.5]));
`);

check('Hisaab preview, ledger, corrections and exports agree down to one paisa', `
  location.hash='#split';go(0);
  startGroup({names:'A,B,C',budget:'500'});
  const data={title:'Dinner',date:today,amt:'100',cat:'0',paid:'0'};
  const output={},f={amt:'100',who:['0','1','2'],querySelector:()=>output};
  previewShares(f);
  assert.equal(output.textContent,'A ₹33.34 · B ₹33.33 · C ₹33.33');
  recordExpense(data,f);
  assert.equal(balances(cash.people,cash.entries).join(','),'6666,-3333,-3333');
  go(2);assert.match($('root').innerHTML,/A ₹33.34/);
  recordExpense({...data,amt:'99.99'},{who:['1','2']},0);
  assert.equal(cash.entries.length,1);
  assert.equal(balances(cash.people,cash.entries).join(','),'9999,-5000,-4999');
  let result;csv=(name,rows)=>{result=rows};
  exportSplit();assert.equal(result[1].at(-1),'50.00|49.99');
  assert.throws(()=>recordExpense({...data,date:'2025-02-30'},f,0));
  assert.equal(cash.entries[0].amt,9999);
`);

check('Hisaab records each payment once and keeps payments out of spending', `
  settleEntry(1,0,5000);settleEntry(1,0,5000);
  assert.equal(cash.entries.length,2);
  settleEntry(2,0,4999);
  assert.equal(balances(cash.people,cash.entries).join(','),'0,0,0');
  go(0);assert.match($('root').innerHTML,/₹99.99/);
  removeExpense(0);
  assert.equal(balances(cash.people,cash.entries).join(','),'-9999,5000,4999');
  recordExpense({title:'Travel',date:'2001-01-01',amt:'1',cat:2,paid:1},{who:['0','1']});
  assert.equal(month,'2001-01');
  removeExpense(cash.entries.length-1);
  assert.equal(month,today.slice(0,7));
`);
