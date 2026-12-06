/* Download sources use ordinary theme links, not a custom menu or skin.
 * Preserve upstream URLs, ghfast mirrors and official GitHub counts.
 */
(function () {
  "use strict";
  if (window.__dlOptsInited) return;
  window.__dlOptsInited = 1;
  var MIRROR = "https://ghfast.top/";
  function isMirrorable(url) {
    return /^https:\/\/(github\.com|raw\.githubusercontent\.com)\//.test(url);
  }
  function item(label, href, source, extras) {
    var a = document.createElement("a");
    a.className = "dl-opts__item";
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = label;
    (extras || []).forEach(function (node) {
      if (node && node.textContent) {
        a.append(document.createTextNode(" · "), node);
      }
    });
    return a;
  }
  function disclosure(links) {
    var box = document.createElement("span");
    box.className = "dl-opts";
    links.forEach(function (link, index) {
      if (index) box.appendChild(document.createTextNode(" / "));
      box.appendChild(link);
    });
    return box;
  }
  function enhanceButton(anchor) {
    if (anchor.closest(".dl-opts")) return;
    var href = anchor.getAttribute("href") || "";
    if (!isMirrorable(href)) return;
    var src = item("GitHub 源站", href);
    var mir = item("GitHub 镜像", MIRROR + href);
    [src, mir].forEach(function (a) {
      var meta = document.createElement("small");
      meta.className = "dl-opts__meta";
      a.appendChild(meta);
    });
    var box = disclosure([src, mir]);
    box.dataset.src = href;
    var following = anchor.nextElementSibling;
    if (following && following.matches("a.gh-mirror") && following.href === MIRROR + href) following.remove();
    anchor.replaceWith(box);
  }
  function fillCounts(root) {
    var boxes = [].slice.call(root.querySelectorAll(".dl-opts[data-src]:not([data-counted])"));
    var urls = [];
    boxes.forEach(function (box) {
      box.dataset.counted = "1";
      if (urls.indexOf(box.dataset.src) < 0) urls.push(box.dataset.src);
    });
    for (var i = 0; i < urls.length; i += 50) {
      (function (chunk) {
        fetch("/api/github/assetcounts?urls=" + encodeURIComponent(chunk.join(",")), {cache:"no-store"})
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (data) {
            var counts = (data && data.counts) || {};
            boxes.forEach(function (box) {
              var n = counts[box.dataset.src];
              if (typeof n !== "number") return;
              box.querySelectorAll(".dl-opts__meta").forEach(function (el) {
                el.textContent = " · " + n.toLocaleString("zh-CN") + " 次下载";
                el.title = "GitHub 官方统计的文件下载次数";
              });
            });
          }).catch(function () { /* Do not invent unavailable counts. */ });
      })(urls.slice(i, i + 50));
    }
  }
  function scan(root) {
    root = root || document;
    root.querySelectorAll("a.md-button.mc-button").forEach(enhanceButton);
    fillCounts(root);
  }
  window.DLOptions = {scan:scan, item:item, disclosure:disclosure};
  function start() {
    scan(document);
    if (window.document$ && typeof window.document$.subscribe === "function") {
      window.document$.subscribe(function () { scan(document); });
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
