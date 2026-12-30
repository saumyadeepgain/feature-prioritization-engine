"""Build the shareable queue from aggregate cumulative counts, without order rows."""
import csv
import json
import math
from pathlib import Path

with Path('reports/holdout.csv').open(encoding='utf-8') as f:
    rows = sorted(csv.DictReader(f), key=lambda x: -float(x['score']))
points = []
hits = last = 0
for percent in range(1,101):
    size = math.ceil(len(rows)*percent/100)
    hits += sum(int(row['late']) for row in rows[last:size])
    points.append(dict(p=percent, length=size, hits=hits, score=float(rows[size-1]['score'])))
    last = size
Path('reports/queue.json').write_text(json.dumps(points, indent=2)+'\n', encoding='utf-8')
