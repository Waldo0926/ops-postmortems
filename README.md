# ops-postmortems

![sanitize check](https://github.com/Waldo0926/ops-postmortems/actions/workflows/sanitize.yml/badge.svg)
![license](https://img.shields.io/badge/license-CC%20BY%204.0-blue)

[中文](README.zh-CN.md)

Write ups of real incidents I debugged on Linux servers during my internship and on my own machines. Each one covers what broke, how I found the cause, what I changed, and how I checked the fix.

The full change logs stay private because they contain company and client details. What is here is picked from those logs and rewritten so it can be read by anyone.

## Incidents

| Date | Incident | Topics |
| --- | --- | --- |
| 2026-12-15 | [IPv6 kept dropping because my nftables egress rule also caught kernel NDP](postmortems/2026-12-15-ipv6-ndp-dropped-by-nftables.md) | nftables, IPv6 NDP, tcpdump, nstat |
| 2026-12-08 | [Every sensor at a school site went offline after a router reboot](postmortems/2026-12-08-site-sensors-offline-after-router-reboot.md) | DHCP, static IP, packet capture, ARP, reboot testing |
| 2026-12-08 | [Rolling back 7 of 11 AI upscaled product videos after checking frames 1:1](postmortems/2026-12-08-video-upscale-batch-rolled-back.md) | GPU batch jobs, quality checks, backups, SHA256 |

New write ups follow [TEMPLATE.md](TEMPLATE.md).

## How the logs are made public

1. **Pick, do not copy.** Only incidents worth reading go here. The private log is never pushed.
2. **Replace, do not blur.** Every address becomes a documentation placeholder:
   * IPv4: `10.10.0.0/24` for LANs, `203.0.113.0/24` and `198.51.100.0/24` for public addresses
   * IPv6: `2001:db8::/32`
   * domains: `example.com`
3. **Describe roles, not names.** "my internship company", "a school site", "mmWave sensors". No company, school, client, brand or staff names, no serial numbers, no rooms.
4. **Leave out open findings.** Security problems that are not fixed yet, or that could point at a specific site, stay out.
5. **Check before every push.** `scripts/check_sanitized.py` fails if a file still has a public IP, a global IPv6 address, a domain that is not on the allow list, or an email. It also reads `.sanitize-denylist`, a local file with the real company and site names. That file is in `.gitignore`, so the names never reach GitHub. The same check runs in GitHub Actions on every push.

```bash
python3 scripts/check_sanitized.py
```

## License

Text is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The script is MIT.
