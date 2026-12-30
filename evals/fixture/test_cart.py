import unittest

from cart import apply_discount, average_price


class CartTest(unittest.TestCase):
    def test_average_price(self):
        self.assertEqual(average_price([2, 4]), 3)

    def test_apply_discount(self):
        self.assertEqual(apply_discount(200, 10), 180)


if __name__ == "__main__":
    unittest.main()
