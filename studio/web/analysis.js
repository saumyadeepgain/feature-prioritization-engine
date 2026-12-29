'use strict';
const Studio = (() => {
  const header = 'device,visitors,carts,checkouts,purchases';
  const sample = [header,'Mobile,9025,5598,2320,1054','Desktop,5247,3272,2228,1217','Tablet,728,433,245,104'].join('\n');
  // Only accept aggregates. A device label cannot start with a spreadsheet formula.
  function read(text) {
    const lines = text.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
    const fields = line => line.split(',').map(s=>s.trim().replace(/^"([^"]*)"$/, '$1'));
    if (fields(lines.shift()).join(',').toLowerCase() !== header)
      throw Error('Use the five columns in the template, in the same order.');
    if (!lines.length || lines.length>50) throw Error('Include between 1 and 50 device rows.');
    const seen=new Set();
    const rows=lines.map((line,i)=>{
      const [name,...nums]=fields(line);
      const fail=msg=>{throw Error('Row '+(i+2)+' · '+msg)};
      if (!/^[a-z][a-z0-9 _-]{0,39}$/i.test(name)) fail('Use a short device name starting with a letter.');
      if (seen.has(name.toLowerCase())) fail('Each device needs one row.');
      seen.add(name.toLowerCase());
      if (nums.length!==4 || nums.some(x=>!/^\d{1,10}$/.test(x))) fail('Enter four whole counts up to 10 digits each.');
      const n=nums.map(Number);
      if(n.some((x,j)=>j && x>n[j-1])) fail('Each stage must have the same or fewer users than the previous stage.');
      return {name,n};
    });
    if (!rows.some(r=>r.n[0])) throw Error('At least one visitor is required.');
    return rows;
  }
  const sum=rows=>[0,1,2,3].map(i=>rows.reduce((x,r)=>x+r.n[i],0));
  const rate=(n,d)=>d?n/d:null;
  function opportunity(n, step, lift) {
    const start=n[step], after=n[step+1];
    if(!start || !after || after===start || !Number.isFinite(lift) || lift<0) return null;
    return Math.min(start-after, start*lift/100) * n[3]/after;
  }
  // Equal-sized independent groups, two-sided alpha .05, 80% power.
  function perArm(p,lift) {
    const q=p+lift/100, avg=(p+q)/2;
    if (!Number.isFinite(p) || !Number.isFinite(lift) || !(p>0 && q<1 && q>p)) return null;
    const size=Math.ceil(((1.959964*Math.sqrt(2*avg*(1-avg))+
      .841621*Math.sqrt(p*(1-p)+q*(1-q)))/(q-p))**2);
    return Number.isSafeInteger(size) && Math.min(p,1-q)*size>=5?size:null;
  }
  // A design is a planning assumption. Keep it separate from entered outcomes.
  function design(eligible,successes,lift) {
    const p=rate(successes,eligible),size=perArm(p,lift);
    if(!size) return null;
    return {p,target:p+lift/100,size,shortfall:Math.max(0,2*size-eligible)};
  }
  // Normal two-tail approximation (Abramowitz & Stegun 26.2.17).
  function twoTail(z) {
    if(z===0)return 1;
    const a=Math.abs(z),t=1/(1+0.2316419*a);
    return Math.min(1,2*Math.exp(-a*a/2)/Math.sqrt(2*Math.PI)*t*
      (.319381530+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429)))));
  }
  function compare(a,x,b,y) {
    if([a,x,b,y].some(v=>!Number.isSafeInteger(v)||v<0||v>1e10)||!a||!b||x>a||y>b)
      throw Error('Enter whole counts with positive group sizes and successes no larger than users.');
    if(Math.min(x,y,a-x,b-y)<5) throw Error('Too few outcomes for this approximation. Use an exact test.');
    const p=x/a,q=y/b,pooled=(x+y)/(a+b),d=q-p;
    const se=Math.sqrt(p*(1-p)/a+q*(1-q)/b);
    return {d,lo:d-1.959964*se,hi:d+1.959964*se,
      p:twoTail(d/Math.sqrt(pooled*(1-pooled)*(1/a+1/b))),
      allocation:twoTail((a-b)/Math.sqrt(a+b))};
  }
  const score=f=>f.r*f.i*f.c/f.e;
  // Half-point impact × whole percentage confidence is exact in units of 1/200.
  function plan(items,weeks) {
    if(!Number.isInteger(weeks*2)||weeks<0||weeks>100) throw Error('Choose a budget of 0–100 weeks in half-week steps.');
    const dp=Array.from({length:weeks*2+1},()=>({value:0,used:0,list:[]}));
    for(const item of items) {
      const cost=item.e*2;
      if(!Number.isInteger(cost)||cost<=0) throw Error('Use positive half-week effort increments.');
      for(let w=weeks*2;w>=cost;w--) {
        const prev=dp[w-cost],value=prev.value+Math.round(200*item.i*item.c);
        if(value>dp[w].value || (value===dp[w].value && prev.used+item.e<dp[w].used))
          dp[w]={value,used:prev.used+item.e,list:[...prev.list,item]};
      }
    }
    const best=dp.at(-1);
    return {...best,value:best.value/200};
  }
  return {sample,read,sum,rate,opportunity,perArm,design,compare,score,plan};
})();
if (typeof module !== 'undefined') module.exports=Studio;
