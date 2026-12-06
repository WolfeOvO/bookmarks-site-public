---
title: 路由器与 OpenWrt
description: OpenWrt、Asuswrt-Merlin 路由器上的透明代理插件与面板。 共 22 个项目。
tags:
  - "储物间"
  - "代理"
---

路由器与 OpenWrt {#openwrt}
==========================

*OpenWrt、Asuswrt-Merlin 路由器上的透明代理插件与面板。共 **22** 个项目，按平台分成 2 个 tab。*

<div class="proxy-live-bar" data-live="bar">
<span class="proxy-live-bar__status">正在从 GitHub 读取 22 个项目的最新版本…</span>
<button type="button" class="proxy-live-bar__refresh">刷新</button>
</div>

!!! abstract "速览"

    - **平台分布**：OpenWrt 18 · Asuswrt-Merlin 5
    - **核心 / 生态**：多内核 8 · Mihomo 6 · Xray 4 · sing-box 3 · 其他 1
    - **版本数据**：卡片与下方「版本一览」由浏览器现场读取 GitHub，页首状态条可手动刷新

!!! tip "按核心找"

    - **多内核（8 个，按更新排序）**：OpenWrt Clashoo、ShadowSocksR Plus+、PassWall
    - **Mihomo（6 个，按更新排序）**：Nikki、OpenClash、SSClash
    - **Xray（4 个，按更新排序）**：openwrt-xray、ASUSWRT Merlin XrayUI、v2rayA for OpenWrt
    - **sing-box（3 个，按更新排序）**：Momo、NekoBox for OpenWrt、HomeProxy

=== "OpenWrt · 18"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/yichya-openwrt-xray-5a17a05f3f29.webp" alt="" width="24" height="24" loading="lazy"> **[openwrt-xray](d/yichya-openwrt-xray.md)**

        ---

        OpenWrt 用的 Xray 预编译二进制包，供 LuCI 客户端与其他插件调用

        <span class="proxy-meta" data-live="card" data-repo="yichya/openwrt-xray" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/clashoo-e1f8595136c4.webp" alt="" width="24" height="24" loading="lazy"> **[OpenWrt Clashoo](d/clashoo.md)**

        ---

        基于 Mihomo 和 sing-box 的 OpenWrt LuCI 代理应用

        <span class="proxy-meta" data-live="card" data-repo="kenzok8/openwrt-clashoo" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/nikki-1d8476f70573.webp" alt="" width="24" height="24" loading="lazy"> **[Nikki](d/nikki.md)**

        ---

        在 OpenWrt 上运行 Mihomo 的透明代理插件

        <span class="proxy-meta" data-live="card" data-repo="nikkinikki-org/OpenWrt-nikki" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ssr-plus-cd6d22f92ded.webp" alt="" width="24" height="24" loading="lazy"> **[ShadowSocksR Plus+](d/ssr-plus.md)**

        ---

        OpenWrt LuCI 代理插件，仓库提供多种代理组件的集成

        <span class="proxy-meta" data-live="card" data-repo="fw876/helloworld" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/passwall-9b5b15f69ff6.webp" alt="" width="24" height="24" loading="lazy"> **[PassWall](d/passwall.md)**

        ---

        OpenWrt LuCI 代理应用，支持选择多种代理核心

        <span class="proxy-meta" data-live="card" data-repo="Openwrt-Passwall/openwrt-passwall" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/passwall2-9b5b15f69ff6.webp" alt="" width="24" height="24" loading="lazy"> **[PassWall2](d/passwall2.md)**

        ---

        OpenWrt LuCI 代理应用，提供节点、规则和核心管理

        <span class="proxy-meta" data-live="card" data-repo="Openwrt-Passwall/openwrt-passwall2" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/openclash-c3fcc06fe62e.webp" alt="" width="24" height="24" loading="lazy"> **[OpenClash](d/openclash.md)**

        ---

        OpenWrt LuCI 代理客户端，官方仓库提供 OpenWrt 上的 Clash 系管理界面

        <span class="proxy-meta" data-live="card" data-repo="vernesong/OpenClash" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ssclash-e56a8abe5b6b.webp" alt="" width="24" height="24" loading="lazy"> **[SSClash](d/ssclash.md)**

        ---

        面向 OpenWrt 的简易 Clash.Meta 代理应用

        <span class="proxy-meta" data-live="card" data-repo="zerolabnet/SSClash" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/momo-1d8476f70573.webp" alt="" width="24" height="24" loading="lazy"> **[Momo](d/momo.md)**

        ---

        在 OpenWrt 上运行 sing-box 的透明代理插件

        <span class="proxy-meta" data-live="card" data-repo="nikkinikki-org/OpenWrt-momo" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shellcrash-3fa0ba87a1e4.webp" alt="" width="24" height="24" loading="lazy"> **[ShellCrash](d/shellcrash.md)**

        ---

        在 Linux、路由器和 Shell 环境部署与管理 Mihomo、sing-box 等核心

        <span class="proxy-meta" data-live="card" data-repo="juewuy/ShellCrash" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/v2raya-openwrt-f9a704034117.webp" alt="" width="24" height="24" loading="lazy"> **[v2rayA for OpenWrt](d/v2raya-openwrt.md)**

        ---

        为 OpenWrt 提供 v2rayA 的 opkg feed

        <span class="proxy-meta" data-live="card" data-repo="v2rayA/v2raya-openwrt" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/openwrt-nekobox-7079d391cc57.webp" alt="" width="24" height="24" loading="lazy"> **[NekoBox for OpenWrt](d/openwrt-nekobox.md)**

        ---

        OpenWrt 上的 NekoBox LuCI 代理应用，使用 sing-box 工具链

        <span class="proxy-meta" data-live="card" data-repo="Thaolga/openwrt-nekobox" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/openwrt-neko-e7bd27131fe9.webp" alt="" width="24" height="24" loading="lazy"> **[Neko for OpenWrt](d/openwrt-neko.md)**

        ---

        基于 TUN 的 OpenWrt 代理应用，可调用 Mihomo、sing-box 和 Xray 等组件

        <span class="proxy-meta" data-live="card" data-repo="nosignals/openwrt-neko" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/yichya-luci-app-xray-5a17a05f3f29.webp" alt="" width="24" height="24" loading="lazy"> **[luci-app-xray](d/yichya-luci-app-xray.md)**

        ---

        OpenWrt 上的 Xray LuCI 客户端，支持 HTTP/HTTPS/SOCKS/TProxy 入站、多协议出站、DNS 服务与 bridge 反向代理

        <span class="proxy-meta" data-live="card" data-repo="yichya/luci-app-xray" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/luci-bypass-229113b2c322.webp" alt="" width="24" height="24" loading="lazy"> **[luci-app-bypass](d/luci-bypass.md)**

        ---

        OpenWrt LuCI 分流和 DNS 相关插件，依赖 ChinaDNS-NG 等组件

        <span class="proxy-meta" data-live="card" data-repo="tianiue/luci-app-bypass" data-family="其他">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/homeproxy-aca2b3cc21f1.webp" alt="" width="24" height="24" loading="lazy"> **[HomeProxy](d/homeproxy.md)**

        ---

        ImmortalWrt 维护的 sing-box 代理平台，面向 ARM64 和 AMD64

        <span class="proxy-meta" data-live="card" data-repo="immortalwrt/homeproxy" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/helloworld-vssr-3b51f6af789c.webp" alt="" width="24" height="24" loading="lazy"> **[HelloWorld (luci-app-vssr)](d/helloworld-vssr.md)**

        ---

        OpenWrt 的 LuCI 分流插件，基于 SSR Plus 衍生；原上游已不可访问，此处链接到仍公开的 OpenWrt-Actions 分支

        <span class="proxy-meta" data-live="card" data-repo="OpenWrt-Actions/luci-app-vssr" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/fchomo-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[FullCombo Shark](d/fchomo.md)**

        ---

        为 OpenWrt 提供 Mihomo 灵活配置的 LuCI 应用

        <span class="proxy-meta" data-live="card" data-repo="fcshark-org/openwrt-fchomo" data-family="Mihomo">读取中…</span>

    </div>
=== "Asuswrt-Merlin · 5"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/merlin-xrayui-b89ab0c98f1f.webp" alt="" width="24" height="24" loading="lazy"> **[ASUSWRT Merlin XrayUI](d/merlin-xrayui.md)**

        ---

        在 Asuswrt-Merlin 路由器上管理 Xray Core 的 Web 界面

        <span class="proxy-meta" data-live="card" data-repo="DanielLavrushin/asuswrt-merlin-xrayui" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shellcrash-3fa0ba87a1e4.webp" alt="" width="24" height="24" loading="lazy"> **[ShellCrash](d/shellcrash.md)**

        ---

        在 Linux、路由器和 Shell 环境部署与管理 Mihomo、sing-box 等核心

        <span class="proxy-meta" data-live="card" data-repo="juewuy/ShellCrash" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/merlinclash2-13e3d2a711a2.webp" alt="" width="24" height="24" loading="lazy"> **[MerlinClash2](d/merlinclash2.md)**

        ---

        华硕 KoolCenter 官改／梅改固件代理插件；官方发布频道提供 ARM32、ARM64 包与更新说明

        <span class="proxy-meta">Mihomo · v0.5.5 · 2025-12-11 · 见发布方许可说明 · **官方发布频道**</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/vclash-41dc621fd6a0.webp" alt="" width="24" height="24" loading="lazy"> **[vClash (Asuswrt-Merlin)](d/vclash.md)**

        ---

        面向 Koolshare 和 Asuswrt-Merlin 固件的 Clash 插件

        <span class="proxy-meta" data-live="card" data-repo="vxiaov/vClash" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/fancyss-264a867b2ac1.webp" alt="" width="24" height="24" loading="lazy"> **[fancyss](d/fancyss.md)**

        ---

        面向华硕 Asuswrt/Merlin 路由器的软件中心代理工具

        <span class="proxy-meta" data-live="card" data-repo="hq450/fancyss" data-family="多内核">读取中…</span>

    </div>

## 版本一览 {#_1}

| 项目 | 平台 | 核心 | 版本 | 更新 | 许可 |
| --- | --- | --- | --- | --- | --- |
| [ASUSWRT Merlin XrayUI](d/merlin-xrayui.md) | Asuswrt-Merlin | Xray | <span data-live="cell" data-repo="DanielLavrushin/asuswrt-merlin-xrayui" data-field="version">读取中…</span> | <span data-live="cell" data-repo="DanielLavrushin/asuswrt-merlin-xrayui" data-field="date">读取中…</span> | <span data-live="cell" data-repo="DanielLavrushin/asuswrt-merlin-xrayui" data-field="license">读取中…</span> |
| [fancyss](d/fancyss.md) | Asuswrt-Merlin | 多内核 | <span data-live="cell" data-repo="hq450/fancyss" data-field="version">读取中…</span> | <span data-live="cell" data-repo="hq450/fancyss" data-field="date">读取中…</span> | <span data-live="cell" data-repo="hq450/fancyss" data-field="license">读取中…</span> |
| [FullCombo Shark](d/fchomo.md) | OpenWrt | Mihomo | <span data-live="cell" data-repo="fcshark-org/openwrt-fchomo" data-field="version">读取中…</span> | <span data-live="cell" data-repo="fcshark-org/openwrt-fchomo" data-field="date">读取中…</span> | <span data-live="cell" data-repo="fcshark-org/openwrt-fchomo" data-field="license">读取中…</span> |
| [HelloWorld (luci-app-vssr)](d/helloworld-vssr.md) | OpenWrt | 多内核 | <span data-live="cell" data-repo="OpenWrt-Actions/luci-app-vssr" data-field="version">读取中…</span> | <span data-live="cell" data-repo="OpenWrt-Actions/luci-app-vssr" data-field="date">读取中…</span> | <span data-live="cell" data-repo="OpenWrt-Actions/luci-app-vssr" data-field="license">读取中…</span> |
| [HomeProxy](d/homeproxy.md) | OpenWrt | sing-box | <span data-live="cell" data-repo="immortalwrt/homeproxy" data-field="version">读取中…</span> | <span data-live="cell" data-repo="immortalwrt/homeproxy" data-field="date">读取中…</span> | <span data-live="cell" data-repo="immortalwrt/homeproxy" data-field="license">读取中…</span> |
| [luci-app-bypass](d/luci-bypass.md) | OpenWrt | 其他 | <span data-live="cell" data-repo="tianiue/luci-app-bypass" data-field="version">读取中…</span> | <span data-live="cell" data-repo="tianiue/luci-app-bypass" data-field="date">读取中…</span> | <span data-live="cell" data-repo="tianiue/luci-app-bypass" data-field="license">读取中…</span> |
| [luci-app-xray](d/yichya-luci-app-xray.md) | OpenWrt | Xray | <span data-live="cell" data-repo="yichya/luci-app-xray" data-field="version">读取中…</span> | <span data-live="cell" data-repo="yichya/luci-app-xray" data-field="date">读取中…</span> | <span data-live="cell" data-repo="yichya/luci-app-xray" data-field="license">读取中…</span> |
| [MerlinClash2](d/merlinclash2.md)（官方发布频道）| Asuswrt-Merlin | Mihomo | v0.5.5 | 2025-12-11 | 见发布方许可说明 |
| [Momo](d/momo.md) | OpenWrt | sing-box | <span data-live="cell" data-repo="nikkinikki-org/OpenWrt-momo" data-field="version">读取中…</span> | <span data-live="cell" data-repo="nikkinikki-org/OpenWrt-momo" data-field="date">读取中…</span> | <span data-live="cell" data-repo="nikkinikki-org/OpenWrt-momo" data-field="license">读取中…</span> |
| [Neko for OpenWrt](d/openwrt-neko.md) | OpenWrt | 多内核 | <span data-live="cell" data-repo="nosignals/openwrt-neko" data-field="version">读取中…</span> | <span data-live="cell" data-repo="nosignals/openwrt-neko" data-field="date">读取中…</span> | <span data-live="cell" data-repo="nosignals/openwrt-neko" data-field="license">读取中…</span> |
| [NekoBox for OpenWrt](d/openwrt-nekobox.md) | OpenWrt | sing-box | <span data-live="cell" data-repo="Thaolga/openwrt-nekobox" data-field="version">读取中…</span> | <span data-live="cell" data-repo="Thaolga/openwrt-nekobox" data-field="date">读取中…</span> | <span data-live="cell" data-repo="Thaolga/openwrt-nekobox" data-field="license">读取中…</span> |
| [Nikki](d/nikki.md) | OpenWrt | Mihomo | <span data-live="cell" data-repo="nikkinikki-org/OpenWrt-nikki" data-field="version">读取中…</span> | <span data-live="cell" data-repo="nikkinikki-org/OpenWrt-nikki" data-field="date">读取中…</span> | <span data-live="cell" data-repo="nikkinikki-org/OpenWrt-nikki" data-field="license">读取中…</span> |
| [OpenClash](d/openclash.md) | OpenWrt | Mihomo | <span data-live="cell" data-repo="vernesong/OpenClash" data-field="version">读取中…</span> | <span data-live="cell" data-repo="vernesong/OpenClash" data-field="date">读取中…</span> | <span data-live="cell" data-repo="vernesong/OpenClash" data-field="license">读取中…</span> |
| [OpenWrt Clashoo](d/clashoo.md) | OpenWrt | 多内核 | <span data-live="cell" data-repo="kenzok8/openwrt-clashoo" data-field="version">读取中…</span> | <span data-live="cell" data-repo="kenzok8/openwrt-clashoo" data-field="date">读取中…</span> | <span data-live="cell" data-repo="kenzok8/openwrt-clashoo" data-field="license">读取中…</span> |
| [openwrt-xray](d/yichya-openwrt-xray.md) | OpenWrt | Xray | <span data-live="cell" data-repo="yichya/openwrt-xray" data-field="version">读取中…</span> | <span data-live="cell" data-repo="yichya/openwrt-xray" data-field="date">读取中…</span> | <span data-live="cell" data-repo="yichya/openwrt-xray" data-field="license">读取中…</span> |
| [PassWall](d/passwall.md) | OpenWrt | 多内核 | <span data-live="cell" data-repo="Openwrt-Passwall/openwrt-passwall" data-field="version">读取中…</span> | <span data-live="cell" data-repo="Openwrt-Passwall/openwrt-passwall" data-field="date">读取中…</span> | <span data-live="cell" data-repo="Openwrt-Passwall/openwrt-passwall" data-field="license">读取中…</span> |
| [PassWall2](d/passwall2.md) | OpenWrt | 多内核 | <span data-live="cell" data-repo="Openwrt-Passwall/openwrt-passwall2" data-field="version">读取中…</span> | <span data-live="cell" data-repo="Openwrt-Passwall/openwrt-passwall2" data-field="date">读取中…</span> | <span data-live="cell" data-repo="Openwrt-Passwall/openwrt-passwall2" data-field="license">读取中…</span> |
| [ShadowSocksR Plus+](d/ssr-plus.md) | OpenWrt | 多内核 | <span data-live="cell" data-repo="fw876/helloworld" data-field="version">读取中…</span> | <span data-live="cell" data-repo="fw876/helloworld" data-field="date">读取中…</span> | <span data-live="cell" data-repo="fw876/helloworld" data-field="license">读取中…</span> |
| [ShellCrash](d/shellcrash.md) | Linux / OpenWrt / Asuswrt-Merlin / Android Root | 多内核 | <span data-live="cell" data-repo="juewuy/ShellCrash" data-field="version">读取中…</span> | <span data-live="cell" data-repo="juewuy/ShellCrash" data-field="date">读取中…</span> | <span data-live="cell" data-repo="juewuy/ShellCrash" data-field="license">读取中…</span> |
| [SSClash](d/ssclash.md) | OpenWrt | Mihomo | <span data-live="cell" data-repo="zerolabnet/SSClash" data-field="version">读取中…</span> | <span data-live="cell" data-repo="zerolabnet/SSClash" data-field="date">读取中…</span> | <span data-live="cell" data-repo="zerolabnet/SSClash" data-field="license">读取中…</span> |
| [v2rayA for OpenWrt](d/v2raya-openwrt.md) | OpenWrt | Xray | <span data-live="cell" data-repo="v2rayA/v2raya-openwrt" data-field="version">读取中…</span> | <span data-live="cell" data-repo="v2rayA/v2raya-openwrt" data-field="date">读取中…</span> | <span data-live="cell" data-repo="v2rayA/v2raya-openwrt" data-field="license">读取中…</span> |
| [vClash (Asuswrt-Merlin)](d/vclash.md) | Asuswrt-Merlin | Mihomo | <span data-live="cell" data-repo="vxiaov/vClash" data-field="version">读取中…</span> | <span data-live="cell" data-repo="vxiaov/vClash" data-field="date">读取中…</span> | <span data-live="cell" data-repo="vxiaov/vClash" data-field="license">读取中…</span> |

!!! note "收录口径"

    版本、更新日期与许可证由浏览器实时读取自 GitHub（不是构建时快照），卡片与表格里的「读取中…」读完后会替换成上游真实值；已归档项目保留供查找。非 GitHub 项目（如 App Store 上架）显示目录收录信息。

<span class="proxy-stat" data-projects="22"></span>
