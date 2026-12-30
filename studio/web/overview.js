// The index uses only observed benchmark counts and labelled examples.
const studyDetails=[
 ['Construction','What has to be approved before installation?','Issue a drawing revision and see which deliveries and site tasks reopen.','10 sample packages','Prototype'],
 ['Operations','Which orders should a team review first?','Compare two classifiers and choose how much capacity to spend on intervention.','18,603 test orders','Backtest'],
 ['Energy','When does a simple forecast win?','Switch meters to find the two meter series where repeating the last reading worked better.','40 meter series','Backtest'],
 ['Product','Is this checkout test feasible?','Compare devices, size an experiment and budget a feature release.','15,000 simulated visitors','Simulation'],
 ['Fintech','Who owes what after a shared expense?','Split an uneven bill, correct a charge and audit each transfer to the last paisa.','499 settlement cases','Prototype'],
 ['Search','Which sources does retrieval miss?','Vary the cutoff, compare rankings and inspect the missed evidence for one query.','30 questions','Benchmark']
];
function overview(){
 const root=$('root');
 root.className='overview';document.title='Project studio · Saumyadeep Gain';
 const cards=projects.map(([key,name,sub,cat],i)=>{
  const [area,title,body,metric,stage]=studyDetails[i];
  return `<a class="case" href="#${key}" aria-label="Open ${name}">
   <div class="row"><b>${icon(i)} ${name}</b><small>${e(area)} &nbsp; ↗</small></div>
   <h2>${e(title)}</h2><p>${e(body)}</p>
   <div class="row evidence"><span>${e(metric)}</span>${pill(stage,stage==='Backtest'?'ok':'')}</div>
   </a>`;
 }).join('');
 root.innerHTML=`<header><a class="crumb" href="https://saumyadeep-gain.onrender.com/">← Portfolio</a><span>Saumyadeep Gain &nbsp; · &nbsp; IIT Kharagpur</span></header>
 <div class="studio-intro"><div class="label">Architecture &nbsp; / &nbsp; Product &nbsp; / &nbsp; Data</div>
 <h1 tabindex="-1">Project studio</h1><p class="lead">Explore a decision, change the inputs and check the result.</p></div>
 <div class="casegrid">${cards}</div>
 <p class="help edge">The simulations and pilot examples are illustrative. Historical results come from the datasets named in each study. Use “How it works” for scope and limitations.</p>`;
}
