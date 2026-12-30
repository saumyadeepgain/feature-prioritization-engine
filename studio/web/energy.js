
let siteIdx=0,method='boost',meterResult=null,tariff=8,share=10;
const methods=['previous','yesterday','weekly','boost'],mNames=['Last hour','Yesterday','Last week','Boosting'];
function meterPage(){
 let a=DB.energy,t=a.sites[siteIdx],j=methods.indexOf(method),nav=tabs('Forecast','All meters','Import meter'),
 acts=tools(btn('Sample CSV',"download('meter.csv',DB.sampleMeter)"),btn('Import CSV',"pickMeter()",'primary'));
 let selected=a.metrics[method],delta=1-selected.mae/a.metrics.previous.mae;
 let kpis=stats([['Meter series',a.meters,'Genome 1 · subset'],['Forecasts',n(a.n),'Held-out hours'],['Pooled MAE',selected.mae.toFixed(3),mNames[j]],[delta<0?'Error increase':'Error reduction',pct(Math.abs(delta)),'vs last hour',delta<0?'warn':delta>0?'good':'']]);
 let body=tab===1?stats(methods.map((k,i)=>[mNames[i],a.metrics[k].mae.toFixed(3),'Pooled hourly MAE'])):kpis;
 if(tab===0){
 let best=methods.reduce((x,y)=>t.metrics[x].mae<=t.metrics[y].mae?x:y);
 body+=grid(panel('Daily mean readings',tools(sel('Building',a.sites.map((s,i)=>[i,s.site.replace('_',' ')]),siteIdx,'siteIdx=+this.value;draw()'),sel('Method',methods.map((k,i)=>[k,mNames[i]]),method,'method=this.value;draw()'))+chart(t.daily.map(v=>[fmt(v[0]),v[1],v[j+2]]),['Observed',mNames[j]])+
 note(mNames[methods.indexOf(best)]+' has the lowest error at this site','One-hour forecasts evaluated on '+n(t.n)+' matched hours. Daily means include only matched hours. The scores use hourly errors. Days without matched readings are omitted.')+
 '<div class="edge"></div>'+table(['Method','MAE ↓','RMSE ↓'],methods.map((k,i)=>[k===method?pill(mNames[i],'ok'):mNames[i],t.metrics[k].mae.toFixed(3),t.metrics[k].rmse.toFixed(3)])),btn('Export daily','exportMeter()','plain')),
 panel('Boosting peak warnings',`<p class="help">The training period’s 95th percentile is <b>${n(t.threshold)}</b>. A boosting forecast at or above it triggers an alert.</p>
 <div class="item">${t.peaks?'<b>'+t.hits+' / '+t.peaks+'</b> true peaks flagged'+bar(t.hits/t.peaks):'No peaks on matched hours. Recall is unavailable for this site.'}</div><div class="item"><b>${t.alerts-t.hits}</b> false alerts out of ${t.alerts}</div><div class="item">Precision <b>${pct(Studio.rate(t.hits,t.alerts))}</b> · Recall <b>${pct(Studio.rate(t.hits,t.peaks))}</b></div>`)+
 panel('Boosting underpredictions',table(['UTC','Actual','Forecast','Gap'],t.misses.map(([d,x,y])=>[d.slice(5),n(x),n(y),n(x-y)]))+'<p class="sub">Check meter quality and operating hours before treating an error as waste.</p>'))
 }
 if(tab===1)body+=panel('Site comparison',table(['Building','Hours',...mNames,'Best MAE'],a.sites.map((t,i)=>{let ma=methods.map(k=>t.metrics[k].mae);return [btn(t.site.replace('_',' '),`siteIdx=${i};go(0)`,'plain'),n(t.n),...ma.map(x=>x.toFixed(3)),pill(mNames[ma.indexOf(Math.min(...ma))],ma[3]===Math.min(...ma)?'ok':'hot')]})),pill('Hourly MAE · lower is better'));
 if(tab===2){
 body=panel('Evaluate a private meter',`<p class="help">Choose a CSV with the header <b>timestamp,kw</b> and 240 to 35,040 consecutive hourly readings. Use YYYY-MM-DD HH:00, in UTC. Your data stays in this tab.</p><div class="gap">${tools(btn('Run sample','loadMeter(DB.sampleMeter);draw()'),btn('Choose file','pickMeter()','primary'))}</div>`);
 if(meterResult){let r=meterResult[0],total=sum(r.rows.map(x=>x.actual));
 body+=grid(panel('Your last 20%',table(['Baseline','MAE','RMSE','Next kW'],meterResult.map(t=>[Meter.names[t.lag],n(t.mae),n(t.rmse),n(t.next)]))+note('Next hour · '+r.when+' UTC','Baselines are ranked by mean absolute error on the final '+n(r.rows.length)+' hours. Only the reference meters use the trained model.')+
 chart(r.rows.slice(-48).map(x=>[x.time.slice(5,13)+'h',x.actual,x.pred]),['Observed kW',Meter.names[r.lag]])+tools(btn('Export hourly errors','exportErrors()'),btn('Clear readings','meterResult=null;draw()','plain'))),
 panel('Energy scenario',form(num('Tariff (₹/kWh)','tariff',tariff,0,1e5,.01)+num('Reduction (%)','share',share,0,100),'d=>{tariff=+d.tariff;share=+d.share;draw()}','Estimate')+note('₹'+n(total*tariff*share/100)+' potential savings',n(total)+' kWh over '+r.rows.length+' held-out hours at a flat rate. Assumed reduction only.')))}
 }
 return [nav,acts,body]
}
function pickMeter(){pick(loadMeter)}
function loadMeter(s){let data=Meter.parse(s);meterResult=[1,24,168].map(k=>Meter.evaluate(data,k)).sort((a,b)=>a.mae-b.mae);tab=2}
function exportMeter(){let t=DB.energy.sites[siteIdx];csv(t.site+'.csv',[['UTC day','Observed',...mNames],...t.daily])}
function exportErrors(){
 const headers=['UTC','Actual kW',...meterResult.flatMap(({lag})=>[Meter.names[lag]+' kW',Meter.names[lag]+' error kW'])];
 const rows=meterResult[0].rows.map(({time,actual},i)=>[
  time,actual,...meterResult.flatMap(t=>[t.rows[i].pred,t.rows[i].error])
 ]);
 csv('meter_errors.csv',[headers,...rows]);
}

let topK=5,domain='All',algorithm='Fusion',auditFilter='All queries';
const ragModels=['Words','Characters','Fusion'],cutoffs=[1,3,5,10];
function setRagDomain(value){domain=value;draw()}

function ragAudit(r,model=algorithm,k=topK){
 const found=r[model].slice(0,k);
 const missing=r.gold.filter(id=>!found.includes(id));
 const recall=(r.gold.length-missing.length)/r.gold.length;
 return {id:r.id,gold:r.gold,found,missing,recall};
}

function ragRows(){
 return DB.retrieval.rows.filter(x=>domain==='All'||x.domain===domain);
}

function ragVisible(){
 return ragRows().map(r=>ragAudit(r))
  .filter(r=>auditFilter==='All queries'||(auditFilter==='No matches'?r.recall===0:r.recall<1))
  .sort((a,b)=>a.recall-b.recall);
}

function exportAudit(){
 const rows=ragVisible().map(r=>[
  r.id,algorithm,topK,r.gold.join(' '),r.found.join(' '),r.missing.join(' '),r.recall
 ]);
 csv('retrieval_audit.csv',[['Query','Method','Cutoff','Source IDs','Retrieved IDs','Missing IDs','Recall'],...rows]);
}

function ragPage(){
 const rows=ragRows();
 const avg=(model,k=topK)=>sum(rows.map(r=>ragAudit(r,model,k).recall))/rows.length;
 const misses=rows.filter(r=>ragAudit(r).recall===0).length;
 const nav=tabs('Comparison','Query audit');
 const acts=tools(
  sel('Domain',['All','finance','biomedical','legal'],domain,'setRagDomain(this.value)'),
  sel('Cutoff',cutoffs.map(k=>[k,'Top '+k]),topK,'topK=+this.value;draw()'),
  sel('Algorithm',ragModels,algorithm,'algorithm=this.value;draw()')
 );
 let page=stats([
  ['Queries',rows.length,domain==='All'?'All domains':domain],
  ['Documents',DB.retrieval.docs,'Pooled across domains'],
  ['Mean recall',pct(avg(algorithm)),algorithm+' @ '+topK,'good'],
  ['Total misses',misses,'No source document found']
 ]);
 if(tab===0){
  const counts=ragModels.map(k=>{
   const recalls=rows.map(r=>ragAudit(r,k).recall);
   const full=recalls.filter(x=>x===1).length,none=recalls.filter(x=>x===0).length;
   return [k,full,rows.length-full-none,none];
  });
  page+=grid(
   panel('Recall at '+topK,bars(ragModels.map(k=>[k,avg(k),pct(avg(k))]))+
    table(['Method','Full recall','Partial','None'],counts)+
    note('How to read recall','Each query counts equally. The original source documents act as relevance labels. This measures search coverage only.')),
   panel('Recall by cutoff',bars(cutoffs.map(k=>['Top '+k,avg(algorithm,k),pct(avg(algorithm,k))]))+
    '<div class="edge">'+btn('Inspect missing sources',"auditFilter='Missing sources';go(1)",'primary')+'</div>'+
    note('Method','Words uses TF-IDF on single words and pairs. Characters matches fragments within words. Fusion combines reciprocal ranks with a constant of 60.'),pill(algorithm))
  );
 }else{
  const visible=ragVisible();
  const lines=visible.map(r=>[
   e(r.id),r.gold.join(', '),r.found.map(id=>r.gold.includes(id)?pill(id,'ok'):id).join(' ')||'—',
   r.missing.join(', ')||'—',pct(r.recall)
  ]);
  page+=panel('Query audit · '+visible.length+' of '+rows.length,
   '<p class="sub gap">Highlighted IDs match source documents. The summary above covers the entire selected domain.</p>'+
   table(['Query','Source IDs','Retrieved IDs','Missing IDs','Recall'],lines),
   tools(sel('Show',['All queries','Missing sources','No matches'],auditFilter,'auditFilter=this.value;draw()'),
    btn('Export audit','exportAudit()'))
  );
 }
 return [nav,acts,page];
}
