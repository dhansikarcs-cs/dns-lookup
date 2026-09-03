import socket
import unittest
from resolver import resolve, reverse_lookup, dns_query_raw, parse_dns_response


class TestResolve(unittest.TestCase):
    def test_google_returns_ipv4(self):
        ips = resolve("google.com")
        ipv4s = [ip for fam, ip in ips if fam == "IPv4"]
        self.assertTrue(len(ipv4s) >= 1, "google.com should have at least one IPv4")

    def test_invalid_domain_raises(self):
        with self.assertRaises(socket.gaierror):
            resolve("thisdoesnotexist12345xyz.com")


class TestReverseLookup(unittest.TestCase):
    def test_google_dns(self):
        hostname = reverse_lookup("8.8.8.8")
        self.assertIsNotNone(hostname)
        self.assertIn("google", hostname.lower())

    def test_non_routable_returns_none(self):
        # 192.0.2.1 is TEST-NET, no reverse record exists
        hostname = reverse_lookup("192.0.2.1")
        self.assertIsNone(hostname)


class TestRawDNS(unittest.TestCase):
    def test_query_returns_response(self):
        response, elapsed = dns_query_raw("google.com", "8.8.8.8")
        self.assertIsInstance(response, bytes)
        self.assertGreater(len(response), 12)
        self.assertGreater(elapsed, 0)

    def test_parse_a_record(self):
        response, _ = dns_query_raw("google.com", "8.8.8.8")
        answers = parse_dns_response(response)
        ips = [ip for ip, _ in answers]
        self.assertTrue(len(ips) >= 1, "should parse at least one A record")
        for ip in ips:
            socket.inet_aton(ip)  # valid IPv4


if __name__ == "__main__":
    unittest.main()
