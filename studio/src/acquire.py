"""Optional public-source download for retraining. Run from the project directory."""
from pathlib import Path
from urllib.request import Request,urlopen
import csv,io,json,sys
D=Path('raw')
D.mkdir(exist_ok=True)
def get(repo,path):
    url=f'https://raw.githubusercontent.com/{repo}/HEAD/{path}'
    print('Fetching',url,flush=True)
    return urlopen(Request(url,headers={'User-Agent':'ProjectStudio-research/1.0'}),timeout=180)
def run(group):
    if group in ('all','olist'):
        for k,expected in [('order_items',112650),('orders',99441),('customers',99441),('sellers',3095)]:
            target=D/(k+'.csv')
            if target.exists():continue
            with get('olist/work-at-olist-data','datasets/olist_'+k+'_dataset.csv') as f:
                raw=f.read()
            count=len(raw.splitlines())-1
            if count!=expected:raise ValueError(f'{k} changed. Expected {expected}, found {count}')
            target.write_bytes(raw)
    if group in ('all','energy') and not (D/'energy40.csv').exists():
        with get('buds-lab/the-building-data-genome-project','data/raw/temp_open_utc.csv') as r:
            rows=csv.reader(io.TextIOWrapper(r,encoding='utf-8-sig',newline=''))
            names=next(rows)[:41]
            subset=[a[:41] for a in rows if a and '2014-12-01'<=a[0]<'2015-12-01']
        if len(subset)!=8760 or names[1]!='PrimClass_Jolie':raise ValueError('Check date range, upstream data or column order')
        with (D/'energy40.csv').open('w',encoding='utf-8',newline='') as f:csv.writer(f).writerows([names]+subset)
    if group in ('all','rag'):
        for domain in ['finance','biomedical','legal']:
            name=domain+'_10.json'
            if (D/name).exists():continue
            with get('saumyadeepgain/agentic-rag-eval-pipeline','data/ragbench_samples/'+name) as r:
                raw=r.read()
            if len(json.loads(raw))!=10:raise ValueError('Unexpected RAG sample')
            (D/name).write_bytes(raw)
if __name__=='__main__':
    group=sys.argv[1] if len(sys.argv)>1 else 'all'
    if group not in ['all','olist','energy','rag']:raise SystemExit('Use all, olist, energy or rag')
    run(group)
