from django.test import TestCase
from datetime import date, timedelta
from .scoring import calculate_scores, detect_cycle

class ScoringTests(TestCase):
    def test_overdue_has_high_score(self):
        t = {'id': 1, 'title': 'Old', 'due_date': date.today() - timedelta(days=5), 'importance': 5, 'estimated_hours': 2, 'dependencies': []}
        res = calculate_scores([t])['results'][0]
        self.assertTrue(res['score'] > 50)

    def test_quick_win_vs_long(self):
        t1 = {'id': 1, 'title': 'Quick', 'due_date': date.today() + timedelta(days=10), 'importance': 5, 'estimated_hours': 1, 'dependencies': []}
        t2 = {'id': 2, 'title': 'Long', 'due_date': date.today() + timedelta(days=10), 'importance': 5, 'estimated_hours': 10, 'dependencies': []}
        results = calculate_scores([t1, t2])['results']
        self.assertEqual(results[0]['id'], 1)

    def test_detect_cycle(self):
        a = {'id': 1, 'dependencies': [2]}
        b = {'id': 2, 'dependencies': [1]}
        c, nodes = detect_cycle([a, b])
        self.assertTrue(c)
        self.assertTrue(len(nodes) > 0)
