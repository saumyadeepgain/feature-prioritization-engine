'use strict';
(()=>{
const $=id=>document.getElementById(id), all=q=>[...document.querySelectorAll(q)];
function group(id,handler){
  const root=$(id);if(!root)return;
  const items=[...root.querySelectorAll('button')];
  items.forEach((b,i)=>b.addEventListener('click',()=>{
    items.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
    handler(i,b.textContent)
  }));
}
function range(id,handler){
  const input=$(id);if(!input)return;
  input.addEventListener('input',()=>handler(Number(input.value)));handler(Number(input.value))
}
const light=$('lightbox');
for(const b of all('[data-zoom]'))b.addEventListener('click',()=>{
  const img=b.querySelector('img'), large=light.querySelector('img');
  large.src=img.src;large.alt=img.alt;light.showModal()
});
light.addEventListener('click',e=>{if(e.target===light)light.close()});
const projects=all('[data-img]');
for(const a of projects){
 function show(){
  const k=a.dataset.img,preview=$('preview'),img=preview.querySelector('img'),title=a.querySelector('strong span').textContent;
  projects.forEach(b=>b.classList.toggle('active',b===a));
  preview.href=a.href;
  img.src='assets/'+k+(k==='occupancy'?'.svg':'.webp');
  img.alt='Open '+title;
  $('previewtitle').textContent=a.querySelector('.indexno').textContent+' / '+title;
  $('previewtype').textContent=(k==='occupancy'?'Course data':'Illustrative model')+' · Open project ↗'
 }
 a.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')show()});
 a.addEventListener('focus',show)
}
group('routes',i=>{
 const target=['','build','walk','service'][i];
 for(const el of all('[data-region]'))el.classList.toggle('dim',!!i&&el.dataset.region!==target);
 $('routetitle').textContent=['One district, four uses','Reading the blocks','The Kinetic Ribbon','Behind the venues'][i];
 $('routecopy').textContent=['Choose a layer to follow the orange pedestrian route, trace service access or read the building footprints.','Housing and warehouses occupy the upper band. The mall and the stadium share an arrival edge below.','The orange path connects the arrival stair to the mall gallery and stadium concourse. Above the service road, it preserves a continuous walk.','The dashed route reaches the loading yard and venue edges. A separate lower-level network links plant rooms to vertical risers.'][i]
});
if($('site')){
 function area(){
  const site=Number($('site').value),far=Number($('far').value);
  $('farout').textContent=far.toFixed(2);
  const ok=site>0&&site<=10000000&&$('site').validity.valid;
  $('area').textContent=ok?(site*far).toLocaleString('en-US')+' m² of counted floor area':'Enter a whole plot area from 1 to 10,000,000 m².';
  $('formula').textContent=ok?site.toLocaleString('en-US')+' m² × '+far.toFixed(2)+'. Illustrative arithmetic only. Local exclusions and approvals are outside this study.':''
 }
 $('site').addEventListener('input',area);range('far',area)
}
if($('holes')){
 function pattern(){
  const r=+$('radius').value,w=+$('wave').value;let cuts='',area=0;
  $('radiusout').textContent=r+' units';$('waveout').textContent=w;
  for(let i=0;i<28;i++)for(let j=0;j<15;j++){
   const rad=r*(w===0?1:.645+.355*Math.sin((i/28*w+.19*Math.cos(j*.43))*Math.PI*2));
   cuts+='<circle cx="'+(63+22*i)+'" cy="'+(70+22*j)+'" r="'+rad.toFixed(3)+'"/>';
   area+=Math.PI*rad*rad
  }
  $('holes').innerHTML=cuts;$('openarea').textContent=(100*area/(28*15*22*22)).toFixed(1)+'% open area'
 }
 range('radius',pattern);range('wave',pattern)
}
if($('wet')){
 $('wet').style.display='none';$('wet').removeAttribute('hidden');
 group('seasons',i=>{
  $('wet').style.display=i?'':'none';$('dry').style.display=i?'none':'';
  $('seasoncopy').textContent=i?'At the eaves, gutters would collect runoff and carry it away from the walk. The covered threshold keeps the route to the next classroom usable in rain.':'The roof projects beyond the wall to limit direct sun on the glazing. The area under the overhang becomes an outdoor teaching space.'
 })
}
range('compare',v=>{document.querySelector('.slider-image').style.setProperty('--edge',v+'%');$('compareout').textContent=v+'%'});
if($('study')){
 const profiles=JSON.parse($('study').textContent),plot=$('plot');
 let period='Weekdays';
 function draw(){
  const p=profiles[period],h=+$('hour').value;
  $('hourout').textContent=String(h).padStart(2,'0')+':00';
  const x=i=>70+i*25,y=v=>246-v*2.13;
  let svg='';
  for(let i=0;i<=100;i+=25){
   svg+='<path d="M53 '+y(i)+'H664" stroke="#c8c9bd"/><text x="45" y="'+(y(i)+5)+'" text-anchor="end">'+i+'</text>'
  }
  for(let i=0;i<24;i++){
   const watts=p.cooling[i]*1000;
   svg+='<rect x="'+(x(i)-8)+'" width="16" y="'+y(watts)+'" height="'+(watts*2.13)+'" fill="'+(i===h?'#173c31':'#659788')+'"/>';
   if(i%4===0||i===23)svg+='<text x="'+x(i)+'" y="276" text-anchor="middle">'+String(i).padStart(2,'0')+'</text>'
  }
  for(const [key,color,style] of [['withoutRH','#61665d','stroke-dasharray="6 5"'],['withRH','#ae3e1e','']]){
   svg+='<polyline points="'+p[key].map((v,i)=>x(i)+','+y(v)).join(' ')+'" stroke="'+color+'" stroke-width="3" fill="none" '+style+'/>'
  }
  svg+='<path stroke="#25372f" stroke-width="1.5" d="M'+x(h)+' 21V246"/><circle cx="'+x(h)+'" cy="'+y(p.withRH[h])+'" r="6" fill="#ae3e1e" stroke="#fff" stroke-width="2"/>';
  plot.innerHTML=svg;
  const entries=[['Higher CO₂',p.withRH[h].toFixed(1)+'%'],['Without RH',p.withoutRH[h].toFixed(1)+'%'],['CO₂',Math.round(p.co2[h])+' ppm'],['Cooling',watts('cooling')],['Lights + fans',watts('light')],['Computers',watts('computer')],['Plug load',watts('plug')],['Four meters',watts('metered')]];
  function watts(k){return (p[k][h]*1000).toFixed(1)+' W'}
  $('reading').innerHTML=entries.map(([key,v])=>'<div><dt>'+key+'</dt><dd>'+v+'</dd></div>').join('');
  $('observations').textContent=period+' · '+$('hourout').textContent+' · '+p.n[h]+' complete hours · Mean temperature '+p.temp[h].toFixed(1)+' °C · Relative humidity '+p.rh[h].toFixed(1)+'%';
 }
 group('day',(_,label)=>{period=label;draw()});range('hour',draw);
 plot.addEventListener('click',e=>{
  const point=new DOMPoint(e.clientX,e.clientY).matrixTransform(plot.getScreenCTM().inverse());
  $('hour').value=Math.max(0,Math.min(23,Math.round((point.x-70)/25)));draw()
 })
}
})();
document.querySelectorAll('.hero figcaption b').forEach(el=>el.addEventListener('click',()=>el.closest('.hero').querySelector('button').click()));
