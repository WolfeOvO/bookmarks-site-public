/* 代理目录实时数据：卡片、版本一览、详情页全部现场读取 GitHub（站内只读代理 /api/github）。
 *
 * 页面不再展示构建时快照：静态 HTML 里只有「读取中…」占位，
 *   [data-live="card"]   卡片元信息（★ 星标 · 核心 · 版本 · 日期 · 许可）
 *   [data-live="cell"]   版本一览表格单元格（字段 version / date / license）
 *   [data-live="detail"] 详情页头部与状态行（version / date / license / stars / pushed / archived）
 *   [data-live="cell-detail"] 详情页「项目信息」表（官网 / 语言 / 许可证 / 星标 / Fork / Issue / 分支 / 主题…）
 *   [data-live="notes"]  详情页「更新说明」（最新 release 正文，markdown 现场渲染）
 *   [data-live="pkg"]    详情页「下载与安装包」（按平台分 tab，来自最新一次 release，含体积与下载量）
 * 批量接口 /batch 一次取一页的所有项目（服务端 60 秒内复用，避免打爆 GitHub 额度）。
 */
import { renderReleaseNotes } from "./release-notes.js";

const API = "/api/github";
const CHUNK = 120;
const NIGHTLY = /^(?:rolling|autobuild|latest|nightly)$/i;
const NOISE = /(?:\.sig|\.sha(?:1|256|512)(?:sum)?|\.asc|\.json|\.ya?ml|\.txt|\.blockmap|\.pem|\.md5)$/i;
const PKG_ORDER = ["Windows", "macOS", "Linux", "Android", "iOS", "压缩包", "其他"];

const fmtStars = (n) => (typeof n !== "number" ? "" : n >= 1000 ? `${(n / 1000).toFixed(1).replace(/\.0$/, "")}k` : String(n));

function fmtDate(value) {
  if (!value) return "";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value).slice(0, 10);
  const p = (x) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function fmtTime(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  const p = (x) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

const fmtSize = (n) => {
  if (!n) return "—";
  if (n >= 1048576) return `${(n / 1048576).toFixed(1)} MB`;
  if (n >= 1024) return `${Math.round(n / 1024)} KB`;
  return `${n} B`;
};

const licenseOf = (repo) => {
  const id = repo && repo.license && (repo.license.spdx_id || repo.license.name);
  return !id || id === "NOASSERTION" ? "" : id;
};

/** 与后端 pick_release 同一套口径，保证卡片与详情页选的是同一次发布。 */
function pickRelease(rows) {
  if (!Array.isArray(rows)) return null;
  const alive = rows.filter((r) => r && !r.draft);
  const stable = alive.filter((r) => !r.prerelease);
  const named = stable.filter((r) => !NIGHTLY.test(r.tag_name || ""));
  const pool = named.length ? named : stable.length ? stable : alive;
  return pool.slice().sort((a, b) => String(b.published_at || "").localeCompare(String(a.published_at || "")))[0] || null;
}

async function getJSON(path) {
  const res = await fetch(`${API}${path}`, { headers: { Accept: "application/json" }, cache: "no-store" });
  if (!res.ok) throw new Error(`${res.status}`);
  return res.json();
}

async function batchFetch(repos, force = false) {
  const slices = [];
  for (let i = 0; i < repos.length; i += CHUNK) slices.push(repos.slice(i, i + CHUNK));
  const pages = await Promise.all(slices.map(async (slice) => {
    const res = await fetch(`${API}/batch?repos=${encodeURIComponent(slice.join(","))}${force ? "&force=1" : ""}`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!res.ok) throw new Error(`${res.status}`);
    const data = await res.json();
    return data.repos || {};
  }));
  return Object.assign({}, ...pages);
}

const errText = (err) => {
  const s = String(err && err.message ? err.message : err);
  if (/404/.test(s)) return "仓库已删除";
  if (/403|429/.test(s)) return "读取受限";
  return "读取失败";
};

function isRateLimit(err) {
  const text = String((err && (err.message || err)) || "");
  return /rate-limit|rate limit|403|429|quota/i.test(text);
}

/** 额度耗尽时详情页只剩一个大按钮，别的块（信息表、安装包、更新说明）直接移除。 */
function renderFallback(repo) {
  const main = document.querySelector(".md-content__inner") || document.querySelector("article") || document.body;
  const wanted = ["下载与安装包", "更新说明", "项目信息", "相关链接"];
  // Material 的标题里带 ¶ 锚点，去掉再比
  const norm = (t) => String(t).replace(/[¶#]/g, "").replace(/\s+/g, " ").trim();
  const headings = [...main.querySelectorAll("h2")].filter((h) => wanted.includes(norm(h.textContent)));

  const box = document.createElement("div");
  box.className = "proxy-fallback";
  const note = document.createElement("p");
  note.className = "proxy-fallback__note";
  note.textContent = "GitHub API 请求额度已用完，暂时读不到这个项目的版本、安装包与更新说明。稍后刷新页面即可恢复，也可以直接去仓库看。";
  const btn = document.createElement("a");
  btn.className = "md-button md-button--primary proxy-fallback__btn";
  btn.href = `https://github.com/${repo}`;
  btn.target = "_blank";
  btn.rel = "noopener";
  btn.textContent = "前往 GitHub 官网";
  box.append(note, btn);

  const first = headings[0];
  if (first && first.parentElement) first.parentElement.insertBefore(box, first);
  else {
    const head = main.querySelector("h1");
    if (head && head.parentElement) head.parentElement.insertBefore(box, head.nextSibling);
    else main.appendChild(box);
  }

  headings.forEach((h) => {
    const kill = [h];
    let node = h.nextElementSibling;
    while (node && node.tagName !== "H2") { kill.push(node); node = node.nextElementSibling; }
    kill.forEach((el) => el.remove());
  });
  main.querySelectorAll(".proxy-live-facts, .proxy-pkgs, .proxy-notes").forEach((el) => el.remove());
  // 头部那行「内核 · 版本 · 日期」还在等数据，整行去掉；简介也只留标题 + 按钮
  const headLine = main.querySelector('[data-live="detail"]');
  if (headLine) {
    const line = headLine.closest("p");
    if (line) line.remove();
    else headLine.remove();
  }
  [...main.querySelectorAll(".admonition")].forEach((box) => {
    const title = box.querySelector(".admonition-title");
    if (title && norm(title.textContent) === "简介") box.remove();
  });
}

function fail(el, err) {
  const raw = String(err && err.message ? err.message : err);
  const kind = el.dataset.live;
  const field = el.dataset.field || "";
  if (/404/.test(raw)) {
    // 仓库已删除：只在「版本 / 状态」位置说一次，其余字段留「—」，别把一句话重复四遍
    el.textContent = (kind === "card") || field === "version" || field === "archived"
      ? "仓库已删除（404）"
      : "—";
  } else {
    el.textContent = errText(err);
  }
  el.title = `GitHub 实时读取失败：${raw}`;
  el.classList.add("is-error");
}

function renderCard(el, info) {
  const repo = (info && info.repo) || {};
  const rel = (info && info.release) || {};
  const bits = [];
  if (typeof repo.stargazers_count === "number") bits.push(`★ ${fmtStars(repo.stargazers_count)}`);
  if (el.dataset.family) bits.push(el.dataset.family);
  if (rel.tag_name) bits.push(rel.tag_name);
  const day = fmtDate(rel.published_at);
  if (day) bits.push(day);
  const lic = licenseOf(repo);
  if (lic) bits.push(lic);
  if (repo.archived) bits.push("已归档");
  el.textContent = bits.length ? bits.join(" · ") : "暂无发布";
  el.classList.add("is-live");
}

function renderCell(el, info) {
  const repo = (info && info.repo) || {};
  const rel = (info && info.release) || {};
  const field = el.dataset.field;
  let text = "—";
  if (field === "version") text = rel.tag_name || (repo.archived ? "已归档" : "—");
  else if (field === "date") text = fmtDate(rel.published_at) || "—";
  else if (field === "license") text = licenseOf(repo) || "—";
  el.textContent = text;
  el.classList.add("is-live");
}

const hostOf = (u) => {
  try {
    return new URL(u).host.replace(/^www\./, "");
  } catch {
    return String(u || "").replace(/^https?:\/\//, "").replace(/\/$/, "");
  }
};

const num = (n) => (typeof n === "number" ? n.toLocaleString("zh-CN") : "—");

function renderDetail(el, repo, rel) {
  const field = el.dataset.field;
  let text = "—";
  if (field === "version") text = rel.tag_name || "—";
  else if (field === "date") text = fmtDate(rel.published_at) || "—";
  else if (field === "license") text = licenseOf(repo) || "—";
  else if (field === "stars") text = typeof repo.stargazers_count === "number" ? `★ ${repo.stargazers_count.toLocaleString("zh-CN")}` : "—";
  else if (field === "pushed") text = fmtTime(repo.pushed_at);
  else if (field === "archived") text = repo.archived ? "仓库已归档（只读）" : "仓库正常";
  el.textContent = text;
  el.classList.add("is-live");
}

/** 详情页表格：能点的地方给链接，数量按千分位，缺字段统一「—」。 */
function renderCellDetail(el, repo, owner, rel) {
  const field = el.dataset.field;
  el.textContent = "";
  el.classList.add("is-live");

  const link = (href, text, title) => {
    if (!href) { el.textContent = "—"; return; }
    const a = document.createElement("a");
    a.href = href;
    a.textContent = text;
    a.title = title || text;
    a.rel = "noopener";
    a.target = "_blank";
    el.appendChild(a);
  };

  if (field === "homepage") {
    return link(repo.homepage || repo.html_url, hostOf(repo.homepage || repo.html_url),
      repo.homepage ? "项目官网" : "没有单独官网，指向仓库主页");
  }
  if (field === "owner_link") {
    return link(owner.html_url || `https://github.com/${owner.login || ""}`, `@${owner.login || "—"}`, "作者 / 组织主页");
  }
  if (field === "rel_author") {
    const login = (rel.author && rel.author.login) || "";
    return link((rel.author && rel.author.html_url) || (login ? `https://github.com/${login}` : ""), login ? `@${login}` : "", "发布者");
  }
  if (field === "rel_target") { el.textContent = rel.target_commitish || "—"; return; }
  if (field === "owner_blog") {
    const blog = owner.blog || "";
    return link(/^https?:/.test(blog) ? blog : blog ? `https://${blog}` : "", hostOf(blog), "作者主页");
  }

  const text = (() => {
    if (field === "owner_type") return owner.type === "Organization" ? "组织" : owner.type === "User" ? "个人" : "—";
    if (field === "owner_followers") return num(owner.followers);
    if (field === "language") return repo.language || "—";
    if (field === "license") {
      const name = (repo.license && repo.license.name) || "";
      el.title = name;
      return licenseOf(repo) || "—";
    }
    if (field === "size") return typeof repo.size === "number" ? fmtSize(repo.size * 1024) : "—";
    if (field === "stars") return num(repo.stargazers_count);
    if (field === "forks") return num(repo.forks_count);
    if (field === "watchers") return num(repo.subscribers_count);
    if (field === "issues") return num(repo.open_issues_count);
    if (field === "pushed") return fmtTime(repo.pushed_at);
    if (field === "updated") return fmtTime(repo.updated_at);
    if (field === "created") return fmtDate(repo.created_at) || "—";
    if (field === "branch") return repo.default_branch || "—";
    if (field === "archived") return repo.archived ? "已归档（只读）" : "正常";
    if (field === "topics") {
      const topics = Array.isArray(repo.topics) ? repo.topics : [];
      return topics.length ? topics.map((t) => `#${t}`).join(" ") : "—";
    }
    if (field === "downloads") {
      const total = ((rel && rel.assets) || []).reduce((sum, a) => sum + (a.download_count || 0), 0);
      return total ? total.toLocaleString("zh-CN") : "—";
    }
    return "—";
  })();
  el.textContent = text;
}

/** 删掉只含 <summary>、正文为空的上游折叠分节。 */
function pruneEmptyDetails(root) {
  // 上游偶尔会发空的 <details> 分节（只有 summary、没有正文），渲染出来就是一个
  // 点开后空白的折叠框。内层先删，外层若因此也空了会被一并收掉。
  [...root.querySelectorAll("details")].reverse().forEach((d) => {
    const probe = d.cloneNode(true);
    const summary = probe.querySelector(":scope > summary");
    if (summary) summary.remove();
    if (!probe.textContent.trim() && !probe.querySelector("img, table, pre, hr")) d.remove();
  });
}

/** 详情页「更新说明」：最新一次 release 的正文，markdown 现场渲染。 */
function renderNotes(box, repo, rel, rows) {
  box.textContent = "";
  if (!rel || !rel.tag_name) {
    const p = document.createElement("p");
    p.className = "proxy-notes__status";
    p.textContent = "上游还没有发布记录，暂无可展示的更新说明。";
    box.appendChild(p);
    return;
  }
  const head = document.createElement("p");
  head.className = "proxy-notes__head";
  const a = document.createElement("a");
  a.href = rel.html_url || `https://github.com/${repo}/releases`;
  const label = rel.name && rel.name !== rel.tag_name ? `${rel.name} · ${rel.tag_name}` : (rel.tag_name || rel.name || "最新发布");
  a.textContent = label;
  a.rel = "noopener";
  a.target = "_blank";
  head.append(a);
  head.append(document.createTextNode(` · ${fmtDate(rel.published_at)}`));

  const body = document.createElement("div");
  body.className = "proxy-notes__body";
  const html = rel.body ? renderReleaseNotes(rel.body, `https://github.com/${repo}`) : "";
  if (html) {
    body.innerHTML = html;
    pruneEmptyDetails(body);
    if (!body.textContent.trim() && !body.querySelector("img, table, pre")) {
      body.textContent = "这次发布没有填写更新说明。";
    }
  } else {
    body.textContent = "这次发布没有填写更新说明。";
  }
  box.append(head, body);

  // 近期发布：除当前版本外再列最近几条，方便对照升级
  const older = (Array.isArray(rows) ? rows : []).filter((r) => r && !r.draft && r.tag_name !== rel.tag_name).slice(0, 5);
  if (older.length) {
    const details = document.createElement("details");
    details.className = "proxy-notes__history";
    const summary = document.createElement("summary");
    summary.textContent = `近期发布（${older.length}）`;
    const ul = document.createElement("ul");
    older.forEach((r) => {
      const li = document.createElement("li");
      const link = document.createElement("a");
      link.href = r.html_url || `https://github.com/${repo}/releases`;
      link.textContent = r.tag_name || r.name || "未命名版本";
      link.rel = "noopener";
      link.target = "_blank";
      li.append(link, document.createTextNode(` · ${fmtDate(r.published_at)}${r.prerelease ? " · 预发布" : ""}`));
      ul.appendChild(li);
    });
    details.append(summary, ul);
    box.appendChild(details);
  }
}

function pkgGroup(name) {
  const n = String(name || "").toLowerCase();
  if (n.endsWith(".exe") || n.endsWith(".msi") || n.endsWith(".msix") || n.endsWith(".appx")) return "Windows";
  if (n.endsWith(".dmg") || n.endsWith(".pkg")) return "macOS";
  if (/(\.deb|\.rpm|\.appimage|\.snap|\.flatpak|\.tar\.gz|\.tar\.xz|\.tar\.zst|\.tgz)$/.test(n)) return "Linux";
  if (n.endsWith(".apk")) return "Android";
  if (n.endsWith(".ipa")) return "iOS";
  if (/(\.zip|\.7z|\.tar|\.gz)$/.test(n)) return "压缩包";
  return "其他";
}

/** 保留下载源双项与浏览器 Popover 顶层，外观沿用主题组件。 */
function downloadOptions(f) {
  const url = f.browser_download_url || f.url || "#";
  const api = window.DLOptions;
  if (!api || !/^https:\/\/(github\.com|raw\.githubusercontent\.com)\//.test(url)) {
    const a = document.createElement("a"); a.href = url; a.textContent = "下载"; a.rel = "noopener";
    return a;
  }
  const count = () => {
    const el = document.createElement("small"); el.className = "dl-opts__meta";
    el.textContent = typeof f.download_count === "number" ? `${f.download_count.toLocaleString("zh-CN")} 次下载` : "";
    return el;
  };
  return api.disclosure([
    api.item("GitHub 源站", url, null, [count()]),
    api.item("GitHub 镜像", `https://ghfast.top/${url}`, null, [count()]),
  ]);
}

let packageTabsId = 0;
/** 实时安装包使用 pymdownx.tabbed 的原生 DOM，外观全部交给主题。 */
function packageTabs(groups, order) {
  const id = `pkg-tabs-${++packageTabsId}`;
  const tabs = document.createElement("div"); tabs.className = "tabbed-set tabbed-alternate";
  tabs.dataset.tabs = `${id}:${order.length}`;
  const labels = document.createElement("div"); labels.className = "tabbed-labels";
  const content = document.createElement("div"); content.className = "tabbed-content";
  function indicator() {
    const input = tabs.querySelector(":scope > input:checked");
    if (!input) return;
    const index = Array.from(tabs.querySelectorAll(":scope > input")).indexOf(input);
    const label = labels.children[index]; if (!label) return;
    labels.style.setProperty("--md-indicator-x", `${label.offsetLeft}px`);
    labels.style.setProperty("--md-indicator-width", `${label.offsetWidth}px`);
  }
  order.forEach((key, index) => {
    const input = document.createElement("input"); input.type = "radio";
    input.id = `${id}-${index}`; input.name = id; input.checked = index === 0;
    input.addEventListener("change", indicator); tabs.appendChild(input);
    const label = document.createElement("label"); label.htmlFor = input.id;
    label.textContent = `${key} · ${groups.get(key).length}`; labels.appendChild(label);
    const block = document.createElement("div"); block.className = "tabbed-block";
    const wrap = packageTableWrap();
    wrap.appendChild(pkgTable(groups.get(key))); block.appendChild(wrap); content.appendChild(block);
  });
  tabs.append(labels, content);
  // 异步内容不经过主题首屏扫描；仅回填同一套原生指示器变量。
  setTimeout(indicator, 0);
  if (window.ResizeObserver) {
    const observer = new ResizeObserver(() => {
      if (!tabs.isConnected) { observer.disconnect(); return; }
      indicator();
    });
    observer.observe(labels);
  }
  return tabs;
}

function packageTableWrap() {
  const wrap = document.createElement("div");
  wrap.className = "md-typeset__scrollwrap proxy-pkgs__tablewrap";
  return wrap;
}

function pkgTable(files) {
  const table = document.createElement("table");
  const head = document.createElement("tr");
  ["文件", "大小", "下载量", "链接"].forEach((t) => {
    const th = document.createElement("th");
    th.textContent = t;
    head.appendChild(th);
  });
  const thead = document.createElement("thead");
  thead.appendChild(head);
  const tbody = document.createElement("tbody");
  files.forEach((f) => {
    const tr = document.createElement("tr");
    const name = document.createElement("td");
    const code = document.createElement("code");
    code.textContent = f.name || "";
    name.appendChild(code);
    if (f.digest) {
      const algo = String(f.digest).split(":")[0].toUpperCase();
      const value = String(f.digest).replace(/^[a-z0-9]+:/i, "");
      const row = document.createElement("p");
      row.className = "proxy-pkgs__digest";
      const span = document.createElement("span");
      span.textContent = `${algo} ${value.slice(0, 16)}…`;
      span.title = `${algo}: ${value}`;
      const copy = document.createElement("button");
      copy.type = "button";
      copy.className = "md-button proxy-pkgs__copy";
      copy.textContent = "复制";
      copy.setAttribute("aria-label", `复制 ${algo} 校验值`);
      copy.setAttribute("aria-live", "polite");
      copy.addEventListener("click", async () => {
        if (copy.disabled) return;
        copy.disabled = true;
        try {
          if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error("clipboard_unavailable");
          await navigator.clipboard.writeText(value);
          copy.textContent = "已复制";
        } catch (_) {
          copy.textContent = "复制失败";
          span.title = `${algo}: ${value}（可手动选中复制）`;
        } finally {
          copy.disabled = false;
          setTimeout(() => { copy.textContent = "复制"; }, 1600);
        }
      });
      row.append(span, copy);
      name.appendChild(row);
    }
    const size = document.createElement("td");
    size.textContent = fmtSize(f.size);
    const count = document.createElement("td");
    count.textContent = typeof f.download_count === "number" ? f.download_count.toLocaleString("zh-CN") : "—";
    const dl = document.createElement("td");
    dl.appendChild(downloadOptions(f));
    tr.append(name, size, count, dl);
    tbody.appendChild(tr);
  });
  table.append(thead, tbody);
  const container = document.createElement("div");
  container.className = "md-typeset__table";
  container.appendChild(table);
  return container;
}

function renderPkg(box, repo, rel) {
  box.textContent = "";
  const status = document.createElement("div");
  status.className = "proxy-pkgs__status is-ok";
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  const now = new Date();
  const stamp = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  const refresh = document.createElement("button");
  refresh.type = "button";
  refresh.className = "md-button proxy-pkgs__refresh";
  refresh.textContent = "刷新";
  refresh.setAttribute("aria-label", "刷新安装包信息");
  refresh.addEventListener("click", () => loadPkg(box, repo));
  const actions = document.createElement("p");
  actions.className = "proxy-pkgs__actions";
  actions.appendChild(refresh);
  box.append(status, actions);

  if (!rel) {
    const note = document.createElement("p");
    note.textContent = `上游还没有发布记录 · 读取于 ${stamp}`;
    status.appendChild(note);
    return;
  }

  const assets = (rel.assets || []).filter((a) => a && !NOISE.test(a.name || ""));
  const totalSize = assets.reduce((sum, a) => sum + (a.size || 0), 0);
  const version = document.createElement("strong");
  version.className = "proxy-pkgs__version";
  version.textContent = `最新发布 ${rel.tag_name || ""}`;
  const versionLine = document.createElement("p");
  versionLine.appendChild(version);
  const meta = document.createElement("p");
  meta.className = "proxy-pkgs__facts";
  const facts = [fmtTime(rel.published_at), assets.length ? `${assets.length} 个文件${totalSize ? `（共 ${fmtSize(totalSize)}）` : ""}` : "未附带安装包"];
  if (rel.author && rel.author.login) facts.push(`由 ${rel.author.login} 发布`);
  facts.push(`读取于 ${stamp}`);
  facts.forEach((text) => {
    const fact = document.createElement("span");
    fact.className = "proxy-pkgs__fact";
    fact.textContent = text;
    if (meta.childNodes.length) meta.append(document.createTextNode(" · "));
    meta.appendChild(fact);
  });
  status.append(versionLine, meta);

  // 发布里自带的校验文件（SHA256SUMS / *.sha256 等）直接给出链接
  const sums = (rel.assets || []).filter((a) => a && /sha(?:1|256|512)(?:sums?)?|checksums?|digests?/i.test(a.name || ""));
  if (sums.length) {
    const line = document.createElement("p");
    line.className = "proxy-pkgs__sums";
    line.append(document.createTextNode("校验文件："));
    sums.slice(0, 4).forEach((a, i) => {
      const link = document.createElement("a");
      link.href = a.browser_download_url || "#";
      link.textContent = a.name;
      link.rel = "noopener";
      link.target = "_blank";
      if (i) line.append(document.createTextNode("、"));
      line.appendChild(link);
    });
    box.appendChild(line);
  }

  if (!assets.length) {
    const empty = document.createElement("p");
    empty.className = "proxy-pkgs__empty";
    empty.textContent = "这次发布没有附带安装包，去发布页看看。";
    const link = document.createElement("a");
    link.href = rel.html_url || `https://github.com/${repo}/releases`;
    link.textContent = "打开发布页";
    link.rel = "noopener";
    empty.append(" ", link);
    box.appendChild(empty);
    return;
  }

  const groups = new Map();
  assets.forEach((a) => {
    const key = pkgGroup(a.name);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(a);
  });
  const order = PKG_ORDER.filter((k) => groups.has(k));

  if (order.length === 1) {
    const wrap = packageTableWrap();
    wrap.appendChild(pkgTable(groups.get(order[0])));
    box.appendChild(wrap);
    return;
  }

  box.appendChild(packageTabs(groups, order));
}

async function loadPkg(box, repo) {
  const status = box.querySelector(".proxy-pkgs__status");
  if (status) {
    status.className = "proxy-pkgs__status";
    status.textContent = "正在从 GitHub 读取最新发布与安装包…";
  }
  try {
    const rows = await getJSON(`/repos/${repo}/releases`);
    renderPkg(box, repo, pickRelease(rows));
  } catch (err) {
    box.textContent = "";
    const p = document.createElement("p");
    p.className = "proxy-pkgs__status is-error";
    p.textContent = `实时读取失败（${err.message}）`;
    const link = document.createElement("a");
    link.href = `https://github.com/${repo}/releases`;
    link.textContent = "去 GitHub 发布页";
    link.rel = "noopener";
    p.append(" · ", link);
    box.appendChild(p);
  }
}

/** 详情页：仓库信息 + 最新发布各取一次，头部、项目信息、更新说明、安装包一起渲染。 */
async function loadDetail(detailNodes, noteBoxes, pkgBoxes) {
  const repo = detailNodes[0].dataset.repo;
  let payload = null;
  try {
    payload = await getJSON(`/detail/${repo}`);
  } catch (err) {
    detailNodes.forEach((el) => fail(el, err));
    noteBoxes.forEach((box) => {
      box.textContent = "";
      const p = document.createElement("p");
      p.className = "proxy-notes__status is-error";
      p.textContent = `实时读取失败（${err.message}）`;
      box.appendChild(p);
    });
    pkgBoxes.forEach((box) => loadPkg(box, repo));
    return;
  }
  if (payload && payload.error) {
    const err = new Error(payload.error);
    if (isRateLimit(err)) {
      renderFallback(repo);
      return;
    }
    detailNodes.forEach((el) => fail(el, err));
    noteBoxes.forEach((box) => { box.textContent = ""; const p = document.createElement("p"); p.className = "proxy-notes__status is-error"; p.textContent = `实时读取失败（${payload.error}）`; box.appendChild(p); });
    pkgBoxes.forEach((box) => loadPkg(box, repo));
    return;
  }
  const rows = (payload && payload.releases) || [];
  const rel = pickRelease(rows);
  const repoData = (payload && payload.repo) || {};
  const owner = (payload && payload.owner) || {};
  detailNodes.forEach((el) => {
    if (el.dataset.live === "cell-detail") renderCellDetail(el, repoData, owner, rel || {});
    else renderDetail(el, repoData, rel || {});
  });
  noteBoxes.forEach((box) => renderNotes(box, repo, rel, rows));
  pkgBoxes.forEach((box) => renderPkg(box, repo, rel));
}

/** 列表页（分类 / 概览）：卡片与版本一览一起刷新，返回成功与失败数。 */
async function loadList(nodes, force = false) {
  const repos = [...new Set(nodes.map((el) => el.dataset.repo).filter(Boolean))];
  if (!repos.length) return { total: 0, ok: 0, fail: 0 };
  let data = {};
  try {
    data = await batchFetch(repos, force);
  } catch (err) {
    nodes.forEach((el) => fail(el, err));
    return { total: repos.length, ok: 0, fail: repos.length, error: err };
  }
  let ok = 0;
  let bad = 0;
  let rateLimited = 0;
  for (const el of nodes) {
    const info = data[el.dataset.repo];
    if (!info || info.error) {
      if (isRateLimit(info && info.error)) el.textContent = "—";
      else fail(el, info && info.error);
      bad += 1;
      if (isRateLimit(info && info.error)) rateLimited += 1;
      continue;
    }
    const repo = info.repo || {};
    const rel = info.release || {};
    if (el.dataset.live === "card") renderCard(el, info);
    else if (el.dataset.live === "cell") renderCell(el, info);
    else if (el.dataset.live === "cell-detail") renderCellDetail(el, repo, {}, rel);
    else renderDetail(el, repo, rel);
    ok += 1;
  }
  return { total: repos.length, ok, fail: bad, rateLimited };
}

function barStatus(stats, count) {
  const now = new Date();
  const stamp = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  const base = `上游数据读取于 ${stamp} · 本页 ${count || stats.total} 条`;
  if (stats.fail && stats.rateLimited) return "GitHub 请求额度已用完，实时数据暂不可用（点卡片可直接去官网）";
  return stats.fail ? `${base} · ${stats.fail} 条读取失败` : base;
}

function bindBar(bar, nodes) {
  const status = bar.querySelector(".proxy-live-bar__status");
  const btn = bar.querySelector(".proxy-live-bar__refresh");
  if (!btn) return;
  btn.classList.add("md-button");
  btn.addEventListener("click", async () => {
    if (btn.disabled) return;
    btn.disabled = true;
    btn.textContent = "刷新中…";
    if (status) status.textContent = "正在重新读取上游数据…";
    const stats = await loadList(nodes, true);
    if (status) status.textContent = barStatus(stats, Number(bar.dataset.count) || 0);
    btn.disabled = false;
    btn.textContent = "刷新";
  });
}

async function main() {
  const nodes = [...document.querySelectorAll("[data-live]")];
  if (!nodes.length) return;

  const cards = nodes.filter((el) => el.dataset.live === "card");
  const detail = nodes.filter((el) => el.dataset.live === "detail" || el.dataset.live === "cell-detail");
  const notes = nodes.filter((el) => el.dataset.live === "notes");
  const pkgs = nodes.filter((el) => el.dataset.live === "pkg");
  const bars = nodes.filter((el) => el.dataset.live === "bar");

  // 详情页（没有卡片、只有单个项目）：走全量接口，能拿到官网、Fork、Issue、更新说明
  if (!cards.length && detail.length && detail[0].dataset.repo) {
    await loadDetail(detail, notes, pkgs);
    return;
  }

  const others = nodes.filter((el) => !["pkg", "notes", "bar"].includes(el.dataset.live));
  if (others.length) {
    const stats = await loadList(others, false);
    bars.forEach((bar) => {
      const status = bar.querySelector(".proxy-live-bar__status");
      bar.dataset.count = String(cards.length);
      if (status && !bar.dataset.overview) status.textContent = barStatus(stats, cards.length);
      bindBar(bar, others);
    });
  }

  pkgs.forEach((box) => loadPkg(box, box.dataset.repo));
}

if (window.document$ && typeof window.document$.subscribe === "function") {
  window.document$.subscribe(() => main());
} else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", main);
else main();
