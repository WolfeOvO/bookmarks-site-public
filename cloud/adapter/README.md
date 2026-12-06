# Repository-owned nav publication adapter

This code replaces the non-secret Pages build-source environment variables, not
Cloudflare credentials. It is scoped to `nav.example.com` and the authenticated
`cf-pages-nav-anchor.example.com` anchor; MC is not part of this adapter.

## Build and test without deployment

Use Python 3.12 and Node 22 on a GitHub-hosted runner:

```bash
python -m pip install -r requirements-cloud.txt
npm ci --ignore-scripts --no-audit --no-fund
npm test
bash build-pages.sh
```

`build-pages.sh` runs the existing content build, then uses the repository-local
esbuild 0.25.10 to produce the Advanced Mode `_worker.js`. Every request passes
through this wrapper (`_routes.json` includes `/*`), so a direct unsigned anchor
request cannot fetch an otherwise-static file. Missing or newly added Functions
routes fail the build rather than being silently omitted. Build receipts bind
the adapter sources, bundler version and output digest.

- `signed-request.mjs` preserves the existing v1 HMAC payload and 30-second window.
  It is byte-identical to the audited platform signing module.
- `wrapper.mjs` validates the anchor signature, restores the canonical host and
  visitor IP, and rejects other deployment hostnames. No new secret is generated.
- `nav-app.mjs` delegates to the original middleware and `ASSETS`; `/__ts/*` is 404.
- `cloud_postbuild.py` no longer injects Turnstile, matching current production.
- Existing GitHub metadata routes and redirect rules remain. External-links JS
  is a repository-owned static asset declared in `cloud/static-assets.json`,
  copied and hash-checked by postbuild and served through `ASSETS` after wrapper
  authentication. It does not contact the server's old `/nav/shared/` bridge.
  Unknown static paths and the retired asset URL return404.

Test keys and API responses in `qa/pages-adapter.test.mjs` are explicit fixtures,
not production keys or evidence of a real upstream request. The Python build test
executes that JS suite against the actual bundled worker without deploying it.
The external-link browser fixtures use Playwright from `requirements-test.txt`;
install Chromium with `python -m playwright install chromium`, then run
`python -m unittest discover -s qa -p test_external_links_browser.py -v`.
They intercept every page/request (including example external destinations),
exercise real new tabs and preserve URL/Referer, dynamic updates and download
exceptions. These are fixture checks, not a claim that production changed.

## Public-source build is not a production activation

This public repository has independent Git history and no production deployment
integration, source-refresh schedule, deploy hook or copied secrets. Its workflow
only tests and builds the public data edition with read-only repository
permissions. Offline/imported production datasets are not distributed; their
navigation pages are explicit link-only notices. Publishing this repository does
not change the production Pages project, backend or private source repository.

Before an authorized cutover, read the exact project configuration again. The
future Pages build command is:

```bash
python -m pip install -r requirements-cloud.txt && npm ci --ignore-scripts --no-audit --no-fund && bash build-pages.sh
```

Select a tested Node 22 runtime and keep `PAGES_ADAPTER_KEY`, `SITE_ORIGIN_KEY`,
`fail_open=false`, the authenticated anchor and the existing CDN/SaaS topology.
Do not append the old `CF_ADAPTER_BUILD_SOURCE` execution to this entrypoint.
Remove `CF_ADAPTER_BUILD_SOURCE`, `CF_ADAPTER_SIGNED_SOURCE`,
`CF_ADAPTER_WRAPPER_SOURCE` and the unused label only after the repository build
and formal deployment have been accepted, using an explicit configuration change
and readback. None of those platform settings is changed by this repository work.

## Audited source provenance

The source-only audit recorded these SHA256 values (no secret values):

- Platform Python overlay: `1ab07eaa486d8ab0ed05a1a7f059fc75b3063933bd331cad3f7da99dd121a68e`
- Signing module: `329ecc93d5c282b8cc1931020652cb886e4468d8fad100a0212530b7abb56df7`
- Wrapper template: `87d7e35b2857c588221a33f9c7e8722ac9b3aab0fc12222d4abd71658e690e25`

The Python overlay is replaced by explicit repository files and a pinned local
bundler. Wrapper changes are fixed nav host constants, the repository app import,
and explicit rejection of unknown deployment hostnames; signing is unchanged.
