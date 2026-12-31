'use strict';
const service=(['localhost','127.0.0.1'].includes(location.hostname)?'http://'+location.hostname+':8080':'https://sg-workrooms.onrender.com')+'/'+kind;
let room=/^#room=([\w-]{32})$/.exec(location.hash)?.[1]||'', version=0,writing=false,dirty=false,epoch=0;
const statusText=t=>$('state').textContent=t;
const sample=()=>kind==='site'?seedSite():seedSplit();
function applySnapshot(value){
 if(kind==='site'){site=value;notes=site.sample?sampleNotes:'';filter='All'}else{cash=value}
 draw()
}
async function api(method,body){
 const headers=room?{Authorization:'Bearer '+room}:{};
 if(body)headers['Content-Type']='application/json';
 let r=await fetch(service,{method,headers,body:body?JSON.stringify(body):undefined,cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(65000)});
 if(!r.ok)throw Error(({404:'Room expired or unavailable',409:'Another person edited first',413:'Room size limit',429:'Rooms full',400:'Check the room limits'})[r.status]||'Server unavailable');
 return r.json()
}
function share(){
 if(room){
 modal('Shared demo',note('Anyone with this link can edit','The room expires after two hours or on restart. Use made-up data only.')+'<div class="gap"></div><label>Invitation link<input id="invite" readonly onfocus="this.select()" value="'+e(location.href)+'"></label>'+tools(btn('Copy link','copyInvite()','primary'),btn('Return to local','leaveRoom()')))
 }else modal('Start a shared demo',note('A fresh example for your team','Only new sample data and edits made in this room are sent to the demo server. Your current local work stays here. Use fictional data only. Anyone with the link can edit until the room expires in two hours or the service restarts.')+'<p class="gap">The free server may take a minute to start.</p>'+btn('Create sample room','startRoom()','primary'))
}
async function copyInvite(){try{await navigator.clipboard.writeText(location.href);toast('Invite copied')}catch{$('invite').select();toast('Copy the selected link')}}
function leaveRoom(){if(!dirty||confirm('Discard the unsynced changes?'))location.replace(location.pathname+'?local='+Date.now())}
async function startRoom(){
 if(writing||room)return;
 writing=true;$('dialog').close();statusText('Waking server…');$('root').inert=true;
 try{
 const data=sample(),r=await api('POST',{data});room=r.token;version=r.v;
 history.replaceState(null,'','#room='+room);applySnapshot(data);online();share()
 }catch(err){statusText('Local only');toast('Could not start room. '+err.message)}
 finally{writing=false;$('root').inert=false}
}
function online(){statusText('Team demo · v'+version);$('share').textContent='Invite / leave';$('recover').hidden=true}
function failure(err){
 statusText(err.message);$('recover').hidden=false;
 if(dirty){$('root').inert=true;toast('Unsaved edit. Export a backup before loading the team version.')}
}
async function poll(force=false){
 if(!room||writing||(!force&&(dirty||document.hidden||$('dialog').open||document.activeElement?.matches('textarea,input,select'))))return;
 const snapshot=epoch;
 try{
 const r=await api('GET');
 if(epoch!==snapshot||writing||(!force&&($('dialog').open||document.activeElement?.matches('textarea,input,select'))))return;
 if(r.v>version||force){version=r.v;dirty=false;applySnapshot(r.data);$('root').inert=false}
 online()
 }catch(err){if(snapshot===epoch)failure(err)}
}
async function sync(value){
 if(!room)return;
 if(!version||writing)return;
 writing=true;epoch++;dirty=true;$('root').inert=true;statusText('Saving…');
 try{const r=await api('PUT',{v:version,data:value});dirty=false;version=r.v;online();$('root').inert=false}
 catch(err){failure(err)}
 finally{writing=false;epoch++}
}
function reloadTeam(){if(!dirty||confirm('Replace your unsynced edit with the current shared version?'))poll(true)}
function backup(){if(kind==='site')exportSite();else exportSplit()}
function init(){
 draw();
 if(room){$('root').inert=true;statusText('Joining room…');$('share').textContent='Invite / leave';poll(true)}
 setInterval(()=>poll(),5000);
 window.addEventListener('hashchange',()=>location.reload())
}
init()
