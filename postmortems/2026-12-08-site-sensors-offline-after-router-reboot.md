# Every sensor at a school site went offline after a router reboot

**Date:** 2026-12-08
**Where:** an on site Ubuntu server for a school monitoring system my internship company looks after. It collects data from mmWave sensors and environment monitors on the LAN and serves a dashboard through a tunnel.
**Impact:** all field devices showed offline. After the main fix, one sensor stayed offline and another kept talking to an old subnet.
**中文版:** [2026-12-08-site-sensors-offline-after-router-reboot.zh-CN.md](2026-12-08-site-sensors-offline-after-router-reboot.zh-CN.md)

Addresses below are placeholders. The server is `10.10.0.10`, the LAN is `10.10.0.0/24`.

## What happened

The school's router was restarted. After that the whole system showed every device offline.

## How I found it

**Problem 1: the server lost its own address.**
NetworkManager on the server tried DHCP three times in a row and got no lease, so the server sat without `10.10.0.10` for about 11 minutes. Every device is configured to send data to that address, so all of them went offline. Once the server got its address back, 3 sensors reconnected on their own within 1 to 11 seconds.

**Problem 2: one sensor still offline.**
The router could ping it, but the system still showed it offline. A packet capture on the server showed it never opened a connection at all. In the device's own config page the server address had an extra digit at the front. After fixing it and restarting the device, it came online.

**Problem 3: one device still using an old test subnet.**
The capture also showed a device with a static IP from an old test network, sending ARP for a gateway that no longer exists. I reconfigured it on site and cleared the `FAILED` ARP entries on the server. After that all 6 sensors were connected to the server.

## Fix

* Gave the server a static address and shrank the router's DHCP pool to `.120` to `.249`, so it stays away from the switch and the fixed devices. A router reboot can no longer take the server's address away.
* Right after the change, DNS on the server stopped working, because the static profile no longer got DNS from DHCP. I set fixed DNS servers with `nmcli` and turned off automatic DNS.
* Fixed a typo in the time zone mount in `docker-compose.yml` and rebuilt the containers.
* Turned on AC power recovery in the BIOS and masked the sleep, suspend, hibernate and hybrid sleep targets, so a power cut does not leave the box off or asleep.
* Fixed a webhook path typo that made the MQTT broker's online and offline callbacks return 404, and changed the alert email links from the old IP to the school's domain.

## How I checked it

I rebooted the server on purpose and checked that the address, DNS, time sync, every container, the tunnel, the sensors and the monitors all came back without anyone touching them.

## What I took from it

* A server that other devices point at by IP should not depend on DHCP. The other two problems were separate, and I only found them because I was already capturing packets.
* Devices that are configured by hand on a web page need to be checked one by one. A one digit typo looked exactly like a network fault until I captured packets.
* Testing the reboot path on purpose found the time zone typo and the BIOS setting. I would rather find those on a planned reboot than on the next power cut.
