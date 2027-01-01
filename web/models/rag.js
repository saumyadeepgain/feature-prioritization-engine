'use strict';
const notes=[
  ['Speech · new experiment','speech','Six language groups were tested on 72 recordings with 27.78% accuracy. The acoustic baseline used 192 training recordings.'],
  ['Faces · transfer','vision','On DeepFakeFace the frequency-based detector reached 48.14% accuracy before mixed training.'],
  ['Captions · expanded','caption','The updated caption model was trained on 832 images. CIDEr-D improved to 0.332. BLEU-4 improved to 0.113.'],
  ['Speech · split','speech','Eight speakers were tested in the accent study. Training used 21 other speakers and validation used six. Each recording contributed three windows.'],
  ['Speech · labels','speech','Hindi and Bengali are the two archive labels. WavLM combined its sixth and ninth layers for the speech classifier.'],
  ['Speech · performance','speech','The original accent classifier matched the label on two of eight recordings. Its 25% accuracy is below the constant baseline of 50%.'],
  ['Faces · threshold','vision','The face model flags scores at or above a threshold of 0.50 by default. Increasing this threshold reduces the number of flagged images.'],
  ['Faces · test images','vision','The deepfake test set contains 64 real photographs and 64 StyleGAN images. The classifier uses DenseNet-121 features.'],
  ['Faces · errors','vision','At the default cutoff, 28 real images were falsely flagged and 12 generated images were missed. Accuracy was 68.75%.'],
  ['Captions · references','caption','Each generated caption was compared with five human references from Flickr8k. The test covers 96 images.'],
  ['Captions · attention','caption','The caption decoder distributes attention across 16 image regions. The encoder is a frozen ResNet-50.'],
  ['Captions · evaluation','caption','The original caption model achieved a corpus BLEU-4 score of 0.089. CIDEr-D was 0.184 and ROUGE-L was 0.334.'],
  ['Retrieval · reader','rag','The RAG reader uses DistilBERT to extract a text span from one of the top three retrieved documents. The reader cited a paired source on 17 of 30 questions.'],
  ['Retrieval · ranking','rag','The neural run fuses MiniLM and BM25 rankings over 778 chunks. Whole-document BM25 achieved 77.1% mean recall at five.'],
  ['Retrieval · benchmark','rag','RAGBench contains 30 sample questions across finance, biomedicine and law in this study. Their associated documents serve as approximate relevance labels.']
];
function ask(){
 const text=$('q').value.trim(),custom=$('sources').value.trim()
 const docs=custom?custom.split(/\n\s*\n+/).map((t,i)=>['Source '+(i+1),null,t]):notes
 $('nDocs').textContent=docs.length+' sources'
 const corpus=EvidenceReader.prepare(docs.map(n=>n[2])),neural=$('method').value!=='lex'
 const results=EvidenceReader.search(corpus,text,$('method').value==='strict'?{...ragWeights,threshold:ragWeights.strict}:ragWeights)
 if(!neural)results.rows.sort((a,b)=>b.lexical-a.lexical)
 const top=neural?results.answer:results.rows[0]
 const citations=$('citations');citations.replaceChildren()
 results.rows.slice(0,3).forEach((r,i)=>{
   const [title,page,passage]=docs[r.doc],block=document.createElement('div')
   block.className='cite'
   const a=document.createElement(page?'a':'b')
   if(page)a.href=page+'.html'
   a.textContent='['+(i+1)+'] '+title+' · '+(neural?r.score:r.lexical).toFixed(2)
   const p=document.createElement('p'),mark=document.createElement('mark')
   mark.textContent=r.text
   p.append(passage.slice(Math.max(0,r.start-70),r.start),mark,passage.slice(r.end,r.end+70))
   block.append(a,p);citations.append(block)
 })
 if(!results.rows.length)citations.textContent='No note matched this question.'
 $('outcome').textContent=top?(neural?'Neural':'Lexical')+' · Source excerpt · [1]':'No supporting note'
 $('answer').textContent=top?top.text:'Add more context or try a more specific question.'
}
$('method').onchange=ask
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
