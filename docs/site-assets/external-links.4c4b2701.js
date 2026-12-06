/* Document sites: external web links use a new tab, without changing URLs. */
(() => {
  'use strict';
  if (location.hostname !== 'nav.example.com') return;
  if (window.__wolfeExternalLinksVersion) return;
  window.__wolfeExternalLinksVersion = 'nav-1';

  const managed = new WeakMap();
  const selector = 'a[href],area[href]';

  function enhance(link) {
    if (!(link instanceof Element) || !link.matches(selector)) return;
    let url;
    try { url = new URL(link.getAttribute('href'), document.baseURI); }
    catch (_) { return; }
    const external = /^https?:$/.test(url.protocol) &&
      url.origin !== location.origin && !link.hasAttribute('download');
    const previous = managed.get(link);
    if (!external) {
      if (!previous) return;
      if (link.getAttribute('target') === '_blank') {
        if (previous.target === null) link.removeAttribute('target');
        else link.setAttribute('target', previous.target);
      }
      const rel = new Set((link.getAttribute('rel') || '').split(/\s+/).filter(Boolean));
      if (!previous.noopener) rel.delete('noopener');
      if (previous.opener) rel.add('opener');
      if (rel.size) link.setAttribute('rel', [...rel].join(' '));
      else link.removeAttribute('rel');
      managed.delete(link);
      return;
    }
    const rel = new Set((link.getAttribute('rel') || '').split(/\s+/).filter(Boolean));
    if (!previous) managed.set(link, {
      target: link.getAttribute('target'),
      noopener: rel.has('noopener'),
      opener: rel.has('opener')
    });
    link.setAttribute('target', '_blank');
    rel.delete('opener');
    rel.add('noopener');
    link.setAttribute('rel', [...rel].join(' '));
  }

  function scan(root) {
    enhance(root);
    if (root.querySelectorAll) root.querySelectorAll(selector).forEach(enhance);
  }

  function onActivation(event) {
    const link = event.composedPath().find(node =>
      node instanceof Element && node.matches(selector));
    if (link) enhance(link);
  }

  // Native navigation preserves middle-click, Ctrl/Cmd-click and download handlers.
  ['click', 'auxclick', 'contextmenu'].forEach(name =>
    document.addEventListener(name, onActivation, true));

  function start() {
    scan(document);
    new MutationObserver(records => {
      for (const record of records) {
        if (record.type === 'attributes') enhance(record.target);
        else record.addedNodes.forEach(node => {
          if (node.nodeType === 1 || node.nodeType === 11) scan(node);
        });
      }
    }).observe(document.documentElement, {
      childList: true, subtree: true, attributes: true,
      attributeFilter: ['href', 'download']
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, {once: true});
  } else start();
})();
