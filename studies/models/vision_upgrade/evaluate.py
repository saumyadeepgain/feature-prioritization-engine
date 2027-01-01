"""Independent transfer test. Run after fit_spectrum.py from the feature directory."""
import numpy as np, json, sys
from pathlib import Path
from sklearn.metrics import accuracy_score, roc_auc_score, confusion_matrix
from spectrum import decode,features,pq
d=np.load('vision-spectrum.npz')
def score(x,y):
 z=((x-d['mean'])/d['scale'])@d['weight']+d['bias']
 return dict(n=len(y),accuracy=accuracy_score(y,z>=0),auc=roc_auc_score(y,z),matrix=confusion_matrix(y,z>=0).tolist())
t=np.load('spectrum-test.npz')
seen=set(np.load('spectrum-learn.npz')['keys'])
assert not seen.intersection(t['keys'])
seen.update(t['keys'])
r={'validation':json.load(open('validation.json')),'test':score(t['x'],t['y'])}
X=[]; Y=[]
for label,f in enumerate(['wiki','text2img']):
 for batch in pq.ParquetFile(f+'.parquet').iter_batches(32):
  for row in batch.to_pylist():
   im,k=decode(row['image'])
   if k in seen: continue
   seen.add(k); X.append(features(im)); Y.append(label)
   if len(Y)==(label+1)*512: break
  if len(Y)==(label+1)*512:break
 assert len(Y)==(label+1)*512
r['transfer']=score(np.stack(X),Y)
print(r)
Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+'\n')
