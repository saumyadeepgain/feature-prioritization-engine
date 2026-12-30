'use strict';
const Meter=(()=>{
  const names={1:'Last hour',24:'Same hour yesterday',168:'Same hour last week'};
  const hour=3600000;
  const stamp=t=>new Date(t).toISOString().slice(0,16).replace('T',' ');
  function parse(text){
    const rows=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
    if(rows.shift().trim().toLowerCase()!=='timestamp,kw')throw Error('Use the header timestamp,kw');
    if(rows.length<240||rows.length>35040)throw Error('Include 240 to 35,040 hourly readings.');
    let start;
    const data=rows.map((row,i)=>{
      const m=/^(\d{4}-\d\d-\d\d)[ T](\d\d):00(?::00)?,\s*(\d+(?:\.\d+)?)$/.exec(row.trim());
      if(!m||Number(m[3])>1e8)throw Error('Row '+(i+2)+' · Use a whole hour and a nonnegative kW value up to 100 million.');
      const time=m[1]+' '+m[2]+':00',t=Date.parse(m[1]+'T'+m[2]+':00:00Z');
      if(!i)start=t;
      if(!Number.isFinite(t)||stamp(t)!==time||t!==start+i*hour)
        throw Error('Row '+(i+2)+' · Check for invalid dates, missing hours, duplicates or unsorted readings.');
      return Number(m[3]);
    });
    return {start,data};
  }
  function evaluate({start,data},lag){
    if(![1,24,168].includes(lag))throw Error('Unsupported lag');
    const split=Math.floor(.8*data.length);
    let ae=0,se=0;
    const rows=data.slice(split).map((actual,j)=>{
      const i=split+j,pred=data[i-lag],error=actual-pred;
      ae+=Math.abs(error);se+=error**2;
      return {time:stamp(start+i*hour),actual,pred,error};
    });
    const count=rows.length;
    return {rows,lag,mae:ae/count,rmse:Math.sqrt(se/count),next:data[data.length-lag],when:stamp(start+data.length*hour)};
  }
  return {names,stamp,parse,evaluate,hour};
})();
if(typeof module!=='undefined')module.exports=Meter;
