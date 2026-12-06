---
title: 代理核心
description: 代理内核与协议实现，供客户端或脚本调用。 共 20 个项目。
tags:
  - "储物间"
  - "代理"
---

代理核心 {#_1}
==========================

*代理内核与协议实现，供客户端或脚本调用。共 **20** 个项目，按平台分成 6 个 tab。*

<div class="proxy-live-bar" data-live="bar">
<span class="proxy-live-bar__status">正在从 GitHub 读取 20 个项目的最新版本…</span>
<button type="button" class="proxy-live-bar__refresh">刷新</button>
</div>

!!! abstract "速览"

    - **平台分布**：Linux 20 · Windows 19 · macOS 19 · Android 8 · FreeBSD 6 · OpenWrt 1
    - **核心 / 生态**：Shadowsocks 3 · Mihomo 2 · GOST 2 · Trojan 2 · Mieru 1
    - **版本数据**：卡片与下方「版本一览」由浏览器现场读取 GitHub，页首状态条可手动刷新

!!! tip "按核心找"

    - **Shadowsocks（3 个，按更新排序）**：Shadowsocks Rust、Shadowsocks C、go-shadowsocks2
    - **Mihomo（2 个，按更新排序）**：meow-rs、Mihomo
    - **GOST（2 个，按更新排序）**：GOST v3、GOST (Go)
    - **Trojan（2 个，按更新排序）**：Trojan-Go、Trojan

=== "Linux · 20"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/enfein-mieru-286e0dc6b338.webp" alt="" width="24" height="24" loading="lazy"> **[Mieru](d/enfein-mieru.md)**

        ---

        开源代理软件，仓库提供客户端和服务器实现

        <span class="proxy-meta" data-live="card" data-repo="enfein/mieru" data-family="Mieru">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xray-core-1c61cad7a3d9.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-core](d/xray-core.md)**

        ---

        面向多种网络代理场景的开源核心和平台

        <span class="proxy-meta" data-live="card" data-repo="XTLS/Xray-core" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/singbox-core-e59b482bb479.svg" alt="" width="24" height="24" loading="lazy"> **[sing-box](d/singbox-core.md)**

        ---

        通用代理平台，官方仓库和文档同时提供核心、桌面、Android 与 Apple 客户端

        <span class="proxy-meta" data-live="card" data-repo="SagerNet/sing-box" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/naiveproxy-dbc3a6b4e4b8.webp" alt="" width="24" height="24" loading="lazy"> **[NaïveProxy](d/naiveproxy.md)**

        ---

        基于 HTTP/2 的代理实现，官方仓库提供多平台构建和下载说明

        <span class="proxy-meta" data-live="card" data-repo="klzgrad/naiveproxy" data-family="NaïveProxy">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/hysteria-8d88d7b6e972.svg" alt="" width="24" height="24" loading="lazy"> **[Hysteria 2](d/hysteria.md)**

        ---

        开源代理软件，官方说明提供 SOCKS5、HTTP、转发和 TUN 等运行模式

        <span class="proxy-meta" data-live="card" data-repo="HyNetworks/hysteria" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/meow-rs-meow-rs-274a7bb30efc.webp" alt="" width="24" height="24" loading="lazy"> **[meow-rs](d/meow-rs-meow-rs.md)**

        ---

        Clash/Mihomo 协议生态的 Rust 代理核心实现

        <span class="proxy-meta" data-live="card" data-repo="meow-rs/meow-rs" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mihomo-core-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[Mihomo](d/mihomo-core.md)**

        ---

        MetaCubeX 的规则代理核心，提供 YAML 配置、DNS、TUN 与多协议出站；文档和发布入口见下方

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/mihomo" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/dae-fa3e54c6bd9f.webp" alt="" width="24" height="24" loading="lazy"> **[dae](d/dae.md)**

        ---

        使用 eBPF 的 Linux 透明代理和流量分流方案

        <span class="proxy-meta" data-live="card" data-repo="daeuniverse/dae" data-family="dae">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/go-gost-gost-6ec419a8c4a1.webp" alt="" width="24" height="24" loading="lazy"> **[GOST v3](d/go-gost-gost.md)**

        ---

        GOST 的 v3 实现，提供多协议代理、链式转发与路由能力

        <span class="proxy-meta" data-live="card" data-repo="go-gost/gost" data-family="GOST">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-rust-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks Rust](d/shadowsocks-rust.md)**

        ---

        使用 Rust 编写的 Shadowsocks 实现

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-rust" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/v2fly-6690fc7c1f76.webp" alt="" width="24" height="24" loading="lazy"> **[V2Fly](d/v2fly.md)**

        ---

        用于构建代理服务的开源平台和核心

        <span class="proxy-meta" data-live="card" data-repo="v2fly/v2ray-core" data-family="V2Ray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/anytls-anytls-go-887c0f9ac4e7.webp" alt="" width="24" height="24" loading="lazy"> **[AnyTLS](d/anytls-anytls-go.md)**

        ---

        AnyTLS 代理协议的 Go 参考实现

        <span class="proxy-meta" data-live="card" data-repo="anytls/anytls-go" data-family="AnyTLS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/eycorsican-leaf-b1d28559f695.webp" alt="" width="24" height="24" loading="lazy"> **[Leaf](d/eycorsican-leaf.md)**

        ---

        面向多平台的轻量代理框架，提供 Rust 核心实现

        <span class="proxy-meta" data-live="card" data-repo="eycorsican/leaf" data-family="Leaf">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-c-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks C](d/shadowsocks-c.md)**

        ---

        轻量 C 语言 Shadowsocks 实现（原 shadowsocks-libev，仓库已改名），面向嵌入式与低配设备，支持多用户、管理 API 与 TCP Fast Open

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-c" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ginuerzh-gost-34480c87ab67.webp" alt="" width="24" height="24" loading="lazy"> **[GOST (Go)](d/ginuerzh-gost.md)**

        ---

        使用 Go 实现的网络隧道和多协议代理工具

        <span class="proxy-meta" data-live="card" data-repo="ginuerzh/gost" data-family="GOST">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ihciah-shadow-tls-2f742684d62c.webp" alt="" width="24" height="24" loading="lazy"> **[ShadowTLS](d/ihciah-shadow-tls.md)**

        ---

        提供 TLS 隧道包装的开源网络代理组件

        <span class="proxy-meta" data-live="card" data-repo="ihciah/shadow-tls" data-family="ShadowTLS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/tuic-6a5ea7129ba2.webp" alt="" width="24" height="24" loading="lazy"> **[TUIC](d/tuic.md)**

        ---

        基于 QUIC 的代理协议实现和生态项目

        <span class="proxy-meta" data-live="card" data-repo="tuic-protocol/tuic" data-family="TUIC">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/p4gefau1t-trojan-go-f2b702b45691.webp" alt="" width="24" height="24" loading="lazy"> **[Trojan-Go](d/p4gefau1t-trojan-go.md)**

        ---

        使用 Go 实现的 Trojan 代理软件

        <span class="proxy-meta" data-live="card" data-repo="p4gefau1t/trojan-go" data-family="Trojan">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-go-shadowsocks2-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[go-shadowsocks2](d/shadowsocks-go-shadowsocks2.md)**

        ---

        使用 Go 实现的 Shadowsocks 客户端与服务器

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/go-shadowsocks2" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/trojan-860c423e0a65.webp" alt="" width="24" height="24" loading="lazy"> **[Trojan](d/trojan.md)**

        ---

        Trojan 协议的开源代理软件实现

        <span class="proxy-meta" data-live="card" data-repo="trojan-gfw/trojan" data-family="Trojan">读取中…</span>

    </div>
=== "Windows · 19"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/enfein-mieru-286e0dc6b338.webp" alt="" width="24" height="24" loading="lazy"> **[Mieru](d/enfein-mieru.md)**

        ---

        开源代理软件，仓库提供客户端和服务器实现

        <span class="proxy-meta" data-live="card" data-repo="enfein/mieru" data-family="Mieru">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xray-core-1c61cad7a3d9.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-core](d/xray-core.md)**

        ---

        面向多种网络代理场景的开源核心和平台

        <span class="proxy-meta" data-live="card" data-repo="XTLS/Xray-core" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/singbox-core-e59b482bb479.svg" alt="" width="24" height="24" loading="lazy"> **[sing-box](d/singbox-core.md)**

        ---

        通用代理平台，官方仓库和文档同时提供核心、桌面、Android 与 Apple 客户端

        <span class="proxy-meta" data-live="card" data-repo="SagerNet/sing-box" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/naiveproxy-dbc3a6b4e4b8.webp" alt="" width="24" height="24" loading="lazy"> **[NaïveProxy](d/naiveproxy.md)**

        ---

        基于 HTTP/2 的代理实现，官方仓库提供多平台构建和下载说明

        <span class="proxy-meta" data-live="card" data-repo="klzgrad/naiveproxy" data-family="NaïveProxy">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/hysteria-8d88d7b6e972.svg" alt="" width="24" height="24" loading="lazy"> **[Hysteria 2](d/hysteria.md)**

        ---

        开源代理软件，官方说明提供 SOCKS5、HTTP、转发和 TUN 等运行模式

        <span class="proxy-meta" data-live="card" data-repo="HyNetworks/hysteria" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/meow-rs-meow-rs-274a7bb30efc.webp" alt="" width="24" height="24" loading="lazy"> **[meow-rs](d/meow-rs-meow-rs.md)**

        ---

        Clash/Mihomo 协议生态的 Rust 代理核心实现

        <span class="proxy-meta" data-live="card" data-repo="meow-rs/meow-rs" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mihomo-core-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[Mihomo](d/mihomo-core.md)**

        ---

        MetaCubeX 的规则代理核心，提供 YAML 配置、DNS、TUN 与多协议出站；文档和发布入口见下方

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/mihomo" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/go-gost-gost-6ec419a8c4a1.webp" alt="" width="24" height="24" loading="lazy"> **[GOST v3](d/go-gost-gost.md)**

        ---

        GOST 的 v3 实现，提供多协议代理、链式转发与路由能力

        <span class="proxy-meta" data-live="card" data-repo="go-gost/gost" data-family="GOST">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-rust-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks Rust](d/shadowsocks-rust.md)**

        ---

        使用 Rust 编写的 Shadowsocks 实现

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-rust" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/v2fly-6690fc7c1f76.webp" alt="" width="24" height="24" loading="lazy"> **[V2Fly](d/v2fly.md)**

        ---

        用于构建代理服务的开源平台和核心

        <span class="proxy-meta" data-live="card" data-repo="v2fly/v2ray-core" data-family="V2Ray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/anytls-anytls-go-887c0f9ac4e7.webp" alt="" width="24" height="24" loading="lazy"> **[AnyTLS](d/anytls-anytls-go.md)**

        ---

        AnyTLS 代理协议的 Go 参考实现

        <span class="proxy-meta" data-live="card" data-repo="anytls/anytls-go" data-family="AnyTLS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/eycorsican-leaf-b1d28559f695.webp" alt="" width="24" height="24" loading="lazy"> **[Leaf](d/eycorsican-leaf.md)**

        ---

        面向多平台的轻量代理框架，提供 Rust 核心实现

        <span class="proxy-meta" data-live="card" data-repo="eycorsican/leaf" data-family="Leaf">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-c-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks C](d/shadowsocks-c.md)**

        ---

        轻量 C 语言 Shadowsocks 实现（原 shadowsocks-libev，仓库已改名），面向嵌入式与低配设备，支持多用户、管理 API 与 TCP Fast Open

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-c" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ginuerzh-gost-34480c87ab67.webp" alt="" width="24" height="24" loading="lazy"> **[GOST (Go)](d/ginuerzh-gost.md)**

        ---

        使用 Go 实现的网络隧道和多协议代理工具

        <span class="proxy-meta" data-live="card" data-repo="ginuerzh/gost" data-family="GOST">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ihciah-shadow-tls-2f742684d62c.webp" alt="" width="24" height="24" loading="lazy"> **[ShadowTLS](d/ihciah-shadow-tls.md)**

        ---

        提供 TLS 隧道包装的开源网络代理组件

        <span class="proxy-meta" data-live="card" data-repo="ihciah/shadow-tls" data-family="ShadowTLS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/tuic-6a5ea7129ba2.webp" alt="" width="24" height="24" loading="lazy"> **[TUIC](d/tuic.md)**

        ---

        基于 QUIC 的代理协议实现和生态项目

        <span class="proxy-meta" data-live="card" data-repo="tuic-protocol/tuic" data-family="TUIC">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/p4gefau1t-trojan-go-f2b702b45691.webp" alt="" width="24" height="24" loading="lazy"> **[Trojan-Go](d/p4gefau1t-trojan-go.md)**

        ---

        使用 Go 实现的 Trojan 代理软件

        <span class="proxy-meta" data-live="card" data-repo="p4gefau1t/trojan-go" data-family="Trojan">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-go-shadowsocks2-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[go-shadowsocks2](d/shadowsocks-go-shadowsocks2.md)**

        ---

        使用 Go 实现的 Shadowsocks 客户端与服务器

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/go-shadowsocks2" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/trojan-860c423e0a65.webp" alt="" width="24" height="24" loading="lazy"> **[Trojan](d/trojan.md)**

        ---

        Trojan 协议的开源代理软件实现

        <span class="proxy-meta" data-live="card" data-repo="trojan-gfw/trojan" data-family="Trojan">读取中…</span>

    </div>
=== "macOS · 19"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/enfein-mieru-286e0dc6b338.webp" alt="" width="24" height="24" loading="lazy"> **[Mieru](d/enfein-mieru.md)**

        ---

        开源代理软件，仓库提供客户端和服务器实现

        <span class="proxy-meta" data-live="card" data-repo="enfein/mieru" data-family="Mieru">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xray-core-1c61cad7a3d9.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-core](d/xray-core.md)**

        ---

        面向多种网络代理场景的开源核心和平台

        <span class="proxy-meta" data-live="card" data-repo="XTLS/Xray-core" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/singbox-core-e59b482bb479.svg" alt="" width="24" height="24" loading="lazy"> **[sing-box](d/singbox-core.md)**

        ---

        通用代理平台，官方仓库和文档同时提供核心、桌面、Android 与 Apple 客户端

        <span class="proxy-meta" data-live="card" data-repo="SagerNet/sing-box" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/naiveproxy-dbc3a6b4e4b8.webp" alt="" width="24" height="24" loading="lazy"> **[NaïveProxy](d/naiveproxy.md)**

        ---

        基于 HTTP/2 的代理实现，官方仓库提供多平台构建和下载说明

        <span class="proxy-meta" data-live="card" data-repo="klzgrad/naiveproxy" data-family="NaïveProxy">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/hysteria-8d88d7b6e972.svg" alt="" width="24" height="24" loading="lazy"> **[Hysteria 2](d/hysteria.md)**

        ---

        开源代理软件，官方说明提供 SOCKS5、HTTP、转发和 TUN 等运行模式

        <span class="proxy-meta" data-live="card" data-repo="HyNetworks/hysteria" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/meow-rs-meow-rs-274a7bb30efc.webp" alt="" width="24" height="24" loading="lazy"> **[meow-rs](d/meow-rs-meow-rs.md)**

        ---

        Clash/Mihomo 协议生态的 Rust 代理核心实现

        <span class="proxy-meta" data-live="card" data-repo="meow-rs/meow-rs" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mihomo-core-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[Mihomo](d/mihomo-core.md)**

        ---

        MetaCubeX 的规则代理核心，提供 YAML 配置、DNS、TUN 与多协议出站；文档和发布入口见下方

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/mihomo" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/go-gost-gost-6ec419a8c4a1.webp" alt="" width="24" height="24" loading="lazy"> **[GOST v3](d/go-gost-gost.md)**

        ---

        GOST 的 v3 实现，提供多协议代理、链式转发与路由能力

        <span class="proxy-meta" data-live="card" data-repo="go-gost/gost" data-family="GOST">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-rust-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks Rust](d/shadowsocks-rust.md)**

        ---

        使用 Rust 编写的 Shadowsocks 实现

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-rust" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/v2fly-6690fc7c1f76.webp" alt="" width="24" height="24" loading="lazy"> **[V2Fly](d/v2fly.md)**

        ---

        用于构建代理服务的开源平台和核心

        <span class="proxy-meta" data-live="card" data-repo="v2fly/v2ray-core" data-family="V2Ray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/anytls-anytls-go-887c0f9ac4e7.webp" alt="" width="24" height="24" loading="lazy"> **[AnyTLS](d/anytls-anytls-go.md)**

        ---

        AnyTLS 代理协议的 Go 参考实现

        <span class="proxy-meta" data-live="card" data-repo="anytls/anytls-go" data-family="AnyTLS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/eycorsican-leaf-b1d28559f695.webp" alt="" width="24" height="24" loading="lazy"> **[Leaf](d/eycorsican-leaf.md)**

        ---

        面向多平台的轻量代理框架，提供 Rust 核心实现

        <span class="proxy-meta" data-live="card" data-repo="eycorsican/leaf" data-family="Leaf">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-c-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks C](d/shadowsocks-c.md)**

        ---

        轻量 C 语言 Shadowsocks 实现（原 shadowsocks-libev，仓库已改名），面向嵌入式与低配设备，支持多用户、管理 API 与 TCP Fast Open

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-c" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ginuerzh-gost-34480c87ab67.webp" alt="" width="24" height="24" loading="lazy"> **[GOST (Go)](d/ginuerzh-gost.md)**

        ---

        使用 Go 实现的网络隧道和多协议代理工具

        <span class="proxy-meta" data-live="card" data-repo="ginuerzh/gost" data-family="GOST">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/ihciah-shadow-tls-2f742684d62c.webp" alt="" width="24" height="24" loading="lazy"> **[ShadowTLS](d/ihciah-shadow-tls.md)**

        ---

        提供 TLS 隧道包装的开源网络代理组件

        <span class="proxy-meta" data-live="card" data-repo="ihciah/shadow-tls" data-family="ShadowTLS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/tuic-6a5ea7129ba2.webp" alt="" width="24" height="24" loading="lazy"> **[TUIC](d/tuic.md)**

        ---

        基于 QUIC 的代理协议实现和生态项目

        <span class="proxy-meta" data-live="card" data-repo="tuic-protocol/tuic" data-family="TUIC">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/p4gefau1t-trojan-go-f2b702b45691.webp" alt="" width="24" height="24" loading="lazy"> **[Trojan-Go](d/p4gefau1t-trojan-go.md)**

        ---

        使用 Go 实现的 Trojan 代理软件

        <span class="proxy-meta" data-live="card" data-repo="p4gefau1t/trojan-go" data-family="Trojan">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-go-shadowsocks2-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[go-shadowsocks2](d/shadowsocks-go-shadowsocks2.md)**

        ---

        使用 Go 实现的 Shadowsocks 客户端与服务器

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/go-shadowsocks2" data-family="Shadowsocks">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/trojan-860c423e0a65.webp" alt="" width="24" height="24" loading="lazy"> **[Trojan](d/trojan.md)**

        ---

        Trojan 协议的开源代理软件实现

        <span class="proxy-meta" data-live="card" data-repo="trojan-gfw/trojan" data-family="Trojan">读取中…</span>

    </div>
=== "Android · 8"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/enfein-mieru-286e0dc6b338.webp" alt="" width="24" height="24" loading="lazy"> **[Mieru](d/enfein-mieru.md)**

        ---

        开源代理软件，仓库提供客户端和服务器实现

        <span class="proxy-meta" data-live="card" data-repo="enfein/mieru" data-family="Mieru">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xray-core-1c61cad7a3d9.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-core](d/xray-core.md)**

        ---

        面向多种网络代理场景的开源核心和平台

        <span class="proxy-meta" data-live="card" data-repo="XTLS/Xray-core" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/singbox-core-e59b482bb479.svg" alt="" width="24" height="24" loading="lazy"> **[sing-box](d/singbox-core.md)**

        ---

        通用代理平台，官方仓库和文档同时提供核心、桌面、Android 与 Apple 客户端

        <span class="proxy-meta" data-live="card" data-repo="SagerNet/sing-box" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/naiveproxy-dbc3a6b4e4b8.webp" alt="" width="24" height="24" loading="lazy"> **[NaïveProxy](d/naiveproxy.md)**

        ---

        基于 HTTP/2 的代理实现，官方仓库提供多平台构建和下载说明

        <span class="proxy-meta" data-live="card" data-repo="klzgrad/naiveproxy" data-family="NaïveProxy">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/meow-rs-meow-rs-274a7bb30efc.webp" alt="" width="24" height="24" loading="lazy"> **[meow-rs](d/meow-rs-meow-rs.md)**

        ---

        Clash/Mihomo 协议生态的 Rust 代理核心实现

        <span class="proxy-meta" data-live="card" data-repo="meow-rs/meow-rs" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mihomo-core-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[Mihomo](d/mihomo-core.md)**

        ---

        MetaCubeX 的规则代理核心，提供 YAML 配置、DNS、TUN 与多协议出站；文档和发布入口见下方

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/mihomo" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/v2fly-6690fc7c1f76.webp" alt="" width="24" height="24" loading="lazy"> **[V2Fly](d/v2fly.md)**

        ---

        用于构建代理服务的开源平台和核心

        <span class="proxy-meta" data-live="card" data-repo="v2fly/v2ray-core" data-family="V2Ray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/eycorsican-leaf-b1d28559f695.webp" alt="" width="24" height="24" loading="lazy"> **[Leaf](d/eycorsican-leaf.md)**

        ---

        面向多平台的轻量代理框架，提供 Rust 核心实现

        <span class="proxy-meta" data-live="card" data-repo="eycorsican/leaf" data-family="Leaf">读取中…</span>

    </div>
=== "FreeBSD · 6"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xray-core-1c61cad7a3d9.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-core](d/xray-core.md)**

        ---

        面向多种网络代理场景的开源核心和平台

        <span class="proxy-meta" data-live="card" data-repo="XTLS/Xray-core" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/singbox-core-e59b482bb479.svg" alt="" width="24" height="24" loading="lazy"> **[sing-box](d/singbox-core.md)**

        ---

        通用代理平台，官方仓库和文档同时提供核心、桌面、Android 与 Apple 客户端

        <span class="proxy-meta" data-live="card" data-repo="SagerNet/sing-box" data-family="sing-box">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/hysteria-8d88d7b6e972.svg" alt="" width="24" height="24" loading="lazy"> **[Hysteria 2](d/hysteria.md)**

        ---

        开源代理软件，官方说明提供 SOCKS5、HTTP、转发和 TUN 等运行模式

        <span class="proxy-meta" data-live="card" data-repo="HyNetworks/hysteria" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mihomo-core-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[Mihomo](d/mihomo-core.md)**

        ---

        MetaCubeX 的规则代理核心，提供 YAML 配置、DNS、TUN 与多协议出站；文档和发布入口见下方

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/mihomo" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/v2fly-6690fc7c1f76.webp" alt="" width="24" height="24" loading="lazy"> **[V2Fly](d/v2fly.md)**

        ---

        用于构建代理服务的开源平台和核心

        <span class="proxy-meta" data-live="card" data-repo="v2fly/v2ray-core" data-family="V2Ray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/shadowsocks-c-b3431b25f4f2.webp" alt="" width="24" height="24" loading="lazy"> **[Shadowsocks C](d/shadowsocks-c.md)**

        ---

        轻量 C 语言 Shadowsocks 实现（原 shadowsocks-libev，仓库已改名），面向嵌入式与低配设备，支持多用户、管理 API 与 TCP Fast Open

        <span class="proxy-meta" data-live="card" data-repo="shadowsocks/shadowsocks-c" data-family="Shadowsocks">读取中…</span>

    </div>
=== "OpenWrt · 1"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mihomo-core-aff9f27d0441.webp" alt="" width="24" height="24" loading="lazy"> **[Mihomo](d/mihomo-core.md)**

        ---

        MetaCubeX 的规则代理核心，提供 YAML 配置、DNS、TUN 与多协议出站；文档和发布入口见下方

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/mihomo" data-family="Mihomo">读取中…</span>

    </div>

## 版本一览 {#_2}

| 项目 | 平台 | 核心 | 版本 | 更新 | 许可 |
| --- | --- | --- | --- | --- | --- |
| [AnyTLS](d/anytls-anytls-go.md) | Windows / macOS / Linux | AnyTLS | <span data-live="cell" data-repo="anytls/anytls-go" data-field="version">读取中…</span> | <span data-live="cell" data-repo="anytls/anytls-go" data-field="date">读取中…</span> | <span data-live="cell" data-repo="anytls/anytls-go" data-field="license">读取中…</span> |
| [dae](d/dae.md) | Linux | dae | <span data-live="cell" data-repo="daeuniverse/dae" data-field="version">读取中…</span> | <span data-live="cell" data-repo="daeuniverse/dae" data-field="date">读取中…</span> | <span data-live="cell" data-repo="daeuniverse/dae" data-field="license">读取中…</span> |
| [go-shadowsocks2](d/shadowsocks-go-shadowsocks2.md) | Windows / macOS / Linux | Shadowsocks | <span data-live="cell" data-repo="shadowsocks/go-shadowsocks2" data-field="version">读取中…</span> | <span data-live="cell" data-repo="shadowsocks/go-shadowsocks2" data-field="date">读取中…</span> | <span data-live="cell" data-repo="shadowsocks/go-shadowsocks2" data-field="license">读取中…</span> |
| [GOST (Go)](d/ginuerzh-gost.md) | Windows / macOS / Linux | GOST | <span data-live="cell" data-repo="ginuerzh/gost" data-field="version">读取中…</span> | <span data-live="cell" data-repo="ginuerzh/gost" data-field="date">读取中…</span> | <span data-live="cell" data-repo="ginuerzh/gost" data-field="license">读取中…</span> |
| [GOST v3](d/go-gost-gost.md) | Windows / macOS / Linux | GOST | <span data-live="cell" data-repo="go-gost/gost" data-field="version">读取中…</span> | <span data-live="cell" data-repo="go-gost/gost" data-field="date">读取中…</span> | <span data-live="cell" data-repo="go-gost/gost" data-field="license">读取中…</span> |
| [Hysteria 2](d/hysteria.md) | Windows / macOS / Linux / FreeBSD | Hysteria | <span data-live="cell" data-repo="HyNetworks/hysteria" data-field="version">读取中…</span> | <span data-live="cell" data-repo="HyNetworks/hysteria" data-field="date">读取中…</span> | <span data-live="cell" data-repo="HyNetworks/hysteria" data-field="license">读取中…</span> |
| [Leaf](d/eycorsican-leaf.md) | Windows / macOS / Linux / Android / iOS | Leaf | <span data-live="cell" data-repo="eycorsican/leaf" data-field="version">读取中…</span> | <span data-live="cell" data-repo="eycorsican/leaf" data-field="date">读取中…</span> | <span data-live="cell" data-repo="eycorsican/leaf" data-field="license">读取中…</span> |
| [meow-rs](d/meow-rs-meow-rs.md) | Windows / macOS / Linux / Android | Mihomo | <span data-live="cell" data-repo="meow-rs/meow-rs" data-field="version">读取中…</span> | <span data-live="cell" data-repo="meow-rs/meow-rs" data-field="date">读取中…</span> | <span data-live="cell" data-repo="meow-rs/meow-rs" data-field="license">读取中…</span> |
| [Mieru](d/enfein-mieru.md) | Windows / macOS / Linux / Android | Mieru | <span data-live="cell" data-repo="enfein/mieru" data-field="version">读取中…</span> | <span data-live="cell" data-repo="enfein/mieru" data-field="date">读取中…</span> | <span data-live="cell" data-repo="enfein/mieru" data-field="license">读取中…</span> |
| [Mihomo](d/mihomo-core.md)（官方文档）| Windows / macOS / Linux / Android / OpenWrt / FreeBSD | Mihomo | <span data-live="cell" data-repo="MetaCubeX/mihomo" data-field="version">读取中…</span> | <span data-live="cell" data-repo="MetaCubeX/mihomo" data-field="date">读取中…</span> | <span data-live="cell" data-repo="MetaCubeX/mihomo" data-field="license">读取中…</span> |
| [NaïveProxy](d/naiveproxy.md) | Windows / macOS / Linux / Android | NaïveProxy | <span data-live="cell" data-repo="klzgrad/naiveproxy" data-field="version">读取中…</span> | <span data-live="cell" data-repo="klzgrad/naiveproxy" data-field="date">读取中…</span> | <span data-live="cell" data-repo="klzgrad/naiveproxy" data-field="license">读取中…</span> |
| [Shadowsocks C](d/shadowsocks-c.md) | Windows / macOS / Linux / FreeBSD | Shadowsocks | <span data-live="cell" data-repo="shadowsocks/shadowsocks-c" data-field="version">读取中…</span> | <span data-live="cell" data-repo="shadowsocks/shadowsocks-c" data-field="date">读取中…</span> | <span data-live="cell" data-repo="shadowsocks/shadowsocks-c" data-field="license">读取中…</span> |
| [Shadowsocks Rust](d/shadowsocks-rust.md) | Windows / macOS / Linux | Shadowsocks | <span data-live="cell" data-repo="shadowsocks/shadowsocks-rust" data-field="version">读取中…</span> | <span data-live="cell" data-repo="shadowsocks/shadowsocks-rust" data-field="date">读取中…</span> | <span data-live="cell" data-repo="shadowsocks/shadowsocks-rust" data-field="license">读取中…</span> |
| [ShadowTLS](d/ihciah-shadow-tls.md) | Windows / macOS / Linux | ShadowTLS | <span data-live="cell" data-repo="ihciah/shadow-tls" data-field="version">读取中…</span> | <span data-live="cell" data-repo="ihciah/shadow-tls" data-field="date">读取中…</span> | <span data-live="cell" data-repo="ihciah/shadow-tls" data-field="license">读取中…</span> |
| [sing-box](d/singbox-core.md) | Windows / macOS / Linux / Android / iOS / tvOS / FreeBSD | sing-box | <span data-live="cell" data-repo="SagerNet/sing-box" data-field="version">读取中…</span> | <span data-live="cell" data-repo="SagerNet/sing-box" data-field="date">读取中…</span> | <span data-live="cell" data-repo="SagerNet/sing-box" data-field="license">读取中…</span> |
| [Trojan](d/trojan.md) | Windows / macOS / Linux | Trojan | <span data-live="cell" data-repo="trojan-gfw/trojan" data-field="version">读取中…</span> | <span data-live="cell" data-repo="trojan-gfw/trojan" data-field="date">读取中…</span> | <span data-live="cell" data-repo="trojan-gfw/trojan" data-field="license">读取中…</span> |
| [Trojan-Go](d/p4gefau1t-trojan-go.md) | Windows / macOS / Linux | Trojan | <span data-live="cell" data-repo="p4gefau1t/trojan-go" data-field="version">读取中…</span> | <span data-live="cell" data-repo="p4gefau1t/trojan-go" data-field="date">读取中…</span> | <span data-live="cell" data-repo="p4gefau1t/trojan-go" data-field="license">读取中…</span> |
| [TUIC](d/tuic.md) | Windows / macOS / Linux | TUIC | <span data-live="cell" data-repo="tuic-protocol/tuic" data-field="version">读取中…</span> | <span data-live="cell" data-repo="tuic-protocol/tuic" data-field="date">读取中…</span> | <span data-live="cell" data-repo="tuic-protocol/tuic" data-field="license">读取中…</span> |
| [V2Fly](d/v2fly.md) | Windows / macOS / Linux / Android / FreeBSD | V2Ray | <span data-live="cell" data-repo="v2fly/v2ray-core" data-field="version">读取中…</span> | <span data-live="cell" data-repo="v2fly/v2ray-core" data-field="date">读取中…</span> | <span data-live="cell" data-repo="v2fly/v2ray-core" data-field="license">读取中…</span> |
| [Xray-core](d/xray-core.md) | Windows / macOS / Linux / Android / FreeBSD | Xray | <span data-live="cell" data-repo="XTLS/Xray-core" data-field="version">读取中…</span> | <span data-live="cell" data-repo="XTLS/Xray-core" data-field="date">读取中…</span> | <span data-live="cell" data-repo="XTLS/Xray-core" data-field="license">读取中…</span> |

!!! note "收录口径"

    版本、更新日期与许可证由浏览器实时读取自 GitHub（不是构建时快照），卡片与表格里的「读取中…」读完后会替换成上游真实值；已归档项目保留供查找。非 GitHub 项目（如 App Store 上架）显示目录收录信息。

<span class="proxy-stat" data-projects="20"></span>
