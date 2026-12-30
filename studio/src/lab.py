"""Additional retrieval baselines over the user's 30 RAGBench queries and 89 documents."""
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
import sys,json
import numpy as np
D=Path(sys.argv[1] if len(sys.argv)>1 else 'raw')
docs=[];queries=[];results=[]
for domain in ['finance','biomedical','legal']:
    for i,row in enumerate(json.loads((D/(domain+'_10.json')).read_text())):
        ids=[]
        for s in row['documents']:
            ids.append(len(docs));docs.append(s)
        queries.append(row['question'])
        results.append(dict(domain=domain,id=domain+'-'+str(i+1),gold=ids))
def tf(analyzer,span):
    tfidf=TfidfVectorizer(analyzer=analyzer,ngram_range=span,sublinear_tf=True,stop_words='english' if analyzer=='word' else None)
    x=tfidf.fit_transform(docs)
    return (tfidf.transform(queries)@x.T).toarray()
def rrf(score):
    n=np.argsort(np.argsort(-score,axis=1,kind='stable'),axis=1)
    return (score>0)/(61+n)
words=tf('word',(1,2));char=tf('char_wb',(3,5))
for i,r in enumerate(results):
    for m,score in [('Words',words),('Characters',char),('Fusion',rrf(words)+rrf(char))]:
        r[m]=[int(z) for z in np.argsort(-score[i],kind='stable') if score[i,z]>0][:10]
for k in ['Words','Characters','Fusion']:
    print(k,np.mean([len(set(r[k][:5])&set(r['gold']))/len(r['gold']) for r in results]))
Path('reports/retrieval.json').write_text(json.dumps(dict(docs=len(docs),rows=results)))
