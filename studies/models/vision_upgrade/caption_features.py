"""Extend the original 128-pixel feature bank with unique Flickr8K images."""
from pathlib import Path
import hashlib
import io
import sys
import time

import pyarrow.parquet as pq
import torch
import torchvision.transforms as T
from PIL import Image

sys.path.insert(0, str(Path("multimodal-image-captioning-main").resolve()))
from src.model import ImageCaptioningModel

transform = T.Compose([
    T.Resize((128,128)),
    T.ToTensor(),
    T.Normalize([.485,.456,.406],[.229,.224,.225]),
])

def key(image):
    return hashlib.sha256(str(image.size).encode()+image.tobytes()).hexdigest()

def rows(name):
    for batch in pq.ParquetFile(name+'.parquet').iter_batches(batch_size=16,use_threads=False):
        for row in batch.to_pylist():
            with Image.open(io.BytesIO(row['image']['bytes'])) as raw:
                rgb=raw.convert('RGB')
                yield rgb,key(rgb),[row[f'caption_{i}'] for i in range(5)]

@torch.inference_mode()
def build(extra):
    torch.set_num_threads(1)
    torch.manual_seed(42)
    start=time.monotonic()
    print('preparing',extra,flush=True)
    x,y=torch.load('caption-cache.pt',weights_only=True)
    seen=set()
    for name,index,n in [('flickrA',0,384),('flickrB',384,96)]:
        for j,(_,digest,refs) in zip(range(n),rows(name)):
            assert refs==y[index+j] and digest not in seen
            seen.add(digest)
    assert len(seen)==480
    print('verified pilot',round(time.monotonic()-start,2),flush=True)
    encoder=ImageCaptioningModel(128,10,2,4).encoder.eval().to(memory_format=torch.channels_last)
    groups,features,images=[],[],[]
    for j,(rgb,digest,refs) in enumerate(rows('flickrA')):
        if j<384 or digest in seen:
            continue
        seen.add(digest)
        images.append(transform(rgb))
        groups.append(refs)
        if len(images)==16:
            features.append(encoder.backbone(torch.stack(images).to(memory_format=torch.channels_last)))
            images.clear()
            if len(groups)%64==0:
                print(len(groups),round(time.monotonic()-start,2),flush=True)
            if len(groups)%256==0:
                num=320+len(groups)
                torch.save((torch.cat([x[:320],*features,x[320:]]), y[:320]+groups+y[320:]),f'flickr-{num}.pt')
            if len(groups)==extra:
                return
    raise RuntimeError('Insufficient unique images')

if __name__=='__main__':
    build(int(sys.argv[1]))
