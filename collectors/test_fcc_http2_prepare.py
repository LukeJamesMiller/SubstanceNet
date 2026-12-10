import unittest

from fcc_http2_prepare import check_response


class ResponseTest(unittest.TestCase):
    headers = b'HTTP/1.1 200 Connection established\r\n\r\nHTTP/2 200\r\nContent-Type: text/csv\r\nContent-Encoding: gzip\r\nContent-Length: 10\r\n\r\n'

    def test_complete_encoded_csv(self):
        self.assertEqual(check_response('2 200', self.headers, 10, 20)[1], 'gzip')

    def test_protocol_fallback_or_partial_status_is_not_success(self):
        for result in ('1.1 200', '2 206', '2 429'):
            with self.subTest(result=result), self.assertRaises(ValueError):
                check_response(result, self.headers, 10, 20)

    def test_short_or_over_budget_response(self):
        for size, limit in ((9, 20), (10, 9), (0, 20)):
            with self.subTest(size=size, limit=limit), self.assertRaises(ValueError):
                check_response('2 200', self.headers, size, limit)
