"""Analyse locally held IAQ and energy spreadsheets, export aggregated profiles only.
python occupancy.py --iaq FILE.xlsx --energy FILE.xlsx --output profiles.json
python occupancy.py --example --output demo.json    # simulated pipeline check
"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.mixture import GaussianMixture
from sklearn.metrics import adjusted_rand_score
from threadpoolctl import threadpool_limits

def simulated():
    rng=np.random.default_rng(25)
    t=pd.date_range("2023-05-12", "2023-11-21", freq="15min", inclusive="left")
    v=((t.dayofweek<5)&(t.hour>=9)&(t.hour<18)).astype(float)*rng.uniform(.2,1,len(t))
    sample=lambda a,b:rng.normal(a,b,len(t))
    data=dict(co2=380+v*560+sample(0,23),temp=sample(27,1.4)-v*2,
              rh=sample(65,8)+v*7,computer=.004+v*.08,plug=v*.01,cooling=v*.8,light=v*.09)
    return pd.DataFrame(data,index=t).resample("h").mean()

def hourly(file,selected,names):
    source=pd.read_excel(file)
    time=pd.to_datetime(source.iloc[:,-1],dayfirst=True,format="mixed",errors="coerce")
    frame=source.iloc[:,selected].apply(pd.to_numeric,errors="coerce")
    frame.columns=names
    frame.index=time
    # Keep only exact quarter-hour ticks. Average repeated ticks before counting intervals.
    frame=frame[time.eq(time.dt.floor("15min")).values].groupby(level=0).mean()
    hours=frame.resample("h")
    return hours.mean().where(hours.count()==4).dropna()

def fit(frame,features,train):
    scale=StandardScaler().fit(frame.loc[train,features])
    X=scale.transform(frame[features])
    model=GaussianMixture(n_components=3,n_init=8,random_state=25,
                          covariance_type="full",max_iter=500).fit(X[train])
    assert model.converged_
    order=np.argsort(model.means_[:,0])
    posterior=model.predict_proba(X)[:,order]
    centers=scale.inverse_transform(model.means_[order]).round(2).tolist()
    return posterior,centers

def analyse(frame,example):
    frame=frame.sort_index()
    assert frame.index.is_unique and not frame.isna().any().any()
    train=frame.index < "2023-09-01"
    assert 500<sum(train)<len(frame)-500
    with threadpool_limits(limits=1):
        base,a=fit(frame,["co2","temp","rh"],train)
        reduced,b=fit(frame,["co2","temp"],train)
    diff=(base.argmax(axis=1)!=reduced.argmax(axis=1))
    frame=frame.copy()
    frame["withRH"]=base[:,2]*100
    frame["withoutRH"]=reduced[:,2]*100
    frame["disagree"]=diff*100
    frame["metered"]=frame[["computer","plug","cooling","light"]].sum(axis=1)
    out=dict(simulated=example,n=len(frame),fit=int(sum(train)),test=int(sum(~train)),
             centers=a,centersReduced=b,disagree=round(100*float(diff[~train].mean()),1),
             ari=round(adjusted_rand_score(base[~train].argmax(1),reduced[~train].argmax(1)),3),
             start=str(frame.index.min().date()),end=str(frame.index.max().date()),groups={})
    for key,mask in [("Weekdays",frame.index.dayofweek<5),("Weekends",frame.index.dayofweek>=5)]:
        g=frame[mask].groupby(frame[mask].index.hour)
        assert len(g)==24 and g.size().min()>=10
        vals=g.mean().round(5)
        vals["n"]=g.size()
        out["groups"][key]=vals.to_dict("list")
    for k,v in out["groups"].items():
        print(k, "hour, high-state %, without RH %, AC W, total W")
        for t in range(24):
            print(t,round(v["withRH"][t],1),round(v["withoutRH"][t],1),round(v["cooling"][t]*1000,1),round(v["metered"][t]*1000,1))
    print({k:v for k,v in out.items() if k!="groups"})
    return out

if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--iaq",type=Path)
    arg.add_argument("--energy",type=Path)
    arg.add_argument("--output",type=Path,required=True)
    arg.add_argument("--example",action="store_true")
    args=arg.parse_args()
    if args.example: data=simulated()
    else:
        if not args.iaq or not args.energy:arg.error("Supply both input files or --example")
        air=hourly(args.iaq,[0,1,3],["co2","temp","rh"])
        power=hourly(args.energy,[0,1,2,3],["computer","plug","cooling","light"])
        data=air.join(power,how="inner")
    args.output.write_text(json.dumps(analyse(data,args.example),allow_nan=False,indent=2)+"\n")
