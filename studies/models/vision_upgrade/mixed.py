"""Fresh, disjoint per-source evaluation after the transfer failure. Exclude the first 512 external samples per class, then reserve 512 new ones per class."""
import sys,json
from pathlib import Path
from spectrum import decode,features,pq,np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,roc_auc_score,confusion_matrix
d=np.load("spectrum-learn.npz")
seen=set(d['keys'])|set(np.load("spectrum-test.npz")['keys'])
def bank(source,skip,quota):
 x=[];y=[];counts=[0,0]
 for batch in pq.ParquetFile(source+".parquet").iter_batches(32):
  for row in batch.to_pylist():
   label=row.get("label",int(source=="text2img"))
   if counts[label]>=skip+quota:continue
   raw=row["image"];im,k=decode(raw if isinstance(raw,bytes) else raw["bytes"])
   if k in seen:continue
   seen.add(k);counts[label]+=1
   if counts[label]>skip:x.append(features(im));y.append(label)
  if len(y)==quota*(2 if source.startswith('face') else 1):break
 print(source,counts,flush=True)
 assert len(y)==quota*(2 if source.startswith('face') else 1)
 return np.stack(x),np.array(y)
a,b=[bank(f,512,1536) for f in ['wiki','text2img']]
x=np.vstack([d['x'],a[0][:1024],b[0][:1024]])
y=np.concatenate([d['y'],a[1][:1024],b[1][:1024]])
sc=StandardScaler().fit(x);m=LogisticRegression(C=.001,max_iter=1500).fit(sc.transform(x),y)
np.savez("mixed.npz",scale=sc.scale_,mean=sc.mean_,weight=m.coef_[0],bias=m.intercept_[0])
def test(X,y):
 p=m.predict_proba(sc.transform(X))[:,1]
 return dict(n=len(y),accuracy=accuracy_score(y,p>=.5),auc=roc_auc_score(y,p),matrix=confusion_matrix(y,p>=.5).tolist())
r=dict(external=test(np.vstack([a[0][1024:],b[0][1024:]]),np.repeat([0,1],512)),original=None)
c,e=[bank(f,0,256) for f in ['faceA','faceB']]
r['original']=test(np.vstack([c[0],e[0]]),np.concatenate([c[1],e[1]]))
print(r)
Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+'\n')
