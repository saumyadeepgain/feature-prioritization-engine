'use strict';
const $=id=>document.getElementById(id);
const n=(x,d=0)=>Number(x).toLocaleString('en-IN',{minimumFractionDigits:d,maximumFractionDigits:d});
const stats=(el,items)=>$(el).innerHTML=items.map(([t,v])=>'<div><small>'+t+'</small><b>'+v+'</b></div>').join('');
const table=(el,head,rows)=>$(el).innerHTML='<table><thead><tr>'+head.map(x=>'<th scope="col">'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
const saveCSV=(file,rows)=>{
  const url=URL.createObjectURL(new Blob([rows.map(row=>row.map(s=>'"'+String(s).replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download=file+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000)
};
// Coordinate labels are drawn in SVG and kept available as a table on each page.
function trend(el,labels,series,min,max,title){
  const wrap=$(el), w=Math.max(wrap.clientWidth,235),h=w<440?200:240;
  const X=i=>48+i*(w-66)/(labels.length-1),Y=v=>h-32-(v-min)*(h-50)/(max-min);
  const colors=['var(--accent)','var(--extra)','#61768d'];
  let out='<svg role="img" aria-label="'+title+'" viewBox="0 0 '+w+' '+h+'" font-size="12" fill="#485663">';
  for(let j=0;j<5;j++){
    const v=min+(max-min)*j/4,y=Y(v);
    out+='<path d="M48 '+y+'H'+(w-18)+'" stroke="#dedfd9" stroke-dasharray="3 3"/><text x="39" y="'+(y+4)+'" text-anchor="end">'+n(v)+'</text>'
  }
  const skip= Math.max(1,Math.ceil(35*labels.length/(w-60)));
  labels.forEach((l,i)=>{if(!i||i===labels.length-1|| (i%skip===0&&i<=labels.length-1-skip))out+='<text x="'+X(i)+'" y="'+(h-7)+'" text-anchor="middle">'+l+'</text>'});
  series.forEach(([key,values,dash],j)=>{
    const pts=values.map((v,i)=>v==null?null:[X(i),Y(v),i,v]).filter(Boolean);
    const path=pts.map(([x,y],i)=>(i?'L':'M')+x+' '+y).join('');
    if(!j)out+='<path d="'+path+'L'+X(labels.length-1)+' '+Y(min)+'H48 Z" fill="var(--tint)" opacity=".7"/>';
    out+='<path d="'+path+'" fill="none" stroke="'+colors[j]+'" stroke-linejoin="round" stroke-width="2.6" stroke-dasharray="'+(dash?'6 5':'none')+'"/>';
    for(const [x,y,i,v] of pts)out+='<circle cx="'+x+'" cy="'+y+'" r="'+(j===1?4:3.3)+'" stroke="'+colors[j]+'" stroke-width="2" fill="white"><title>'+labels[i]+' · '+key+' '+n(v,1)+'</title></circle>'
  });
  wrap.innerHTML=out+'</svg><div class="legend">'+series.map(([key],j)=>'<span><i style="background:'+colors[j]+'"></i>'+key+'</span>').join('')+'</div>';
}
function autoChart(el,draw){
  let width;
  new ResizeObserver(()=>{const next=$(el).clientWidth;if(next!==width){width=next;draw()}}).observe($(el))
}
// Preserve space for results on smaller screens. The desktop controls stay expanded.
function compactPanel(label,description){
 const aside=document.querySelector('.aside'), panel=aside.parentNode, media=window.matchMedia('(max-width:760px)');
 const toggle=document.createElement('button');
 toggle.id='panel-toggle';toggle.setAttribute('aria-controls','input-panel');
 aside.id='input-panel';panel.insertBefore(toggle,aside);
 const refresh=()=>{
   toggle.setAttribute('aria-expanded',String(!aside.hidden));
   toggle.textContent=(aside.hidden?label:'Hide controls')+' · '+description();
 };
 const layout=()=>{toggle.hidden=!media.matches;aside.hidden=media.matches;refresh()};
 toggle.onclick=()=>{aside.hidden=!aside.hidden;refresh()};
 aside.addEventListener('change',refresh);
 aside.addEventListener('click',refresh);
 media.addEventListener('change',layout);layout()
}
