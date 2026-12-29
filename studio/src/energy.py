"""One hour ahead. Pooled GBM vs three persistence forecasts on common timestamps."""
from pathlib import Path
import sys, json
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
src=Path(sys.argv[1] if len(sys.argv)>1 else 'raw')/'energy40.csv'
meters=pd.read_csv(src,index_col=0,parse_dates=True)
assert meters.shape==(8760,40)
assert meters.index.equals(pd.date_range(meters.index[0],periods=8760,freq='h'))
split=meters.index[7008]
series=[]
for name,load in meters.items():
    scale=load[load.index<split].mean()
    df=pd.DataFrame(dict(actual=load,previous=load.shift(1),yesterday=load.shift(24),weekly=load.shift(168),
                         hour=load.index.hour,weekday=load.index.weekday,meter=name,scale=scale))
    series.append(df.dropna())
df=pd.concat(series)
x=df[['previous','yesterday','weekly','hour','weekday']].copy()
for col in x.columns[:3]:
    x[col]=x[col]/df.scale
fit=df.index<split
test=df[~fit].copy()
m=HistGradientBoostingRegressor(learning_rate=.075,max_iter=110,max_leaf_nodes=25,random_state=7,early_stopping=False)
m.fit(x[fit],(df.actual/df.scale)[fit])
test['boost']=m.predict(x[~fit])*test.scale
def scores(g):
    return {k:dict(mae=float((g[k]-g.actual).abs().mean()),rmse=float(np.sqrt(((g[k]-g.actual)**2).mean()))) for k in ('previous','yesterday','weekly','boost')}
summary=dict(meters=len(meters.columns),total=int(meters.count().sum()),train=int(fit.sum()),n=len(test),split=str(split),metrics=scores(test),sites=[])
for site,g in test.groupby('meter'):
    h=meters[site].iloc[:7008].quantile(.95)
    flag=g.boost>=h
    day=g.groupby(g.index.date)
    peak=g.actual>=h
    misses=g.assign(delta=g.actual-g.boost).nlargest(6,'delta')
    summary['sites'].append(dict(site=site,n=len(g),metrics=scores(g),threshold=h,hits=int((flag&peak).sum()),alerts=int(flag.sum()),peaks=int(peak.sum()),
       daily=[[str(i),*np.round(item[['actual','previous','yesterday','weekly','boost']].mean().values,4)] for i,item in day],
       misses=[[str(i)[:16],round(r.actual,3),round(r.boost,3)] for i,r in misses.iterrows()]))
test.to_csv('reports/energy_holdout.csv',float_format='%.6f')
print(str(summary)[:490])
Path('reports/energy.json').write_text(json.dumps(summary,allow_nan=False,separators=(',',':')))
# Demo import is real unbroken hourly history. Retain its timestamps.
for col in meters:
    good=meters[col].notna()
    runs=meters[col][good].groupby((~good).cumsum()[good])
    longest=max((s for _,s in runs),key=len)
    if len(longest)>=240:
        longest.iloc[:720].rename('kw').to_csv('examples/meter.csv',date_format='%Y-%m-%d %H:%M',index_label='timestamp')
        print('Demo meter:',col,len(longest.iloc[:720]))
        break
