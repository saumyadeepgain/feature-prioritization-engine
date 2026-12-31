"""Reproduce with python recalibrate.py PATH/TO/holdout.csv > monitoring.json (studio/src/train.py)."""
import sys,json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
data=pd.read_csv(sys.argv[1],usecols=['score','date','late'])
assert data.score.between(0,1).all() and data.late.isin([0,1]).all()
june=data.date.str.startswith('2018-06')
assert len(data)==18603 and june.any()
z=np.log(data.score.clip(1e-8,1-1e-8)/(1-data.score.clip(1e-8,1-1e-8))).to_numpy().reshape(-1,1)
model=LogisticRegression(C=1e5,max_iter=400,tol=1e-10).fit(z[june],data.late[june])
data['scaled']=model.predict_proba(z)[:,1]
assert model.coef_[0,0]>0
bins=np.unique(np.quantile(data.score[june],np.arange(.1,1,.1)))
def profile(s):
    counts=np.bincount(np.digitize(s,bins),minlength=len(bins)+1)+.5
    return counts/counts.sum()
ref=profile(data.score[june])
def report(d):
    dr=d.sort_values('score',ascending=False,kind='stable')
    y=dr.late
    dist=profile(dr.score)
    def summary(x):
        return dict(mean=x.mean(),brier=brier_score_loss(y,x),loss=log_loss(y,x))
    def bucket(g):
        return [len(g),g.late.mean(),g.score.mean(),g.scaled.mean()]
    def top(p):
        k=int(np.ceil(len(dr)*p/100))
        return [k,int(y.iloc[:k].sum())]
    return dict(n=len(y),late=int(y.sum()),rate=y.mean(),raw=summary(dr.score),adj=summary(dr.scaled),
        auc=roc_auc_score(y,dr.score),psi=sum((dist-ref)*np.log(dist/ref)),
        bands=[bucket(dr.iloc[indices]) for indices in np.array_split(np.arange(len(dr)),10)],
        capacity=[top(p) for p in range(1,51)])
a=data.date.str.startswith('2018-07')
b=data.date.str.startswith('2018-08')
assert (june|a|b).all()
print(json.dumps({'fit':[model.intercept_[0],model.coef_[0,0]],'June':report(data[june]),'July':report(data[a]),'August':report(data[b]),'July + August':report(data[~june])},allow_nan=False))
