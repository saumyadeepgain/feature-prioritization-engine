"""Reproducible educational example. All measures, weights, stages and records are synthetic.
Run python opensoft.py to rebuild the static chart payload. Requires numpy only.
"""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import json
import argparse
from pathlib import Path
import numpy as np

STAGES = ["Onboarding","Early career","Independent contributor","Senior contributor",
          "Team lead","Manager","Senior manager","Director"]
# Dimension, two illustrative 0–100 measures, relative importance for each composite.
RUBRIC = [
    ("Listening","Paraphrasing","Clarifying",5,2),
    ("Perspective","Seeking context","Checking assumptions",5,2),
    ("Awareness","Recognising cues","Naming feelings",4,3),
    ("Communication","Giving context","Inviting questions",4,2),
    ("Inclusion","Inviting input","Sharing credit",5,2),
    ("Collaboration","Offering help","Asking for help",4,3),
    ("Feedback","Seeking feedback","Following up",3,3),
    ("Adaptability","Replanning","Changing approach",2,5),
    ("Recovery","Taking breaks","Setting boundaries",1,5),
    ("Reflection","Reviewing setbacks","Applying lessons",2,4),
    ("Problem solving","Defining the issue","Testing options",2,4),
    ("Focus","Prioritising","Managing interruptions",1,4),
    ("Persistence","Retrying tasks","Tracking progress",2,5)]
rng = np.random.default_rng(202504)
n, months, lookback, hidden = 500, 20, 5, 10
stage = np.arange(n)%8
fixed = rng.normal(62,8,(n,1,1))+rng.normal(0,6,(n,1,26))
state = np.zeros((n,months,1))
for t in range(1,months):
    state[:,t] = .75*state[:,t-1]+rng.normal(0,3,(n,1))
values = (fixed + state + rng.normal(0,14,(n,months,26))).round().clip(0,100)
weights = np.repeat(np.array([r[-2:] for r in RUBRIC]),2,axis=0)
scores = values@(weights/weights.sum(axis=0))
assert scores.shape==(500,20,2) and np.allclose((weights/weights.sum(0)).sum(0),1)
assert np.all((scores>=0)&(scores<=100))
# Input window ends one month before its target. Same simulated panel, rolling origin.
def windows(start,end):
    X = np.concatenate([scores[:,t-lookback:t] for t in range(start-1,end)])
    Y = np.concatenate([scores[:,t,0] for t in range(start-1,end)])
    assert len(Y)==n*(end-start+1)
    return X,Y
train, valid, test = (windows(a,b) for a,b in [(6,14),(15,16),(17,20)])
mu, sd = train[0].mean((0,1)),train[0].std((0,1))
def normal(d):
    return (d[0]-mu)/sd,(d[1]-mu[0])/sd[0]
x,y=normal(train)
# Single-layer LSTM. Gate order input, forget, output, proposal.
H=hidden
par=[rng.normal(0,.25,(H+2,4*H)),np.zeros(4*H),rng.normal(0,.25,H),np.zeros(1)]
par[1][H:2*H]=1
def run(X,target=None):
    W,b,V,a=par
    h=c=np.zeros((len(X),H))
    cache=[]
    for d in X.transpose(1,0,2):
        z=np.concatenate([h,d],1)
        gates=z@W+b
        i,f,o=np.split(1/(1+np.exp(-gates[:,:3*H])),3,1)
        g=np.tanh(gates[:,3*H:])
        old=c
        c=f*old+i*g
        h=o*np.tanh(c)
        cache.append((z,i,f,o,g,c,old))
    pred=h@V+a
    if target is None:
        return pred
    dy=2*(pred-target)/len(pred)
    grad=[np.zeros_like(W),np.zeros_like(b),h.T@dy,np.array([dy.sum()])]
    dh=dy[:,None]*V
    dc=0
    for z,i,f,o,g,c,old in reversed(cache):
        tc=np.tanh(c)
        dc=dc+dh*o*(1-tc**2)
        d=np.concatenate([dc*g*i*(1-i),dc*old*f*(1-f),dh*tc*o*(1-o),dc*i*(1-g*g)],1)
        grad[0]+=z.T@d
        grad[1]+=d.sum(0)
        dh=(d@W.T)[:,:H]
        dc=dc*f
    return grad

def check_gradients():
    X,Y=x[:16],y[:16]
    grads=run(X,Y)
    for p,g in zip(par,grads):
        direction=rng.normal(size=p.shape)
        old=p.copy()
        def loss(step):
            p[:]=old+step*direction
            return np.mean((run(X)-Y)**2)
        num=(loss(1e-5)-loss(-1e-5))/2e-5
        p[:]=old
        assert np.allclose(num,(g*direction).sum(),atol=1e-7)
check_gradients()
def predict(X):
    return run((X-mu)/sd)*sd[0]+mu[0]
def mae(est,obs):
    return round(float(np.abs(est-obs).mean()),4)
# Adam, retain the epoch with best validation MAE. Hold out months 17–20.
m=[np.zeros_like(p) for p in par]
v=[np.zeros_like(p) for p in par]
step=0
best=float("inf")
for epoch in range(1,36):
    for idx in np.array_split(rng.permutation(len(x)),32):
        step+=1
        for j,g in enumerate(run(x[idx],y[idx])):
            m[j]=.9*m[j]+.1*g
            v[j]=.999*v[j]+.001*g*g
            par[j]-=.006*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-8)
    val=mae(predict(valid[0]),valid[1])
    if val<best:
        best=val
        saved=[p.copy() for p in par]
        chosen=epoch
par=saved
X,Y=test
pred=predict(X)
metrics=dict(epoch=chosen,validation=best,mae=mae(pred,Y),previous=mae(X[:,-1,0],Y),
             moving=mae(X[:,:,0].mean(1),Y),rmse=round(float(np.sqrt(((pred-Y)**2).mean())),4))
print(metrics)
def show(t):
    return t.round(2).tolist()
data=[]
for s,label in enumerate(STAGES):
    mask=stage==s
    others=mask.copy()
    others[s]=False
    data.append(dict(name=label,peers=int(others.sum()),actual=show(scores[s]),
                     peer=show(scores[others].mean(0)),forecast=show(pred.reshape(4,n)[:,s]),
                     last=show(values[s,-1]),error=mae(pred.reshape(4,n)[:,mask],Y.reshape(4,n)[:,mask])))
payload=dict(rubric=RUBRIC,stages=data,metrics=metrics)
parser=argparse.ArgumentParser(description='Write dashboard payload for the synthetic LSTM case.')
parser.add_argument('--out',type=Path,default=Path('forecasts.js'))
out=parser.parse_args().out
out.write_text('const forecastData='+json.dumps(payload,separators=(',',':'))+';\n')
