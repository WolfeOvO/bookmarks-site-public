import test from 'node:test';
import assert from 'node:assert/strict';
import {createHmac} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {signRequest, verifyRequest} from '../cloud/adapter/signed-request.mjs';

const HOST = 'nav.example.com';
const ANCHOR = 'cf-pages-nav-anchor.example.com';
// Fixture-only keys, never production credentials.
const KEY = 'fixture-only-adapter-key';
const NOW = 1800000000000;

function request(path = '/proxies/?q=中文', options = {}) {
  return new Request(`https://${ANCHOR}${path}`, {
    headers: {'User-Agent': 'fixture-browser', Cookie: 'fixture=1', Origin: `https://${HOST}`},
    ...options,
  });
}

function changeHeader(original, name, value) {
  const headers = new Headers(original.headers);
  if (value === null) headers.delete(name);
  else headers.set(name, value);
  return new Request(original, {headers});
}

test('valid signature reconstructs canonical identity and removes internal headers', async () => {
  const input = changeHeader(changeHeader(request(), 'CF-Connecting-IP', '192.0.2.99'),
    'X-Site-Origin-Key', 'untrusted-client-value');
  const signed = await signRequest(input, KEY, HOST, '2001:db8::1', NOW);
  const payload = JSON.stringify(['v1', String(NOW / 1000), 'GET', HOST,
    '/proxies/?q=%E4%B8%AD%E6%96%87', '2001:db8::1', 'fixture-browser', 'fixture=1', `https://${HOST}`]);
  assert.equal(signed.headers.get('X-Wolfe-Adapter-Signature'),
    createHmac('sha256', KEY).update(payload).digest('hex'));
  const canonical = await verifyRequest(signed, KEY, HOST, NOW);
  assert.equal(canonical.url, `https://${HOST}/proxies/?q=中文`.replace('中文', '%E4%B8%AD%E6%96%87'));
  assert.equal(canonical.headers.get('Host'), HOST);
  assert.equal(canonical.headers.get('CF-Connecting-IP'), '2001:db8::1');
  assert.equal(canonical.headers.get('X-Real-IP'), '2001:db8::1');
  for (const name of ['X-Wolfe-Adapter-Host', 'X-Wolfe-Adapter-IP', 'X-Wolfe-Adapter-Time',
    'X-Wolfe-Adapter-Signature', 'X-Wolfe-Pages-Hop', 'X-Site-Origin-Key']) {
    assert.equal(canonical.headers.get(name), null, name);
  }
  assert.equal(canonical.headers.get('Cookie'), 'fixture=1');
  assert.equal(canonical.headers.get('Origin'), `https://${HOST}`);
});

test('signature binds every declared field and rejects malformed or missing configuration', async () => {
  const signed = await signRequest(request(), KEY, HOST, '192.0.2.1', NOW);
  for (const [header, value] of [
    ['X-Wolfe-Adapter-Host', 'mc.example.com'], ['X-Wolfe-Adapter-IP', '192.0.2.2'],
    ['X-Wolfe-Adapter-Time', String(NOW / 1000 + 1)], ['User-Agent', 'other-browser'],
    ['Cookie', 'other=1'], ['Origin', 'https://other.example'],
    ['X-Wolfe-Adapter-Signature', '0'.repeat(64)], ['X-Wolfe-Adapter-Signature', 'invalid'],
    ['X-Wolfe-Adapter-IP', 'not-an-ip'], ['X-Wolfe-Adapter-Time', 'bad'],
    ['X-Wolfe-Adapter-Signature', null],
  ]) {
    assert.equal(await verifyRequest(changeHeader(signed, header, value), KEY, HOST, NOW), null, header);
  }
  for (const url of [`https://${ANCHOR}/changed/?q=中文`, `https://${ANCHOR}/proxies/?q=other`]) {
    assert.equal(await verifyRequest(new Request(url, signed), KEY, HOST, NOW), null);
  }
  assert.equal(await verifyRequest(new Request(signed, {method: 'HEAD'}), KEY, HOST, NOW), null);
  assert.equal(await verifyRequest(signed, 'fixture-only-wrong-key', HOST, NOW), null);
  assert.equal(await verifyRequest(signed, '', HOST, NOW), null);
  assert.equal(await verifyRequest(signed, KEY, 'mc.example.com', NOW), null);
  assert.equal(await verifyRequest(signed, KEY, HOST, NOW + 31000), null);
  assert.equal(await verifyRequest(signed, KEY, HOST, NOW - 31000), null);
  assert.ok(await verifyRequest(signed, KEY, HOST, NOW + 30000));
  await assert.rejects(signRequest(request(), '', HOST, '192.0.2.1', NOW));
  await assert.rejects(signRequest(request(), KEY, HOST, '', NOW));
});

test('unsigned or wrong-host deployment URLs cannot reach assets or dynamic origin', async () => {
  const path = process.env.PAGES_ADAPTER_BUNDLE;
  assert.ok(path, 'run this test through qa/test_pages_adapter.py with the actual bundle');
  const source = await readFile(path);
  const worker = (await import(`data:text/javascript;base64,${source.toString('base64')}`)).default;
  let calls = 0;
  const env = {PAGES_ADAPTER_KEY: KEY, ASSETS: {fetch: () => {calls++; return new Response('asset');}}};
  for (const host of [ANCHOR, 'wolfe-bookmarks.pages.dev', 'branch.wolfe-bookmarks.pages.dev', 'other.example']) {
    const response = await worker.fetch(new Request(`https://${host}/`), env, {waitUntil() {}});
    assert.equal(response.status, 404, host);
    assert.equal(response.headers.get('Cache-Control'), 'no-store');
  }
  assert.equal(calls, 0);
});

test('built worker preserves assets, redirects, metadata and the disabled-gate policy', async () => {
  const source = await readFile(process.env.PAGES_ADAPTER_BUNDLE);
  const worker = (await import(`data:text/javascript;base64,${source.toString('base64')}`)).default;
  const assets = [];
  const ctx = {waitUntil() {}};
  const env = {PAGES_ADAPTER_KEY: KEY, SITE_ORIGIN_KEY: 'fixture-only-origin-key',
    ASSETS: {fetch: async req => {
      assets.push(req);
      return new Response(req.method === 'HEAD' ? null : 'fixture asset', {headers: {'Content-Type': 'text/plain'}});
    }}};
  async function send(path, options = {}, config = env) {
    const signed = await signRequest(request(path, options), KEY, HOST, '192.0.2.1');
    return worker.fetch(signed, config, ctx);
  }
  const asset = await send('/proxies/');
  assert.equal(asset.status, 200);
  assert.equal(await asset.text(), 'fixture asset');
  assert.equal(assets[0].url, `https://${HOST}/proxies/`);
  assert.equal(assets[0].headers.get('CF-Connecting-IP'), '192.0.2.1');
  assert.equal(assets[0].headers.get('X-Wolfe-Adapter-Signature'), null);
  assert.equal((await send('/proxies/', {method: 'HEAD'})).status, 200);
  const redirect = await send('/games/download/?q=keep');
  assert.equal(redirect.status, 301);
  assert.equal(redirect.headers.get('Location'), 'https://mc.example.com/launchers/?q=keep');
  assert.equal((await send('/games/others/')).status, 200);
  const archive = JSON.parse(await readFile(new URL('../data/archive-redirects.json', import.meta.url)));
  const [archivePath, row] = Object.entries(archive)[0];
  assert.equal((await send(archivePath)).headers.get('Location'), row.url);
  const before = assets.length;
  for (const path of ['/new', '/new/child/', '/bookmarks/new/', '/gamelib/new/',
    '/api/unknown', '/__ts/download/modal.js', '/__ts/download/prepare', '/site-assets/unknown.js']) {
    const result = await send(path);
    assert.equal(result.status, 404, path);
    assert.equal(result.headers.get('Cache-Control'), 'no-store', path);
  }
  assert.equal(assets.length, before);
  assert.equal((await send('/api/github/detail/owner/repo', {}, {...env, SITE_ORIGIN_KEY: ''})).status, 503);
  const originalFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, options) => {
    calls.push({url: String(url), ...options});
    return new Response('{"fixture":true}', {headers: {'Access-Control-Allow-Origin': '*'}});
  };
  try {
    const metadata = await send('/api/github/detail/owner/repo?x=1');
    assert.equal(metadata.status, 200);
    assert.equal(metadata.headers.get('Cache-Control'), 'private, no-store, max-age=0');
    assert.equal(metadata.headers.get('Vary'), 'Cookie');
    assert.equal(metadata.headers.get('Access-Control-Allow-Origin'), null);
    assert.equal(calls[0].url, 'https://sites-origin.example.com/nav/github/detail/owner/repo?x=1');
    assert.equal(calls[0].headers.get('X-Site-Origin-Key'), env.SITE_ORIGIN_KEY);
    assert.equal(calls[0].headers.get('X-Site-Client-IP'), '192.0.2.1');
    const manifest = JSON.parse(await readFile(new URL('../cloud/static-assets.json', import.meta.url)));
    const staticPath = manifest.external_links.path;
    const local = await send(staticPath, {}, {...env, SITE_ORIGIN_KEY: ''});
    assert.equal(local.status, 200);
    assert.equal(assets.at(-1).url, `https://${HOST}${staticPath}`);
    assert.equal(calls.length, 1, 'static assets must not contact the origin');
    assert.equal((await send('/site-assets/external-links.5e5d263a.js')).status, 404);
    const count = calls.length;
    const disabled = await send('/__ts/download/prepare', {method: 'POST', body: 'fixture'});
    assert.equal(disabled.status, 404);
    assert.equal(calls.length, count);
  } finally {
    globalThis.fetch = originalFetch;
  }
});
