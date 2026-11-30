import unittest

from backend.app.expense_splits import allocate_shares, expense_balances, suggest_settlements


class ExpenseSplitTests(unittest.TestCase):
    def test_equal_split_rounding_is_independent_of_input_order(self):
        for members in (["c", "a", "b"], ["b", "c", "a"]):
            self.assertEqual(allocate_shares(100, members, "equal"), {"a": 34, "b": 33, "c": 33})

    def test_percentage_assigns_remainder_to_the_largest_fraction(self):
        weights = {"a": 3300, "b": 3300, "c": 3400}
        self.assertEqual(
            allocate_shares(5, list(weights), "percentage", weights), {"a": 2, "b": 1, "c": 2}
        )

    def test_custom_split_with_multiple_payers(self):
        shares = allocate_shares(100, ["a", "b", "c", "d"], "custom", {
            "a": 20, "b": 15, "c": 35, "d": 30,
        })
        balances = expense_balances(shares, {"a": 50, "b": 50})
        for payer, recipient, amount in suggest_settlements(balances):
            self.assertGreater(amount, 0)
            self.assertLess(balances[payer], 0)
            self.assertGreater(balances[recipient], 0)
            balances[payer] += amount
            balances[recipient] -= amount
        self.assertEqual(balances, dict.fromkeys(shares, 0))

    def test_rejects_invalid_shares(self):
        for mode, values in (
            ("percentage", {"a": 5000, "b": 4000}),
            ("custom", {"a": 110, "b": -10}),
            ("custom", {"a": 100}),
            ("custom", {"a": 50.0, "b": 50}),
        ):
            with self.subTest(mode=mode, values=values), self.assertRaises(ValueError):
                allocate_shares(100, ["a", "b"], mode, values)

    def test_rejects_duplicate_participants_and_unknown_payers(self):
        with self.assertRaises(ValueError):
            allocate_shares(10, ["a", "a"], "equal")
        with self.assertRaises(ValueError):
            expense_balances({"a": 5, "b": 5}, {"c": 10})

    def test_rejects_unbalanced_or_inexact_records(self):
        with self.assertRaises(ValueError):
            expense_balances({"a": 5, "b": 5}, {"a": 9})
        with self.assertRaises(ValueError):
            suggest_settlements({"a": 5, "b": -4})
        with self.assertRaises(ValueError):
            allocate_shares(True, ["a"], "equal")
