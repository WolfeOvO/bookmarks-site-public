---
title: 配置模板与覆写脚本
description: Mihomo 配置模板与覆写脚本 —— 17 个仓库：官方文档、可直接套用的分流模板与 Sub-Store 覆写脚本
tags:
  - "储物间"
  - "代理"
---

配置模板与覆写脚本 {#_1}
==========================

*Mihomo 配置模板与覆写脚本 —— 17 个仓库 · 2026-11-03 逐仓核验*

!!! info "「先读官方文档」"
    模板只提供策略结构与默认值，字段语义以官方文档为准。套用前先确认客户端内核版本（Mihomo 与 mihomo_smart 的字段支持不同）、订阅格式与 DNS 方案；标 ⭐ 的两项是原整理者主包参考或用过的配置。

***

## ▷ 官方文档与完整示例 {#_2}

- ⭐ **[Mihomo 官方文档](https://wiki.metacubex.one/config/)** — 逐字段说明代理组、规则、DNS、TUN、sniffer 与 Geo 数据，附各协议参数表；改模板前先在这里核对字段含义 <span class="wtags">官方 · 字段说明</span>
- ⭐ **[官方完整配置示例](https://github.com/MetaCubeX/mihomo/blob/Alpha/docs/config.yaml)** — 内核仓库自带的全量 config.yaml，覆盖通用项、DNS、TUN、sniffer、proxy-providers 与 rule-providers，可直接当作自建配置的骨架 <span class="wtags">官方 · 全量示例</span>

***

## ▷ 配置模板 {#_3}

- ⭐ **[HenryChiao/MIHOMO_YAMLS · Mihomo 的千种配置](https://github.com/HenryChiao/MIHOMO_YAMLS)** — 按用途整理的配置合集，GitHub Actions 每日同步上游规则，README 给出从入门到进阶的说明；仓库以 Shell 脚本生成配置 <span class="wtags">配置合集 · 每日构建</span>
- **[Accademia/Clash_Configuration_Template](https://github.com/Accademia/Clash_Configuration_Template)** —「美国数字居民级」Clash 模板：一套策略同时适配 Clash Meta 系（Clash Verge Rev、OpenClash 等）与 Stash，主打低功耗、DNS 不泄漏与 IP 归属地保持 <span class="wtags">模板 · 多客户端</span>
- **[yyhhyyyyyy/selfproxy](https://github.com/yyhhyyyyyy/selfproxy)** — 长期维护的自用配置仓库：Mihomo 分单订阅与多订阅两版，另有 Surge（macOS / iOS）配置；Sing-Box 部分已停止维护，只留历史参考 <span class="wtags">自用 · Mihomo + Surge</span>
    - 文件：[Mihomo 多订阅](https://github.com/yyhhyyyyyy/selfproxy/blob/main/Mihomo/mihomo_multi.yaml) · [单订阅](https://github.com/yyhhyyyyyy/selfproxy/blob/main/Mihomo/mihomo_single.yaml)
- ⭐ **[echs-top/proxy](https://github.com/echs-top/proxy)** — 自用优先的 mihomo / mihomo_smart 模板与规则：TUN/VPN、多订阅组、地区策略与较激进的分流设置，另提供单订阅 JS 脚本；作者标注「暂缓更新，忙于找工作中」<span class="wtags">模板 · TUN</span>
    - 文件：[mihomo.yaml](https://github.com/echs-top/proxy/blob/main/mihomo.yaml) · [mihomo_smart.yaml](https://github.com/echs-top/proxy/blob/main/mihomo_smart.yaml) · [单订阅脚本](https://mihomo.echs.top/mihomo.js)
- **[Seven1echo/Yaml](https://github.com/Seven1echo/Yaml)** —「配置随笔」：面向 OpenClash、Nikki、ClashMi、FlClash、Bettbox 等 Mihomo 内核客户端，按 Geo 数据库 / Rule-Set 规则集与常规 / Smart 核心分成四类配置，附 Windows 生成工具与图文教程 <span class="wtags">配置 · 规则集</span>
- **[YiXuanZX/rules](https://github.com/YiXuanZX/rules)** — 自用的 mihomo 与 sing-box 配置文件，按工具分目录存放，可直接取对应 YAML / JS 使用 <span class="wtags">自用 · mihomo + sing-box</span>
    - 文件：[mihomo.yaml](https://github.com/YiXuanZX/rules/blob/main/mihomo.yaml)
- **[loneshu7/mihomo_rules](https://github.com/loneshu7/mihomo_rules)** — 面向多机场的 Mihomo 分流模板：地区策略组提供 url-test / fallback / load-balance / select 四种模式，含链式代理、常用服务分流与 MRS 远程规则集；公开版不含订阅与私有凭据 <span class="wtags">多机场 · 分流模板</span>
- **[Tangerinell/mihomo_rules_profile](https://github.com/Tangerinell/mihomo_rules_profile)** — 个人配置仓库：profile/ 下分完整、JSON 与精简三版 mihomo.yaml，rules/ 附 MRS 与 YAML 双格式规则，另带规则打包脚本 <span class="wtags">配置 · MRS 规则</span>
- **[Ayanami0xL1l1th/Ayanami0-configs](https://github.com/Ayanamikizuna/Ayanami0-configs)** — 自用 mihomo 配置仓库（账号现名 Ayanamikizuna），含配置、覆写、规则与图标 <span class="wtags">自用 · 配置合集</span>
- **[kanwox/Clash-Rule](https://github.com/kanwox/Proxy-Rule)** — 现代代理客户端的分流规则库（仓库现名 Proxy-Rule），按 Clash、Egern、Loon、Quantumult X、Shadowrocket、Stash 分目录提供规则 <span class="wtags">规则库 · 多客户端</span>

***

## ▷ 覆写脚本 {#_4}

- ⭐ **[AIsouler/MyClash](https://github.com/AIsouler/MyClash)** — Mihomo 覆写脚本与配置：地区节点自动分组、倍率分类、过滤无效节点，自动处理机场私有 DNS 与 hosts 映射，内置 AI / YouTube / Google / Telegram / Steam / Netflix 等分流组；使用时需关闭客户端的 DNS 覆写 <span class="wtags">覆写 · 分流</span>
- **[dahaha-365/YaNet](https://github.com/dahaha-365/YaNet)** — Mihomo 全局覆写脚本，已支持在 Sub-Store 中使用；仓库同时记录作者的自用配置思路 <span class="wtags">覆写 · Sub-Store</span>
- **[powerfullz/override-rules](https://github.com/powerfullz/override-rules)** — 面向 Mihomo / Sub-Store 的覆写规则：整合 SukkaW/Surge 与 adblockfilters，IP 规则默认 no-resolve，按节点地区动态生成分组；作者注明不建议用于 Stash <span class="wtags">覆写 · 规则整合</span>
- **[IvanSolis1989/Smart-Config-Kit](https://github.com/IvanSolis1989/Smart-Config-Kit)** — 用同一套规则源生成桌面、移动端与 OpenWrt 各客户端原生格式的配置与覆写脚本，附在线配置页与文档中心；配置入口与文档体量较大，按需取用 <span class="wtags">覆写 · 多端生成</span>
- **[Sakyvo/sing-mix](https://github.com/Sakyvo/sing-mix)** —「像 sing-box 一样的丝滑 Clash 覆写脚本」：Origin 版额外按国家/地区分组，Lite 版已弃用 <span class="wtags">覆写 · 地区分组</span>
- **[sirkey5/clash--singbox--subsotre.js](https://github.com/sirkey5/clash--singbox--subsotre.js)** — 面向 FlClash、Clash Verge Rev 与 Mihomo Party 的「全局懒人」一键脚本；最近提交停在 2026-02，更新节奏较慢 <span class="wtags">覆写 · 一键脚本</span>
- **[Sgraqwq/Proxy-override](https://github.com/Mistw597/Proxy-override)** — 开箱即用的 Mihomo 覆写脚本与配置模板（账号现名 Mistw597），含业务分流与加密 DNS 防泄露 <span class="wtags">覆写 · 开箱即用</span>

***

## ▷ 使用提醒 {#_5}

- **先核对内核**：`mihomo_smart`、ClashMi 等分支对字段支持不同，模板里的 `dns`、`tun`、`sniffer` 写法不能跨内核照搬。
- **订阅与凭据自己填**：公开模板不含真实订阅、私有 DNS 或 hosts 映射；照抄作者的机场名与端口会直接启动失败。
- **覆写脚本先备份**：脚本会重写策略组与规则，套用前保留原订阅，出问题可回退。
- 收录只按仓库公开内容整理，**不做可用性或安全性保证**；脚本会接触订阅与 DNS 配置，使用前请自行审阅。
- 原帖中的 **ZipZhu/Flclash-scripts** 仓库与账号在 2026-11-03 核验时均为 404，未收录。
