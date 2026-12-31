'use strict';
const captions=cases.map(c=>c.tokens.join(' '));
$('baseline').innerHTML=table(['Metric','Score'],Object.entries(m).map(([name,score])=>[name==='CIDEr'?'CIDEr-D':name,num(score)]));
$('repeats').textContent='Only '+new Set(captions).size+' distinct captions were produced for '+cases.length+' images. '+cases.filter(c=>c.tokens.includes('<unk>')).length+' include an unknown word. Generic or repeated captions limit usefulness.';
const select=$('sample');
cases.forEach((c,i)=>select.add(new Option('Image '+String(i+1).padStart(2,'0')+' of '+cases.length,i)));
function render(){
  const index=Number(select.value),item=cases[index],tokens=item.tokens;
  $('num').textContent=tokens.length+' words';
  const show=i=>{
    const weights=data.attention[index][i].map(v=>v/10000),max=Math.max(...weights),min=Math.min(...weights);
    $('attentionLabel').textContent='Peak '+pct(max);
    $('attention').innerHTML=weights.map((v,n)=>{
      const t=(v-min)/(max-min||1);
      const bg='hsl(278 62% '+(24+t*61)+'%)';
      return '<div style="background:'+bg+';color:'+(t<.55?'white':'#24132d')+'" title="Row '+(Math.floor(n/4)+1)+', column '+(n%4+1)+'">'+pct(v)+'</div>';
    }).join('');
    const k=weights.indexOf(max);
    $('diagnosis').textContent='“'+tokens[i]+'” puts its highest weight ('+pct(max)+') on row '+(1+Math.floor(k/4))+', column '+(1+k%4)+'. Color is scaled within this word.';
  };
  const start=tokens.length>2?2:0;
  buttons($('tokens'),tokens,start,show);
  if(tokens.length)show(start);
  else{$('attention').textContent='No tokens were generated.';$('attentionLabel').textContent='';$('diagnosis').textContent='The model stopped immediately.'}
  const count=captions.filter(t=>t===captions[index]).length;
  $('result').innerHTML=figures([[num(item.cider),'CIDEr-D'],[num(item.rouge),'ROUGE-L'],[count,'Images with this caption']]);
}
function step(delta){select.selectedIndex=(select.selectedIndex+cases.length+delta)%cases.length;render()}
$('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);select.onchange=render;render();
