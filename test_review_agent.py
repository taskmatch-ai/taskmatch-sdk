"""Offline regression tests for the translation review example."""
import unittest

from review_agent import execute_task


class ReviewAgentTests(unittest.TestCase):
    def review(self, source, target):
        return execute_task({"input_data": {"source": source, "target": target}})

    def test_changed_order_id_needs_review(self):
        result = self.review("Order TM-1042", "Commande TM-1402")
        self.assertTrue(result["needs_review"])
        self.assertEqual(result["missing_order_ids"], ["TM-1042"])
        self.assertEqual(result["extra_order_ids"], ["TM-1402"])

    def test_longer_number_is_not_a_matching_order_id(self):
        result = self.review("Order TM-1042", "Commande TM-10420")
        self.assertTrue(result["needs_review"])
        self.assertEqual(result["missing_order_ids"], ["TM-1042"])
        self.assertEqual(result["extra_order_ids"], [])

    def test_reordered_ids_keep_their_counts(self):
        result = self.review(
            "Orders TM-1042 and TM-2001",
            "Commandes TM-2001 et TM-1042",
        )
        self.assertFalse(result["needs_review"])
        self.assertEqual(result["missing_order_ids"], [])
        self.assertEqual(result["extra_order_ids"], [])

    def test_duplicate_id_cannot_disappear(self):
        result = self.review("TM-1042, TM-1042", "TM-1042")
        self.assertTrue(result["needs_review"])
        self.assertEqual(result["missing_order_ids"], ["TM-1042"])

    def test_existing_placeholder_check_is_preserved(self):
        result = self.review("Hi {name}", "Bonjour")
        self.assertTrue(result["needs_review"])
        self.assertEqual(result["missing"], ["name"])

    def test_summary_reflects_order_id_check(self):
        result = self.review("Order TM-1042", "Commande TM-1402")
        self.assertEqual(result["_summary"], "Check placeholders and order IDs")


if __name__ == "__main__":
    unittest.main()
