let shop=Studio.read(Studio.sample),device=0,lift=3,basket=850,isDemo=true,ab=[44899,8455,45290,8211],capacityPM=8;
let backlog=[['Shipping estimate',5400,3,.85,3],['Guest checkout',3500,3,.7,4],['Explain fees',4500,1,.95,1],['Payment retry',1800,2,.8,2],['Delivery windows',1500,2,.5,3],['Address lookup',2500,1,.65,1.5]].map(([name,r,i,c,e])=>({name,r,i,c,e}));

// Keep observations separate across hypotheses. A changed design starts a new readout.
let cartTrial='checkout',segment=1,repeatLift=.2;
const cartResults=new Map();
function loadFunnel(text,demo=false){
 shop=Studio.read(text);
 isDemo=demo;device=0;cartTrial='checkout';tab=0;
 cartResults.forEach((_,k)=>{if(k.startsWith('checkout|'))cartResults.delete(k)});
}
function cartDevice(index){
 device=+index;cartTrial='checkout';draw();
}
function cartDesign(kind){
 const repeat=kind==='repeat',g=DB.retention.groups[segment],v=shop[device].n;
 const reach=repeat?g.customers:v[1],success=repeat?g.repeat:v[2],delta=repeat?repeatLift:lift;
 const label=repeat?g.group:shop[device].name,source=repeat?'Olist · June 2018':isDemo?'Simulated funnel':'Imported funnel';
 const title=repeat?'Reminder':'Upfront shipping',metric=repeat?'60-day repeat attempts':'Checkout starts';
 const base=Studio.rate(success,reach),plan=Studio.design(reach,success,delta);
 const key=[kind,label,reach,success,delta].join('|');
 return {kind,repeat,title,label,source,metric,reach,success,delta,base,plan,key};
}
function cartBrief(c){
 const {title,label,source,reach,metric,base,delta,plan,repeat}=c;
 return [title+' · '+label,source+' · '+n(reach)+' eligible users',
  repeat?'Test a reminder against no contact.':'Test upfront shipping costs against the current cart.',
  metric+' per eligible user. Baseline '+pct(base,2)+'. Target '+pct(plan.target,2)+' (+'+delta+' pp).',
  'Assign users once, 50/50. '+n(plan.size)+' per arm, '+n(plan.size*2)+' total. Two-sided α = 0.05, 80% power.',
  'Fix eligibility, follow-up and duration before launch. Analyse once after reaching the sample and completing follow-up.',
  repeat?'Track contribution after contact and discount costs, plus unsubscribes.':'Monitor purchases, revenue per user and refunds.',
  'Planning assumptions only.'].join('\n');
}
function cartSizing(c){
 let {plan,reach,delta,base}=c;
 if(!plan)return note('Cannot size this test',!base||base===1?'Choose a segment with both successes and failures.':'Reduce the lift. The target must stay below 100% with enough expected outcomes per arm.','caution');
 return note(n(plan.size)+' users per arm',pct(base,2)+' → '+pct(plan.target,2)+' (+'+delta+' pp). 50/50 split, 80% power, two-sided α = 0.05.')+
 note(n(plan.size*2)+' users needed',n(reach)+' in this sample. '+(plan.shortfall?n(plan.shortfall)+' more unique users would be needed at this volume.':'This volume would cover the planned sample.'),plan.shortfall?'caution':'');
}
function cartActions(c){
 if(!c.plan)return '';
 return '<div class="edge">'+tools(btn('Open experiment',"cartTrial='"+c.kind+"';go(1)",'primary'),
  btn('Export brief',"download('experiment.txt',cartBrief(cartDesign('"+c.kind+"')))"),
  btn('Add to roadmap',"idea(-1,'"+c.kind+"')"))+'</div>';
}
function cartConversion(){
 let c=cartDesign('checkout'),v=shop[device].n,total=Studio.sum(shop);
 let stages=['Product visitors','Cart users','Checkout starts','Buyers'],orders=Studio.opportunity(v,1,lift);
 let other=Studio.rate(total[2]-v[2],total[1]-v[1]),gap=other==null||c.base==null?'No peer comparison':Math.abs(c.base-other)<1e-8?'Same as other devices':(Math.abs(c.base-other)*100).toFixed(1)+' pp '+(other>c.base?'below':'above')+' other devices';
 let summary=stats([['Visitors',n(v[0]),c.label+' · '+c.source],['Cart users',n(v[1]),pct(Studio.rate(v[1],v[0]))+' of visitors'],['Checkouts',n(v[2]),pct(c.base)+' of cart users'],['Buyers',n(v[3]),pct(Studio.rate(v[3],v[0]))+' conversion','good']]);
 let funnel=bars(v.map((count,i)=>[stages[i],count/(v[0]||1),n(count)]))+
  note(n(v[1]-v[2])+' cart users left before checkout',gap+'. Check fees, payment access and page speed before assigning a cause.')+
  '<div class="edge"></div>'+table(['Device','Cart → checkout','View → buyer'],[...shop.map(({name,n:a},i)=>[btn(name,'cartDevice('+i+')','plain'),pct(Studio.rate(a[2],a[1])),pct(Studio.rate(a[3],a[0]))]),['All devices',pct(Studio.rate(total[2],total[1])),pct(Studio.rate(total[3],total[0]))]])+
  '<p class="sub edge">All devices · '+n(total[0])+' visitors and '+n(total[3])+' buyers. Assign each visitor to one device and count stages in order.</p>';
 let test=form(num('Target lift (pp)','lift',lift,.1,90,.1)+num('Order value (₹)','basket',basket,0,1e7,.01),'d=>{lift=+d.lift;basket=+d.basket;cartDevice(device)}','Size test')+
  cartSizing(c)+(orders==null||!c.plan?'':note('₹'+n(orders*basket)+' potential order value',n(orders)+' additional buyers at the target lift, assuming one order each and unchanged checkout completion.'))+cartActions(c);
 return summary+grid(panel('Purchase funnel',funnel,sel('Device',shop.map((x,i)=>[i,x.name]),device,'cartDevice(this.value)')),panel('Test upfront shipping',test));
}
function cartEvaluate(d){
 let counts=[d.a,d.x,d.b,d.y].map(Number);
 Studio.compare(...counts);
 if(cartTrial==='example')ab=counts;
 else cartResults.set(cartDesign(cartTrial).key,counts);
 draw();
}
function cartProbability(p){return p<.0001?'< 0.0001':'= '+p.toFixed(4)}
function cartExperiment(){
 const example=cartTrial==='example',c=example?null:cartDesign(cartTrial);
 const selector=sel('Experiment',[['checkout','Upfront shipping'],['repeat','Reminder'],['example','Player retention example']],cartTrial,'cartTrial=this.value;draw()');
 const counts=example?ab:cartResults.get(c.key);
 let description=example?'Illustrative player retention counts, independent of the shop.':c.source+' · '+c.label+' · '+c.metric+' per eligible user.';
 let fields=note('Primary outcome',description)+'<p class="help gap">Enter distinct users and users with the outcome in each arm. Use independent groups and a fixed horizon.</p>';
 if(example||c.plan){
  const [a,x,b,y]=counts||['','','',''];
  fields+=form(num('Control users','a',a,1,1e10)+num('Control successes','x',x,0,1e10)+num('Variant users','b',b,1,1e10)+num('Variant successes','y',y,0,1e10),'cartEvaluate','Evaluate');
 }
 if(!example) fields+='<div class="edge">'+btn(c.repeat?'Edit reminder plan':'Edit checkout plan','go('+(c.repeat?3:0)+')','plain')+'</div>';
 let output=example?'':cartSizing(c);
 if(!counts&&c.plan)output+=note('Awaiting results','The target is a planning assumption. Enter observed counts after follow-up ends.');
 if(counts){
  let [a,x,b,y]=counts,r=Studio.compare(...counts),issue=r.allocation<.01,early=!example&&Math.min(a,b)<c.plan.size;
  let verdict=issue?'Investigate allocation':early?'Planned sample incomplete':r.p>=.05?'No clear winner':r.d<0?'Keep control':'Review guardrails before rollout';
  let reason=issue?'Check assignment and tracking before interpreting the effect.':early?'Treat these figures as interim. Avoid repeated significance checks.':example?'Higher retention is preferred.':c.repeat?'Check incremental margin and unsubscribes.':'Check purchases, revenue per user and refunds.';
  output+=bars([['Control',x/a,pct(x/a,2)],['Variant',y/b,pct(y/b,2)]])+
   note((r.d*100).toFixed(2)+' percentage points','95% interval '+(100*r.lo).toFixed(2)+' to '+(100*r.hi).toFixed(2)+' pp. Two-sided p '+cartProbability(r.p)+'.')+
   note(verdict,'50/50 allocation check p '+cartProbability(r.allocation)+'. '+reason,issue||early||r.hi<0?'caution':'');
 }
 return grid(panel('Two-group experiment',fields,selector),panel(counts?'Variant minus control':'Test design',output));
}
function cartRoadmap(){
 let pick=Studio.plan(backlog,capacityPM);
 let rows=backlog.map((f,i)=>[e(f.name)+(f.context?'<small>'+e(f.context)+'</small>':''),n(f.r),n(Studio.score(f)),f.e,pick.list.includes(f)?pill('Selected','ok'):pill('Later'),btn('Edit','idea('+i+')')]);
 return grid(panel('Release plan',table(['Idea','Reach','RICE','Weeks','Plan',''],rows)+
  note('How to read the plan','RICE divides reach × impact × confidence by effort. The solver maximises total impact × confidence within capacity. Compare reach only for similar audiences and periods.'),btn('+ Idea','idea(-1)')),
 panel('Capacity',form(num('Person-weeks','weeks',capacityPM,.5,100,.5),'d=>{capacityPM=+d.weeks;draw()}','Optimise')+
  note(pick.used+' / '+capacityPM+' person-weeks',pick.list.map(v=>v.name).join(' · ')||'No idea fits.')+
  '<div class="edge">'+btn('Export plan',"csv('release.csv',[['Name','Weeks','RICE','Reach','Impact','Confidence','Origin'],...Studio.plan(backlog,capacityPM).list.map(t=>[t.name,t.e,Studio.score(t),t.r,t.i,t.c,t.context||'Manual estimate'])])")+'</div>'+
  note('Plan a test','Add a test from Conversion or Retention to copy its eligible audience. Reach is a snapshot. Review effort, impact and confidence before committing.')));
}
function cartRetention(){
 const t=DB.retention,c=cartDesign('repeat');
 const summary=stats([['Customers',n(t.test),'Olist · June 2018'],['60-day repeat',pct(t.rate,2),'Purchase attempts'],['Top tenth',pct(t.topRate,2),'Observed repeats','good'],['ROC AUC',t.auc.toFixed(3),'Logistic model']]);
 const study=table(['Segment','Customers','Repeats','Observed','Mean score','Mean spend'],t.groups.map(g=>[e(g.group),n(g.customers),g.repeat,pct(g.rate,2),pct(g.pred,2),'R$ '+n(g.spend)]))+
  note('Separate historical study','Trained on '+n(t.train)+' existing buyers as of February 2018. June average precision was '+t.ap.toFixed(4)+' vs '+t.baselineAP.toFixed(4)+' for recency alone. Recent means fewer than 90 days since the last order.')+
  note('Who would return anyway?','The model predicts repeat attempts. To measure the effect of a reminder, randomly assign eligible customers to a reminder or no contact and follow both groups for 60 days.','caution');
 const plan=form(field('Historical segment',sel('segment',t.groups.map((g,i)=>[i,g.group]),segment))+num('Target lift (pp)','delta',repeatLift,.01,90,.01),"d=>{segment=+d.segment;repeatLift=+d.delta;cartTrial='repeat';draw()}",'Size test')+
  '<h3 class="edge">'+e(c.label)+' · '+n(c.success)+' repeats</h3>'+cartSizing(c)+cartActions(c);
 return summary+grid(panel('Repeat purchase by segment',study),panel('Plan a reminder test',plan));
}
function cartPage(){
 let nav=tabs('Conversion','Experiment','Roadmap','Retention');
 let acts=tab===0?tools(btn('Sample CSV',"download('funnel.csv',Studio.sample)"),isDemo?'':btn('Restore sample','loadFunnel(Studio.sample,true);draw()'),btn('Import counts','pick(s=>loadFunnel(s))','primary')):'';
 return [nav,acts,[cartConversion,cartExperiment,cartRoadmap,cartRetention][tab]()];
}
function idea(i,kind){
 let c=kind?cartDesign(kind):null;
 let a=backlog[i]||{name:c?(c.title+' · '+c.label).slice(0,48):'',r:c?c.reach:1500,i:2,c:.7,e:2};
 let intro=c?'<p class="help gap">Reach comes from '+e(c.source)+'. Impact, confidence and effort are editable assumptions.</p>':'';
 modal('Roadmap idea',intro+form(input('Idea','name',a.name,'text','maxlength="48"')+num('Reach','r',a.r,1,1e10)+num('Impact','i',a.i,.5,5,.5)+num('Confidence (%)','c',Math.round(a.c*100),1,100)+num('Person-weeks','e',a.e,.5,100,.5),'d=>saveIdea('+i+',d,'+JSON.stringify(kind||null)+')')+(i>=0?btn('Remove idea','backlog.splice('+i+',1);draw()','plain danger'):''))
}
function saveIdea(i,d,kind){
 if(!d.name.trim())throw Error('Enter an idea.');
 let c=kind?cartDesign(kind):null;
 let context=c?c.source+' · '+c.label+' · +'+c.delta+' pp':backlog[i]?.context;
 backlog[i<0?backlog.length:i]={name:d.name.trim(),r:+d.r,i:+d.i,c:+d.c/100,e:+d.e,context};
 go(2);
}
