"""DeliveryIQ | chronological backtest. No network access. Run from kit root."""
from pathlib import Path
import sys, json, sqlite3
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DATA=Path(sys.argv[1]) if len(sys.argv)>1 else Path('raw')
db=sqlite3.connect(':memory:')
for key in ('orders','order_items','customers','sellers'):
    pd.read_csv(DATA/(key+'.csv'),dtype={'customer_id':str,'order_id':str,'seller_id':str}).to_sql(key,db,index=False)
df=pd.read_sql_query(Path('sql/delivery.sql').read_text(),db)
assert df.order_id.is_unique and df.late.isin([0,1]).all()
dt=pd.to_datetime(df.purchased)
X=df[['days','items','merchants','amount','freight','local']].copy()
X['weekday']=dt.dt.weekday
for region in ('SP','RJ','MG','BA','RS','PR','SC','PE','ES','GO','CE','DF'):
    X['to_'+region]=(df.destination==region).astype(int)
for region in ('SP','RJ','MG','PR','SC','RS'):
    X['from_'+region]=(df.origin==region).astype(int)
X=X.astype('float64'); y=df.late
assert X.notna().all().all()
# Never let outcomes that have yet to arrive at the cutoff enter training.
tr=(dt<'2018-05-01') & (df.received<'2018-06-01')
te=(dt>='2018-06-01') & (dt<'2018-09-01')
xa,xb,ya,yb=X[tr],X[te],y[tr],y[te]
assert df[tr].received.max()<df[te].purchased.min()
model=GradientBoostingClassifier(n_estimators=90,learning_rate=.07,max_depth=3,min_samples_leaf=90,random_state=141).fit(xa,ya)
logit=make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(xa,ya)
gb=model.predict_proba(xb)[:,1]
pr=logit.predict_proba(xb)[:,1]
def stat(actual,score):
    k=max(1,int(np.ceil(.1*len(actual))))
    hits=int(np.array(actual)[np.argsort(-score,kind='stable')[:k]].sum())
    return dict(n=len(actual),late=int(actual.sum()),rate=actual.mean(),top=k,hits=hits,
                precision=hits/k,recall=hits/actual.sum(),lift=(hits/k)/actual.mean(),
                ap=average_precision_score(actual,score),auc=roc_auc_score(actual,score),
                brier=brier_score_loss(actual,score),mean_score=score.mean())
perf={key:stat(yb,s) for key,s in [('boost',gb),('logistic',pr),('constant',np.full(len(yb),ya.mean()))]}
months={}
for date in ['2018-06','2018-07','2018-08']:
    mask=df.purchased[te].str.startswith(date)
    months[date]=stat(yb[mask],pr[mask])
imp=permutation_importance(logit,xb,yb,scoring='average_precision',n_repeats=5,random_state=42)
rank=sorted(zip(X.columns,imp.importances_mean),key=lambda a:-a[1])
summary=dict(raw=db.execute('select count(*) from orders').fetchone()[0],eligible=len(df),train=len(ya),excluded=len(df)-len(ya)-len(yb),trainRate=ya.mean(),scores=perf,months=months,importance=rank)
def write(name,data):
    Path('reports/'+name+'.json').write_text(json.dumps(data,default=lambda o:o.item(),allow_nan=False,separators=(',',':'))+'\n')
write('delivery',summary)
# Serialize numerical tree splits, never pickle untrusted objects.
trees=[]
for est in model.estimators_[:,0]:
    t=est.tree_
    trees.append([[int(f),float(th),int(l),int(r),float(val[0,0])*.07] for f,th,l,r,val in zip(t.feature,t.threshold,t.children_left,t.children_right,t.value)])
write('model',dict(base=float(np.log(ya.mean()/(1-ya.mean()))),names=list(X.columns),trees=trees,logit=dict(intercept=logit[1].intercept_[0],means=logit[0].mean_.tolist(),scale=logit[0].scale_.tolist(),coef=logit[1].coef_[0].tolist())))
test=df[te].copy()
test['score']=pr
test['weekday']=dt[te].dt.weekday
test['date']=dt[te].dt.strftime('%Y-%m-%d')
out=['date','origin','destination','days','items','merchants','amount','freight','local','weekday','late','score']
test[out].to_csv('reports/holdout.csv',index=False)
write('cases',test.sort_values('score',ascending=False)[out].iloc[np.linspace(0,len(test)-1,40).astype(int)].to_dict('records'))
print(json.dumps(summary,indent=2,default=lambda o:o.item())[:2200])
# Predict which existing customers will order again in the next 60 days.
import retention
retention.run(db,write)
