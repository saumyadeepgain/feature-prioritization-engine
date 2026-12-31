const kind='split';docInfo=projects[4];const HELP={split:'<h3>Group ledger</h3><p>Start a fresh group in Group settings. Check individual shares before saving an expense and correct entries in Ledger. Add shared expenses and select participants. Amounts are stored as integer paise. Remainder paise go to the first selected members in order.</p><p>Transfers pair the largest outstanding debtor and creditor until balances are zero. Review before recording any external payment. Local mode saves to this browser. A shared room starts with fresh fictional data and syncs to a temporary server. Do not enter confidential account data.</p>'};

const cats=['Meals','Groceries','Travel','Subscriptions','Supplies','Other'];
const seedSplit=()=>({people:['Sam','Ira','Ritwik','Dev'],budget:600000,entries:[
 ['Mess extras',0,0,146000,[0,1,2,3]],['Station cab',1,2,58000,[0,1,2]],['Shared cloud storage',2,3,19900,[0,1,2,3]],['Model board',3,4,36000,[0,3]],['Groceries',1,1,92550,[0,1,2,3]]
].map(([title,paid,cat,amt,who])=>({title,paid,cat,amt,who,date:today})),sample:true});
let cash=loadState('split',seedSplit),month=today.slice(0,7);
const rupee=v=>'₹'+(v/100).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2});
function paise(value,max=1e7,min=.01){
 const raw=String(value).trim();
 if(!/^(?:\d+\.?\d{0,2}|\.\d{1,2})$/.test(raw)||+raw<min||+raw>max)
  throw Error('Enter an amount from ₹'+min+' to ₹'+max+' with up to two decimal places.');
 const [whole,fraction='']=raw.split('.');
 return Number(whole)*100+Number(fraction.padEnd(2,'0'))
}
// One allocation rule for preview, balances, ledger and export.
function splitShares(people,{amt,who}){
 if(!Number.isSafeInteger(amt)||amt<=0)throw Error('Enter a positive amount in paise.');
 if(!who.length||new Set(who).size!==who.length||who.some(i=>!Number.isInteger(i)||i<0||i>=people.length))
  throw Error('Choose one or more distinct group members.');
 const base=Math.floor(amt/who.length),remainder=amt%who.length;
 return who.map((id,index)=>({id,share:base+(index<remainder?1:0)}))
}
function balances(people,entries){
 const b=people.map(()=>0);
 for(const t of entries){
  if(!Number.isInteger(t.paid)||t.paid<0||t.paid>=b.length)throw Error('Choose a payer from the group.');
  b[t.paid]+=t.amt;
  for(const {id,share} of splitShares(people,t))b[id]-=share
 }
 if(!b.every(Number.isSafeInteger)||sum(b)!==0)throw Error('Unbalanced ledger.');
 return b
}
function settle(b){
 if(!b.every(Number.isSafeInteger)||sum(b)!==0)throw Error('Invalid balances.');
 let arr=b.slice(),out=[];
 while(Math.max(...arr)>0){
  let to=arr.indexOf(Math.max(...arr)),from=arr.indexOf(Math.min(...arr)),amt=Math.min(arr[to],-arr[from]);if(amt<=0)throw Error('Invalid balances');
  out.push({from,to,amt});arr[from]+=amt;arr[to]-=amt
 }
 return out
}
function cashSave(){
 if(!cash.entries.some(t=>t.date.startsWith(month)))month=today.slice(0,7);
 save('split',cash);draw()
}
function shareLabels(t){
 return splitShares(cash.people,t).map(({id,share})=>cash.people[id]+' '+rupee(share))
}
function previewShares(f){
 const data=new FormData(f),preview=f.querySelector('output');
 try{
  const who=data.getAll('who').map(Number),amt=paise(data.get('amt'));
  preview.textContent=shareLabels({amt,who}).join(' · ')
 }catch(err){preview.textContent=err.message}
}
function addExpense(index=-1){
 const v=cash.people.map((p,i)=>[i,p]),edit=index!==-1;
 const t=edit?cash.entries[index]:{title:'',amt:10000,paid:0,cat:0,date:today,who:v.map(([i])=>i)};
 if(!t||t.cat<0)return toast('Choose an expense to edit.');
 const fields=input('Description','title',t.title,'text','maxlength="65"')+num('Total (₹)','amt',t.amt/100,.01,1e7,.01)+
  field('Paid by',sel('paid',v,t.paid))+field('Category',sel('cat',cats.map((c,i)=>[i,c]),t.cat))+
  input('Date','date',t.date,'date','min="2000-01-01" max="'+today+'"')+
  '<div class="wide"><b>Split equally between</b><div class="tools gap">'+
  v.map(([i,name])=>`<label style="display:block"><input type="checkbox" name="who" value="${i}" ${t.who.includes(i)?'checked':''}> ${e(name)}</label>`).join('')+
  '</div><b>Each person’s share</b><div class="info wrap"><output aria-live="polite">'+e(shareLabels(t).join(' · '))+'</output></div><small>Extra paise go to the first selected members in the order shown.</small></div>';
 const editor=form(fields,`(d,f)=>recordExpense(d,f,${index})`,edit?'Save changes':'Add expense');
 modal(edit?'Edit expense':'Shared expense',editor);
 const f=$('dialog').querySelector?.('form');
 if(f)f.oninput=()=>previewShares(f)
}
function recordExpense(v,f,index=-1){
 const who=new FormData(f).getAll('who').map(Number);
 if(!v.title?.trim())throw Error('Give the expense a description.');
 if(!/^\d{4}-\d{2}-\d{2}$/.test(v.date)||v.date<'2000-01-01'||v.date>today||!Number.isFinite(Date.parse(v.date))||iso(v.date)!==v.date)
  throw Error('Choose a valid date up to today.');
 if(!cats[+v.cat])throw Error('Choose an expense category.');
 const entry={title:v.title.trim(),date:v.date,amt:paise(v.amt),cat:+v.cat,paid:+v.paid,who};
 const updated=cash.entries.slice();
 if(index===-1)updated.push(entry);
 else if(updated[index]?.cat>=0)updated[index]=entry;
 else throw Error('Choose an existing expense.');
 balances(cash.people,updated);
 cash.entries=updated;month=v.date.slice(0,7);cashSave()
}
function settleEntry(from,to,amt){
 const pending=settle(balances(cash.people,cash.entries));
 if(!pending.some(x=>x.from===from&&x.to===to&&x.amt===amt))return toast('Transfer no longer due. Check current balances.');
 if(!confirm('Confirm '+cash.people[from]+' has paid '+cash.people[to]+' '+rupee(amt)+' outside Hisaab.'))return;
 cash.entries.push({title:'Settlement',date:today,paid:from,amt,cat:-1,who:[to]});cashSave()
}
function removeExpense(i){
 const t=cash.entries[i];
 if(t&&confirm('Remove “'+t.title+'” for '+rupee(t.amt)+'? Balances will update. Other payments stay in the ledger.')){
  cash.entries.splice(i,1);cashSave()
 }
}
function exportSplit(){
 csv('group.csv',[['Date','Title','Category','Payer','Participants','INR','Shares in INR'],...cash.entries.map(t=>[
  t.date,t.title,cats[t.cat]||'Transfer',cash.people[t.paid],t.who.map(j=>cash.people[j]).join('|'),(t.amt/100).toFixed(2),
  t.cat<0?'':splitShares(cash.people,t).map(x=>(x.share/100).toFixed(2)).join('|')
 ])])
}
function setupSplit(){modal('Group settings',form(input('New member','who','','text','maxlength="24"'),'d=>{if(!d.who||cash.people.some(x=>x.toLowerCase()===d.who.toLowerCase())||cash.people.length>=20)throw Error("Use a unique name. Maximum 20 members."); cash.people.push(d.who);cashSave()}','Add member')+'<div class="gap"></div>'+form(num('Group budget per month (₹)','budget',cash.budget/100,1,1e8,.01),'d=>{cash.budget=paise(d.budget,1e8,1);cashSave()}','Save budget')+'<div class="gap"></div>'+tools(btn('Start empty group','newGroup()'),btn('Restore example','newGroup(true)')))}
function newGroup(sample=false){if(!confirm('Replace this group and its local expense history?'))return;
 if(sample){cash=seedSplit();month=today.slice(0,7);cashSave();return}
 modal('Start a new group',form(input('Member names, comma separated','names','','text','maxlength="200"')+num('Budget (₹)','budget',5000,1,1e8,.01),'startGroup','Create group'))}
function startGroup(d){let p=d.names.split(',').map(s=>s.trim());if(p.length<2||p.length>20||p.some(s=>!s||s.length>24)||new Set(p.map(v=>v.toLowerCase())).size!==p.length)throw Error('Use 2–20 unique names, up to 24 characters each.');cash={people:p,budget:paise(d.budget,1e8,1),entries:[],sample:false};month=today.slice(0,7);cashSave()}
function splitPage(){
 let nav=tabs('Spending','Settle up','Ledger','My share'),acts=tools(btn('Group settings','setupSplit()'),btn('+ Expense','addExpense()','primary'));
 let p=cash.people,b=balances(p,cash.entries),s=settle(b),items=cash.entries.filter(t=>t.date.startsWith(month)&&t.cat>=0),total=sum(items.map(t=>t.amt));
 let by=cats.map((k,i)=>sum(items.filter(t=>t.cat===i).map(t=>t.amt))),main=by.indexOf(Math.max(...by));
 let page=stats([['Group spending',rupee(total),month],[total>cash.budget?'Over budget':'Budget left',rupee(Math.abs(cash.budget-total)),pct(total/cash.budget)+' used',total>cash.budget?'warn':'good'],['Members',p.length,cash.sample?'Example group':'Private group'],['To settle',rupee(sum(s.map(t=>t.amt))),'All months combined']]);
 if(tab===0)page+=grid(panel('Monthly breakdown',bars(cats.map((c,i)=>[c,by[i]/(total||1),rupee(by[i])]))+note('Monthly budget',total?(cats[main]+' accounts for '+pct(by[main]/total)+'. '+(total>cash.budget?'Review the largest group expenses together.':'The group is within budget.')):'No spending this month.',total>cash.budget?'caution':'')+note('Subscriptions',items.filter(t=>t.cat===3).map(t=>t.title+' · '+rupee(t.amt)).join(' / ')||'No shared subscriptions recorded.'),sel('Month',[...new Set([today.slice(0,7),...cash.entries.map(t=>t.date.slice(0,7))])].sort().reverse(),month,'month=this.value;draw()')),
 panel('Net balances · all months',p.map((v,i)=>`<div class="row item"><b>${e(v)}</b>${pill(b[i]===0?'Settled':(b[i]>0?'Gets ':'Owes ')+rupee(Math.abs(b[i])),b[i]>0?'ok':b[i]<0?'hot':'')}</div>`).join('')+'<div class="edge">'+btn('View transfers','go(1)')+'</div>'));
 if(tab===1)page+=panel('Suggested transfers',(s.map(({from,to,amt})=>`<div class="row item"><div><h3>${e(p[from])} → ${e(p[to])}</h3><small>${rupee(amt)}</small></div>${btn('Mark paid',`settleEntry(${from},${to},${amt})`)}</div>`).join('')||'<p>All balances settled.</p>')+note('Manual ledger','This records payments made elsewhere. It never sends money or connects to a bank.'));
 if(tab===2)page+=panel('All entries',table(['Date','Description','Paid by','Shares or recipient','Total',''],cash.entries.map((v,i)=>[
  e(v.date),e(v.title)+'<small>'+e(cats[v.cat]||'Transfer')+'</small>',e(p[v.paid]),
  v.cat<0?e(p[v.who[0]]):shareLabels(v).map(e).join('<br>'),rupee(v.amt),
  tools(v.cat<0?'':btn('Edit',`addExpense(${i})`),btn('Remove',`removeExpense(${i})`,'danger'))
 ]).reverse()),btn('Export CSV','exportSplit()'));
 if(tab===3){
 let i=Math.min(person,p.length-1);
 const part=items.map(t=>[t,splitShares(p,t).find(v=>v.id===i)?.share||0]).filter(([t,v])=>v||t.paid===i);
 page+=panel('Your part of the group budget',note('In '+month+' · '+p[i],'Your share is '+rupee(sum(part.map(row=>row[1])))+' across '+part.filter(row=>row[1]).length+' expenses. You paid '+rupee(sum(part.map(([t])=>t.paid===i?t.amt:0)))+' before settlement transfers.')+table(['Description','Date','Paid by you','Your share'],part.map(([t,amt])=>[e(t.title),e(t.date),rupee(t.paid===i?t.amt:0),rupee(amt)])),tools(sel('Member',p.map((s,j)=>[j,s]),i,'person=+this.value;draw()'),sel('Month',[...new Set([today.slice(0,7),...cash.entries.map(t=>t.date.slice(0,7))])].sort().reverse(),month,'month=this.value;draw()')))
 }
 return [nav,acts,page]
}
let person=0;