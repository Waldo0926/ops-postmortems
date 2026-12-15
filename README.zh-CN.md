# ops-postmortems

![sanitize check](https://github.com/Waldo0926/ops-postmortems/actions/workflows/sanitize.yml/badge.svg)
![license](https://img.shields.io/badge/license-CC%20BY%204.0-blue)

[English](README.md)

我在实习和自己机器上排查过的真实 Linux 服务器故障复盘，每篇写清楚坏了什么、怎么找到原因、改了什么、怎么确认修好

完整变更日志含有公司和客户信息，所以保留在私有仓库，这里放的是从日志里挑出来、重新写过、谁都能看的版本

## 复盘列表

| 日期 | 事件 | 涉及 |
| --- | --- | --- |
| 2026-12-15 | [nftables 出站规则误杀内核 NDP，IPv6 反复断流](postmortems/2026-12-15-ipv6-ndp-dropped-by-nftables.zh-CN.md) | nftables、IPv6 NDP、tcpdump、nstat |
| 2026-12-08 | [路由器重启后学校现场所有传感器离线](postmortems/2026-12-08-site-sensors-offline-after-router-reboot.zh-CN.md) | DHCP、静态 IP、抓包、ARP、重启测试 |
| 2026-12-08 | [AI 超分的 11 条产品视频，1:1 逐帧核对后撤回 7 条](postmortems/2026-12-08-video-upscale-batch-rolled-back.zh-CN.md) | GPU 批处理、质量检查、备份、SHA256 |

新的复盘按 [TEMPLATE.md](TEMPLATE.md) 来写

## 日志怎么公开

1. **挑着写，不照搬**：只放值得读的事件，私有日志本身不上传
2. **替换，不打码**：所有地址都换成文档专用占位符
   * IPv4：局域网用 `10.10.0.0/24`，公网地址用 `203.0.113.0/24` 和 `198.51.100.0/24`
   * IPv6：`2001:db8::/32`
   * 域名：`example.com`
3. **写角色，不写名字**：用"实习公司""一所学校现场""毫米波传感器"这类说法，不写公司、学校、客户、品牌、员工名字，也不写设备序列号和房间
4. **没修好的不写**：还没修复的安全问题，或者能定位到具体现场的内容，不放进来
5. **每次推送前检查**：`scripts/check_sanitized.py` 会检查公网 IP、全局 IPv6 地址、不在白名单里的域名和邮箱，有就报错。它还会读本地的 `.sanitize-denylist`，里面写真实的公司和现场名字，这个文件在 `.gitignore` 里，不会上传到 GitHub。GitHub Actions 每次推送也会跑同样的检查

```bash
python3 scripts/check_sanitized.py
```

## 许可

文字用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，脚本用 MIT
