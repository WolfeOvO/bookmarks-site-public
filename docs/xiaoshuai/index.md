---
title: 小帅书签
description: 公开源码版保留原站入口，不分发第三方书签全文。
tags:
  - 储物间
  - 导航
---

# 小帅书签

!!! info "公开源码版"
    此仓库仅开源自有程序，不分发第三方书签全文、原始接口响应或受保护内容。这里是原站入口说明，不是完整生产书签镜像。

[访问小帅原站](https://xiaoshuai.site/){target="_blank" rel="noopener"}

[访问储物间正式入口](https://nav.example.com/xiaoshuai/){target="_blank" rel="noopener"}

## 代码

`scripts/import_external.py` 和 `scripts/refresh_imported_sources.py` 保留解析、暂存校验、缺页保护与失败保留旧数据的实现。原始输入须由使用者自行授权提供，公开版不运行生产源同步。
