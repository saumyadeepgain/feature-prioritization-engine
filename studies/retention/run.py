"""Run python run.py /path/to/olist. No customer data is written to the report."""
import sqlite3, json,sys
from pathlib import Path
import pandas as pd
from retention import run
db=sqlite3.connect(':memory:')
for key in ('orders','order_items','customers'):
    path=Path(sys.argv[1])/(key+'.csv')
    if not path.exists():path=path.with_name('olist_'+key+'_dataset.csv')
    pd.read_csv(path,dtype={'customer_id':str,'order_id':str,'seller_id':str}).to_sql(key,db,index=False)
def write(name,results):
    assert sum(g['customers'] for g in results['groups'])==results['test']
    Path(name+'.json').write_text(json.dumps(results,default=lambda x:x.item(),allow_nan=False))
run(db,write)
