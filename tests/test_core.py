import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evaluator
import rag


class ChunkTests(unittest.TestCase):
    def test_ids_are_unique_and_stable(self):
        first = [c["id"] for c in rag.load_chunks()]
        second = [c["id"] for c in rag.load_chunks()]
        self.assertEqual(first, second)
        self.assertEqual(len(first), len(set(first)))

    def test_every_chunk_has_source(self):
        for chunk in rag.load_chunks():
            self.assertRegex(chunk["id"], r"^[a-z-]+::\d+$")
            self.assertEqual(chunk["id"].split("::")[0], chunk["source"])


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.index = rag.BM25(rag.load_chunks())

    def test_bcnf_query_finds_bcnf_chunk(self):
        ids = [c["id"] for c in self.index.search("bcnf superkey determinant")]
        self.assertIn("normalization::3", ids)

    def test_join_query_finds_join_chunk(self):
        ids = [c["id"] for c in self.index.search("left join unmatched null")]
        self.assertIn("sql-joins::1", ids)

    def test_unknown_query_returns_nothing(self):
        self.assertEqual(self.index.search("quantum chromodynamics"), [])


class PromptTests(unittest.TestCase):
    def test_prompt_carries_chunk_ids(self):
        chunks = rag.load_chunks()[:2]
        prompt = rag.build_prompt("what is an index", chunks)
        for chunk in chunks:
            self.assertIn(f"[{chunk['id']}]", prompt)


class MetricTests(unittest.TestCase):
    def test_hit_rate_at_k(self):
        self.assertEqual(evaluator.hit_rate_at_k(["a", "b", "c"], ["c"], k=3), 1)
        self.assertEqual(evaluator.hit_rate_at_k(["a", "b", "c"], ["c"], k=2), 0)

    def test_reciprocal_rank(self):
        self.assertEqual(evaluator.reciprocal_rank(["a", "b"], ["b"]), 0.5)
        self.assertEqual(evaluator.reciprocal_rank(["a"], ["z"]), 0.0)

    def test_refusal_detection(self):
        self.assertTrue(evaluator.detect_refusal("I don't know based on the provided notes."))
        self.assertFalse(evaluator.detect_refusal("A clustered index orders the rows."))

    def test_summary_skips_none(self):
        rows = [
            {"hit_rate_at_k": 1, "mrr": 1.0, "groundedness": 0.9, "correctness": None,
             "refusal": 0, "cost": 0.0, "delay_seconds": 1.0},
            {"hit_rate_at_k": 0, "mrr": 0.0, "groundedness": 0.7, "correctness": None,
             "refusal": 1, "cost": 0.0, "delay_seconds": 2.0},
        ]
        summary = evaluator.calculate_summary(rows)
        self.assertEqual(summary["Hit Rate at K"], 0.5)
        self.assertAlmostEqual(summary["Groundedness"], 0.8)
        self.assertIsNone(summary["Correctness"])
        self.assertEqual(summary["Total Questions"], 2)


if __name__ == "__main__":
    unittest.main()