---
title: 面板、订阅与部署工具
description: 订阅转换、管理面板、测速、配置生成与服务端一键部署脚本。 共 27 个项目。
tags:
  - "储物间"
  - "代理"
---

面板、订阅与部署工具 {#_1}
==========================

*订阅转换、管理面板、测速、配置生成与服务端一键部署脚本。共 **27** 个项目，按平台分成 5 个 tab。*

<div class="proxy-live-bar" data-live="bar">
<span class="proxy-live-bar__status">正在从 GitHub 读取 27 个项目的最新版本…</span>
<button type="button" class="proxy-live-bar__refresh">刷新</button>
</div>

!!! abstract "速览"

    - **平台分布**：Linux 14 · Web 14 · macOS 4 · Windows 4 · Android 2
    - **核心 / 生态**：其他 6 · Mihomo 5 · 多内核 3 · Xray 3 · Hysteria 3
    - **版本数据**：卡片与下方「版本一览」由浏览器现场读取 GitHub，页首状态条可手动刷新

!!! tip "按核心找"

    - **其他（6 个，按更新排序）**：Sub-Store、SubCase、Sublink Worker
    - **Mihomo（5 个，按更新排序）**：3m-ui、Yacd-meta、zashboard
    - **多内核（3 个，按更新排序）**：v2ray-agent、ConfigFlow、ProxySU
    - **Xray（3 个，按更新排序）**：Xray_bash_onekey、Xray-script、Xray-install

=== "Linux · 14"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/mack-a-v2ray-agent-10d808e9d833.webp" alt="" width="24" height="24" loading="lazy"> **[v2ray-agent](d/mack-a-v2ray-agent.md)**

        ---

        Xray、TUIC、Hysteria2、sing-box 八合一一键安装脚本，交互菜单带证书申请与协议配置

        <span class="proxy-meta" data-live="card" data-repo="mack-a/v2ray-agent" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/hello-yunshu-xray-bash-onekey-eaf549139d55.webp" alt="" width="24" height="24" loading="lazy"> **[Xray_bash_onekey](d/hello-yunshu-xray-bash-onekey.md)**

        ---

        Xray 一键安装脚本，支持 Reality、VLESS WebSocket / gRPC + TLS 协议，并自动配置 Nginx

        <span class="proxy-meta" data-live="card" data-repo="hello-yunshu/Xray_bash_onekey" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/clickdevtech-celerity-panel-5d8eb011bff8.svg" alt="" width="24" height="24" loading="lazy"> **[C³ CELERITY](d/clickdevtech-celerity-panel.md)**

        ---

        自建 Web 面板，可同时管理 Hysteria 2 与 Xray VLESS 服务端，支持级联拓扑、订阅输出与 API

        <span class="proxy-meta" data-live="card" data-repo="ClickDevTech/CELERITY-panel" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/3m-ui-a2c3997e8226.webp" alt="" width="24" height="24" loading="lazy"> **[3m-ui](d/3m-ui.md)**

        ---

        自托管的 Mihomo 服务端 Web 管理面板，覆盖监听器、用户、订阅和证书

        <span class="proxy-meta" data-live="card" data-repo="kazeyukiro/3m-ui" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/heiher-hev-socks5-tunnel-d6b50afb0091.webp" alt="" width="24" height="24" loading="lazy"> **[Hev SOCKS5 Tunnel](d/heiher-hev-socks5-tunnel.md)**

        ---

        TUN 到 SOCKS5 的开源隧道工具

        <span class="proxy-meta" data-live="card" data-repo="heiher/hev-socks5-tunnel" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/jonssonyan-h-ui-48c85797fb45.webp" alt="" width="24" height="24" loading="lazy"> **[H UI](d/jonssonyan-h-ui.md)**

        ---

        Hysteria 2 的独立 Web 管理面板，用于节点、用户与流量管理

        <span class="proxy-meta" data-live="card" data-repo="jonssonyan/h-ui" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xjasonlyu-tun2socks-b5cf3bbab5d3.webp" alt="" width="24" height="24" loading="lazy"> **[tun2socks](d/xjasonlyu-tun2socks.md)**

        ---

        将 TUN 网络接口流量转发到 SOCKS 代理的工具

        <span class="proxy-meta" data-live="card" data-repo="xjasonlyu/tun2socks" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/returnfi-blitz-c144728f71e9.webp" alt="" width="24" height="24" loading="lazy"> **[Blitz](d/returnfi-blitz.md)**

        ---

        Hysteria 2 服务端管理面板，提供用户管理与流量统计；仓库已归档

        <span class="proxy-meta" data-live="card" data-repo="ReturnFI/Blitz" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/daeuniverse-gg-28ccefacc367.webp" alt="" width="24" height="24" loading="lazy"> **[gg](d/daeuniverse-gg.md)**

        ---

        为 Linux 命令行程序提供透明代理的工具

        <span class="proxy-meta" data-live="card" data-repo="daeuniverse/gg" data-family="其他">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/subconverter-7cefca858b78.webp" alt="" width="24" height="24" loading="lazy"> **[SubConverter](d/subconverter.md)**

        ---

        在多种代理订阅格式之间转换的工具

        <span class="proxy-meta" data-live="card" data-repo="tindy2013/subconverter" data-family="其他">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/rofl0r-proxychains-ng-db6b70b0b591.webp" alt="" width="24" height="24" loading="lazy"> **[ProxyChains-NG (upstream)](d/rofl0r-proxychains-ng.md)**

        ---

        为命令行应用提供代理链支持的官方上游项目

        <span class="proxy-meta" data-live="card" data-repo="rofl0r/proxychains-ng" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/zxcvos-xray-script-d68e1a9fc5c6.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-script](d/zxcvos-xray-script.md)**

        ---

        Xray-XHTTP 管理脚本，提供安装、配置与多用户管理

        <span class="proxy-meta" data-live="card" data-repo="zxcvos/Xray-script" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xtls-xray-install-1c61cad7a3d9.webp" alt="" width="24" height="24" loading="lazy"> **[Xray-install](d/xtls-xray-install.md)**

        ---

        Xray 官方维护的 Linux 安装脚本

        <span class="proxy-meta" data-live="card" data-repo="XTLS/Xray-install" data-family="Xray">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/aleskxyz-reality-ezpz-c62b1f1cd625.webp" alt="" width="24" height="24" loading="lazy"> **[reality-ezpz](d/aleskxyz-reality-ezpz.md)**

        ---

        用 Docker 一键安装 sing-box / Xray，并配置 VLESS、TUIC、Hysteria2、ShadowTLS 等协议

        <span class="proxy-meta" data-live="card" data-repo="aleskxyz/reality-ezpz" data-family="sing-box">读取中…</span>

    </div>
=== "Web · 14"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/clickdevtech-celerity-panel-5d8eb011bff8.svg" alt="" width="24" height="24" loading="lazy"> **[C³ CELERITY](d/clickdevtech-celerity-panel.md)**

        ---

        自建 Web 面板，可同时管理 Hysteria 2 与 Xray VLESS 服务端，支持级联拓扑、订阅输出与 API

        <span class="proxy-meta" data-live="card" data-repo="ClickDevTech/CELERITY-panel" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/configflow-996e89e06aec.webp" alt="" width="24" height="24" loading="lazy"> **[ConfigFlow](d/configflow.md)**

        ---

        通过 Web 界面管理订阅、节点和规则，并生成 Mihomo、Surge、Loon、MosDNS 配置

        <span class="proxy-meta" data-live="card" data-repo="thsrite/configflow" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/sub-store-dfbcbe51ddac.webp" alt="" width="24" height="24" loading="lazy"> **[Sub-Store](d/sub-store.md)**

        ---

        管理和处理 QX、Loon、Surge、Stash、Egern、Shadowrocket 等订阅的工具

        <span class="proxy-meta" data-live="card" data-repo="sub-store-org/Sub-Store" data-family="其他">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/yacd-meta-e7bd27131fe9.webp" alt="" width="24" height="24" loading="lazy"> **[Yacd-meta](d/yacd-meta.md)**

        ---

        MetaCubeX 维护的 YACD 分支和 Mihomo 面板入口

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/Yacd-meta" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/daed-5feb272d2ba3.webp" alt="" width="24" height="24" loading="lazy"> **[daed](d/daed.md)**

        ---

        dae 的 Web Dashboard，仓库已标记归档

        <span class="proxy-meta" data-live="card" data-repo="daeuniverse/daed" data-family="dae">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/zashboard-c6b95807ec74.webp" alt="" width="24" height="24" loading="lazy"> **[zashboard](d/zashboard.md)**

        ---

        面向 Mihomo 的 Web 管理面板，提供核心状态和配置控制

        <span class="proxy-meta" data-live="card" data-repo="Zephyruso/zashboard" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/sub-store-org-sub-store-front-end-3977a3e75ecb.svg" alt="" width="24" height="24" loading="lazy"> **[Sub-Store Front End](d/sub-store-org-sub-store-front-end.md)**

        ---

        Sub-Store 的官方 Web 前端

        <span class="proxy-meta" data-live="card" data-repo="sub-store-org/Sub-Store-Front-End" data-family="订阅管理">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/metacubexd-ca85e0c5bf0c.svg" alt="" width="24" height="24" loading="lazy"> **[MetaCubeXD](d/metacubexd.md)**

        ---

        MetaCubeX 官方 Mihomo Web 面板，用于连接和管理远程核心

        <span class="proxy-meta" data-live="card" data-repo="MetaCubeX/metacubexd" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/jonssonyan-h-ui-48c85797fb45.webp" alt="" width="24" height="24" loading="lazy"> **[H UI](d/jonssonyan-h-ui.md)**

        ---

        Hysteria 2 的独立 Web 管理面板，用于节点、用户与流量管理

        <span class="proxy-meta" data-live="card" data-repo="jonssonyan/h-ui" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/returnfi-blitz-c144728f71e9.webp" alt="" width="24" height="24" loading="lazy"> **[Blitz](d/returnfi-blitz.md)**

        ---

        Hysteria 2 服务端管理面板，提供用户管理与流量统计；仓库已归档

        <span class="proxy-meta" data-live="card" data-repo="ReturnFI/Blitz" data-family="Hysteria">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/sublink-worker-e0cb7b092f7d.webp" alt="" width="24" height="24" loading="lazy"> **[Sublink Worker](d/sublink-worker.md)**

        ---

        部署在 Worker 等环境中的订阅配置生成工具

        <span class="proxy-meta" data-live="card" data-repo="7Sageer/sublink-worker" data-family="其他">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/yacd-94f7ced5c392.webp" alt="" width="24" height="24" loading="lazy"> **[YACD](d/yacd.md)**

        ---

        Clash API 的 Web Dashboard

        <span class="proxy-meta" data-live="card" data-repo="haishanh/yacd" data-family="Mihomo">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/stilleshan-subweb-5fe451d94576.webp" alt="" width="24" height="24" loading="lazy"> **[Sub-Web](d/stilleshan-subweb.md)**

        ---

        面向 SubConverter 的 Web 订阅转换界面

        <span class="proxy-meta" data-live="card" data-repo="stilleshan/subweb" data-family="订阅转换">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/script-hub-849853bfa72b.webp" alt="" width="24" height="24" loading="lazy"> **[Script Hub](d/script-hub.md)**

        ---

        QX、Loon、Surge、Stash、Egern 和 Shadowrocket 的脚本与规则转换工具

        <span class="proxy-meta" data-live="card" data-repo="Script-Hub-Org/Script-Hub" data-family="其他">读取中…</span>

    </div>
=== "macOS · 4"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/heiher-hev-socks5-tunnel-d6b50afb0091.webp" alt="" width="24" height="24" loading="lazy"> **[Hev SOCKS5 Tunnel](d/heiher-hev-socks5-tunnel.md)**

        ---

        TUN 到 SOCKS5 的开源隧道工具

        <span class="proxy-meta" data-live="card" data-repo="heiher/hev-socks5-tunnel" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xjasonlyu-tun2socks-b5cf3bbab5d3.webp" alt="" width="24" height="24" loading="lazy"> **[tun2socks](d/xjasonlyu-tun2socks.md)**

        ---

        将 TUN 网络接口流量转发到 SOCKS 代理的工具

        <span class="proxy-meta" data-live="card" data-repo="xjasonlyu/tun2socks" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/subconverter-7cefca858b78.webp" alt="" width="24" height="24" loading="lazy"> **[SubConverter](d/subconverter.md)**

        ---

        在多种代理订阅格式之间转换的工具

        <span class="proxy-meta" data-live="card" data-repo="tindy2013/subconverter" data-family="其他">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/rofl0r-proxychains-ng-db6b70b0b591.webp" alt="" width="24" height="24" loading="lazy"> **[ProxyChains-NG (upstream)](d/rofl0r-proxychains-ng.md)**

        ---

        为命令行应用提供代理链支持的官方上游项目

        <span class="proxy-meta" data-live="card" data-repo="rofl0r/proxychains-ng" data-family="SOCKS">读取中…</span>

    </div>
=== "Windows · 4"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/heiher-hev-socks5-tunnel-d6b50afb0091.webp" alt="" width="24" height="24" loading="lazy"> **[Hev SOCKS5 Tunnel](d/heiher-hev-socks5-tunnel.md)**

        ---

        TUN 到 SOCKS5 的开源隧道工具

        <span class="proxy-meta" data-live="card" data-repo="heiher/hev-socks5-tunnel" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/xjasonlyu-tun2socks-b5cf3bbab5d3.webp" alt="" width="24" height="24" loading="lazy"> **[tun2socks](d/xjasonlyu-tun2socks.md)**

        ---

        将 TUN 网络接口流量转发到 SOCKS 代理的工具

        <span class="proxy-meta" data-live="card" data-repo="xjasonlyu/tun2socks" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/proxysu-proxysu-2eb03235829b.webp" alt="" width="24" height="24" loading="lazy"> **[ProxySU](d/proxysu-proxysu.md)**

        ---

        Windows 图形化一键部署工具，支持 Xray、V2ray、Trojan、NaiveProxy、Trojan-Go、SSR、Shadowsocks-libev

        <span class="proxy-meta" data-live="card" data-repo="proxysu/ProxySU" data-family="多内核">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/subconverter-7cefca858b78.webp" alt="" width="24" height="24" loading="lazy"> **[SubConverter](d/subconverter.md)**

        ---

        在多种代理订阅格式之间转换的工具

        <span class="proxy-meta" data-live="card" data-repo="tindy2013/subconverter" data-family="其他">读取中…</span>

    </div>
=== "Android · 2"

    <div class="grid cards" markdown>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/heiher-hev-socks5-tunnel-d6b50afb0091.webp" alt="" width="24" height="24" loading="lazy"> **[Hev SOCKS5 Tunnel](d/heiher-hev-socks5-tunnel.md)**

        ---

        TUN 到 SOCKS5 的开源隧道工具

        <span class="proxy-meta" data-live="card" data-repo="heiher/hev-socks5-tunnel" data-family="SOCKS">读取中…</span>

    -   <img class="proxy-icon" src="../../assets/proxy-icons-v2/subcase-dfbcbe51ddac.webp" alt="" width="24" height="24" loading="lazy"> **[SubCase](d/subcase.md)**

        ---

        Sub-Store 的 Android 封装工具

        <span class="proxy-meta" data-live="card" data-repo="sub-store-org/subcase" data-family="其他">读取中…</span>

    </div>

## 版本一览 {#_2}

| 项目 | 平台 | 核心 | 版本 | 更新 | 许可 |
| --- | --- | --- | --- | --- | --- |
| [3m-ui](d/3m-ui.md) | Linux | Mihomo | <span data-live="cell" data-repo="kazeyukiro/3m-ui" data-field="version">读取中…</span> | <span data-live="cell" data-repo="kazeyukiro/3m-ui" data-field="date">读取中…</span> | <span data-live="cell" data-repo="kazeyukiro/3m-ui" data-field="license">读取中…</span> |
| [Blitz](d/returnfi-blitz.md)（已归档）| Web / Linux | Hysteria | <span data-live="cell" data-repo="ReturnFI/Blitz" data-field="version">读取中…</span> | <span data-live="cell" data-repo="ReturnFI/Blitz" data-field="date">读取中…</span> | <span data-live="cell" data-repo="ReturnFI/Blitz" data-field="license">读取中…</span> |
| [ConfigFlow](d/configflow.md) | Web | 多内核 | <span data-live="cell" data-repo="thsrite/configflow" data-field="version">读取中…</span> | <span data-live="cell" data-repo="thsrite/configflow" data-field="date">读取中…</span> | <span data-live="cell" data-repo="thsrite/configflow" data-field="license">读取中…</span> |
| [C³ CELERITY](d/clickdevtech-celerity-panel.md) | Web / Linux | Hysteria | <span data-live="cell" data-repo="ClickDevTech/CELERITY-panel" data-field="version">读取中…</span> | <span data-live="cell" data-repo="ClickDevTech/CELERITY-panel" data-field="date">读取中…</span> | <span data-live="cell" data-repo="ClickDevTech/CELERITY-panel" data-field="license">读取中…</span> |
| [daed](d/daed.md)（已归档）| Web / OpenWrt | dae | <span data-live="cell" data-repo="daeuniverse/daed" data-field="version">读取中…</span> | <span data-live="cell" data-repo="daeuniverse/daed" data-field="date">读取中…</span> | <span data-live="cell" data-repo="daeuniverse/daed" data-field="license">读取中…</span> |
| [gg](d/daeuniverse-gg.md) | Linux | 其他 | <span data-live="cell" data-repo="daeuniverse/gg" data-field="version">读取中…</span> | <span data-live="cell" data-repo="daeuniverse/gg" data-field="date">读取中…</span> | <span data-live="cell" data-repo="daeuniverse/gg" data-field="license">读取中…</span> |
| [H UI](d/jonssonyan-h-ui.md) | Web / Linux | Hysteria | <span data-live="cell" data-repo="jonssonyan/h-ui" data-field="version">读取中…</span> | <span data-live="cell" data-repo="jonssonyan/h-ui" data-field="date">读取中…</span> | <span data-live="cell" data-repo="jonssonyan/h-ui" data-field="license">读取中…</span> |
| [Hev SOCKS5 Tunnel](d/heiher-hev-socks5-tunnel.md) | Linux / Android / iOS / macOS / Windows | SOCKS | <span data-live="cell" data-repo="heiher/hev-socks5-tunnel" data-field="version">读取中…</span> | <span data-live="cell" data-repo="heiher/hev-socks5-tunnel" data-field="date">读取中…</span> | <span data-live="cell" data-repo="heiher/hev-socks5-tunnel" data-field="license">读取中…</span> |
| [MetaCubeXD](d/metacubexd.md) | Web | Mihomo | <span data-live="cell" data-repo="MetaCubeX/metacubexd" data-field="version">读取中…</span> | <span data-live="cell" data-repo="MetaCubeX/metacubexd" data-field="date">读取中…</span> | <span data-live="cell" data-repo="MetaCubeX/metacubexd" data-field="license">读取中…</span> |
| [ProxyChains-NG (upstream)](d/rofl0r-proxychains-ng.md) | Linux / macOS | SOCKS | <span data-live="cell" data-repo="rofl0r/proxychains-ng" data-field="version">读取中…</span> | <span data-live="cell" data-repo="rofl0r/proxychains-ng" data-field="date">读取中…</span> | <span data-live="cell" data-repo="rofl0r/proxychains-ng" data-field="license">读取中…</span> |
| [ProxySU](d/proxysu-proxysu.md) | Windows | 多内核 | <span data-live="cell" data-repo="proxysu/ProxySU" data-field="version">读取中…</span> | <span data-live="cell" data-repo="proxysu/ProxySU" data-field="date">读取中…</span> | <span data-live="cell" data-repo="proxysu/ProxySU" data-field="license">读取中…</span> |
| [reality-ezpz](d/aleskxyz-reality-ezpz.md) | Linux / Docker | sing-box | <span data-live="cell" data-repo="aleskxyz/reality-ezpz" data-field="version">读取中…</span> | <span data-live="cell" data-repo="aleskxyz/reality-ezpz" data-field="date">读取中…</span> | <span data-live="cell" data-repo="aleskxyz/reality-ezpz" data-field="license">读取中…</span> |
| [Script Hub](d/script-hub.md) | Web | 其他 | <span data-live="cell" data-repo="Script-Hub-Org/Script-Hub" data-field="version">读取中…</span> | <span data-live="cell" data-repo="Script-Hub-Org/Script-Hub" data-field="date">读取中…</span> | <span data-live="cell" data-repo="Script-Hub-Org/Script-Hub" data-field="license">读取中…</span> |
| [Sub-Store](d/sub-store.md) | Web | 其他 | <span data-live="cell" data-repo="sub-store-org/Sub-Store" data-field="version">读取中…</span> | <span data-live="cell" data-repo="sub-store-org/Sub-Store" data-field="date">读取中…</span> | <span data-live="cell" data-repo="sub-store-org/Sub-Store" data-field="license">读取中…</span> |
| [Sub-Store Front End](d/sub-store-org-sub-store-front-end.md) | Web | 订阅管理 | <span data-live="cell" data-repo="sub-store-org/Sub-Store-Front-End" data-field="version">读取中…</span> | <span data-live="cell" data-repo="sub-store-org/Sub-Store-Front-End" data-field="date">读取中…</span> | <span data-live="cell" data-repo="sub-store-org/Sub-Store-Front-End" data-field="license">读取中…</span> |
| [Sub-Web](d/stilleshan-subweb.md) | Web | 订阅转换 | <span data-live="cell" data-repo="stilleshan/subweb" data-field="version">读取中…</span> | <span data-live="cell" data-repo="stilleshan/subweb" data-field="date">读取中…</span> | <span data-live="cell" data-repo="stilleshan/subweb" data-field="license">读取中…</span> |
| [SubCase](d/subcase.md) | Android | 其他 | <span data-live="cell" data-repo="sub-store-org/subcase" data-field="version">读取中…</span> | <span data-live="cell" data-repo="sub-store-org/subcase" data-field="date">读取中…</span> | <span data-live="cell" data-repo="sub-store-org/subcase" data-field="license">读取中…</span> |
| [SubConverter](d/subconverter.md) | Windows / macOS / Linux | 其他 | <span data-live="cell" data-repo="tindy2013/subconverter" data-field="version">读取中…</span> | <span data-live="cell" data-repo="tindy2013/subconverter" data-field="date">读取中…</span> | <span data-live="cell" data-repo="tindy2013/subconverter" data-field="license">读取中…</span> |
| [Sublink Worker](d/sublink-worker.md) | Web | 其他 | <span data-live="cell" data-repo="7Sageer/sublink-worker" data-field="version">读取中…</span> | <span data-live="cell" data-repo="7Sageer/sublink-worker" data-field="date">读取中…</span> | <span data-live="cell" data-repo="7Sageer/sublink-worker" data-field="license">读取中…</span> |
| [tun2socks](d/xjasonlyu-tun2socks.md) | Windows / macOS / Linux | SOCKS | <span data-live="cell" data-repo="xjasonlyu/tun2socks" data-field="version">读取中…</span> | <span data-live="cell" data-repo="xjasonlyu/tun2socks" data-field="date">读取中…</span> | <span data-live="cell" data-repo="xjasonlyu/tun2socks" data-field="license">读取中…</span> |
| [v2ray-agent](d/mack-a-v2ray-agent.md) | Linux | 多内核 | <span data-live="cell" data-repo="mack-a/v2ray-agent" data-field="version">读取中…</span> | <span data-live="cell" data-repo="mack-a/v2ray-agent" data-field="date">读取中…</span> | <span data-live="cell" data-repo="mack-a/v2ray-agent" data-field="license">读取中…</span> |
| [Xray-install](d/xtls-xray-install.md) | Linux | Xray | <span data-live="cell" data-repo="XTLS/Xray-install" data-field="version">读取中…</span> | <span data-live="cell" data-repo="XTLS/Xray-install" data-field="date">读取中…</span> | <span data-live="cell" data-repo="XTLS/Xray-install" data-field="license">读取中…</span> |
| [Xray-script](d/zxcvos-xray-script.md) | Linux | Xray | <span data-live="cell" data-repo="zxcvos/Xray-script" data-field="version">读取中…</span> | <span data-live="cell" data-repo="zxcvos/Xray-script" data-field="date">读取中…</span> | <span data-live="cell" data-repo="zxcvos/Xray-script" data-field="license">读取中…</span> |
| [Xray_bash_onekey](d/hello-yunshu-xray-bash-onekey.md) | Linux | Xray | <span data-live="cell" data-repo="hello-yunshu/Xray_bash_onekey" data-field="version">读取中…</span> | <span data-live="cell" data-repo="hello-yunshu/Xray_bash_onekey" data-field="date">读取中…</span> | <span data-live="cell" data-repo="hello-yunshu/Xray_bash_onekey" data-field="license">读取中…</span> |
| [YACD](d/yacd.md) | Web | Mihomo | <span data-live="cell" data-repo="haishanh/yacd" data-field="version">读取中…</span> | <span data-live="cell" data-repo="haishanh/yacd" data-field="date">读取中…</span> | <span data-live="cell" data-repo="haishanh/yacd" data-field="license">读取中…</span> |
| [Yacd-meta](d/yacd-meta.md) | Web | Mihomo | <span data-live="cell" data-repo="MetaCubeX/Yacd-meta" data-field="version">读取中…</span> | <span data-live="cell" data-repo="MetaCubeX/Yacd-meta" data-field="date">读取中…</span> | <span data-live="cell" data-repo="MetaCubeX/Yacd-meta" data-field="license">读取中…</span> |
| [zashboard](d/zashboard.md) | Web | Mihomo | <span data-live="cell" data-repo="Zephyruso/zashboard" data-field="version">读取中…</span> | <span data-live="cell" data-repo="Zephyruso/zashboard" data-field="date">读取中…</span> | <span data-live="cell" data-repo="Zephyruso/zashboard" data-field="license">读取中…</span> |

!!! note "收录口径"

    版本、更新日期与许可证由浏览器实时读取自 GitHub（不是构建时快照），卡片与表格里的「读取中…」读完后会替换成上游真实值；已归档项目保留供查找。非 GitHub 项目（如 App Store 上架）显示目录收录信息。

<span class="proxy-stat" data-projects="27"></span>
