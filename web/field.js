'use strict'
const db=externalData,months=['August','September','October']
const intro=(over,title,body)=>`<div class="intro"><div class="eyebrow">${over}</div><h1>${title}</h1><p>${body}</p></div>`
function cart(m='all'){
 const rows=db.cart.months.filter(a=>m==='all'||a[0]===m)
 const [v,a,p]=[1,2,3].map(i=>sum(rows.map(r=>r[i])))
 const funnel=[['First view',v],['Added to cart',a],['Transaction',p]]
 $('root').innerHTML=intro('Cartscope &nbsp; / &nbsp; Retailrocket · 2015','Where did shoppers leave?','Follow each visitor and item for 24 hours after the first recorded view. A purchase counts only when a cart event came first.')+
 stats([['Eligible view pairs',n(v),'Visitor × product'],['Added to cart',n(a),pct(a/v,2)+' of views'],['Purchased',n(p),pct(p/a)+' of carts'],['Full conversion',pct(p/v,2),'Within 24 hours']])+
 panel('Ordered funnel',funnel.map(([k,c],i)=>`<div class="item"><div class="row"><b>${k}</b><b>${n(c)}</b></div><div class="stripe"><i style="width:${100*c/v}%"></i></div><small>${i? n(funnel[i-1][1]-c)+' pairs dropped since the prior step':'100% · eligible pairs'}</small></div>`).join(''),sel('Cohort',[['all','All cohorts'],...db.cart.months.map(x=>x[0])],m,'cart(this.value)'))+
 panel('First-view cohorts',table(['Month','View pairs','Carts','Transactions','View → order'],db.cart.months.map(([t,v,a,p])=>[t,n(v),n(a),n(p),pct(p/v,2)]))+
 '<p>Across '+n(db.cart.events)+' events, '+n(db.cart.censored)+' pairs lacked a full day of follow-up and were excluded. Strict timestamps exclude ties. A visitor can contribute more than one item.</p><p>Instrument cart errors and missing steps before attributing the drop to checkout design. These observations cannot establish an experiment effect.</p><a href="https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset">Event source ↗</a> · <a href="cartscope.html">Experiment planner →</a>')
}
function delivery(mode='delivery'){
 const d=db[mode],k=mode==='delivery'
 const info=k?'The delivery records have no promised deadline. This study measures trips lasting longer than four hours, an explicit scenario.':'A pickup is late if its recorded time exceeds the promised end of the pickup window.'
 $('root').innerHTML=intro('DeliveryIQ &nbsp; / &nbsp; LaDe · Jilin','Does the risk estimate hold up?',info)+
 stats([['Raw orders',n(d.n),n(d.invalid)+' excluded'],['Train',n(d.train),'May to July'],['Future records',n(sum(d.months.map(x=>x[1]))),'August to October'],['Training event rate',pct(d.prior,2),'Constant baseline']])+
 panel('Forecast and observed rate',chart(d.months.map(([t,count,pos,expected])=>[months[t-8],100*expected,100*pos/count]),['Forecast %','Observed %'])+table(['Month','Orders','Actual','Forecast','Brier ↓','Baseline ↓','AUC'],d.months.map(([t,count,pos,expected,b,base,auc])=>[months[t-8],n(count),pct(pos/count,2),pct(expected,2),pill(b.toFixed(5),b<base?'ok':'hot'),base.toFixed(5),auc?.toFixed(3)??'—'])),sel('Task',[['delivery','Delivery duration'],['pickup','Pickup deadline']],mode,'delivery(this.value)'))+
 panel('What this tests','<p>Frozen logistic model using acceptance hour, region, area type and available window. Training includes only outcomes known by July. A red Brier score means a constant estimate from training was at least as accurate that month.</p><p>This is an independent historical transport study. The original Brazilian Olist model requires its own features and fresh outcomes before release.</p><a href="https://huggingface.co/datasets/Cainiao-AI/LaDe">Source ↗</a> · <a href="delivery.html">Brazil backtest</a> · <a href="#monitor">Monitor new predictions →</a>')
}
let handle=null,runId=0
function bounds(events){
 const n=events.length
 if(!n)return null
 const limit=fn=>sum(events.map(({y,p})=>y===null?fn(p**2,(1-p)**2):(p-y)**2))/n
 return [limit(Math.min),limit(Math.max)]
}
function metrics(raw){
 if(raw.length>8000000)throw Error('Limit the feed to 8 MB.')
 let rows=raw.trim().split(/\r?\n/);if(rows.shift()?.trim()!=='event_id,scored_at,probability,late')throw Error('Check the four column names and their order.')
 const ids=new Set(),now=Date.now()
 let parsed=rows.map((r,i)=>{
  const [key,s,p,y,...extra]=r.split(','),t=Date.parse(s)
  if(!/^[\w-]{1,64}$/.test(key)||ids.has(key)||extra.length||!/^\d{4}-\d\d-\d\dT.*Z$/.test(s)||!Number.isFinite(t)||t>now||! /^(0(\.\d+)?|1(\.0+)?)$/.test(p)||!['0','1',''].includes(y))throw Error('Invalid or duplicate event at line '+(i+2))
  ids.add(key);return {t,p:+p,y:y===''?null:+y}
 }).sort((a,b)=>b.t-a.t)
 if(!parsed.length)throw Error('No events yet.')
 const active=parsed.filter(x=>x.t>=now-7*day),mature=active.filter(x=>x.y!==null),len=mature.length,avg=fn=>sum(mature.map(fn))/len
 const gap=len?avg(x=>x.p-x.y):null,stale=now-parsed[0].t>day
 const interval=bounds(active), incomplete=active.length?1-len/active.length:1
 let alert=stale?'Stale feed · last score over 24 hours ago':incomplete>.2?'Calibration alert paused · over 20% unresolved':len<30?'Waiting for at least 30 labelled events':Math.abs(gap)>.05?'Review calibration · gap over 5 points':'Within the selected alert threshold'
 return `<strong class="${stale||incomplete>.2||len<30||Math.abs(gap)>.05?'danger':'good'}">${alert}</strong><p>Latest score ${new Date(parsed[0].t).toISOString()} · ${n(active.length)} events in seven days · ${n(active.length-len)} pending</p><p>Full-window Brier range with unresolved outcomes · ${interval?interval.map(x=>x.toFixed(4)).join(" to "):"—"}</p>`+stats([['Labelled',n(len),'Trailing 7 days'],['Predicted',len?pct(avg(x=>x.p)):'—','Labelled subset'],['Observed',len?pct(avg(x=>x.y)):'—','Late outcomes'],['Brier score',len?avg(x=>(x.p-x.y)**2).toFixed(4):'—','Lower is better']])
}
function monitor(){
 $('root').innerHTML=intro('DeliveryIQ &nbsp; / &nbsp; Rolling monitor','Watch incoming outcomes.','Connect a local CSV with anonymous event IDs. Rows are processed here in your browser. No external feed is connected by default.')+
 panel('Last seven days','<div class="tools"><input aria-label="Check a snapshot" id="snapshot" type="file" accept=".csv">'+btn('Watch a file','watch()','primary')+btn('Stop','stopFeed()')+btn('Download example','example()')+'</div><p id="feed" role="status">Waiting for a file</p><div id="stream" aria-live="polite"></div>')+
 panel('Feed contract','<p>Use the exact header below. Use an opaque ID, a UTC timestamp ending in Z, probability from 0 to 1 and a late outcome of 0 or 1. Leave the outcome empty until known. Update that row when the delivery closes.</p><code class="wideText">event_id,scored_at,probability,late</code><p>Watch refreshes every 15 seconds while this tab is open in a supported browser. The alert uses a 5 percentage point gap and a 30-label minimum. Monitoring pauses calibration alerts when more than 20% of outcomes are pending or the last score is over a day old. These limits are operational assumptions. Delayed labels can bias the estimate.</p>')
 $('snapshot').onchange=()=>{stopFeed();readFile($('snapshot').files[0],runId,false)}
}
function stopFeed(){clearInterval(handle);runId++;if($('feed'))$('feed').textContent='Stopped'}
async function readFile(f,id,watching){
 try{if(f.size>8000000)throw Error('Limit the feed to 8 MB.');let raw=await f.text();if(id!==runId)return
 $('stream').innerHTML=metrics(raw);$('feed').textContent=(watching?'Watching':'Snapshot')+' · '+new Date().toLocaleTimeString()
 }catch(e){if(id===runId){$('stream').textContent='';$('feed').textContent=e.message}}
}
async function watch(){
 stopFeed();const id=runId
 if(!window.showOpenFilePicker){$('feed').textContent='Use snapshot mode in this browser.';return}
 try{let [f]=await window.showOpenFilePicker();const tick=async()=>{try{await readFile(await f.getFile(),id,true)}catch{if(id===runId){stopFeed();$('feed').textContent='File access lost.';$('stream').textContent=''}}}
 if(id===runId){handle=setInterval(tick,15000);tick()}}catch{if(id===runId)$('feed').textContent='No file selected'}
}
function example(){download('simulated-scores.csv','event_id,scored_at,probability,late\n'+Array.from({length:40},(_,i)=>['demo-'+i,new Date(Date.now()-i*3600000).toISOString(),.3,Number(i%4===0)].join(',')).join('\n'))}
function route(){stopFeed();if(location.hash==='#monitor')monitor();else if(location.hash==='#delivery')delivery();else cart()}
window.addEventListener('hashchange',route);route()
