const kind='site';docInfo=projects[0];const HELP={site:'<h3>Construction review prototype</h3><p>Open Review on a drawing. Request changes, issue a revision and approve it to release the next package. The schedule recalculates once a date or dependency changes.</p><p>Ask one of five questions about the board. A small Naive Bayes classifier matches an intent using 25 hand-written examples. The meeting tool follows the displayed sentence pattern. Review every proposed action.</p><p>Names and dates are illustrative. Changes are saved locally when browser storage is available. Shared demo rooms sync sample changes without identity checks. Drawing files stay outside the demo. Use sample data only.</p>'};

const types=['Drawing','Procurement','Site work'],states=['In review','Changes requested','Approved'];
const seedSite=()=>({name:'Courtyard House',items:[
['Ground floor setting out','Aarav',-8,0,2,2,0],['Window schedule','Ira',-2,0,0,3,1],['Glazing delivery','Nikhil',3,1,0,1,2],
['Lobby ceiling layout','Riya',-1,0,1,2,1],['Lighting fixtures','Dev',5,1,0,1,4],['Ceiling installation','Ira',8,2,0,1,5],
['Stone finish approval','Leela',2,0,0,1,1],['Stone delivery','Karan',6,1,0,1,7],['Entrance flooring','Riya',10,2,0,1,8],['Window installation','Dev',7,2,0,1,3]
].map(([title,owner,d,type,state,rev,dep],i)=>({id:i+1,title,owner,due:shift(today,d),type,state,rev,dep})),log:[],sample:true})
const sampleNotes='Ira to revise the west window schedule by '+shift(today,3)+'\nKaran to confirm the stone delivery by '+shift(today,2);
let site=loadState('site',seedSite),filter='All',q='',answer='',notes=site.sample?sampleNotes:'';
function validSiteDate(value){
 return /^\d{4}-\d{2}-\d{2}$/.test(value)&&value>='2000-01-01'&&value<='2099-12-31'&&Number.isFinite(Date.parse(value))&&iso(value)===value
}
function forecast(items,now=today){
 const byId=new Map(items.map(t=>[t.id,t])),seen=new Set(),cache=new Map();
 function visit(t){
  if(seen.has(t.id))throw Error('This dependency creates a loop.');
  if(cache.has(t.id))return cache.get(t.id);
  seen.add(t.id);
  const prev=byId.get(t.dep);if(t.dep&&!prev)throw Error('Missing predecessor.');
  const p=prev&&visit(prev),blocked=!!prev&&prev.state!==2,late=t.state!==2&&t.due<now;
  const soon=blocked?shift(p.end,1):now;
  const end=t.state===2?t.due:[t.due,now,soon].sort().pop();
  let result={...t,end,blocked,late,slip:(Date.parse(end)-Date.parse(t.due))/day};
  cache.set(t.id,result);seen.delete(t.id);return result
 }
 return items.map(visit)
}
function logSite(msg){site.log.unshift({at:new Date().toISOString(),msg});save('site',site);draw()}
function editSite(id=0,draft){
 let t=site.items.find(x=>x.id===id)||draft||{title:'',owner:'',due:shift(today,3),type:0,dep:0};
 if(t.state===2)return review(id);
 modal(id?'Edit package':'New package',form(input('Work package','title',t.title,'text','maxlength="85"')+input('Owner','owner',t.owner,'text','maxlength="45"')+field('Discipline',sel('type',types.map((s,i)=>[i,s]),t.type))+input('Due on','due',t.due,'date','min="2000-01-01" max="2099-12-31"')+'<div class="wide">'+field('Must follow',sel('dep',[[0,'No dependency'],...site.items.filter(x=>x.id!=id).map(x=>[x.id,x.title])],t.dep))+'</div>',`d=>storeItem(d,${id})`,id?'Save changes':'Create package'))
}
function storeItem(d,id){
 if(!d.title?.trim()||!d.owner?.trim())throw Error('Give the package a name and owner.');
 let a=site.items.slice(),i=a.findIndex(t=>t.id===id),prev=i<0?{id:Math.max(0,...a.map(x=>x.id))+1,rev:1,state:0}:a[i];
 if(id&&i<0)throw Error('Package no longer exists.');
 if(!validSiteDate(d.due))throw Error('Choose a valid date between 2000 and 2099.');
 if(!types[+d.type]||!Number.isSafeInteger(+d.dep))throw Error('Check the discipline and predecessor.');
 let t={...prev,title:d.title.trim(),owner:d.owner.trim(),due:d.due,type:+d.type,dep:+d.dep};
 if(i<0)a.push(t);else a[i]=t;
 if(forecast(a).some(x=>x.state===2&&x.blocked))throw Error('An approved package cannot have an open predecessor. Issue a revision first.');
 if(prev.state===2)throw Error('Issue a revision before editing approved work.');
 site.items=a;filter='All';logSite((id?'Updated ':'Created ')+t.title+' · '+t.owner+' · due '+t.due)
}
// Traverse in dependency order so the review preview and revision cascade agree.
function downstream(items,id){
 const children=new Map();
 for(const item of items){
  if(!children.has(item.dep))children.set(item.dep,[]);
  children.get(item.dep).push(item);
 }
 const result=[],queue=[id],seen=new Set(queue);
 for(const key of queue){
  for(const item of children.get(key)||[]){
   if(seen.has(item.id))throw Error('This dependency creates a loop.');
   result.push(item);queue.push(item.id);seen.add(item.id);
  }
 }
 return result
}
function changeSite(id,op){
 const t=site.items.find(x=>x.id===id);
 if(!t||!['approve','changes','revise'].includes(op))return toast('Choose a valid review action.');
 if(op!=='revise'&&t.state!==0)return toast('Issue a revision before reviewing again.');
 if(op==='approve'&&forecast(site.items).find(x=>x.id===id).blocked)return toast('Approve the predecessor first.');
 if(op==='revise'){
  for(const a of downstream(site.items,id)){
   if(a.state!==2)continue;
   a.state=0;
   site.log.unshift({at:new Date().toISOString(),msg:'Reopened '+a.title+' · R'+a.rev+' after revision of '+t.title})
  }
  t.rev++;t.state=0;
 }else t.state=op==='approve'?2:1;
 logSite(t.title+' · R'+t.rev+' · '+states[t.state])
}
function review(id){
 const rows=forecast(site.items),byId=new Map(rows.map(t=>[t.id,t])),t=byId.get(id);
 const prior=[],next=downstream(rows,id),reopens=next.filter(a=>a.state===2);
 for(let p=byId.get(t.dep);p;p=byId.get(p.dep))prior.unshift(p);
 const link=a=>`<div class="item wrap">${btn(a.title,`review(${a.id})`,'plain')}<small>R${a.rev} · ${e(a.owner)} · ${states[a.state]}${a.state===2?'':' · Forecast '+fmt(a.end)}</small></div>`;
 modal('Review R'+t.rev,`<h3>${e(t.title)}</h3><p class="gap">${e(t.owner)} · due ${e(t.due)} · ${e(states[t.state])}</p>`+
 (t.blocked?note('Waiting on '+byId.get(t.dep).title,'Review the prerequisite below before approving this package.','caution'):'')+
 (t.state===2?note('Approved revision','Issue a new revision to edit this package. Approved work downstream will reopen.'+(reopens.length?' Affected packages include '+reopens.map(a=>a.title).join(', ')+'.':''),reopens.length?'caution':''):'')+
 '<div class="gap"></div>'+tools(
 t.state===0&&!t.blocked?btn('Approve',`changeSite(${id},'approve')`,'primary'):'',
 t.state===0?btn('Request changes',`changeSite(${id},'changes')`):'',
 btn('Issue R'+(t.rev+1),`changeSite(${id},'revise')`,t.state===1?'primary':''),
 t.state!==2?btn('Edit',`editSite(${id})`):'')+
 (prior.length?'<h3 class="edge">Prerequisites</h3>'+prior.map(link).join(''):'')+
 (next.length?'<h3 class="edge">Dependent work</h3>'+next.map(link).join(''):''))
}
const examples={
 overdue:['which drawings are overdue','late work today','show missed deadlines','list delayed tasks','what slipped past the due date'],
 blocked:['show blocked packages','what is waiting on dependencies','which work is held up','list blockers','downstream dependencies'],
 procurement:['when are materials arriving','list vendor deliveries','show procurement status','where are my suppliers','delivery dates for orders'],
 approved:['which tasks are complete','show approved packages','finished work','signed off drawings','completed approvals'],
 changes:['what needs revisions','list revisions requested','pending changes','which changes must be made','changes requested']
};
const siteStopWords=new Set('which are what is the my me a an of to for off on where when do show list work tasks drawings drawing packages package today'.split(' '));
const tokens=s=>(s.toLowerCase().match(/[a-z]+/g)||[]).filter(t=>!siteStopWords.has(t));
// Multinomial Naive Bayes with uniform class priors and Laplace smoothing.
function predictIntent(s){
 let vocab=new Set(tokens(Object.values(examples).flat().join(' '))),query=tokens(s).filter(t=>vocab.has(t));
 if(!query.length)return '';
 let ranked=Object.entries(examples).map(([name,a])=>{let v=tokens(a.join(' '));return [name,sum(query.map(t=>Math.log((v.filter(x=>x===t).length+1)/(v.length+vocab.size))))]}).sort((a,b)=>b[1]-a[1]);
 return ranked[0][1]-ranked[1][1]>.18?ranked[0][0]:''
}
const classify={overdue:t=>t.late,blocked:t=>t.blocked,procurement:t=>t.type===1,approved:t=>t.state===2,changes:t=>t.state===1};
function askSite(v){q=v;answer=predictIntent(v);draw()}
function parseNotes(s){return s.split('\n').filter(v=>v.trim()).map(v=>{let m=v.trim().match(/^(.{1,45}?) to (.{1,85}?) by (\d{4}-\d\d-\d\d)\.?$/i);
 if(!m||!m[1].trim()||!m[2].trim()||!validSiteDate(m[3]))return null;
 return {owner:m[1].trim(),title:m[2].trim(),due:m[3],type:/deliver|order|vendor/i.test(m[2])?1:0,dep:0}})}
function sitePage(){
 let rows=forecast(site.items),late=rows.filter(x=>x.late).sort((a,b)=>a.due.localeCompare(b.due)),blocked=rows.filter(x=>x.blocked),done=rows.filter(x=>x.state===2),exposed=rows.filter(x=>x.slip>0);
 let nav=tabs('Review board','Schedule','Assistant','Activity','Delay simulator'),acts=tools(btn('Export CSV','exportSite()'),btn('+ Package','editSite()','primary'));
 let top=stats([['Approved',done.length+' / '+rows.length,'Current revisions','good'],['Overdue',late.length,'Open past due date','warn'],['Blocked',blocked.length,'Waiting on earlier work'],['Dates at risk',exposed.length,'After dependency check']]);
 const byId=new Map(rows.map(t=>[t.id,t]));
 let menu=sel('View',['All','Overdue','Blocked','Changes requested','Approved',...types],filter,'filter=this.value;draw()');
 let list=rows.filter(t=>filter==='All'||filter==='Overdue'&&t.late||filter==='Blocked'&&t.blocked||filter==='Changes requested'&&t.state===1||filter==='Approved'&&t.state===2||types[t.type]===filter).sort((a,b)=>(a.state===2)-(b.state===2)||a.due.localeCompare(b.due));
 let blueprint=`<svg viewBox="0 0 340 190" aria-hidden="true"><defs><pattern id="grid" width="19" height="19" patternUnits="userSpaceOnUse"><path d="M19 0H0V19" fill="none" stroke="#8ac3ac" stroke-width=".6" opacity=".28"/></pattern></defs><rect width="340" height="190" fill="url(#grid)"/><g stroke="#9acbbc" stroke-width="1" fill="#174e46"><path d="M26 120L180 43 326 107 174 183Z" fill="#226056"/><path d="M66 102V65L162 20 260 64V109L164 155Z"/><path d="M66 65L164 109 260 64M164 109V155"/><path d="M66 65L162 20 260 64 164 109Z M99 65L162 36 226 64 164 94Z" fill="#619585" fill-rule="evenodd"/><path d="M99 65L162 36 226 64 164 94Z"/><path d="M162 36V65L133 79M162 65L194 80"/><path stroke="#c3edb8" stroke-width="2" d="M65 84L164 128 261 82M65 91L164 135 261 90"/>${Array.from({length:10},(_,i)=>`<path d="M${72+i*9} ${68+i*4.06}v36 M${170+i*9} ${106-i*4.2}v44"/>`).join('')}<path d="M61 37L167 86 280 33 M162 6V181 M39 127L306 1" fill="none" stroke-dasharray="3 4"/></g></svg>`;
 let body=`<div class="hero">${blueprint}<div class="label">${site.sample?'Sample project':'Local project'} · ${e(today)}</div><h2>${e(site.name)}</h2><p>${late.length?e(late[0].title)+' is overdue. '+e(late[0].owner)+' owns revision '+late[0].rev+', due '+fmt(late[0].due)+'.':'No packages are past their due date.'}</p><div class="tools">${btn('Project settings','siteSettings()')}</div></div>`+top;
 if(tab===0)body+=panel('Work packages',table(['Drawing or task','Owner','Due','Status',''],list.map(t=>[e(t.title)+'<small>'+types[t.type]+' · R'+t.rev+'</small>',e(t.owner),`<span class="${t.late?'warn':''}">${fmt(t.due)}</span>`,pill(states[t.state],t.state===2?'ok':t.late||t.state===1?'hot':'')+(t.blocked?'<small>Blocked by '+e(byId.get(t.dep).title)+'</small>':''),btn('Review',`review(${t.id})`)])),menu);
 if(tab===1)body+=panel('Dependency forecast',table(['Work package','Must follow','Planned','Earliest finish','Slip',''],list.map(t=>[e(t.title),e(byId.get(t.dep)?.title||'—'),fmt(t.due),t.state===2?'Done':fmt(t.end),pill(t.slip?'+'+t.slip+' days':'On plan',t.slip?'hot':'ok'),t.state===2?btn('Review',`review(${t.id})`):btn('Edit',`editSite(${t.id})`)]))+note('Planning rule','Open work waits at least one calendar day after an unfinished predecessor. Adjust a date to recalculate the chain. No crew or holiday constraints.'),menu);
 if(tab===2){
 const drawings=/\bdrawings?\b/i.test(q);
 let ans=answer?rows.filter(t=>classify[answer](t)&&(!drawings||t.type===0)):[];
 body=grid(panel('Ask about this project',form('<div class="wide">'+input('Question','q',q||'Which drawings are overdue?')+'</div>','d=>askSite(d.q)','Find packages')+'<div class="gap">'+tools(...['Blocked packages','Vendor deliveries','Changes requested'].map(x=>btn(x,`askSite('${x}')`)))+'</div>'+(answer?note('Matched intent · '+answer,ans.length+(drawings?' drawing':' package')+(ans.length===1?'':'s'))+ans.map(t=>`<div class="item">${btn(t.title,`review(${t.id})`,'plain')}<small>${e(t.owner)} · ${fmt(t.due)}</small></div>`).join(''):q?note('No clear match','Try overdue, blocked, procurement, approved or changes.','caution'):'')+'<p class="gap sub">Local text classifier trained on illustrative prompts. Matches one intent. Include “drawing” to limit results to drawings.</p>'),
 panel('Meeting actions',form('<label class="wide">Owner to action by YYYY-MM-DD<textarea name="lines" rows="5" required>'+e(notes)+'</textarea></label>','d=>{notes=d.lines;draw()}','Extract actions')+parseNotes(notes).map((t,i)=>t?`<div class="item">${e(t.title)}<small>${e(t.owner)} · ${e(t.due)}</small>${btn('Review draft',`editSite(0,parseNotes(notes)[${i}])`,'plain')}</div>`:note('Line '+(i+1),'Use the format above.','caution')).join('')))
 }
 if(tab===3)body=panel('Revision history',site.log.length?site.log.map(r=>`<div class="item wrap">${e(r.msg)}<small>${e(new Date(r.at).toLocaleString())}</small></div>`).join(''):'<p class="help">Review a package to record its first change.</p>');
 if(tab===4)body+=impact(rows)
 return [nav,acts,body]
}
function siteSettings(){modal('Project settings',form(input('Project name','name',site.name,'text','maxlength="50"'),'d=>{if(!d.name)throw Error("Name required");site.name=d.name;logSite("Changed project name")}','Rename')+'<div class="gap"></div>'+tools(btn('Start empty','resetSite(false)'),btn('Reset example','resetSite(true)')))}
function resetSite(demo){if(confirm('Replace this local board and its history? Export the CSV first if needed.')){site=demo?seedSite():{name:'New project',items:[],log:[],sample:false};filter='All';q='';answer='';notes=demo?sampleNotes:'';logSite('Board created')}}
function exportSite(){csv('packages.csv',[['ID','Title','Type','Owner','Revision','Status','Due','Depends on','Blocked','Earliest finish'],...forecast(site.items).map(t=>[t.id,t.title,types[t.type],t.owner,t.rev,states[t.state],t.due,t.dep,t.blocked,t.end])])}

let what=2,extra=5;
function impact(rows){
 const open=rows.filter(t=>t.state!==2&&t.due<'2099-11-30');
 if(!open.length)return note('No open work','Add a package with a due date before December 2099 to test its knock-on effects.');
 const t=open.find(t=>t.id===what)||open[0];what=t.id;
 const orig=new Map(rows.map(r=>[r.id,r.end])),later=shift(t.end,extra);
 const changed=forecast(site.items.map(x=>x.id===t.id?{...x,due:later}:x));
 const impacted=changed.filter(r=>r.end>orig.get(r.id)),other=impacted.filter(r=>r.id!==t.id);
 const from=Date.parse(t.end),range=Math.max(...impacted.map(r=>Date.parse(r.end)))-from;
 const end=arr=>arr.map(r=>r.end).sort().pop();
 let diff=(Date.parse(end(changed))-Date.parse(end(rows)))/day;
 return panel('What if sign-off comes late?',tools(field('Open package',sel('Package',open.map(r=>[r.id,r.title]),what,'what=+this.value;draw()')),field('Delay from forecast',sel('Days',[1,2,3,5,7,14,21,30].map(v=>[v,v+' days']),extra,'extra=+this.value;draw()')))+
 `<div class="scenario"><b>${e(t.owner)} · ${fmt(t.end)} → ${fmt(later)}</b><p>${other.length} downstream date(s) move. The last package finishes ${diff?'+'+diff+' days later':'on the same day'} (${fmt(end(changed))}).</p></div>`+
 impacted.map(r=>`<div class="timeline"><span>${e(r.title)}<em>${fmt(orig.get(r.id))} → ${fmt(r.end)} · +${(Date.parse(r.end)-Date.parse(orig.get(r.id)))/day}d</em></span><i><b style="left:${(Date.parse(orig.get(r.id))-from)/range*100}%;width:${(Date.parse(r.end)-Date.parse(orig.get(r.id)))/range*100}%;background:${r.id===what?'#204fc7':'#c75f35'}"></b></i></div>`).join('')+
 note('Preview only','Each open dependency adds at least one calendar day. Crews, holidays and resourcing are excluded. Edit the package to commit a new due date.')+btn('Edit selected package','editSite('+t.id+')'))
}
