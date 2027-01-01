"""Rebuild external, aggregate-only checks. Pass a directory with events.csv from
Kaggle retailrocket/ecommerce-dataset and delivery.csv + pickup.csv from
Cainiao-AI/LaDe delivery/delivery_jl.csv and pickup/pickup_jl.csv (Jilin).
Run with pandas 2.2+ and scikit-learn. No private merchant credentials required.
"""
from pathlib import Path
import pandas as pd, numpy as np,json,sys,hashlib
from sklearn.metrics import roc_auc_score,brier_score_loss
from sklearn.linear_model import LogisticRegression
src=Path(sys.argv[1])
out=Path(__file__).resolve().parents[1]/'web'
def funnel():
 d=pd.read_csv(src/'events.csv',usecols=['timestamp','visitorid','event','itemid'],dtype={'event':'category','visitorid':'int32','itemid':'int32'})
 keys=['visitorid','itemid']
 high=d.timestamp.max()
 v=d[d.event=='view'].groupby(keys).timestamp.min().rename('first').reset_index()
 mature=v[v['first']<=high-86400000].copy()
 def link(event,last):
  b=mature[keys+['first']+([] if last=='first' else [last])].merge(d[d.event==event],on=keys)
  b=b[(b.timestamp>b[last])&(b.timestamp<=b['first']+86400000)]
  return b.groupby(keys).timestamp.min().rename(event)
 mature=mature.join(link('addtocart','first'),on=keys)
 mature=mature.join(link('transaction','addtocart'),on=keys)
 mature['month']=pd.to_datetime(mature['first'],unit='ms',utc=True).dt.strftime('%Y-%m')
 counts=mature.groupby('month')[['first','addtocart','transaction']].count()
 assert (counts['first']>=counts.addtocart).all() and (counts.addtocart>=counts.transaction).all()
 return dict(events=len(d),censored=len(v)-len(mature),months=counts.reset_index().values.tolist(),visitors=int(mature.visitorid.nunique()))
def service(mode):
 d=pd.read_csv(src/(mode+'.csv'),dtype=str)
 n=len(d)
 def times(k):return pd.to_datetime('2000-'+d[k],format='%Y-%m-%d %H:%M:%S',errors='coerce')
 start=times('accept_time');end=times(mode+'_time');duration=(end-start).dt.total_seconds()/60
 due=times('time_window_end') if mode=='pickup' else start+pd.Timedelta(hours=4)
 valid=(duration>=0)&(due>start)&~d.order_id.duplicated()
 x=pd.DataFrame({'hour':start.dt.hour,'zone':d.region_id,'type':d.aoi_type,'window':(due-start).dt.total_seconds()/3600})
 m=start.dt.month
 x=pd.get_dummies(x.astype({'hour':'str','zone':'str','type':'str'}),dtype=float)
 tr=valid&(m<=7)&(end.dt.month<=7)
 y=(end>due).astype(int)
 print(mode,n,valid.sum(),m[valid].value_counts().to_dict(),flush=True)
 model=LogisticRegression(max_iter=600).fit(x[tr],y[tr])
 prior=float(y[tr].mean())
 rows=[]
 for month in sorted(m[valid&(m>7)].unique()):
  ix=valid&(m==month)
  p=model.predict_proba(x[ix])[:,1]; truth=y[ix]
  rows.append([int(month),len(p),int(truth.sum()),float(p.mean()),float(brier_score_loss(truth,p)),float(np.mean((truth-prior)**2)),float(roc_auc_score(truth,p)) if truth.nunique()==2 else None])
 assert rows
 return dict(n=n,invalid=int(n-valid.sum()),train=int(tr.sum()),prior=prior,months=rows)
r={'cart':funnel(),'delivery':service('delivery'),'pickup':service('pickup')}
r['sha256']={f:hashlib.sha256((src/f).read_bytes()).hexdigest() for f in ['events.csv','delivery.csv','pickup.csv']}
print(r)
(out/'field-results.json').write_text(json.dumps(r,indent=2)+'\n')
(out/'field-data.js').write_text('const externalData='+json.dumps(r)+';\n')
