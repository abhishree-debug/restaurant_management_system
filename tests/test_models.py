import unittest
import sqlite3
import models


class TestModels(unittest.TestCase):

    def test_database_connection(self):
        db = models.get_db_connection()
        self.assertIsInstance(db, sqlite3.Connection)
        db.close()

    def test_get_customers(self):
        self.assertEqual(len(models.get_customers()), 10)

    def test_get_menu_items(self):
        self.assertEqual(len(models.get_menu_items()), 32)

    def test_get_bookings(self):
        self.assertEqual(len(models.get_bookings()), 10)

    def test_get_restaurant_tables(self):
        self.assertEqual(len(models.get_restaurant_tables()), 5)

    def test_get_orders(self):
        self.assertEqual(len(models.get_orders()), 3)

    def test_get_order_items(self):
        self.assertEqual(len(models.get_order_items()), 3)

    def test_get_bills(self):
        self.assertEqual(len(models.get_bills()), 1)

    def test_get_users(self):
        self.assertEqual(len(models.get_users()), 0)


if __name__ == '__main__':
    unittest.main()