'use strict';
const $=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('en-US',{maximumFractionDigits:1});
const pct=n=>n==null?'—':(100*n).toFixed(2)+'%';
const pp=n=>(n>0?'+':'')+(n*100).toFixed(2)+' pp';
const value=id=>$(id).valueAsNumber;
const stages=['Product views','Cart users','Checkout starts','Buyers'];
const transitions=['View to cart','Cart to checkout','Checkout to purchase'];
const proposals=['Clarify delivery time on product pages','Show shipping estimates in the cart','Offer guest checkout'];
const pages={funnel:'Conversion funnel',experiment:'Experiment planner',roadmap:'Release roadmap'};
let rows, imported=false, game=false, custom=false, editing=null;
const demo=exampleBacklog.map(x=>({...x})), own=[];
const items=()=>custom?own:demo;
const scope=()=>custom?'Personal backlog':'Illustrative backlog';
const device=()=>$('device').selectedOptions[0].textContent;
const segment=()=> $('device').value==='all'?Studio.sum(rows):rows[+$('device').value].n;
const step=()=>+$('step').value;
const origin=()=>imported?'Imported aggregate counts':'Simulated shop';
function route(moveFocus=false){
  const page=Object.hasOwn(pages,location.hash.slice(1))?location.hash.slice(1):'funnel';
  for(const id in pages) $(id).hidden=page!==id;
  $('heading').textContent=pages[page];
  $('origin').textContent=page==='roadmap'?scope():origin()+(page==='experiment'?' / '+device():'');
  document.querySelectorAll('nav a').forEach(a=>{
    if(a.hash==='#'+page)a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  });
  window.scrollTo(0,0);
  if(moveFocus && !document.querySelector('dialog[open]')) $('heading').focus({preventScroll:true});
}
window.addEventListener('hashchange',()=>route(true));
function updateSource(text,local){
  const validated=Studio.read(text);
  imported=local; rows=validated;
  $('device').replaceChildren(new Option('All devices','all'),...rows.map((r,i)=>new Option(r.name,i)));
  $('device').value='all';
  $('step').value='1';
  $('lift').value=3;
  $('test').reset(); clearTest();
  renderFunnel();route();
}
function renderFunnel(){
  const n=segment(), selected=$('device').value;
  const heights=n.map(x=>n[0]?198*x/n[0]:0);
  const colors=['#186755','#25896d','#54af82','#a4d76f'];
  // Bands have linear thickness proportional to the distinct user count.
  let ribbons='';
  heights.forEach((h,i)=>{
    const x=200*i, y=110-h/2;
    if(i<3){
      const y2=110-heights[i+1]/2;
      ribbons+='<path fill="'+colors[i]+'" opacity=".32" d="M'+(x+129)+' '+y+
        ' C'+(x+192)+' '+y+' '+(x+158)+' '+y2+' '+(x+222)+' '+y2+
        ' V'+(220-y2)+' C'+(x+158)+' '+(220-y2)+' '+(x+192)+' '+(220-y)+' '+(x+129)+' '+(220-y)+'Z"/>';
    }
    ribbons+='<rect x="'+(x+21)+'" y="'+y+'" width="'+(i===3?155:110)+'" height="'+h+'" rx="4" fill="'+colors[i]+'"/>';
  });
  $('graphic').innerHTML='<div class="labels">'+n.map((x,i)=>'<div><span>'+stages[i]+'</span><b>'+fmt(x)+'</b></div>').join('')+
    '</div><svg viewBox="0 0 800 220" aria-hidden="true">'+ribbons+'</svg><div class="labels">'+n.map((x,i)=>
      '<div><small>'+(i?pct(Studio.rate(x,n[i-1]))+' of prior':'Starting group')+'</small></div>').join('')+'</div>';
  $('conversion').textContent=pct(Studio.rate(n[3],n[0]));
  $('breakdown').replaceChildren();
  rows.forEach((r,i)=>{
    const tr=$('breakdown').insertRow(), btn=document.createElement('button');
    tr.className=String(i)===selected?'on':'';
    btn.textContent=r.name;btn.className='text';
    btn.onclick=()=>{$('device').value=i;renderFunnel();$('device').focus({preventScroll:true});window.scrollTo(0,0)};
    tr.insertCell().append(btn);
    r.n.map(fmt).concat([pct(Studio.rate(r.n[2],r.n[1])),pct(Studio.rate(r.n[3],r.n[0]))])
      .forEach(s=>tr.insertCell().textContent=s);
  });
  updateScenario();
}
function updateScenario(){
  const n=segment(),s=step(),lift=value('lift'), lost=n[s]-n[s+1];
  $('insight').textContent=fmt(lost)+' users stopped at this step';
  $('points').textContent='+'+lift+' pp';
  const extra=Studio.opportunity(n,s,lift);
  $('increment').textContent=extra==null?'No estimate':'+'+fmt(Math.round(extra))+' buyers';
  $('assumption').textContent=extra==null?'Select a step with some conversions and some drop-off.':
    'Illustrative gain over this period if later conversion rates stay fixed. Lift is capped at 100% conversion.';
  $('mde').value=lift; updateSize();
}
function updateSize(){
  const s=step(),n=segment(),p=Studio.rate(n[s+1],n[s]);
  $('context').textContent=transitions[s];
  $('hypothesis').textContent='Test idea · '+proposals[s]+'. Randomize at entry to this step and measure progression within a fixed window. Current period rate '+pct(p)+'. Confirm it matches the test window before sizing.';
  const count=Studio.perArm(p,value('mde'));
  $('audience').textContent='';
  $('simulate').href='experiment.html';
  $('simulate').textContent='Open A/B simulator →';
  $('sample').textContent='Choose a baseline and lift with a target below 100%, sufficient outcomes and positive daily traffic.';
  if(count && $('mde').checkValidity() && $('daily').checkValidity()){
    const missing=2*count-n[s];
    $('audience').textContent=fmt(n[s])+' eligible in this snapshot. '+(missing>0?fmt(missing)+' additional users needed.':'Enough users by count.');
    if(count>=500&&count<=30000&&p>=.01&&p<=.95&&value('mde')<=5){
      $('simulate').href='experiment.html?p='+(100*p).toFixed(2)+'&d='+value('mde')+'&k='+count;
      $('simulate').textContent='Simulate this design 1,000 times →';
    }
    $('sample').innerHTML='<b>'+fmt(count)+' users per arm</b>'+fmt(count*2)+' total · '+fmt(Math.ceil(count*2/value('daily')))+' days of enrollment at the stated traffic.';
  }
}
$('device').onchange=renderFunnel;
$('step').onchange=$('lift').oninput=updateScenario;
$('mde').oninput=$('daily').oninput=updateSize;
$('design').onclick=()=>location.hash='experiment';
function clearTest(){
  game=false;$('result').textContent='';
  $('abnote').textContent='Enter independent group totals and successes from a completed 50/50 test. These counts are separate from the funnel.';
}
function compare(){
  try{
    const r=Studio.compare(...['a','x','b','y'].map(value));
    const verdict=r.allocation<.01?'Check the unexpected allocation before interpreting any lift.':
      r.p>=.05?'Inconclusive at 5%. A difference in either direction remains possible.':
      'B has a '+(r.d>0?'higher':'lower')+' observed success rate. Review guardrails before deciding.';
    $('result').innerHTML='<b>'+pp(r.d)+' · B minus A</b>95% interval from '+pp(r.lo)+' to '+pp(r.hi)+
      '. Two-sided z test p '+(r.p<.0001?'&lt; 0.0001':r.p.toFixed(4))+'. Allocation p '+r.allocation.toFixed(4)+'. '+verdict;
  }catch(e){$('result').textContent=e.message}
}
$('test').onsubmit=e=>{e.preventDefault();compare()};
$('test').oninput=clearTest;
$('example').onclick=()=>{
  ['a','x','b','y'].forEach((k,i)=>$(k).value=[44899,8454,45290,8211][i]);
  game=true;
  $('abnote').textContent='Simulated game · Day 7 retention for gate 30 (A) versus gate 40 (B). This example is independent of shopping data.';
  compare();
};
function edit(f){
  editing=f||null;
  const draft=f||{title:'',r:1000,i:1,c:.8,e:2};
  $('title').value=draft.title;$('reach').value=draft.r;$('impact').value=draft.i;
  $('confidence').value=Math.round(draft.c*100);$('effort').value=draft.e;
  $('editor').showModal();
}
function renderRoadmap(){
  const list=items(), weeks=value('budget'), best=Studio.plan(list,weeks);
  $('scope').textContent=custom?'Your own features. Changes stay in memory until you close or refresh this tab.':'Ten example initiatives from the Python project. You can edit this list or switch to a separate personal backlog.';
  $('toggle').textContent=custom?'Example backlog':'My backlog';
  $('weeks').textContent=weeks+' person-weeks';
  $('capacity').textContent=list.length?best.list.length+' of '+list.length+' selected · '+best.used+' weeks used · '+(weeks-best.used)+' spare · '+best.value+' value points':'Add a feature or draft one from the experiment planner.';
  $('items').replaceChildren();
  [...list].sort((a,b)=>Studio.score(b)-Studio.score(a)).forEach(f=>{
    const tr=$('items').insertRow();
    [f.title,fmt(f.r),f.i,Math.round(100*f.c)+'%',f.e,fmt(Studio.score(f)),best.list.includes(f)?'In plan':'Deferred'].forEach(v=>tr.insertCell().textContent=v);
    if(best.list.includes(f))tr.className='on';
    const controls=tr.insertCell();
    for(const name of ['Edit','Remove']){
      const btn=document.createElement('button');
      btn.textContent=name;btn.className='text';btn.setAttribute('aria-label',name+' '+f.title);
      btn.onclick=()=>{if(name==='Edit')edit(f);else if(confirm('Remove '+f.title+' from this backlog?')){list.splice(list.indexOf(f),1);renderRoadmap()}};
      controls.append(btn);
    }
  });
}
$('new').onclick=()=>edit();
$('toggle').onclick=()=>{custom=!custom;renderRoadmap();route()};
$('budget').oninput=renderRoadmap;
$('propose').onclick=()=>{
  custom=true;renderRoadmap();location.hash='roadmap';edit();
  $('title').value=proposals[step()]+' · '+device()+(imported?'':' (sample)');
  $('reach').value=segment()[step()]||'';
};
$('feature').onsubmit=e=>{
  e.preventDefault();
  const f={title:$('title').value.trim(),r:value('reach'),i:value('impact'),c:value('confidence')/100,e:value('effort')};
  if(!f.title)return;
  if(editing)Object.assign(editing,f);else items().push(f);
  $('editor').close();renderRoadmap();
};
document.querySelectorAll('dialog').forEach(dialog=>dialog.addEventListener('close',()=>{
  if(document.activeElement===document.body || !document.activeElement.getClientRects().length) $('heading').focus({preventScroll:true});
}));
document.querySelectorAll('.close').forEach(btn=>btn.onclick=()=>btn.closest('dialog').close());
$('load').onclick=()=>{$('error').textContent='';$('file').value='';$('importer').showModal()};
$('reset').onclick=()=>{updateSource(Studio.sample,false);$('importer').close();location.hash='funnel'};
$('file').onchange=async()=>{
  const file=$('file').files[0]; if(!file)return;
  try{
    if(file.size>65536)throw Error('File is larger than 64 KB. Export aggregate counts only.');
    const text=await file.text();
    if(!$('importer').open||$('file').files[0]!==file)return;
    updateSource(text,true);$('importer').close();location.hash='funnel';
  }catch(e){$('error').textContent=e.message;$('file').value=''}
};
function brief(){
  const lines=['Cartscope · Store review',origin()+' · '+device(),'',
    ...stages.map((s,i)=>s+'  '+fmt(segment()[i])),'View to purchase  '+$('conversion').textContent,'',
    transitions[step()]+' · '+$('points').textContent+' scenario',$('increment').textContent,$('assumption').textContent,'',
    'Experiment plan',$('hypothesis').textContent,'Minimum lift '+$('mde').value+' pp · '+$('daily').value+' daily users',
    $('sample').textContent,'Two-sided 5% level, 80% power. Check purchases, revenue per eligible user and latency.'];
  if($('result').textContent)lines.push('',game?'Separate simulated game test':'Separate test · supplied counts',
    'A '+$('x').value+'/'+$('a').value+' · B '+$('y').value+'/'+$('b').value,$('result').innerText||$('result').textContent);
  lines.push('',scope()+' · '+$('weeks').textContent,$('capacity').textContent,
    'Feature | Reach | Impact | Confidence | Weeks | RICE | Plan',
    ...Array.from($('items').rows,tr=>Array.from(tr.cells).slice(0,7).map(c=>c.textContent).join(' | ')),
    'The plan maximizes summed impact × confidence × 10. Reach is used only in the RICE ranking.');
  return lines.join('\n');
}
$('save').onclick=()=>{
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([brief()],{type:'text/plain;charset=utf-8'}));
  link.download='cartscope-brief.txt';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),10000);
};
updateSource(Studio.sample,false);renderRoadmap();
