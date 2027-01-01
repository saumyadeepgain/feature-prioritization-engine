// Opt-in, local-only task observations. No names, recordings or participant text.
(()=>{
 const care=location.pathname.endsWith('caresignal.html')
 const box=document.createElement('details')
 box.className='session'
 box.innerHTML=`<summary>Run a timed usability test</summary><p>Use fictional data only. This records elapsed time, task completion, click count and a difficulty rating in this tab. No names or patient information. Nothing is sent. Export only if you want to share the result. This exercise does not validate clinical outcomes.</p>
 <p><b>Your task</b> ${care?'Find case A03. Confirm the identity check, request a handoff, simulate its acceptance and sign the note as the new owner.':'On the sample board, find Window schedule. Request changes, issue a new revision and approve it. Check that Glazing delivery is unblocked.'}</p>
 <p>${care?'Start resets the fictional queue.':'Start on a fresh, local sample. Existing work is never reset.'}</p>
 <button id="beginTrial">Start test</button> <button id="stopTrial" disabled>Stop here</button>
 <p id="trialStatus" role="status"></p><div id="trialRating" hidden><label>How easy was it? <select id="trialEase"><option value="">Choose</option><option value="1">1 · Very difficult</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option><option value="7">7 · Very easy</option></select></label> <button id="trialExport">Export result</button></div>`
 const style=document.createElement('style');style.textContent='.session{max-width:1050px;margin:15px auto;padding:14px 18px;background:#eff7f4;color:#143832;border:1px solid #b7d6c5;border-radius:12px;line-height:1.6;font:inherit}.session summary{font-weight:700;cursor:pointer}.session p{max-width:80ch;margin:12px 0}.session button,.session select{background:white;color:#164039;padding:9px 13px;border-radius:8px;border:1px solid #aac2bd;max-width:100%}.session button:disabled{opacity:.5}.session [hidden]{display:none!important}'
 document.head.append(style);document.querySelector('main').prepend(box)
 const get=id=>document.getElementById(id),status=s=>get('trialStatus').textContent=s
 let result,started=0,step=0,clicks=0
 function finish(completed){
  if(!started)return
  result={protocol:care?'CareSignal-A03-v1':'Sitefold-window-v1',seconds:Math.round((performance.now()-started)/100)/10,completed,steps:step,clicks}
  started=0;get('beginTrial').disabled=false;get('stopTrial').disabled=true;get('trialRating').hidden=false;box.open=true
  status((completed?'Task complete':'Stopped before completion')+' · '+result.seconds+' seconds. Choose a rating to export.')
 }
 get('beginTrial').onclick=()=>{
  if(!care&&(room||!site.sample||site.items.find(t=>t.id===2)?.state!==0||site.items.find(t=>t.id===2)?.rev!==3))return status('Open the original local sample in a fresh browser profile. Your current board has been left intact.')
  if(care)get('restart').click()
  step=clicks=0;result=null;get('trialEase').value='';started=performance.now();get('beginTrial').disabled=true;get('stopTrial').disabled=false;get('trialRating').hidden=true;status('Test in progress. Return here to stop or export.')
 }
 get('stopTrial').onclick=()=>finish(false)
 document.addEventListener('click',event=>{
  if(!started||box.contains(event.target))return
  clicks++
  if(care){
   if(event.target.id==='restart')return finish(false)
   if(index===2&&['verify','handoff','accept','close'][step]===event.target.dataset.act){
    if(step===3&&state[2].phase!=='closed')return
    step++;if(step===4)finish(true)
   }
  }
 })
 if(!care){
  const log=logSite
  logSite=function(message){
   log(message)
   if(!started)return
   const item=site.items.find(t=>t.id===2)
   if(!item||!site.sample)return finish(false)
   if(step===0&&item.state===1)step=1
   if(step===1&&item.state===0&&item.rev>3)step=2
   if(step===2&&item.state===2&&forecast(site.items).find(t=>t.id===3)?.blocked===false){step=3;finish(true)}
  }
 }
 get('trialExport').onclick=()=>{
  if(!result||!get('trialEase').value)return status('Select a rating first.')
  const url=URL.createObjectURL(new Blob([JSON.stringify({...result,ease:Number(get('trialEase').value)},null,2)],{type:'application/json'})),a=document.createElement('a')
  a.href=url;a.download=result.protocol+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
})()
