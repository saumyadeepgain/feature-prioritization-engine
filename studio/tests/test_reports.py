import csv,json,unittest
from pathlib import Path
REPORTS = Path(__file__).resolve().parents[1] / 'reports'
def load(k):
    return json.loads((REPORTS / (k + '.json')).read_text(encoding="utf-8"))

class Evidence(unittest.TestCase):
    def test_delivery(self):
        summary = load('delivery')
        queue = load('queue')
        self.assertEqual(len(queue), 100)
        self.assertEqual((queue[9]['length'], queue[9]['hits']), (1861, 134))
        self.assertEqual((queue[-1]['length'], queue[-1]['hits']), (18603, 672))
        self.assertEqual(sum(month['n'] for month in summary['months'].values()), 18603)
        self.assertEqual(summary['scores']['logistic']['hits'], queue[9]['hits'])
        for prev, curr in zip(queue, queue[1:]):
            self.assertGreater(curr['length'], prev['length'])
            self.assertGreaterEqual(curr['hits'], prev['hits'])
            self.assertLessEqual(curr['score'], prev['score'])
        if not (REPORTS / 'holdout.csv').exists():
            return
        with (REPORTS / 'holdout.csv').open() as f:
            rows=sorted(csv.DictReader(f),key=lambda r:-float(r['score']))
        self.assertEqual(len(rows),18603)
        self.assertTrue(all('2018-06-01'<=r['date']<'2018-09-01' for r in rows))
        self.assertEqual(sum(int(t['late']) for t in rows[:1861]),134)
        self.assertEqual(sum(int(t['late']) for t in rows),672)
        self.assertEqual(sum(d['n'] for d in load('delivery')['months'].values()),len(rows))
    def test_meter(self):
        report = load('energy')
        sites = report['sites']
        self.assertEqual(len(sites), 40)
        self.assertEqual(sum(site['n'] for site in sites), 64091)
        for model, metrics in report['metrics'].items():
            weighted = sum(s['n'] * s['metrics'][model]['mae'] for s in sites)
            self.assertAlmostEqual(weighted / report['n'], metrics['mae'], places=5)
        self.assertEqual(round(100 * (1 - report['metrics']['boost']['mae'] /
                                      report['metrics']['previous']['mae']), 1), 43.5)
        if not (REPORTS / 'energy_holdout.csv').exists():
            return
        with (REPORTS / 'energy_holdout.csv').open() as f:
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
