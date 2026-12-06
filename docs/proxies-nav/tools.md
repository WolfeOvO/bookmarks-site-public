---
title: 检测与测速
description: IP / 泄漏 / 解锁检测与测速 —— 验证出口与线路质量
tags:
  - "储物间"
  - "代理"
---

检测与测速 {#_1}
==========================

*IP / 泄漏 / 解锁检测与测速 —— 验证出口与线路质量 · 33 站*

***

!!! tip "如何看检测结果"
    归属地、住宅 / 机房与代理标记可能因数据库、更新时间和访问出口不同而不一致；纯净度或健康分不是通用标准，也不能保证账号安全或服务解锁。建议用不同来源交叉核对；查询次数、验证码与 API 限额以各站说明为准。

***

## ▷ IP 归属地与 ASN {#_2}

- ⭐ **[IP.SB](https://ip.sb/){target="_blank" rel="noopener"}** — 双栈公网 IP、ASN 与位置查询，提供免费 API <span class="wtags">IP · 查询</span>
- **[IPinfo](https://ipinfo.io/){target="_blank" rel="noopener"}** — IP 归属、ASN 与公司信息查询，开发者 API 友好 <span class="wtags">IP · API</span>
- **[IPIP.NET](https://www.ipip.net/ip.html){target="_blank" rel="noopener"}** — IPv4 / IPv6 地址与归属地查询，可从站内工具继续查 ASN 与路由 <span class="wtags">IP · 归属地</span>
- **[IP138](https://www.ip138.com/){target="_blank" rel="noopener"}** — 中文 IP 地址归属地查询，便于与其他数据库交叉核对地区信息 <span class="wtags">IP · 归属地</span>
- **[IP.cn](https://ip.cn/){target="_blank" rel="noopener"}** — 中文 IP 地址与地理位置查询，另有 DNS 与域名 Whois 工具 <span class="wtags">IP · 查询</span>
- **[DB-IP](https://db-ip.com/){target="_blank" rel="noopener"}** — IPv4 / IPv6 地理定位与网络信息查询，提供数据库与 API 产品 <span class="wtags">IP · 数据库</span>
- **[Cloudflare Radar IP](https://radar.cloudflare.com/ip){target="_blank" rel="noopener"}** — 查看当前 IP 的地理位置与自治系统，提供网络质量和 BGP 安全检测入口 <span class="wtags">IP · ASN</span>

***

## ▷ 出口与分流检测 {#_3}

- **[Net.Coffee](https://ip.net.coffee/){target="_blank" rel="noopener"}** — 当前出口 IP、地理位置、网站分流与网络连通性检测 <span class="wtags">出口 · 分流</span>
- **[Sukka IP 工具箱](https://ip.skk.moe/){target="_blank" rel="noopener"}** — 本机 IP、多出口策略路由、网站分流、DNS 出口与 WebRTC UDP 检测 <span class="wtags">出口 · 分流</span>

***

## ▷ IP 纯净度与代理识别 {#_4}

- **[IPPure](https://ippure.com/){target="_blank" rel="noopener"}** — IP 纯净度、风险与出口检测，另有 WebRTC / DNS 泄漏和浏览器指纹工具 <span class="wtags">IP · 纯净度</span>
- **[ipx.al](https://ipx.al/){target="_blank" rel="noopener"}** — IP 健康分、原生 / 广播及家宽 / 机房类型判断，支持多源对照与黑名单查询 <span class="wtags">IP · 健康分</span>
- ⭐ **[Ping0](https://ping0.cc/){target="_blank" rel="noopener"}** — 中文 IP 纯净度检测：风险值、原生 IP、IP 类型与归属 <span class="wtags">IP · 风险</span>
- **[ipapi.is](https://ipapi.is/){target="_blank" rel="noopener"}** — IP 地理定位与 VPN / 代理 / Tor 检测 <span class="wtags">IP · 检测</span>
- **[IPCheck.ing](https://ipcheck.ing/){target="_blank" rel="noopener"}** — 中文 IP 与环境检测（脚本访问被 403，浏览器可正常使用）<span class="wtags">IP · 检测</span>
- **[proxycheck.io](https://proxycheck.io/web/){target="_blank" rel="noopener"}** — 在线检查 IP 的代理 / VPN / Tor 标记、网络类型与风险信息，可批量提交 <span class="wtags">代理 · 识别</span>
- **[Scamalytics](https://scamalytics.com/){target="_blank" rel="noopener"}** — IP 欺诈与风险评分，用于判断代理或机房 IP 的纯净度 <span class="wtags">风控 · 评分</span>

***

## ▷ 泄漏与浏览器指纹 {#_5}

- **[BrowserLeaks](https://browserleaks.com/){target="_blank" rel="noopener"}** — WebRTC、DNS、Canvas、字体等浏览器指纹与泄漏测试套件 <span class="wtags">泄漏 · 浏览器</span>
- **[IPLeak](https://ipleak.net/){target="_blank" rel="noopener"}** — DNS / WebRTC 泄漏与出口 IP 综合检测 <span class="wtags">泄漏 · 检测</span>
- **[DNSLeakTest](https://dnsleaktest.com/){target="_blank" rel="noopener"}** — DNS 泄漏专项测试，含标准与扩展测试 <span class="wtags">DNS · 泄漏</span>
- **[dnscheck.tools](https://dnscheck.tools/){target="_blank" rel="noopener"}** — 识别当前 DNS 解析器，检查 DNS 泄漏、DNSSEC 验证与 ECS 子网暴露 <span class="wtags">DNS · 泄漏</span>
- **[Whoer](https://whoer.net/){target="_blank" rel="noopener"}** — 出口 IP、DNS、WebRTC、语言和时区等浏览器环境检查 <span class="wtags">泄漏 · 环境</span>
- **[IPhey](https://iphey.com/){target="_blank" rel="noopener"}** — 浏览器指纹、IP / VPN、DNS 泄漏与黑名单检测 <span class="wtags">指纹 · 检测</span>
- **[Pixelscan](https://pixelscan.net/){target="_blank" rel="noopener"}** — IP、VPN、浏览器指纹、DNS / WebRTC 泄漏与黑名单检测工具集 <span class="wtags">指纹 · 泄漏</span>

***

## ▷ 黑名单与滥用记录 {#_6}

- **[AbuseIPDB](https://www.abuseipdb.com/){target="_blank" rel="noopener"}** — 查询 IP 的社区滥用举报与历史记录，辅助排查扫描、攻击和垃圾邮件来源 <span class="wtags">滥用 · 举报</span>
- **[IPVoid](https://www.ipvoid.com/ip-blacklist-check/){target="_blank" rel="noopener"}** — 汇总多个 DNSBL 与 IP 信誉服务的黑名单结果，支持 IPv4 / IPv6 <span class="wtags">黑名单 · 信誉</span>
- **[Spamhaus](https://check.spamhaus.org/){target="_blank" rel="noopener"}** — Spamhaus 官方 IP / 域名信誉与封禁列表查询，适合排查邮件投递问题 <span class="wtags">黑名单 · 邮件</span>

***

## ▷ 解锁、测速与网络诊断 {#_7}

- **[Check Unlock Media](https://check.unlock.media/){target="_blank" rel="noopener"}** — Netflix / Disney+ / ChatGPT 等流媒体与服务解锁检测 <span class="wtags">解锁 · 流媒体</span>
- **[网络极智导航](https://ip.yydy.link/){target="_blank" rel="noopener"}** — 测速、IP 溯源、WebRTC / DNS 泄漏、回程与 CDN 命中检测的导航合集 <span class="wtags">导航 · 诊断</span>
- **[Speedtest](https://www.speedtest.net/){target="_blank" rel="noopener"}** — Ookla 基准带宽测速，全球节点 <span class="wtags">测速 · 基准</span>
- **[Cloudflare Speed](https://speed.cloudflare.com/){target="_blank" rel="noopener"}** — 延迟、抖动与上下行测速，轻量无广告 <span class="wtags">测速 · Cloudflare</span>
- **[Fast.com](https://fast.com/){target="_blank" rel="noopener"}** — Netflix 出品的简洁测速页 <span class="wtags">测速 · Netflix</span>
- **[ping.pe](https://ping.pe/){target="_blank" rel="noopener"}** — 170 多个节点的 ping / MTR / TCP / DNS / BGP 测试 <span class="wtags">网络 · 诊断</span>
- **[Test your IPv6](https://test-ipv6.com/){target="_blank" rel="noopener"}** — IPv6 连通性、评分与双栈问题诊断 <span class="wtags">IPv6 · 检测</span>
