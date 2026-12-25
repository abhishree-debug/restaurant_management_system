import unittest
from unittest.mock import patch

# Prevent a real database connection during testing
with patch("mysql.connector.connect"):
    import app as restaurant_app


class TestRestaurantRoutes(unittest.TestCase):

    def setUp(self):
        restaurant_app.app.config['TESTING'] = True
        self.client = restaurant_app.app.test_client()

    def test_home_page(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_routes_exist(self):

        routes = [
            '/',
            '/menu',
            '/booking',
            '/tables',
            '/orders',
            '/kitchen',
            '/billing',
            '/admin',
            '/sales',
            '/analytics'
        ]

        registered_routes = [
            rule.rule
            for rule in restaurant_app.app.url_map.iter_rules()
        ]

        for route in routes:
            self.assertIn(route, registered_routes)


if __name__ == '__main__':
    unittest.main()