import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_sanitized  # noqa: E402


class TestCheckSanitized(unittest.TestCase):
    def test_catches_shortened_global_ipv6(self):
        for line, expected in [
            ("Gateway at 2400::1 failed", "global IPv6 2400::1"),
            ("Peer [2606::1]:443 unreachable", "global IPv6 2606::1"),
            ("Prefix 2400::/32 leaked", "global IPv6 2400::"),
            ("Trailing colon 2400::1: ok", "global IPv6 2400::1"),
            ("Full address 2400:cb00:2048:1:2:3:4:5:", "global IPv6 2400:cb00:2048:1:2:3:4:5"),
            ("Google DNS 2001:4860:4860::8888", "global IPv6 2001:4860:4860::8888"),
        ]:
            with self.subTest(line=line):
                problems = check_sanitized.check_line(line, [])
                self.assertIn(expected, problems)

    def test_allows_doc_dns_and_non_global_ipv6(self):
        for line in [
            "Documentation prefix 2001:db8::/32 and host 2001:db8::1",
            "Cloudflare DNS 2606:4700:4700::1111",
            "Loopback ::1 and unspecified ::",
            "Link-local fe80::1 and ULA fd00::1",
            "Timestamps 12:34:56 and MAC aa:bb:cc:dd:ee:ff",
        ]:
            with self.subTest(line=line):
                self.assertEqual(check_sanitized.check_line(line, []), [])

    def test_ipv4_domain_email_and_denylist(self):
        self.assertEqual(
            check_sanitized.check_line("Leaked 93.184.216.34", []),
            ["public IPv4 93.184.216.34"],
        )
        self.assertEqual(
            check_sanitized.check_line("Docs 203.0.113.10 LAN 10.10.0.5 DNS 1.1.1.1", []),
            [],
        )
        self.assertEqual(
            check_sanitized.check_line("Visit internal.corp.example.net", []),
            [],
        )
        self.assertEqual(
            check_sanitized.check_line("Leaked secret.internal.io", []),
            ["domain secret.internal.io"],
        )
        self.assertEqual(
            check_sanitized.check_line("Contact ops@example.com", []),
            ["email ops@example.com"],
        )
        self.assertEqual(
            check_sanitized.check_line("Mentions AcmeCorp router", ["acmecorp"]),
            ["word from local denylist"],
        )


if __name__ == "__main__":
    unittest.main()
