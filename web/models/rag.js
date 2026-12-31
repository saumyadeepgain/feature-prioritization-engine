'use strict';
const notes=[
  ['Speech · split','speech','Eight speakers were tested in the accent study. Training used 21 other speakers and validation used six. Each recording contributed three windows.'],
  ['Speech · labels','speech','Hindi and Bengali are the two archive labels. WavLM combined its sixth and ninth layers for the speech classifier.'],
  ['Speech · performance','speech','The accent classifier matched the label on two of eight recordings. Its 25% accuracy is below the constant baseline of 50%.'],
  ['Faces · threshold','vision','The face model flags scores at or above a threshold of 0.50 by default. Increasing this threshold reduces the number of flagged images.'],
  ['Faces · test images','vision','The deepfake test set contains 64 real photographs and 64 StyleGAN images. The classifier uses DenseNet-121 features.'],
  ['Faces · errors','vision','At the default cutoff, 28 real images were falsely flagged and 12 generated images were missed. Accuracy was 68.75%.'],
  ['Captions · references','caption','Each generated caption was compared with five human references from Flickr8k. The test covers 96 images.'],
  ['Captions · attention','caption','The caption decoder distributes attention across 16 image regions. The encoder is a frozen ResNet-50.'],
  ['Captions · evaluation','caption','The caption model achieved a corpus BLEU-4 score of 0.089. CIDEr-D was 0.184 and ROUGE-L was 0.334.'],
  ['Retrieval · reader','rag','The RAG reader uses DistilBERT to extract a text span from one of the top three retrieved documents. The reader cited a paired source on 17 of 30 questions.'],
  ['Retrieval · ranking','rag','The neural run fuses MiniLM and BM25 rankings over 778 chunks. Whole-document BM25 achieved 77.1% mean recall at five.'],
  ['Retrieval · benchmark','rag','RAGBench contains 30 sample questions across finance, biomedicine and law in this study. Their associated documents serve as approximate relevance labels.']
];
const stop=new Set('how many who where why did will there these those is at from on in am i and the that as to was of a an it are does do what for were with be can which tell me about'.split(' '));
const words=t=>(t.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>!stop.has(w)).map(w=>w.length>4?w.replace(/s$/,''):w);
function rank(list,query){
  const docs=list.map(words),len=avg(docs.map(d=>d.length))||1,terms=[...new Set(words(query))];
  return docs.map((doc,i)=>{
    let score=0;
    for(const term of terms){
      const f=doc.filter(w=>w===term).length;
      if(!f)continue;
      const df=docs.filter(d=>d.includes(term)).length;
      const idf=Math.log(1+(docs.length-df+.5)/(df+.5));
      score+=idf*f*2.2/(f+1.2*(.25+.75*doc.length/len));
    }
    return {i,score};
  }).filter(x=>x.score>0).sort((a,b)=>b.score-a.score||a.i-b.i);
}
$('nDocs').textContent=notes.length+' notes';
function ask(){
  const text=$('q').value.trim(),ranking=rank(notes.map(n=>n[2]),text).slice(0,3);
  $('citations').innerHTML=ranking.map(({i,score},j)=>{
    const [title,page,passage]=notes[i];
    return '<div class="cite"><div class="line"><b><a href="'+page+'.html">['+(j+1)+'] '+title+'</a></b><span class="small">'+score.toFixed(2)+'</span></div><p>'+passage+'</p></div>';
  }).join('')||'<div class="cite"><p>No note matched this question.</p></div>';
  if(!ranking.length){
    $('outcome').textContent='No supporting note';
    $('answer').textContent='Try a question about the speech, face, caption or retrieval experiments.';
    return;
  }
  const parts=notes[ranking[0].i][2].split(/(?<=[.!?])\s+/);
  const best=rank(parts,text)[0];
  $('outcome').textContent='Source excerpt · [1]';
  $('answer').textContent=parts[best?.i??0];
}
$('query').onsubmit=e=>{e.preventDefault();ask()};
document.querySelectorAll('.chips button').forEach(b=>b.onclick=()=>{$('q').value=b.textContent;ask()});
function benchmark(){
  const subset=cases.filter(r=>r.id.startsWith($('domain').value));
  const get=k=>avg(subset.map(r=>+r[k]));
  $('baseline').innerHTML=figures([[pct(get('bm25_recall5')),'BM25 recall@5'],[pct(get('recall5')),'Hybrid recall@5'],[subset.filter(r=>r.citation_in_gold).length+'/'+subset.length,'Paired citations']]);
  $('report').innerHTML='<p class="fine" style="margin-top:16px">Mean answer token F1 was <strong>'+num(get('token_f1'))+'</strong> against machine-generated reference answers. Short extracts often miss calculations or explanation. Every span was found verbatim in its cited chunk.</p><details><summary>Inspect '+subset.length+' citation checks</summary>'+table(['Query ID','Cited document','Paired?'],subset.map(r=>[r.id,r.citation.split('::')[0],r.citation_in_gold?'Yes':'No']))+'</details>';
}
$('offline').innerHTML=table(['Mode','Recall@5','Errors'],Object.entries(data.offline).map(([name,o])=>[name.replace('_',' + '),pct(o['recall@5'].mean),o.errors]));
$('domain').onchange=benchmark;
ask();benchmark();
