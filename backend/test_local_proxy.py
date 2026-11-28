import unittest
from local_proxy import add_authorization

class HeaderTests(unittest.TestCase):
    def test_adds_one_header(self):
        result = add_authorization(b'GET / HTTP/1.1\r\nHost: local\r\n\r\n', 'x'*40)
        self.assertEqual(result.count(b'Authorization:'), 1)
        self.assertTrue(result.endswith(b'\r\n\r\n'))

    def test_rejects_existing_authorization(self):
        with self.assertRaises(ValueError):
            add_authorization(b'GET / HTTP/1.1\r\nauthorization: old\r\n\r\n', 'x'*40)

    def test_rejects_incomplete_request(self):
        with self.assertRaises(ValueError):
            add_authorization(b'GET / HTTP/1.1\r\n', 'x'*40)

if __name__ == '__main__': unittest.main()
