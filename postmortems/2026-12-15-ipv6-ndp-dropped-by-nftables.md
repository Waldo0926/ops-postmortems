# IPv6 kept dropping because my nftables egress rule also caught kernel NDP

**Date:** 2026-12-15
**Where:** office Ubuntu server at my internship (single host, RTX 4000 Ada, runs the company's internal services in Docker)
**Impact:** IPv6 on the main NIC dropped every few tens of seconds. IPv4 and Docker were not affected.
**中文版:** [2026-12-15-ipv6-ndp-dropped-by-nftables.zh-CN.md](2026-12-15-ipv6-ndp-dropped-by-nftables.zh-CN.md)

## Background

The server runs a proxy daemon (sing-box). A few weeks earlier I wrote an nftables table so that this one process could only reach the public internet, not localhost, the LAN, Docker networks or the office's own public address. The idea was that if the proxy was ever misused it still could not be used to reach anything inside.

The output chain looked like this (addresses replaced with placeholders):

```
table inet proxy_guard {
    chain output {
        type filter hook output priority 0; policy accept;
        meta skuid != "sing-box" accept
        ct direction reply accept
        ip daddr { 127.0.0.53, 127.0.0.54 } meta l4proto { tcp, udp } th dport 53 accept
        ip daddr { 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, ..., 203.0.113.5 } reject
        ip6 daddr { ::1, fc00::/7, fe80::/10, 2001:db8:1200::/56 } reject
    }
}
```

The first rule was meant to say "anything that is not the proxy, let it go". Only proxy traffic should reach the reject rules.

## What I saw

When I turned IPv6 on for the main interface, it worked for a short while and then went unreachable again, over and over.

## How I found it

1. `tcpdump` on the interface showed the router sending Neighbor Solicitations to the server, but no Neighbor Advertisement ever went back.
2. `nstat` made it clear: `Icmp6InNeighborSolicits` was 712 and `Icmp6OutNeighborAdvertisements` was 0. The kernel was trying to answer and the answers were not leaving the box.
3. The only thing in the output path that could reject them was my guard table.

## Root cause

`meta skuid` only has a value when the packet belongs to a socket owned by a user. Neighbor Advertisements are sent by the kernel itself, with no user socket behind them. For those packets `meta skuid != "sing-box"` does not match (there is no UID to compare), so the accept rule is skipped and the packet falls through to the IPv6 reject set, which includes `fe80::/10`. The router's link local address is in `fe80::/10`, so every NA to the router was rejected.

The router then kept losing the server's link layer address, which is why IPv6 came and went instead of failing completely.

So the rule I thought meant "not the proxy" really meant "a socket owned by someone other than the proxy". Kernel generated packets are neither.

## Fix

I took a snapshot of the old config first, then ran one script that:

* Rewrote the guard as a positive match: `meta skuid "sing-box" jump sing_box_out`. Only packets owned by the proxy enter the guard chain, everything else is untouched.
* Replaced the hard coded office public address and IPv6 prefix with two dynamic sets. A small sync script refills them when the proxy starts, when NetworkManager changes the interface, and every 2 minutes from the existing DDNS timer. The hard coded IPv4 had already gone stale once when the ISP changed our address.
* Added a separate inbound IPv6 firewall that accepts `ipv6-icmp`, so NDP and RA are always allowed in.
* Set NetworkManager to `ipv6.method ignore` and let the kernel handle SLAAC through a sysctl file.
* Set the proxy's DNS and routing to `prefer_ipv4` so it can use both stacks.

## How I checked it

* 16 checks in the script all passed.
* After about 3 minutes, `ping6` to a public resolver had 0% loss (average 4.18 ms) and `curl -6` to a public site returned HTTP 200 in 88 ms.
* `Icmp6OutNeighborAdvertisements` went from 0 up to 5, so the kernel was answering again.
* Restarting the proxy gave no IPv6 errors, and IPv4 routing and all Docker containers were unchanged.

## What I took from it

* Be careful with `!=` on a field that can be missing. In nftables a missing `skuid` makes the expression false, not true. A positive match that jumps to its own chain is easier to reason about.
* The `nstat` counters found it much faster than reading rules again. In and Out counters side by side told me exactly where the packets stopped.
* On a home or office line, a public address written into a firewall rule will go stale sooner or later. It should be filled in by the same job that already updates DDNS.
