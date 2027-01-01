/* Fictional administrative exercise only. No clinical decision logic or real messaging. */
(function(root,factory){
 const api=factory();
 if(typeof module==='object'&&module.exports)module.exports=api;
 else root.CareSignal=api;
})(globalThis,function(){
 'use strict';
 const config=[
  {id:'A01',title:'Discharge review',summary:'Two documents disagree about the discharge record.',flag:'Source review',source:'Discharge summary',eventTime:'07:10',received:'07:26',detail:'The latest clinic record differs from the discharge summary. Neither entry resolves that conflict automatically.',next:'Simulate a completed source check by the authorised reviewer.',verifyLabel:'Confirm source check',route:'Voice callback',member:'The team is checking a question about the records from your latest visit.',due:495},
  {id:'A02',title:'Access follow-up',summary:'A previous access survey may be out of date.',flag:'Follow-up',source:'Access survey',eventTime:'3 months ago',received:'3 months ago',detail:'A past transport concern is on file. There is no recent response confirming whether it still applies.',next:'Check whether the record still reflects the member’s needs.',verifyLabel:'Confirm access review',route:'Secure inbox',member:'The team is checking whether you want help reaching an appointment.',due:505},
  {id:'A03',title:'Identity check',summary:'Two records are a possible match. Contact could reach the wrong person.',flag:'Identity hold',hold:'identity',source:'Admission feed',eventTime:'Friday 13:00',received:'07:45',detail:'The event could belong to either of two records. No contact details appear. This example supports only a preset successful verification.',next:'Keep the records separate until the identity review is simulated.',verifyLabel:'Simulate identity clearance',route:'Verified voice',member:'The team has completed a verification exercise.',due:515},
  {id:'A04',title:'Safe contact',summary:'The listed number is disconnected. Permission to text is unknown.',flag:'Consent hold',hold:'consent',source:'Call log',eventTime:'Friday 15:05',received:'Friday 15:06',detail:'No verified SMS permission is available. The fixture simulates a separate voice contact check; SMS stays unavailable.',next:'Simulate a verified voice route with permission. This never enables text messages.',verifyLabel:'Simulate voice consent',route:'Voice only',member:'The team is checking your contact preference.',due:520},
  {id:'A05',title:'Caregiver access',summary:'A representative’s permission expired.',flag:'Proxy hold',hold:'proxy',source:'Permissions register',eventTime:'Sunday 18:00',received:'Sunday 18:00',detail:'A new authorisation is required before proxy access. This fixture continues with the verified member only; proxy sharing remains off.',next:'Verify direct access to the fictional member only.',verifyLabel:'Confirm member-only access',route:'Member only',member:'Your representative’s permission is being checked.',due:535}
 ];
 config.forEach(Object.freeze);
 Object.freeze(config);
 const people=Object.freeze({assigned:'Assigned nurse',support:'Support nurse',next_shift:'Next shift coordinator',member:'Fictional member',clock:'Simulation clock'});
 const SHIFT=510, TRANSFER=15; // Intentionally arbitrary exercise values, not clinical or operational SLAs.
 const clone=x=>JSON.parse(JSON.stringify(x));
 const visible=(c,x)=>!c.hold||x.verified;
 const log=(x,kind,actor,minute,detail)=>x.log.push({kind,actor,minute,detail});
 function initial(){
  return {minute:480,cases:config.map(c=>({id:c.id,verified:false,owner:'assigned',phase:'open',transfer:null,contact:c.hold?'held':'permitted',callback:'none',due:c.due,overdue:false,shiftReview:false,escalations:[],signedBy:null,log:[{kind:'opened',actor:'assigned',minute:480,detail:'Fictional case opened; assigned nurse retains ownership.'}]}))};
 }
 function time(m){
  const day=Math.floor(m/1440),local=m%1440,h=Math.floor(local/60),min=local%60;
  return (day?'Day '+(day+1)+' · ':'')+String(h).padStart(2,'0')+':'+String(min).padStart(2,'0');
 }
 function notice(x,kind,minute,detail){
  x.escalations.push({id:x.escalations.length+1,kind,minute,owner:x.owner,acknowledged:false});
  log(x,'alert_'+kind,'clock',minute,detail);
 }
 function advanceWorld(world,to){
  if(!Number.isInteger(to)||to<world.minute||to>1920)throw Error('Invalid simulation time');
  for(const x of world.cases){
   if(x.phase==='closed')continue;
   const events=[];
   if(x.transfer&&x.transfer.deadline<=to)events.push({kind:'timeout',minute:x.transfer.deadline});
   if(!x.overdue&&x.due<=to)events.push({kind:'overdue',minute:x.due});
   if(!x.shiftReview&&world.minute<SHIFT&&to>=SHIFT&&x.owner==='assigned')events.push({kind:'shift',minute:SHIFT});
   events.sort((a,b)=>a.minute-b.minute||a.kind.localeCompare(b.kind));
   for(const e of events){
    if(e.kind==='timeout'){
     const o=x.owner;
     x.transfer=null; x.phase=o==='assigned'?'open':'accepted';
     log(x,'timeout','clock',e.minute,'Offer expired. Original owner '+people[o]+' retained.');
     notice(x,'timeout',e.minute,'Fictional review alert created for the current owner.');
    }else if(e.kind==='overdue'){
     x.overdue=true;notice(x,'overdue',e.minute,'Illustrative administrative review window elapsed; owner retained.');
    }else{
     x.shiftReview=true;notice(x,'shift',e.minute,'Illustrative shift boundary reached. Review assignment; no automatic transfer.');
    }
   }
  }
  world.minute=to;
 }
 function apply(world,input){
  const deny=message=>({ok:false,world,message});
  if(!world||!input||typeof input.type!=='string')return deny('Invalid exercise action.');
  const {type,mode,actor}=input;
  if(type==='advance'){
   if(mode!=='nurse'||actor!=='clock'||![5,15,30].includes(input.minutes)||world.minute+input.minutes>1920)return deny('Simulation clock cannot advance by that amount.');
   const next=clone(world);advanceWorld(next,next.minute+input.minutes);
   return {ok:true,world:next,message:'Simulation clock advanced '+input.minutes+' minutes. No real alerts sent.'};
  }
  const i=config.findIndex(c=>c.id===input.id);
  if(i<0)return deny('Unknown fictional case.');
  const c=config[i],old=world.cases[i];
  const workOwner=mode==='nurse'&&actor===old.owner;
  const member=mode==='member'&&actor==='member'&&visible(c,old);
  if(!people[actor])return deny('Unknown fictional actor.');
  const next=clone(world),x=next.cases[i],m=next.minute;
  const event=(k,detail)=>log(x,k,actor,m,detail);
  let msg='';
  switch(type){
  case 'verify':
   if(!workOwner||x.verified||x.phase==='closed')return deny('Only the current owner can simulate the outstanding check.');
   x.verified=true;
   if(x.contact==='held')x.contact='permitted';
   msg='Preset source/identity/contact check recorded. SMS and proxy sharing remain off.';
   event('verify',msg);break;
  case 'handoff':
   if(!workOwner||!x.verified||x.phase==='closed'||x.transfer||!['assigned','support','next_shift'].includes(input.target)||input.target===x.owner)return deny('Offer requires a reviewed open case, the current owner and a different recipient.');
   x.transfer={from:x.owner,target:input.target,requestedAt:m,deadline:m+TRANSFER};
   x.phase='pending';msg='Offer to '+people[input.target]+' recorded. Current owner retained until acceptance.';
   event('handoff',msg);break;
  case 'accept':
   if(mode!=='nurse'||!x.transfer||actor!==x.transfer.target||m>=x.transfer.deadline||x.phase!=='pending')return deny('Only the offered recipient can simulate acceptance before expiry.');
   x.owner=x.transfer.target;x.transfer=null;x.phase='accepted';x.shiftReview=false;
   msg=people[x.owner]+' accepted simulated responsibility.';
   event('accept',msg);break;
  case 'timeout':
   if(!workOwner||!x.transfer||x.transfer.deadline>1920)return deny('No current offer to simulate expiring.');
   advanceWorld(next,x.transfer.deadline);return {ok:true,world:next,message:'Clock advanced to the offer deadline. Original owner retained; fictional review alert recorded.'};
  case 'ask':
   if(!member||x.contact!=='permitted'||x.callback==='requested')return deny('Callback requires visible fictional access and permitted contact; duplicates are blocked.');
   if(x.phase==='closed'){
    x.phase=x.owner==='assigned'?'open':'accepted';x.signedBy=null;x.due=m+TRANSFER;x.overdue=false;x.shiftReview=false;x.escalations=[];
   }
   x.callback='requested';msg='One fictional callback request recorded. No call sent.';event('ask',msg);break;
  case 'withdraw':
   if(!member||x.contact!=='permitted')return deny('No permitted contact route to withdraw.');
   x.contact='withdrawn';msg='Contact permission withdrawn. Any outstanding callback stays tracked but contact is held.';
   event('withdraw',msg);break;
  case 'restore':
   if(!member||x.contact!=='withdrawn')return deny('Only the visible fictional member can opt back in.');
   x.contact='permitted';msg='Member explicitly opted back into the verified scenario route. No text or proxy permission added.';
   event('restore',msg);break;
  case 'cancel':
   if(!member||x.callback!=='requested')return deny('No outstanding fictional callback to cancel.');
   x.callback='cancelled';msg='Member cancelled the fictional callback. Event history retained.';event('cancel',msg);break;
  case 'answer':
   if(!workOwner||!x.verified||x.contact!=='permitted'||x.callback!=='requested'||x.phase==='closed')return deny('Callback recording blocked: requires the current owner, reviewed evidence, active consent and an open request.');
   x.callback='completed';msg='Simulated administrative callback marked complete. No clinical assessment made.';event('answer',msg);break;
  case 'ack':
   if(!workOwner||x.phase==='closed')return deny('Only the current owner can acknowledge a review alert.');
   const e=x.escalations.find(v=>v.id===input.alert&&!v.acknowledged);
   if(!e)return deny('Review alert is missing or already acknowledged.');
   e.acknowledged=true;e.ackBy=actor;e.ackMinute=m;msg='Review alert acknowledged; accountability and overdue status are unchanged.';
   event('ack',msg);break;
  case 'close':
   if(!workOwner||!x.verified||x.phase==='closed'||x.transfer||x.callback==='requested'||input.reviewed!==true||x.escalations.some(e=>!e.acknowledged))return deny('Sign-off requires the owner, completed check, reviewed note, resolved callback/transfer and acknowledged review alerts.');
   x.phase='closed';x.signedBy=actor;msg='Owner reviewed the preset administrative note and closed the fictional case.';
   event('close',msg);break;
  default:return deny('Unknown administrative exercise action.');
  }
  return {ok:true,world:next,message:msg};
 }
 function stats(world){
  const open=world.cases.filter(x=>x.phase!=='closed');
  return {open:open.length,pending:open.filter(x=>x.transfer).length,held:open.filter(x=>x.contact!=='permitted').length,overdue:open.filter(x=>x.overdue).length,alerts:open.reduce((n,x)=>n+x.escalations.filter(e=>!e.acknowledged).length,0)};
 }
 function status(c,x){
  if(x.phase==='closed')return 'Closed';
  if(x.transfer)return 'Awaiting acceptance';
  if(c.hold&&!x.verified)return c.flag;
  if(x.callback==='requested')return x.contact==='permitted'?'Callback requested':'Callback held';
  if(x.contact==='withdrawn')return 'Contact withdrawn';
  if(x.overdue)return 'Review overdue';
  if(x.shiftReview)return 'Shift review';
  return x.verified?(x.owner==='assigned'?'Reviewed':'Accepted handoff'):c.flag;
 }
 const tasks=Object.freeze({
  A03:Object.freeze({id:'A03',label:'A03 · Verification and transfer',steps:['verify','handoff','accept','close'],description:'Open A03 in the workbench, confirm the fictional identity check, offer handoff to support, simulate acceptance by support and review the preset note to close.'}),
  A01:Object.freeze({id:'A01',label:'A01 · Expired handoff',steps:['verify','handoff','timeout','ack'],description:'Open A01, review its source, offer handoff to support, simulate timeout, and acknowledge the expired-offer alert. The original owner must remain assigned.'}),
  A04:Object.freeze({id:'A04',label:'A04 · Withdraw and restore contact',steps:['verify','ask','withdraw','restore','answer','close'],description:'Open A04, simulate verified voice consent, request a callback as the fictional member, withdraw contact permission, opt back in, then complete the fictional callback and review/sign the note as owner.'})
 });
 function progress(world,taskId){
  const t=tasks[taskId];if(!t)throw Error('Unknown test task');
  const x=world.cases.find(c=>c.id===t.id);let count=0;
  for(const e of x.log){if(e.kind===t.steps[count])count++;}
  const correct=t.id==='A03'?(x.owner==='support'&&x.phase==='closed'&&x.signedBy==='support'):
   t.id==='A01'?(x.owner==='assigned'&&!x.transfer&&x.escalations.some(e=>e.kind==='timeout'&&e.acknowledged)):
   (x.callback==='completed'&&x.contact==='permitted'&&x.phase==='closed');
  return {steps:count,total:t.steps.length,complete:count===t.steps.length&&correct};
 }
 return Object.freeze({config,people,initial,apply,stats,status,visible,time,tasks,progress,SHIFT,TRANSFER});
});
