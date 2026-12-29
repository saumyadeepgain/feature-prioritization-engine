import csv,json,unittest
from pathlib import Path
def load(k):return json.loads(Path('reports/'+k+'.json').read_text())
class Evidence(unittest.TestCase):
    def test_delivery(self):
        with open('reports/holdout.csv') as f:
            rows=sorted(csv.DictReader(f),key=lambda r:-float(r['score']))
        self.assertEqual(len(rows),18603)
        self.assertTrue(all('2018-06-01'<=r['date']<'2018-09-01' for r in rows))
        self.assertEqual(sum(int(t['late']) for t in rows[:1861]),134)
        self.assertEqual(sum(int(t['late']) for t in rows),672)
        self.assertEqual(sum(d['n'] for d in load('delivery')['months'].values()),len(rows))
    def test_meter(self):
        with open('reports/energy_holdout.csv') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),64091)
        self.assertEqual(len(set(t['meter'] for t in rows)),40)
        scores=load('energy')['metrics']
        for k in ('previous','yesterday','weekly','boost'):
            mae=sum(abs(float(t[k])-float(t['actual'])) for t in rows)/len(rows)
            self.assertAlmostEqual(mae,scores[k]['mae'],places=5)
        self.assertEqual(round(100*(1-scores['boost']['mae']/scores['previous']['mae']),1),43.5)
    def test_buyers(self):
        r=load('retention')
        self.assertEqual(sum(g['customers'] for g in r['groups']),77194)
        self.assertEqual(sum(g['repeat'] for g in r['groups']),314)
    def test_retrieval(self):
        r=load('retrieval')['rows']
        for k in ['Words','Characters','Fusion']:
            self.assertTrue(all(len(set(a[k]))==len(a[k]) and len(a[k])<=10 for a in r))
        value=sum(len(set(a['Words'][:5])&set(a['gold']))/len(a['gold']) for a in r)/len(r)
        self.assertAlmostEqual(value,.7244444444)
