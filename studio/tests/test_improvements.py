"""Boundary tests for DeliveryIQ contract and batch ranking."""
import math
import unittest

from fastapi.testclient import TestClient

from api import app


class DeliveryContract(unittest.TestCase):
    client = TestClient(app)
    basket = dict(origin='SP', destination='SP', days=12, items=2, merchants=2,
                  amount=120, freight=16, weekday=1)

    def test_strict_types_and_locations(self):
        for changes in [{'days': True}, {'amount': False}, {'multi_state': 'false'},
                        {'multi_state': True, 'merchants': 1}]:
            with self.subTest(changes=changes):
                resp = self.client.post('/score', json=self.basket | changes)
                self.assertEqual(resp.status_code, 422)

    def test_contributions_and_rank(self):
        foreign = self.basket | {'multi_state': True}
        batch = [self.basket, foreign, self.basket]
        scores = []
        for basket in batch:
            result = self.client.post('/score', json=basket).json()
            logit = result['intercept'] + sum(result['log_odds_contributions'].values())
            self.assertAlmostEqual(result['ranking_score'], 1 / (1 + math.exp(-logit)))
            scores.append(result['ranking_score'])
        self.assertNotEqual(scores[0], scores[1])
        ranking = self.client.post('/rank', json=batch).json()
        self.assertEqual([r['index'] for r in ranking], sorted(range(3), key=lambda i: -scores[i]))
        self.assertEqual([r['score'] for r in ranking], sorted(scores, reverse=True))

    def test_maximum_batch(self):
        response = self.client.post('/rank', json=[self.basket] * 250)
        self.assertEqual([r['index'] for r in response.json()], list(range(250)))
        self.assertEqual(self.client.post('/rank', json=[self.basket] * 251).status_code, 422)
