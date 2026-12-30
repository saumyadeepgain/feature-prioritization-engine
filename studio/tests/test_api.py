from fastapi.testclient import TestClient
from api import app,BASE
import unittest,json
c=TestClient(app)
data=json.loads((BASE/'reports/cases.json').read_text())
def params(d):
    return {k:d[k] for k in ('origin','destination','days','merchants','amount','freight','weekday','items')}|{'multi_state':(d['origin']==d['destination'] and not d['local'])}
class TestService(unittest.TestCase):
    def test_case(self):
        for d in data:
            r=c.post('/score',json=params(d))
            self.assertEqual(r.status_code,200)
            self.assertAlmostEqual(r.json()['ranking_score'],d['score'],places=10)
    def test_bad(self):
        for k,v in [('destination','XX'),('days',0),('amount',-1),('late',1),('merchants',999)]:
            self.assertEqual(c.post('/score',json=params(data[0])|{k:v}).status_code,422)
    def test_rank(self):
        self.assertEqual(c.post('/rank',json=[]).status_code,422)
        a=c.post('/rank',json=[params(x) for x in data[::-1]]).json()
        self.assertEqual(a[0]['index'],len(data)-1)
    def test_http(self):
        self.assertEqual(c.get('/health').json()['status'],'ok')
        self.assertEqual(c.get('/monitor').json()['scores']['logistic']['hits'],134)
        self.assertIn('Project studio',c.get('/').text)
