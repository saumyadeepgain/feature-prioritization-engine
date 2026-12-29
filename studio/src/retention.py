"""Snapshot at a calendar cutoff, future 60 days as label. All purchase attempts."""
import pandas as pd
import numpy as np
from sklearn.metrics import average_precision_score,roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def run(db,write):
    d=pd.read_sql_query("""SELECT customer_unique_id AS uid,purchased, amount FROM
    (SELECT customer_id,order_purchase_timestamp purchased,order_id FROM orders)
    JOIN customers USING(customer_id)
    JOIN (SELECT order_id,SUM(price) amount FROM order_items GROUP BY order_id) USING(order_id)""",db)
    d.purchased=pd.to_datetime(d.purchased)
    def sample(as_of):
        start=pd.Timestamp(as_of)
        prev=d[d.purchased<start].groupby('uid').agg(last=('purchased','max'),first=('purchased','min'),spend=('amount','sum'),orders=('purchased','size'))
        prev['recency']=(start-prev['last']).dt.days
        prev['age']=(start-prev['first']).dt.days
        future=d[(d.purchased>=start)&(d.purchased<start+pd.Timedelta(days=60))]
        return prev,prev.index.isin(future.uid).astype(int)
    train,y=sample('2018-02-01')
    test,real=sample('2018-06-01')
    feats=lambda a:np.log1p(a[['recency','orders','spend','age']])
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)).fit(feats(train),y)
    p=model.predict_proba(feats(test))[:,1]
    test['seen']=real;test['prediction']=p
    test['group']=np.where(test.orders>=2,'Repeat','One order') + pd.Series(np.where(test.recency<90,' · recent',' · 90d+'),index=test.index)
    g=test.groupby('group').agg(customers=('seen','size'),repeat=('seen','sum'),rate=('seen','mean'),pred=('prediction','mean'),spend=('spend','mean')).reset_index()
    k=int(np.ceil(len(p)*.1))
    info=dict(train=len(train),test=len(test),rate=real.mean(),ap=average_precision_score(real,p),auc=roc_auc_score(real,p),
        baselineAP=average_precision_score(real,-test.recency),topRate=real[np.argsort(-p)[:k]].mean(),groups=g.to_dict('records'))
    print(info);write('retention',info)
