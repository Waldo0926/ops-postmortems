# nftables 出站规则误杀内核 NDP，IPv6 反复断流

**日期：** 2026-12-15
**位置：** 实习公司的办公室 Ubuntu 服务器（单机，RTX 4000 Ada，用 Docker 跑公司内部服务）
**影响：** 主网卡的 IPv6 每隔几十秒断一次，IPv4 和 Docker 不受影响
**English:** [2026-12-15-ipv6-ndp-dropped-by-nftables.md](2026-12-15-ipv6-ndp-dropped-by-nftables.md)

## 背景

服务器上跑着一个代理程序 sing-box。几周前我写了一张 nftables 表，让这个进程只能访问公网，不能访问本机、局域网、Docker 网段和公司自己的公网地址，就算代理被滥用也碰不到内网

出站链大概是这样（地址已换成占位符）：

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

第一条的本意是"不是代理的流量都放行"，只有代理的流量才会走到后面的 reject

## 现象

给主网卡开 IPv6 以后，通一小会儿就断，然后又恢复，一直这样循环

## 排查过程

1. 在网卡上 `tcpdump`，能看到路由器一直发 Neighbor Solicitation 过来，但服务器从来没有回 Neighbor Advertisement
2. `nstat` 一看就清楚了：`Icmp6InNeighborSolicits` 是 712，`Icmp6OutNeighborAdvertisements` 是 0，内核想回，但回复出不去
3. 出站路径上能拒绝这些包的，只有我写的这张表

## 根因

`meta skuid` 只有在包属于某个用户的 socket 时才有值。NA 是内核自己发的，背后没有用户 socket。对这种包，`meta skuid != "sing-box"` 不会匹配（没有 UID 可以比较），所以跳过了 accept，一路落到 IPv6 的 reject 集合里，而集合里有 `fe80::/10`。路由器的链路本地地址正好在 `fe80::/10` 里，所以发给路由器的 NA 全被拒了

路由器那边就一直丢掉服务器的链路层地址，表现出来就是 IPv6 时通时断，而不是完全不通

也就是说，我以为这条规则的意思是"不是代理"，实际意思是"属于代理以外某个用户的 socket"，内核发的包两边都不算

## 修复

先给旧配置拍了快照，然后用一个脚本做了这些事：

* 把防护改成正向匹配：`meta skuid "sing-box" jump sing_box_out`，只有代理发的包才进防护链，别的完全不碰
* 写死的公司公网 IPv4 和 IPv6 前缀换成两个动态集合，由一个同步脚本在代理启动、NetworkManager 网卡变化，以及原有 DDNS 定时器每 2 分钟的时候重新填。之前写死的 IPv4 已经因为运营商换 IP 失效过一次
* 单独加了一条 IPv6 入站防火墙，放行 `ipv6-icmp`，保证 NDP 和 RA 一定能进来
* NetworkManager 设为 `ipv6.method ignore`，用 sysctl 文件交给内核做 SLAAC
* 代理的 DNS 和路由策略改成 `prefer_ipv4`，两个协议栈都能用

## 验证

* 脚本里 16 项检查全部通过
* 跑了大约 3 分钟后，`ping6` 公共 DNS 丢包 0%，平均 4.18 ms；`curl -6` 访问公网网站返回 HTTP 200，用时 88 ms
* `Icmp6OutNeighborAdvertisements` 从 0 涨到 5，内核又能正常回复了
* 重启代理没有 IPv6 报错，IPv4 路由和所有 Docker 容器都没变化

## 收获

* 对可能为空的字段用 `!=` 要小心，在 nftables 里 `skuid` 不存在时表达式是假，不是真。正向匹配再跳到单独的链，更容易想清楚
* 看 `nstat` 计数器比反复读规则快得多，In 和 Out 放在一起一眼就知道包卡在哪
* 家用或办公宽带上，防火墙规则里写死公网地址迟早会出问题，应该交给本来就在更新 DDNS 的那个任务去填
