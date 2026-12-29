
let reviewPage=0;
let capacity=10,eff=30,value=60,cost=2,orderTrial={origin:'SP',destination:'RJ',days:12,amount:120,freight:16,items:2,merchants:1,weekday:1};
const hold=(DB.hold||"").trim().split('\n').slice(1).map((s,i)=>{
 let [date,origin,destination,days,items,merchants,amount,freight,local,weekday,late,score]=s.split(',');
 return {id:i+1,date,origin,destination,days:+days,items:+items,merchants:+merchants,amount:+amount,freight:+freight,local:+local,weekday:+weekday,late:+late,score:+score}
}).sort((a,b)=>b.score-a.score);
const statesBR='AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split(' ');
function risk(x){
 let m=DB.model,l=m.logit,contributions=m.names.map((key,j)=>{
 let v=key.startsWith('to_')?+(x.destination===key.slice(3)):key.startsWith('from_')?+(x.origin===key.slice(5)):key==='local'?x.local??+(x.destination===x.origin&&!x.multi_state):+x[key];
 return [key,(v-l.means[j])*l.coef[j]/l.scale[j]]});
 let score=1/(1+Math.exp(-l.intercept-sum(contributions.map(t=>t[1]))));
 return {score,contributions:contributions.sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))};
}
function scoreTrial(d){
 if(+d.merchants>+d.items)throw Error('More sellers than items.');
 const multi_state=d.multi_state==='multiple';
 if(multi_state&&+d.merchants<2)throw Error('Multiple states require at least two sellers.');
 orderTrial={...d,multi_state};
 draw();
}
function breakEven(hits,count,price,fee){
 if(!fee)return '0%';
 const expense=count*Math.round(fee*100),maximum=hits*Math.round(price*100);
 if(expense>maximum)return 'Unreachable';
 return pct(expense/maximum,2);
}
function queueTable(q){
 if(DB.queue){
  const points=DB.queue.filter(t=>[1,5,10,20,50,100,capacity].includes(t.p));
  return panel('Capacity comparison',table(['Top share','Reviewed','Late identified','Recall','Cutoff'],points.map(t=>[
   t.p+'%',n(t.length),n(t.hits),pct(t.hits/DB.delivery.scores.logistic.late),pct(t.score,2)
  ]))+note('Published summary','This version uses aggregate counts. Score a new example in the next tab. The source includes scripts to rebuild individual review queues locally.'));
 }
 const start=reviewPage*10,end=Math.min(q.length,start+10);
 const pager=tools(
  start>10?btn('First','reviewPage=0;draw()'):'',
  start?btn('Previous','reviewPage--;draw()'):'',
  '<small>'+n(start+1)+'–'+n(end)+' of '+n(q.length)+'</small>',
  end<q.length?btn('Next','reviewPage++;draw()'):'',
  end+10<q.length?btn('Cutoff','reviewPage='+Math.floor((q.length-1)/10)+';draw()'):''
 );
 const rows=q.slice(start,end).map((t,i)=>[
  n(start+i+1),'#'+t.id,t.date,t.origin+' → '+t.destination,t.days+' days',
  pct(t.score,2),pill(t.late?'Late':'On time',t.late?'hot':'ok'),
  btn('Inspect',`orderTrial={...hold.find(t=>t.id===${t.id})};go(1)`)
 ]);
 return panel('Ranked orders',table(['Rank','Row','Date','Route','Promise','Risk score','Outcome',''],rows),pager);
}
function deliveryPage(){
 let nav=tabs('Review queue','Score an order','Model checks'),d=DB.delivery,r=d.scores.logistic;
 let q=DB.queue?DB.queue[capacity-1]:hold.slice(0,Math.ceil(hold.length*capacity/100)),hits=DB.queue?q.hits:sum(q.map(x=>x.late)),lift=hits/q.length/r.rate,net=hits*eff/100*value-q.length*cost;
 let body=stats([['Held-out orders',n(r.n),'Jun – Aug 2018'],['Late deliveries',r.late,pct(r.rate,2)+' of orders'],['In review queue',n(q.length),capacity+'% capacity'],['Late-order lift',lift.toFixed(2)+'×',hits+' late in queue','good']]);
 if(tab===0){
 let by=DB.queue?DB.queue.filter(v=>v.p%10===0).map((v,i,a)=>(v.hits-(a[i-1]?.hits||0))/(v.length-(a[i-1]?.length||0))):Array.from({length:10},(_,i)=>{let chunk=hold.slice(Math.ceil(i*hold.length/10),Math.ceil((i+1)*hold.length/10));return sum(chunk.map(x=>x.late))/chunk.length});
 body+=grid(panel('Late rate by score band','<p class="sub">Each row covers one tenth of the orders, ranked from highest to lowest risk.</p>'+bars(by.map((a,i)=>[i===0?'Highest risk':i===9?'Lowest risk':'Band '+(i+1),a/Math.max(...by),pct(a,2),i===0?'#c16439':'#388b79']))+note('Ranking only','The mean score was '+pct(r.mean_score)+' versus '+pct(r.rate)+' actually late. Use it to rank reviews. The scores overstate risk.','caution')),
 panel('Review scenario',form(num('Capacity (%)','k',capacity,1,100)+num('Rescue rate (%)','eff',eff,0,100)+num('Value saved (R$)','value',value,0,1e5,.01)+num('Review cost (R$)','cost',cost,0,1e4,.01),'d=>{reviewPage=0;capacity=+d.k;eff=+d.eff;value=+d.value;cost=+d.cost;draw()}','Recalculate')+
 `<div class="item"><small>Estimated net value</small><h2 class="${net<0?'warn':'good'}">R$ ${n(net)}</h2></div><div class="item"><b>${breakEven(hits,q.length,value,cost)}</b> break-even rescue rate</div>
 <div class="item"><b>${pct(hits/q.length,2)}</b> of reviewed orders were late<br><b>${pct(hits/r.late)}</b> of late orders identified</div>
 <div class="item"><b>${n(q.length-hits)}</b> on-time orders reviewed<br><b>${n(r.late-hits)}</b> late orders outside the queue</div>`+note('Hypothetical impact','Assumes the intervention rescues a share of flagged late orders. No intervention was observed.')))+
 '<div class="edge">'+queueTable(q)+'</div>'
 }
 if(tab===1){
 let t=orderTrial,z=risk(t),multi=t.multi_state??(t.local===0&&t.origin===t.destination);
 // A browser rescore can differ from the exported score by a few floating-point units.
 let above=z.score>=(DB.queue?q.score:q.at(-1).score)-1e-12;
 let fields=field('Origin state',sel('origin',statesBR,t.origin))+field('Buyer state',sel('destination',statesBR,t.destination))+num('Days promised','days',t.days,1,365)+field('Purchase day',sel('weekday',['Mon','Tue','Wed','Thu','Fri','Sat','Sun'].map((k,i)=>[i,k]),t.weekday))+num('Item count','items',t.items,1,500)+num('Sellers','merchants',t.merchants,1,500)+field('Seller locations',sel('multi_state',[['single','One state'],['multiple','Multiple states']],multi?'multiple':'single'))+num('Price (R$)','amount',t.amount,0,1e7,.01)+num('Freight (R$)','freight',t.freight,0,1e7,.01);
 body=grid(panel('Purchase-time features',form(fields,'scoreTrial','Score order')+note('Input assumption','Enter the first seller state alphabetically. A shipment is local only if all sellers are in the buyer’s state. When buyer and first seller states differ, historical rows do not identify additional states.')),
 panel(t.id?'Historical row '+t.id:'New order',`<div class="stat"><span>Logistic risk score</span><strong>${pct(z.score,2)}</strong>${pill(above?'Meets score cutoff':'Below score cutoff',above?'hot':'ok')}<small>${capacity}% capacity · cutoff ${pct((DB.queue?q.score:q.at(-1).score),2)}</small></div><p class="sub edge">This score ranks orders and overstates the observed late rate. Ties use original row order.</p><h3 class="edge">Largest contributions</h3>`+
 z.contributions.slice(0,5).map(([k,v])=>`<div class="row item"><span>${e(k.replace('_',' '))}</span><b class="${v>0?'warn':'good'}">${v>0?'+':''}${v.toFixed(3)}</b></div>`).join('')+note('Relative to the average feature values','Contributions are changes in log odds. They explain the score, without proving cause.')))
 }
 if(tab===2)body+=panel('Model comparison',table(['Model','ROC AUC','Avg precision','Brier ↓','Late in top 10%'],[['Logistic regression',r],['Gradient boosting',d.scores.boost],['Training average',d.scores.constant]].map(([name,v],i)=>[name,v.auc.toFixed(3),v.ap.toFixed(4),v.brier.toFixed(4),i===2?'Tied scores':v.hits]))+note('Calibration warning','The constant model has a better Brier score. Validate on a new period and recalibrate before any operational use.','caution'))+
 panel('Monthly monitoring',table(['Period','Orders','Late rate','Mean score','ROC AUC','Lift at 10%'],Object.entries(d.months).map(([key,v])=>[key,n(v.n),pct(v.rate),pct(v.mean_score),v.auc.toFixed(3),v.lift.toFixed(2)+'×']))+note('Distribution shift','Monthly ranking quality weakened. Check promise windows and route mix. Monthly queues and the pooled queue have different cutoffs.'))+
 panel('Permutation importance',bars(d.importance.slice(0,6).map(([k,v])=>[k,v/d.importance[0][1],v.toFixed(4)]))+'<p class="sub">Mean drop in average precision across five random shuffles per feature on held-out orders.</p>');
 if(DB.queue)return [nav,btn('Export summary',"csv('capacity.csv',[['CapacityPct','Reviewed','Late','Cutoff'],...DB.queue.map(t=>[t.p,t.length,t.hits,t.score])])",'primary'),body];
 return [nav,btn('Export queue',`download('review.csv','row,date,route,score,late\\n'+hold.slice(0,${q.length}).map(t=>[t.id,t.date,t.origin+'-'+t.destination,t.score,t.late].join(',')).join('\\n'))`,'primary'),body]
}
