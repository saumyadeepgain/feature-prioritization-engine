/* Local rendering for the fictional administrative exercise; no network or storage APIs. */
(()=> {
 const E=window.CareSignal;
 const get=id=>document.getElementById(id);
 const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;");
 const P=E.people;
 let world=E.initial(),index=0,member=false;
 let trial=null,result=null,startedAt=0,timer=null;
 const active=()=>Boolean(trial);
 const selected=()=>[E.config[index],world.cases[index]];
 const btn=(k,l,primary=false,more='')=>'<button class="'+(primary?'solid':'')+'" data-act="'+k+'" '+more+'>'+esc(l)+'</button>';
 const fact=(title,val)=>'<div><small>'+esc(title)+'</small><b>'+esc(val)+'</b></div>';
 const msg=text=>{get('notice').textContent=text;};
 const route=(c,x)=>x.contact==='permitted'?c.route:x.contact==='withdrawn'?'Withdrawn':'Paused';
 const actorLabel=a=>P[a]||a;
 function draw(message=''){
  const [c,x]=selected();
  const blocked=!E.visible(c,x),metrics=E.stats(world);
  [...get('role').children].forEach((b,j)=>b.setAttribute('aria-pressed',member===!!j));
  get('sideLabel').textContent=member?'01 / Fictional profile selector':'01 / Monday · administrative queue';
  get('queueHeading').textContent=member?'Choose a fictional profile':metrics.open+' open cases';
  get('cases').innerHTML=E.config.map((item,j)=>'<button data-profile="'+j+'" aria-pressed="'+(j===index)+'"><b>'+esc(member?'Member '+item.id:item.id+' · '+item.title)+'</b><span>'+esc(member?'Fictional profile':E.status(item,world.cases[j]))+'</span></button>').join('');
  get('mobile-case').innerHTML=E.config.map((item,j)=>'<option value="'+j+'">'+esc(member?'Member '+item.id:item.id+' · '+item.title)+'</option>').join('');
  get('mobile-case').value=String(index);
  get('caseHelp').textContent=member?'Browse fictional examples. Real members would see only their own records. This is not authentication.':'Owner remains accountable until a named recipient accepts. Advance time to inspect fictional alerts.';
  get('clock').textContent=E.time(world.minute);
  get('shiftLabel').textContent=world.minute<E.SHIFT?'Initial shift':'Shift boundary crossed';
  get('advanceClock').hidden=member;
  [...get('advanceClock').children].forEach(b=>b.disabled=world.minute+Number(b.dataset.minutes)>1920);
  get('queueMetrics').hidden=member;
  get('queueMetrics').innerHTML=[['Open',metrics.open],['Offers',metrics.pending],['Contact held',metrics.held],['Review overdue',metrics.overdue],['Unacknowledged alerts',metrics.alerts]].map(([l,v])=>'<div><b>'+v+'</b><small>'+esc(l)+'</small></div>').join('');
  let h='';
  if(member){
   h='<div class="row"><h3>Member '+esc(c.id)+'</h3><span class="tag">Fictional member view</span></div>';
   if(blocked)h+='<h2>Verification needed</h2><p>Access is paused. No source details or callback actions are available until the preset verification is completed in the workbench.</p>';
   else{
    h+='<h2>'+esc(x.phase==='closed'?'Review complete':x.callback==='requested'?'Request tracked':'Your follow-up')+'</h2><p>'+esc(c.member)+'</p>';
    const note=x.callback==='requested'?(x.contact==='permitted'?'The simulated team has one callback request.':'The callback remains tracked but contact permission is withdrawn.'):(x.phase==='closed'?'The synthetic administrative note was closed; a new callback request can reopen this case.':x.contact==='withdrawn'?'Contact is paused. You may opt back into the verified route below.':'You can request a fictional callback.');
    h+='<div class="note"><strong>Contact permission: '+esc(route(c,x))+'</strong><p>'+esc(note)+'</p></div><div class="actions space">';
    if(x.contact==='permitted'&&x.callback!=='requested')h+=btn('ask','Request a callback',true);
    if(x.contact==='permitted')h+=btn('withdraw','Withdraw contact permission');
    if(x.contact==='withdrawn')h+=btn('restore','Opt back into verified contact',true);
    if(x.callback==='requested')h+=btn('cancel','Cancel callback request');
    h+='</div>';
   }
   h+='<p class="small space">Practice mode only. No real call, contact detail, message, proxy account or treatment is present.</p><div class="actions">'+btn('nurse','View nurse workbench')+'</div>';
  }else{
   h='<div class="row"><h3>'+esc(c.id+' · '+c.title)+'</h3><span class="tag">'+esc(E.status(c,x))+'</span></div><p>'+esc(c.summary)+'</p>';
   h+='<div class="facts">'+fact('Current owner',actorLabel(x.owner))+fact('Contact route',route(c,x))+fact('Callback',x.callback==='requested'&&x.contact!=='permitted'?'Held, still tracked':x.callback==='none'?'None open':x.callback)+fact('Illustrative review due',E.time(x.due))+fact('Assignment','Owner remains until acceptance')+fact('Proxy / SMS sharing','Unavailable')+'</div>';
   h+='<div class="evidence"><div class="row"><b>'+esc(c.source)+'</b><span class="tag">'+(x.verified?'Reviewed':'Needs review')+'</span></div><p class="small">Event '+esc(c.eventTime)+' · Received '+esc(c.received)+'</p><p>'+esc(c.detail)+'</p></div>';
   if(x.transfer){
    h+='<div class="transfer-box"><strong>Handoff offered to '+esc(actorLabel(x.transfer.target))+'</strong><p class="small">From '+esc(actorLabel(x.owner))+' · Expires '+esc(E.time(x.transfer.deadline))+' · '+(x.transfer.deadline-world.minute)+' simulated minutes left. The current owner remains accountable.</p><div class="actions">'+btn('accept','Simulate acceptance',true,'aria-label="Simulate acceptance by '+esc(actorLabel(x.transfer.target))+'"')+btn('timeout','Simulate timeout')+'</div><p class="small">Acceptance exercises the named recipient’s authority; this switch is synthetic and not authentication.</p></div>';
   }
   if(x.escalations.length){
    const names={timeout:'Handoff expired',overdue:'Administrative review window elapsed',shift:'Shift assignment review'};
    h+='<div class="alert-box"><strong>Illustrative review alerts</strong><p class="small">These exercise alerts are not urgency rules or real notifications. Overdue and contact holds stay visible after acknowledgement.</p><ul>';
    for(const e of x.escalations)h+='<li><div><b>'+esc(names[e.kind])+' · '+esc(E.time(e.minute))+'</b>'+(!e.acknowledged&&x.phase!=='closed'?btn('ack','Acknowledge review alert',false,'data-alert="'+e.id+'" aria-label="Acknowledge '+esc(names[e.kind])+'"'):'<span class="tag">Acknowledged</span>')+'</div><p class="small">Owner at alert: '+esc(actorLabel(e.owner))+ (e.acknowledged?' · Acknowledged by '+esc(actorLabel(e.ackBy)):'')+'</p></li>';
    h+='</ul></div>';
   }
   if(!x.verified){
    h+='<p class="space">'+esc(c.next)+'</p><div class="actions">'+btn('verify',c.verifyLabel,true)+'</div>';
   }else if(x.phase==='closed'){
    h+='<div class="note"><strong>Signed administrative note</strong><p>Review closed by '+esc(actorLabel(x.signedBy))+'. A new member callback request can reopen this item with the same owner.</p></div><div class="actions">'+btn('member','See member view')+'</div>';
   }else{
    if(x.callback==='requested'){
     h+='<div class="note"><strong>Callback requested</strong><p>'+esc(x.contact==='permitted'?'Record only a simulated administrative follow-up; no call will be made.':'Contact permission is withdrawn. Callback remains tracked; completion and closure are blocked until explicitly resolved.')+'</p></div><div class="actions">';
     if(x.contact==='permitted')h+=btn('answer','Record callback completed',true);
     else h+=btn('member','View fictional member controls',false);
     h+='</div>';
    }
    const closeAllowed=!x.transfer&&x.callback!=='requested'&&!x.escalations.some(e=>!e.acknowledged);
    h+='<div class="note"><strong>Preset draft for owner review</strong><p>'+esc(c.source)+' checked. Contact: '+esc(route(c,x))+'. Callback: '+esc(x.callback)+'. No diagnosis, treatment or patient data.</p>';
    if(!closeAllowed)h+='<p class="small">Sign-off is blocked until all outstanding offers, requests and review-alert acknowledgements are resolved.</p>';
    h+='</div><div class="actions">'+btn('close','Review note & close',true,closeAllowed?'':'disabled')+'</div>';
    if(!x.transfer){
     const targets=['assigned','support','next_shift'].filter(a=>a!==x.owner);
     h+='<div class="transfer-form"><label for="handoffTarget">Offer responsibility to<select id="handoffTarget">'+targets.map(a=>'<option value="'+a+'">'+esc(actorLabel(a))+'</option>').join('')+'</select></label>'+btn('handoff','Request handoff')+'</div>';
    }
   }
   h+='<details><summary>Activity log · '+x.log.length+' '+(x.log.length===1?'event':'events')+'</summary><ol>'+x.log.map(e=>'<li class="activity-item"><span class="time-detail">'+esc(E.time(e.minute))+' · '+esc(actorLabel(e.actor))+'</span>'+esc(e.detail)+'</li>').join('')+'</ol></details>';
  }
  get('work').innerHTML=h;msg(message);trialUpdate();
 }
 function navigate(j){
  if(!Number.isInteger(j)||j<0||j>=E.config.length)return;
  index=j;draw();
 }
 get('mobile-case').onchange=e=>navigate(Number(e.target.value));
 get('cases').onclick=e=>{const b=e.target.closest('[data-profile]');if(!b)return;navigate(Number(b.dataset.profile));get('cases').children[index]?.focus({preventScroll:true});};
 Array.from(get('role').children).forEach((b,j)=>b.onclick=()=>{member=!!j;draw();});
 get('advanceClock').onclick=e=>{
  const b=e.target.closest('[data-minutes]');if(!b)return;
  submit({type:'advance',mode:'nurse',actor:'clock',minutes:Number(b.dataset.minutes)});
 };
 function submit(data){
  if(active())trial.attempts++;
  const r=E.apply(world,data);
  if(active()&&!r.ok)trial.rejected++;
  world=r.world;draw(r.message);
  return r;
 }
 get('work').onclick=e=>{
  const b=e.target.closest('[data-act]');if(!b||b.disabled)return;
  const type=b.dataset.act;
  if(type==='nurse'||type==='member'){member=type==='member';draw();return;}
  const [c,x]=selected();
  const input={type,id:c.id,mode:member?'member':'nurse',actor:member?'member':x.owner};
  if(type==='accept')input.actor=x.transfer?.target;
  if(type==='handoff')input.target=get('handoffTarget')?.value;
  if(type==='ack')input.alert=Number(b.dataset.alert);
  if(type==='close')input.reviewed=true;
  submit(input);
  get('work').querySelector('button:not([disabled])')?.focus({preventScroll:true});
 };
 function clearTimer(){if(timer!==null)clearInterval(timer);timer=null;}
 function seconds(){return Math.max(0,Math.round((performance.now()-startedAt)/100)/10);}
 function renderElapsed(){
  get('trialElapsed').textContent=active()?seconds().toFixed(1)+' s':'';
 }
 function finish(completed){
  if(!active())return;
  const t=E.progress(world,trial.task);
  result={protocol:'CareSignal-fictional-v2',evidenceType:'self-administered-fictional-task',task:trial.task,completed:completed&&t.complete,steps:t.steps,totalSteps:t.total,seconds:seconds(),actionAttempts:trial.attempts,rejectedAttempts:trial.rejected};
  trial=null;startedAt=0;clearTimer();renderElapsed();
  get('trialRating').hidden=false;get('beginTrial').disabled=false;get('stopTrial').disabled=true;get('withdrawTrial').disabled=false;get('trialTask').disabled=false;get('trialEase').value='';
  get('trialStatus').textContent=(result.completed?'Task complete':'Stopped before completion')+' · '+result.steps+'/'+result.totalSteps+' accepted steps · '+result.seconds+' seconds. Export is optional.';
  get('trialStatus').closest('details').open=true;
 }
 function trialUpdate(){
  if(!active())return;
  const t=E.progress(world,trial.task);
  if(t.complete){finish(true);return;}
  get('trialStatus').textContent='Test in progress · '+t.steps+'/'+t.total+' accepted steps. Stop or withdraw at any time.';
  renderElapsed();
 }
 function erase(){
  trial=null;result=null;startedAt=0;clearTimer();renderElapsed();
  get('beginTrial').disabled=false;get('stopTrial').disabled=true;get('withdrawTrial').disabled=true;get('trialTask').disabled=false;get('trialRating').hidden=true;get('trialEase').value='';
  get('trialStatus').textContent='Local test record erased. No export is available.';
 }
 get('trialTask').innerHTML=Object.values(E.tasks).map(t=>'<option value="'+t.id+'">'+esc(t.label)+'</option>').join('');
 get('trialTask').value='A03';
 function goal(){get('trialGoal').textContent=E.tasks[get('trialTask').value].description;}
 get('trialTask').onchange=goal;goal();
 get('beginTrial').onclick=()=>{
  if(active())return;
  world=E.initial();index=0;member=false;result=null;
  trial={task:get('trialTask').value,attempts:0,rejected:0};startedAt=performance.now();
  get('beginTrial').disabled=true;get('stopTrial').disabled=false;get('withdrawTrial').disabled=false;get('trialTask').disabled=true;get('trialRating').hidden=true;get('trialEase').value='';
  timer=setInterval(renderElapsed,250);draw('Fictional queue reset for the consented local task.');
 };
 get('stopTrial').onclick=()=>finish(false);
 get('withdrawTrial').onclick=erase;
 get('restart').onclick=()=>{
  if(active())erase();
  world=E.initial();index=0;member=false;draw('Simulation reset. Any in-progress task was erased.');
 };
 get('trialExport').onclick=()=>{
  if(!result||active())return;
  const value=get('trialEase').value;
  const payload={...result,ease:value?Number(value):null};
  const u=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'})),a=document.createElement('a');
  a.href=u;a.download='CareSignal-fictional-'+payload.task+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
  get('trialStatus').textContent='Local result exported at your request. No data sent.';
 };
 function capacity(){
  const [a,b,c]=['rn','mins','days'].map(id=>+get(id).value);
  get('rnLabel').textContent=a;get('minLabel').textContent=b+' min';get('daysLabel').textContent=c;
  get('capacity').textContent=n(a*b*c/60,1)+' hypothetical hours potentially available for member contact.';
 }
 ['rn','mins','days'].forEach(id=>get(id).oninput=capacity);
 draw();capacity();
})();
