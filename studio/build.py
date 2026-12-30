"""Assemble a portable HTML file. Requires only Python 3.10+."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
def read(name):return (ROOT/name).read_text(encoding='utf-8')
data={key:json.loads(read('reports/'+key+'.json')) for key in ('model','energy','delivery','retention','retrieval')}
import sys
public='--public' in sys.argv or not (ROOT/'reports/holdout.csv').exists()
if public:
    data['queue']=json.loads(read('reports/queue.json'))
else:
    data['hold']=read('reports/holdout.csv')
data['sampleMeter']=read('examples/meter.csv')
data['model'].pop('trees')
html="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Project studio · Saumyadeep Gain</title><style>"""+read('web/app.css')+"""</style></head>
<body><aside class="side"><a class="brand" href="#overview" aria-label="Project overview"><span class="mono">SG</span><div>Saumyadeep Gain<small>IIT Kharagpur</small></div></a>
<div><div class="label">Project studio</div><nav id="nav" aria-label="Projects"></nav></div>
<div class="foot"><b><span class="dot"></span>Local demo</b>Runs in this browser. No data is sent to a server.</div></aside>
<main><div id="root"></div></main><dialog id="dialog" aria-labelledby="dialog-title"></dialog><div role="status" hidden id="msg"></div>
<noscript>Open this file in a browser with JavaScript enabled.</noscript><script>
const DB="""+json.dumps(data,separators=(',',':')).replace('<',r'\u003c')+';\n'
html+='\n'.join(read('web/'+src+'.js') for src in ('meter','analysis','base','overview','site','delivery','energy','cart','split','help'))+'</script></body></html>'
(ROOT/('Studio_Public.html' if public else 'Project_Studio.html')).write_text(html,encoding='utf-8')
