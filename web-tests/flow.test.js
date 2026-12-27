// Run with jsdom 26 installed. No browser, remote scripts or network needed.
const {JSDOM}=require('jsdom');
const {readFileSync}=require('node:fs');
const assert=require('node:assert/strict');
const test=require('node:test');
const read=file=>readFileSync(__dirname+'/../web/'+file,'utf8');
function page() {
  const dom=new JSDOM(read('cartscope.html'),{runScripts:'outside-only',url:'https://example.test/cartscope.html'});
  const w=dom.window;
  w.scrollTo=()=>{};
  w.confirm=()=>true;
  w.HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','')};
  w.HTMLDialogElement.prototype.close=function(){this.removeAttribute('open')};
  const files=['analysis.js','backlog.js','desk.js'];
  w.eval(files.map(read).join('\n')+'\nwindow.getBrief=brief;');
  return {w,id:k=>w.document.getElementById(k)};
}
test('sample, experiment and release reproduce portfolio calculations',()=>{
  const {w,id}=page();
  assert.equal(id('conversion').textContent,'15.83%');
  assert.match(id('capacity').textContent,/8 of 10 selected · 24 weeks used · 1 spare · 119 value points/);
  id('breakdown').querySelector('button').click();
  assert.match(id('insight').textContent,/3,278/);
  id('example').click();
  assert.match(id('result').textContent,/0.0068/);
  id('propose').click();
  assert.equal(id('reach').value,'5598');
  id('feature').requestSubmit();
  assert.match(w.getBrief(),/Show shipping estimates in the cart · Mobile/);
  assert.match(w.getBrief(),/Separate simulated game test/);
  id('items').querySelector('button').click();
  id('title').value='<em>Example</em>';
  id('feature').requestSubmit();
  assert.equal(id('items').querySelector('em'),null);
  id('items').querySelectorAll('button')[1].click();
  assert.equal(id('items').rows.length,0);
  w.close();
});
test('bad imports preserve the last valid funnel and a new file clears the old outcome',async()=>{
  const {w,id}=page();
  const pick=async data=>{
    id('load').click();
    Object.defineProperty(id('file'),'files',{value:[{size:data.length,text:async()=>data}],configurable:true});
    await id('file').onchange();
  };
  id('example').click();
  await pick('broken');
  assert.match(id('error').textContent,/five columns/);
  assert.equal(id('conversion').textContent,'15.83%');
  await pick('device,visitors,carts,checkouts,purchases\nTV,100,50,30,20');
  assert.equal(id('conversion').textContent,'20.00%');
  assert.equal(id('result').textContent,'');
  assert.match(w.getBrief(),/Imported aggregate counts/);
  w.close();
});
