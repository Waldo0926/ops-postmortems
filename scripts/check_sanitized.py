#!/usr/bin/env python3
"""Fail if a Markdown file still holds something that looks like a real address.

Checks every tracked .md file for:
  * public IPv4 addresses outside the documentation ranges
  * global IPv6 addresses outside 2001:db8::/32
  * domain names that are not on the allow list
  * email addresses
  * any word from .sanitize-denylist (a local file that is never committed)

Usage: python3 scripts/check_sanitized.py [files...]
With no files it scans every .md file under the repo root.
"""

import ipaddress
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Addresses that are fine to publish: documentation ranges and well known public resolvers.
ALLOWED_V4 = [
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24",
    "1.1.1.1/32", "8.8.8.8/32",
]
ALLOWED_V6 = ["2001:db8::/32", "2606:4700:4700::1111/128"]

ALLOWED_DOMAINS = {
    "example.com", "example.net", "example.org",
    "github.com", "google.com", "kernel.org", "nftables.org",
    "huggingface.co", "docs.docker.com",
    "sxwen.com", "docs.sxwen.com",
    "shields.io", "img.shields.io", "creativecommons.org",
}
TLDS = "com|net|org|io|my|tech|co|cn|dev|app|edu"

V4_RE = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?:/\d{1,2})?(?![\d.])")
V6_RE = re.compile(
    r"(?<![0-9a-fA-F:])([0-9a-fA-F]{0,4}(?::[0-9a-fA-F]{0,4}){2,7}):?(?![0-9a-fA-F:])"
)
DOMAIN_RE = re.compile(rf"\b((?:[a-z0-9-]+\.)+(?:{TLDS}))\b", re.IGNORECASE)
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")


def in_any(addr, nets):
    return any(addr in ipaddress.ip_network(n) for n in nets)


def domain_ok(name):
    name = name.lower()
    return any(name == d or name.endswith("." + d) for d in ALLOWED_DOMAINS)


def load_denylist():
    path = ROOT / ".sanitize-denylist"
    if not path.exists():
        return []
    words = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            words.append(line.lower())
    return words


def check_line(line, denylist):
    problems = []
    for m in V4_RE.finditer(line):
        try:
            addr = ipaddress.IPv4Address(m.group(1))
        except ValueError:
            continue
        if addr.is_global and not in_any(addr, ALLOWED_V4):
            problems.append(f"public IPv4 {addr}")
    for m in V6_RE.finditer(line):
        raw = m.group(1)
        try:
            addr = ipaddress.IPv6Address(raw)
        except ValueError:
            if raw.endswith(":") and not raw.endswith("::"):
                try:
                    addr = ipaddress.IPv6Address(raw[:-1])
                except ValueError:
                    continue
            else:
                continue
        if addr.is_global and not in_any(addr, ALLOWED_V6):
            problems.append(f"global IPv6 {addr}")
    for m in DOMAIN_RE.finditer(line):
        if not domain_ok(m.group(1)):
            problems.append(f"domain {m.group(1)}")
    for m in EMAIL_RE.finditer(line):
        problems.append(f"email {m.group(0)}")
    low = line.lower()
    for word in denylist:
        if word in low:
            problems.append("word from local denylist")
    return problems


def main(argv):
    files = [Path(a) for a in argv] or sorted(ROOT.rglob("*.md"))
    denylist = load_denylist()
    failed = 0
    for path in files:
        if ".git" in path.parts:
            continue
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for problem in check_line(line, denylist):
                print(f"{path}:{no}: {problem}")
                failed += 1
    if failed:
        print(f"\n{failed} problem(s) found. Replace them with placeholders before pushing.")
        return 1
    print(f"OK, {len(files)} file(s) checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
