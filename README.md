# 储物间

储物间的公开源码版，基于 Zensical，包含导航、官方搜索、项目目录生成器、实时 GitHub 元数据前端、Cloudflare Pages 适配器与回归测试。

- 正式网站：部署者自行绑定的自有域名（本仓库不公布生产域名，自托管示例 `https://nav.example.com/`）
- 开源仓库：<https://github.com/WolfeOvO/bookmarks-site-public>
- 自有代码：MIT，见 [LICENSE](LICENSE)；第三方内容与素材不随代码重新授权，见 [NOTICE.md](NOTICE.md)。

本仓库从已审计的生产源码提取，以独立初始提交发布，不携带私有 Git 历史、Actions 日志/附件、认证信息或离线/付费资料。它不是生产发布仓库，也不会改动正式网站。

## 云端构建

使用 Python 3.12 和 Node.js 22：

```bash
git clone https://github.com/WolfeOvO/bookmarks-site-public.git
cd bookmarks-site-public
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-cloud.txt
npm ci --ignore-scripts --no-audit --no-fund
npm test
python -m unittest discover -s qa -p 'test_cloud_*.py' -v
python -m unittest discover -s qa -p test_public_source.py -v
python -m unittest discover -s qa -p test_gen_proxy_index.py -v
bash build-cloud.sh
```

静态产物位于 `zpreview-site/`，可用 `python -m http.server 8000 --directory zpreview-site` 预览；`build-receipts/` 保存导航、侧栏与单站检查结果。代理目录唯一源为 `data/proxy_catalog.json`。完整构建由 GitHub-hosted CI 执行，不依赖原服务器目录。

GitHub Actions 的 `Cloud build` 只测试、构建和上传产物，不部署、不写仓库，不包含生产 Secret 或 Deploy Hook。认证 Pages 产物入口为 `bash build-pages.sh`；它按原站域名和认证链设计，不是复制后即可部署到任意域名的通用模板，详见 [发布适配器](cloud/adapter/README.md)。

## 代码与数据边界

- 保留生成器与采集保护代码，但不分发第三方原始 HTML/JSON、离线/付费压缩包、书签全文、内部审计/升级状态或缓存。
- `docs/imported/`、`docs/more/` 和小帅索引使用原站入口说明页，保留导航路径，不冒充完整生产内容。生产站既有数据未删除或替换。
- 原始输入须由使用者自行取得合法授权后放入忽略的 `import-src/`；本仓库不会自动拉取付费内容，也不运行生产定时同步。
- `scripts/sync_editorial.py` 和部分历史 QA 依赖未分发的数据集；公开构建不调用该统计器。不要把全量 `unittest discover` 当作公开版验收入口，使用上面的命令及仓库工作流。
- 实时 GitHub API 继续使用受认证后端。储物间浏览和下载均无验证码，`/__ts/*` 返回404；MC 严格门禁及共享 gate 服务不在本项目变更范围。
- robots 保持现行线上 `Disallow: /`。
- 小帅/奶酪的缺页、认证失败和内容缩水保留旧数据，不能用失败抓取清空页面。
- 公开自有代码不授予第三方文章、书签合集、图标或商标的再分发权。

## 动态后端与部署

静态内容可独立构建。项目详情的实时字段使用同源 `/api/github/`；完整实时功能需要自行提供兼容的受认证后端，未配置时明确返回 503，不包含原站后端凭据或私有运行数据。

`SITE_ORIGIN_KEY` 和 `PAGES_ADAPTER_KEY` 只应存放在部署平台 Secret 中，不能写入源码、构建产物或日志。测试中的 `fixture-only-*` 是明确的测试值。浏览/下载无 Turnstile，`/__ts/*` 返回 404；原始 HTTP 链接通过 `Cache-Control: no-transform` 保留。

`deploy.sh` 和部分升级脚本是旧服务器流程，不是公开版部署入口；不要直接执行。开源发布不修改正式站 Cloudflare/DNS/后台服务或原生产私库。
