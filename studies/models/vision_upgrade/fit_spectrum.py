"""Select regularization by validation log loss and freeze a linear model."""
from pathlib import Path
import json
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import log_loss,accuracy_score

def fit():
    d=np.load('spectrum-learn.npz')
    x,y=d['x'],d['y']
    assert len(set(d['keys']))==len(x)==4608
    rng=np.random.default_rng(42)
    splits=[]
    for s in (0,2304):
        for label in (0,1):
            pool=s+np.where(y[s:s+2304]==label)[0]
            assert len(pool)==1152
            splits.append(rng.permutation(pool))
    tr=np.stack(splits)[:,:1024].ravel()
    va=np.stack(splits)[:,1024:].ravel()
    scaler=StandardScaler().fit(x[tr])
    z=scaler.transform(x.astype('float64'))
    best=float('inf')
    history=[]
    for C in [0.001,0.01,0.1,1.0]:
        model=LogisticRegression(C=C,max_iter=2500,tol=1e-5).fit(z[tr],y[tr])
        val=model.predict_proba(z[va])[:,1]
        loss=log_loss(y[va],val)
        history.append([C,loss,accuracy_score(y[va],val>=0.5)])
        print(history[-1],flush=True)
        if loss<best:
            best=loss
            np.savez("vision-spectrum.npz",scale=scaler.scale_,mean=scaler.mean_,
                    weight=model.coef_[0],bias=model.intercept_[0],C=C)
    Path("validation.json").write_text(json.dumps(history))

if __name__=='__main__':
    fit()
