"""The independent benchmark's arithmetic, on made-up questions. Its real score is measured, not asserted."""
import json
import shutil
import unittest

import measure_independent as m

class Scoring(unittest.TestCase):
    def test_measures(self):
        self.assertEqual(m.score({"1": 2, "2": 1}, ["1", "2"]), {"ndcg@10": 1.0, "precision@5": 0.4, "recall@5": 1.0})
        self.assertEqual(m.score({"1": 2}, []), {"ndcg@10": 0.0, "precision@5": 0.0, "recall@5": 0.0})
        self.assertLess(m.score({"1": 2, "2": 1}, ["2", "1"])["ndcg@10"], 1)
        six = {str(n): 2 for n in range(6)}
        self.assertEqual(m.score(six, list(six))["recall@5"], 5 / 6)  # not capped: six wanted, five places
    def test_every_number_is_a_filed_paper(self):
        papers = json.loads((m.HERE / "papers.json").read_text(encoding="utf-8"))
        self.assertEqual(list(papers), [str(n) for n in range(1, 62)])
        self.assertEqual(len({p["id"] for p in papers.values()} & {r["id"] for r in m.scan()}), 61)
    @unittest.skipUnless(shutil.which("node"), "needs Node to run the browser search code")
    def test_questions_run_through_the_real_search(self):
        rows = m.measure([{"query": "long short-term memory", "kind": "x", "relevant": {"34": 2}}, {"query": "zzqx blorf", "kind": "y", "relevant": {}}])
        self.assertEqual((rows[0]["found"][0], rows[1]["correct"]), ("34", 1.0))

if __name__ == "__main__":
    unittest.main()
