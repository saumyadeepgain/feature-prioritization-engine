"""Native 256-pixel frequency descriptors and pixel-level deduplication."""
import hashlib
import io
import json
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from scipy.fft import rfft2

WINDOW=np.outer(np.hanning(256),np.hanning(256)).astype('float32')


def features(im):
    gray=np.asarray(im.convert("L"),dtype=np.float32)
    centered=gray-gray.mean()
    power=np.log1p(np.abs(rfft2(centered*WINDOW,workers=1)))
    # Treat horizontal flips equally and pool into 4 x 4 frequency bands.
    folded=(power[1:129,1:]+power[-1:-129:-1,1:])/2
    tiles=folded.reshape(32,4,32,4)
    means=tiles.mean(axis=(1,3))
    # Axis and harmonic peaks can carry periodic patterns from upsampling.
    harmonics=np.arange(8,129,8)
    axis=np.stack([power[0,harmonics],power[harmonics,0],power[harmonics,harmonics]])
    peaks=tiles.max(axis=(1,3))-means
    return np.concatenate([means.ravel(),peaks.ravel(),axis.ravel()])


def decode(raw):
    with Image.open(io.BytesIO(raw)) as im:
        im=im.convert('RGB').resize((256,256), Image.Resampling.BILINEAR)
        return im,hashlib.sha256(im.tobytes()).hexdigest()


def sample(files,quota,seen):
    bank=[]
    labels=[]
    keys=[]
    skipped=0
    start=time.monotonic()
    for name in files:
        pf=pq.ParquetFile(name+'.parquet')
        schema=json.loads(pf.schema_arrow.metadata[b'huggingface'])['info']['features']
        assert schema['label']['names']==['real','fake']
        counts=[0,0]
        for batch in pf.iter_batches(batch_size=64,use_threads=False):
            for row in batch.to_pylist():
                label=row['label']
                if counts[label]==quota:
                    continue
                im,key=decode(row['image']['bytes'])
                if key in seen:
                    skipped+=1
                    continue
                seen.add(key)
                keys.append(key)
                counts[label]+=1
                labels.append(label)
                bank.append(features(im))
                if len(bank)%512==0:
                    print(name,len(bank),skipped,round(time.monotonic()-start,2),flush=True)
            if counts==[quota]*2:
                break
        assert counts==[quota]*2
    return dict(x=np.stack(bank),y=np.array(labels),keys=np.array(keys),skipped=skipped)


if __name__=='__main__':
    seen=set()
    for files,n,name in [(['faceC','faceD'],1152,'learn'),(['faceA','faceB'],256,'test')]:
        path=Path('spectrum-'+name+'.npz')
        if path.exists():
            raise FileExistsError(path)
        np.savez(path,**sample(files,n,seen))
