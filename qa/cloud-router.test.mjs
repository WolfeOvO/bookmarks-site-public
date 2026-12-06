import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync} from 'node:fs';
import assets from '../cloud/static-assets.json' with {type: 'json'};

test('cloud router handles only declared dynamic paths', async () => {
  assert.ok(existsSync(new URL('../cloud/router.mjs', import.meta.url)), 'missing cloud request router');
  const {classify} = await import('../cloud/router.mjs');
  assert.deepEqual(classify('/api/github/detail/owner/repo', 'GET'), {kind:'github', path:'/detail/owner/repo'});
  assert.deepEqual(classify('/api/github/assetcounts', 'GET'), {kind:'github', path:'/assetcounts'});
  assert.equal(classify('/__ts/download/prepare', 'POST'), null);
  assert.equal(classify('/__ts/check', 'GET'), null);
  assert.equal(classify('/api/github/../../admin', 'GET'), null);
  assert.equal(classify('/api/github/detail/owner/repo', 'POST'), null);
  assert.equal(classify('/api/dl/increment', 'POST'), null);
  assert.equal(classify('/__ts/verify', 'POST'), null);
});

test('nav does not declare any legacy Turnstile route', async () => {
  const {classify} = await import('../cloud/router.mjs');
  for (const path of ['/__ts/download/modal.js', '/__ts/download/modal.css',
    '/__ts/download/prepare', '/__ts/download/verify', '/__ts/download/commit']) {
    for (const method of ['GET', 'HEAD', 'POST']) {
      assert.equal(classify(path, method), null, `${method} ${path}`);
    }
  }
});

test('only the manifest-owned static file is served without dynamic origin', async () => {
  const {classify} = await import('../cloud/router.mjs');
  for (const method of ['GET', 'HEAD']) {
    assert.deepEqual(classify(assets.external_links.path, method),
      {kind: 'static', path: assets.external_links.path});
  }
  assert.equal(classify(assets.external_links.path, 'POST'), null);
  assert.equal(classify('/site-assets/external-links.5e5d263a.js', 'GET'), null);
  assert.equal(classify('/site-assets/unknown.js', 'GET'), null);
  assert.equal(classify('/site-assets/%2e%2e/private', 'GET'), null);
});
