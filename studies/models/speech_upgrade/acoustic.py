"""Independent compact spectral baseline. All windows stay with their recording."""
import numpy as np, json, sys,io,hashlib
from pathlib import Path
from scipy.fft import dct,rfft
from scipy.signal import resample_poly
import pyarrow.parquet as pq
import soundfile as sf
import re,random
from sklearn.metrics import confusion_matrix,accuracy_score,f1_score
from sklearn.linear_model import RidgeClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
SEED=42
COHORTS={"six":["English","Spanish","Arabic","Mandarin","French","Korean"],"pilot":["Hindi","Bengali"]}
def split(files):
    names = []
    for path in files:
        field = pq.ParquetFile(path).read(columns=["audio.path"], use_threads=False)[
            "audio"
        ]
        names += field.combine_chunks().field("path").to_pylist()
    assert len(names) == len(set(names)) == 2138
    records = {}
    for study, labels in COHORTS.items():
        rng = random.Random(SEED)
        for label, tag in enumerate(labels):
            group = sorted(
                n for n in names if re.fullmatch(tag.lower() + r"\d+\.mp3", n)
            )
            rng.shuffle(group)
            if study == "six":
                assert len(group) >= 52
                group = group[:52]
                n_test, n_val = 12, 8
            else:
                assert len(group) == [18, 17][label]
                n_test, n_val = 4, 3
            for pos, name in enumerate(group):
                part = (
                    "test"
                    if pos < n_test
                    else "validation"
                    if pos < n_test + n_val
                    else "train"
                )
                assert name not in records
                records[name] = (study, label, part, pos)
    return records



def describe(audio,rate):
 wave=resample_poly(audio.mean(1),8000,rate)
 frames=np.lib.stride_tricks.sliding_window_view(wave,200)[::120]
 energy=frames.std(1)
 x=frames[energy>max(1e-6,.1*np.percentile(energy,90))]
 x=np.diff(x,axis=1)
 spec=np.abs(rfft(x*np.hanning(x.shape[-1]),n=256,axis=1))**2
 bands=np.array_split(spec[:,1:],32,axis=1)
 cep=dct(np.log(np.stack([b.mean(1) for b in bands],1)+1e-8),norm='ortho')[:,:20]
 delta=np.diff(cep,axis=0)
 return np.concatenate([cep.mean(0),cep.std(0),np.percentile(cep,[10,50,90],axis=0).ravel(),delta.std(0),np.abs(delta).mean(0)])
def run(folder,out):
 paths=[folder/f'archive{i}.parquet' for i in range(3)]
 lookup=split(paths);rows=[];seen=set()
 for p in paths:
  for b in pq.ParquetFile(p).iter_batches(32,columns=['audio'],use_threads=False):
   for row in b.column(0):
    name=row['path'].as_py()
    if name not in lookup:continue
    x,sr=sf.read(io.BytesIO(row['bytes'].as_py()),dtype='float32',always_2d=True)
    digest=hashlib.sha256(x.tobytes()).digest()
    assert digest not in seen
    seen.add(digest)
    rows.append((*lookup.pop(name),describe(x,sr)))
    if len(rows)%25==0:print(len(rows),flush=True)
 assert not lookup
 report={}
 for name,labels in COHORTS.items():
  def group(part):
   selected=sorted([(i,j,d) for n,i,p,j,d in rows if n==name and p==part])
   return np.stack([r[2] for r in selected]),np.array([r[0] for r in selected])
  X,y=group('train');V,v=group('validation');T,t=group('test')
  grid=[]
  for a in [1,10,100,1000]:
   clf=make_pipeline(StandardScaler(),RidgeClassifier(alpha=a)).fit(X,y)
   grid.append((clf.score(V,v),a,clf))
  val,alpha,model=max(grid,key=lambda r:r[:2])
  pred=model.predict(T)
  report[name]=dict(labels=labels,train=len(y),validation=len(v),test=len(t),alpha=alpha,val=val,
    accuracy=accuracy_score(t,pred),macro_f1=f1_score(t,pred,average='macro'),matrix=confusion_matrix(t,pred).tolist())
  scaler,reg=model.steps[0][1],model.steps[1][1]
  np.savez(name+'-acoustic.npz',mean=scaler.mean_,scale=scaler.scale_,weight=reg.coef_,bias=reg.intercept_,labels=labels)
 print(report)
 out.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
 run(Path(sys.argv[1]),Path(sys.argv[2]))
