'use strict';
const tags=data.labels;
$('baseline').innerHTML=figures([[pct(m.accuracy),'Accuracy'],[num(m.macro_f1),'Macro F1'],[pct(m.uar),'Mean recall']]);
const [[hh,hb],[bh,bb]]=m.matrix;
$('confusion').innerHTML=matrix([[hh,'Hindi → Hindi'],[hb,'Hindi → Bengali'],[bh,'Bengali → Hindi'],[bb,'Bengali → Bengali']]);
let chosen=0,part=0;
function show(){
  const item=cases[chosen];
  $('caseTitle').textContent='Recording '+String(chosen+1).padStart(2,'0');
  const all=[item.scores,...item.windows];
  const scores=all[part],pred=+(scores[1]>scores[0]);
  $('voice').innerHTML='<div class="big">'+tags[pred]+'</div><div class="scores">'+all.map(([a,b],i)=>'<div class="score"><span>'+(part===i?'● ':'')+(i?'Part '+i:'All')+'</span><div aria-label="Hindi '+pct(a)+', Bengali '+pct(b)+'"><i style="width:'+a*100+'%"></i><i style="width:'+b*100+'%"></i></div><span>'+Math.round(a*100)+'%</span></div>').join('')+'</div><p class="fine">The number at right is the Hindi-label score.</p>';
  const agree=item.windows.filter(v=>+(v[1]>v[0])===pred).length;
  $('result').innerHTML=figures([[pct(scores[0]),'Hindi'],[pct(scores[1]),'Bengali'],[agree+'/3','Parts agree']])+'<p class="label">Archive label</p><h2>'+tags[item.label]+'</h2><p class="fine">'+(pred===item.label?'The highest score matches the archive label.':'The highest score differs from the archive label.')+'</p>';
}
buttons($('cases'),cases.map((_,i)=>String(i+1).padStart(2,'0')),0,i=>{chosen=i;show()});
buttons($('windows'),['All','Part 1','Part 2','Part 3'],0,i=>{part=i;show()});
show();
