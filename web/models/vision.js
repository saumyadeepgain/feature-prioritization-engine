'use strict';
$('baseline').innerHTML=figures([[pct(m.accuracy),'Accuracy'],[num(m.roc_auc),'ROC AUC'],[num(m.f1),'F1 score']]);
const bins=Array.from({length:20},()=>[0,0]);
cases.forEach(([label,score])=>bins[Math.min(19,Math.floor(score*20))][label]++);
function render(){
  const cut=Number($('cut').value)/100;
  $('threshold').textContent=cut.toFixed(2);
  const cm=[[0,0],[0,0]];
  for(const [label,score] of cases)cm[label][Number(score>=cut)]++;
  const [[tn,fp],[fn,tp]]=cm;
  $('result').innerHTML=matrix([[tn,'Real, kept'],[fp,'Real, flagged'],[fn,'Generated, missed'],[tp,'Generated, flagged']])+figures([[pct((tn+tp)/cases.length),'Accuracy'],[tp+fp?pct(tp/(tp+fp)):'—','Precision'],[pct(tp/(fn+tp)),'Recall']]);
  $('take').textContent=fp+' of 64 real photos are flagged. '+fn+' of 64 generated images pass the cutoff undetected.';
  let bars='',grid='';
  const top=Math.ceil(Math.max(...bins.flat())/4)*4;
  for(let i=0;i<=4;i++){
    const y=205-i*45;
    grid+='<path d="M30 '+y+'H510" stroke="#ffffff36"/><text x="20" y="'+(y+4)+'" text-anchor="end">'+top*i/4+'</text>';
  }
  bins.forEach((values,i)=>values.forEach((v,j)=>{
    const h=v*180/top;
    bars+='<rect rx="1.8" x="'+(31+24*i+10*j)+'" y="'+(205-h)+'" width="9" height="'+h+'" fill="var('+(j?'--c':'--light')+')"><title>Score '+(i*.05).toFixed(2)+' to '+((i+1)*.05).toFixed(2)+' · '+(j?'StyleGAN':'Real')+' · '+v+'</title></rect>';
  }));
  let ticks='';
  for(let i=0;i<=4;i++)ticks+='<text x="'+(30+120*i)+'" y="228" text-anchor="middle">'+(i/4).toFixed(2)+'</text>';
  $('hist').innerHTML='<svg role="img" aria-label="Two score distributions for real and generated images with threshold at '+cut+'" viewBox="0 0 535 242" font-family="monospace" font-size="14" fill="#fff"><text x="0" y="9">Images</text>'+grid+bars+ticks+'<path d="M'+(30+480*cut)+' 15V205" stroke="white" stroke-width="2.5" stroke-dasharray="6 4"/></svg>';
}
$('cut').oninput=render;
$('reset').onclick=()=>{$('cut').value=50;render()};
render();

function transferView(compressed){
 $('normal').setAttribute('aria-pressed',String(!compressed))
 $('compressed').setAttribute('aria-pressed',String(compressed))
 $('cleanResult').hidden=compressed
 $('jpegResult').hidden=!compressed
 $('transferSummary').textContent=compressed?'After resizing to 192 pixels, restoring to 256 and saving at JPEG quality 85, inpainting accuracy fell to 59.77%. The detector missed 328 of 512 edits.':'On unseen inpainting, accuracy rose from 61.91% to 75.49%. The detector still missed 202 of 512 edited images.'
}
$('normal').onclick=()=>transferView(false)
$('compressed').onclick=()=>transferView(true)
