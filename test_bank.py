"""Chalane ke liye:  python -m unittest -v"""
import os
import tempfile
import unittest

import bank
from bank import Bank, BankError


class BankTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        bank.DB_PATH = self.path
        bank.init_db()
        self.acc = Bank.create_account("Shubham", "2006-05-10", "9990001111", "1234", 40000)

    def tearDown(self):
        os.remove(self.path)

    def test_deposit_and_withdraw(self):
        self.acc.deposit(500)
        self.acc.withdraw(1500)
        self.assertEqual(Bank.get("9990001111").balance, 39000)

    def test_cannot_overdraw(self):
        with self.assertRaises(BankError):
            self.acc.withdraw(50000)
        self.assertEqual(Bank.get("9990001111").balance, 40000)

    def test_invalid_amounts(self):
        for bad in (0, -5, "abc", 10**7):
            with self.assertRaises(BankError):
                self.acc.deposit(bad)

    def test_duplicate_mobile_blocked(self):
        with self.assertRaises(BankError):
            Bank.create_account("Other", "2000-01-01", "9990001111", "4321", 0)

    def test_pin_is_hashed(self):
        with bank.get_connection() as conn:
            stored = conn.execute("SELECT pin_hash FROM accounts").fetchone()[0]
        self.assertNotIn("1234", stored)

    def test_lock_after_three_wrong_pins(self):
        for _ in range(3):
            with self.assertRaises(BankError):
                Bank.login("9990001111", "0000")
        with self.assertRaises(BankError) as ctx:
            Bank.login("9990001111", "1234")  # sahi PIN bhi ab nahi chalega
        self.assertIn("locked", str(ctx.exception))

    def test_history_records_transactions(self):
        self.acc.deposit(100)
        kinds = [t["type"] for t in self.acc.history()]
        self.assertEqual(kinds, ["Deposit", "Opening deposit"])


if __name__ == "__main__":
    unittest.main()
