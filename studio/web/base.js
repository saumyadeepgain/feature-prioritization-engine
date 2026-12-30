
'use strict';
const $=id=>document.getElementById(id),e=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
n=x=>Number(x).toLocaleString('en-US',{maximumFractionDigits:2}),pct=(x,d=1)=>x==null?'—':(100*x).toFixed(d)+'%',sum=a=>a.reduce((t,v)=>t+v,0),day=86400000,iso=t=>new Date(t).toISOString().slice(0,10),today=iso(Date.now()-new Date().getTimezoneOffset()*60000),shift=(d,t)=>iso(Date.parse(d)+t*day),fmt=d=>new Date(d+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});
const icons=['M3 20V6l9-3 9 3v14M8 20V9h8v11M2 20h20M8 13h8','M2 6h12v12H2z M14 10h5l3 4v4h-8 M6 18a2 2 0 1 0 .1 0 M18 18a2 2 0 1 0 .1 0','M2 12h5l3-9 4 18 3-9h5','M3 4h18v4l-7 7v5l-4 1v-6L3 8z','M3 6h16v14H3z M4 6V4l12-2v4 M21 11h-7v4h7z','M6 4h12v5l-4 4v6h4 M10 13v6H5 M2 21h20'];
const projects=[
 ['site','Sitefold','Drawing review and construction scheduling','Product design'],
 ['delivery','DeliveryIQ','Order risk and review capacity','Data science'],
 ['meter','Meterdesk','Electricity demand forecasting','Building analytics'],
 ['cart','Cartscope','Checkout, experiments and customer retention','Product analytics'],
 ['split','Hisaab','Shared expenses and monthly budgets','Product design'],
 ['rag','Retrieval Lab','Search quality across three domains','Applied AI']];
const icon=i=>`<svg width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24"><path d="${icons[i]}"/></svg>`;
const btn=(t,f,cls='')=>`<button type="button" class="${cls}" onclick="${e(f)}">${e(t)}</button>`,
panel=(title,html,right='')=>`<section class="panel">${title?`<div class="row"><h2>${e(title)}</h2>${right}</div>`:''}${html}</section>`,
stats=rows=>`<div class="stats">${rows.map(([k,v,s,c=''])=>`<div class="stat"><span>${e(k)}</span><strong class="${c}">${e(v)}</strong><small>${e(s)}</small></div>`).join('')}</div>`,
table=(hdr,rows)=>`<div class="table"><table><thead><tr>${hdr.map(t=>'<th>'+e(t)+'</th>').join('')}</tr></thead><tbody>${rows.map(r=>'<tr>'+r.map(s=>'<td>'+s+'</td>').join('')+'</tr>').join('')}</tbody></table>${rows.length?'':'<p class="gap sub">No matches in this view.</p>'}</div>`,
pill=(s,c='')=>`<span class="pill ${c}">${e(s)}</span>`,
note=(s,body,c='')=>`<div class="note ${c}"><b>${e(s)}</b>${e(body)}</div>`,
bar=(x,c)=>`<div class="bar"><i style="width:${Math.min(100,Math.max(0,x*100))}%;${c?'background:'+c:''}"></i></div>`,
bars=rows=>rows.map(([t,x,a,c])=>`<div class="meterbar"><span>${e(t)}</span>${bar(x,c)}<b>${e(a)}</b></div>`).join(''),
input=(t,k,v='',type='text',opts='')=>`<label>${e(t)}<input name="${k}" type="${type}" value="${e(v)}" required ${opts}></label>`,
num=(t,k,v,min=0,max=1e7,step=1)=>input(t,k,v,'number',`min="${min}" max="${max}" step="${step}"`),
sel=(k,list,v,fn='')=>`<select aria-label="${e(k)}" name="${k}" onchange="${e(fn)}">${list.map(z=>{let [key,name]=Array.isArray(z)?z:[z,z];return `<option value="${e(key)}" ${String(key)==String(v)?'selected':''}>${e(name)}</option>`}).join('')}</select>`,
field=(t,s)=>`<label>${e(t)}${s}</label>`,
form=(fields,fn,title='Save')=>`<form onsubmit="submitForm(event,${e(fn)})"><div class="fields">${fields}</div><div class="error" role="alert"></div><div class="tools"><button class="primary">${e(title)}</button></div></form>`,
grid=(x,y)=>`<div class="grid"><div>${x}</div><div>${y}</div></div>`,
tools=(...v)=>`<div class="tools">${v.join('')}</div>`;
function submitForm(ev,fn){ev.preventDefault();let f=ev.target;try{let d=Object.fromEntries(new FormData(f));Object.keys(d).forEach(k=>d[k]=d[k].trim());fn(d,f)}catch(err){f.querySelector('.error').textContent=err.message}}
function modal(t,s){$('dialog').innerHTML=`<div class="row"><h2 id="dialog-title">${e(t)}</h2>${btn('Close',"$('dialog').close()")}</div>`+s;$('dialog').showModal()}
let timer;function toast(s){$('msg').textContent=s;$('msg').hidden=false;clearTimeout(timer);timer=setTimeout(()=>$('msg').hidden=true,4000)}
function loadState(key,seed){try{return JSON.parse(localStorage.getItem('sg.v1.'+key))||seed()}catch{return seed()}}
function save(key,val){try{localStorage.setItem('sg.v1.'+key,JSON.stringify(val))}catch{toast('Storage unavailable. Changes last for this session only.')}}
function csv(name,rows){let s=rows.map(r=>r.map(v=>'"'+(typeof v=='string'&&/^\s*[=@+\-]/.test(v)?"'":'')+String(v).replaceAll('"','""')+'"').join(',')).join('\n');download(name,s)}
function download(name,s){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:name.endsWith('.csv')?'text/csv':'text/plain'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)}
function pick(fn){let a=document.createElement('input');a.type='file';a.accept='.csv';a.onchange=async()=>{try{let f=a.files[0];if(!f)return;if(f.size>3000000)throw Error('Choose a CSV below 3 MB.');fn(await f.text());draw()}catch(err){toast(err.message)}};a.click()}
let tab=0,docInfo;function tabs(...items){if(tab>=items.length)tab=0;return '<div class="tabs">'+items.map((v,i)=>btn(v,`go(${i})`,i==tab?'active':'').replace('<button ', '<button aria-pressed="'+(i===tab)+'" ')).join('')+'</div>'}
function go(t){tab=t;draw();$('root').querySelector?.('.tabs button.active')?.focus?.({preventScroll:true})}
function info(){modal(docInfo[1]+' · method','<div class="help">'+HELP[docInfo[0]]+'</div>')}
function draw(){
 const focused=document.activeElement,restoreSelect=focused?.tagName==='SELECT'&&$('root').contains?.(focused)?focused.name:null;
 $('dialog').close();let i=projects.findIndex(p=>p[0]===location.hash.slice(1));if(i<0)i=-1;
 docInfo=projects[i];
 $('nav').innerHTML=projects.map(([k,t],j)=>`<a href="#${k}" ${i===j?'aria-current="page"':''} class="${i==j?'active':''}">${icon(j)}${t}</a>`).join('');
 const navEl=$('nav'),currentLink=navEl.querySelector?.('[aria-current="page"]');
 if(currentLink&&navEl.scrollWidth>navEl.clientWidth){
  const a=currentLink.getBoundingClientRect(),n=navEl.getBoundingClientRect();
  if(a.right>n.right)navEl.scrollLeft+=a.right-n.right+6;
  else if(a.left<n.left)navEl.scrollLeft+=a.left-n.left-6;
 }
 if(i===-1){overview();return}
 let [key,name,sub,cat]=projects[i];let [nav,actions,page]=[sitePage,deliveryPage,meterPage,cartPage,splitPage,ragPage][i]();
 $('root').className='page-'+key;
 document.title=name+' · Saumyadeep Gain';
 $('root').innerHTML=`<header><span><a class="crumb" href="#overview">Project studio</a> &nbsp; / &nbsp; <b>${cat}</b></span>${btn('How it works','info()','plain')}</header>
 <div class="headline"><div><h1 tabindex="-1">${name}</h1><p class="lead">${sub}</p></div>${actions}</div>${nav}${page}`;
 if(restoreSelect)Array.from($('root').querySelectorAll?.('select')||[]).find(el=>el.name===restoreSelect)?.focus?.({preventScroll:true});
}
window.addEventListener('hashchange',()=>{tab=0;draw();window.scrollTo(0,0);$('root').querySelector?.('h1')?.focus?.({preventScroll:true})});
function chart(rows,labels,colours=['#087562','#e38753']){
 let W=660,H=212,left=53,hi=Math.max(.001,...rows.flatMap(x=>x.slice(1)))*1.08,X=i=>left+589*i/Math.max(1,rows.length-1),Y=v=>180-160*v/hi;
 let s=`<svg class="chart" role="img" aria-label="${e(labels.join(' versus '))}" viewBox="0 0 ${W} ${H}">`;
 for(let i=0;i<5;i++){let v=i*hi/4;s+=`<path d="M53 ${Y(v)}H642" stroke="#dfe9e1" stroke-dasharray="3 3"/><text x="43" text-anchor="end" y="${Y(v)+4}" fill="#586f66" font-size="12">${n(v)}</text>`}
 labels.forEach((k,j)=>{s+=`<polyline stroke-width="2.6" stroke="${colours[j]}" fill="none" points="${rows.map((a,i)=>X(i)+','+Y(a[j+1])).join(' ')}"/>`});
 rows.forEach((r,i)=>{s+=`<rect x="${X(i)-4}" y="12" width="9" height="170" fill="transparent"><title>${e(r.join(' · '))}</title></rect>`;if(i%Math.ceil(rows.length/4)==0)s+=`<text x="${X(i)}" y="204" text-anchor="middle" fill="#536c62" font-size="12">${e(r[0])}</text>`});
 return s+'</svg><div class="legend">'+labels.map((l,j)=>`<span><i style="background:${colours[j]}"></i>${e(l)}</span>`).join('')+'</div>'
}
