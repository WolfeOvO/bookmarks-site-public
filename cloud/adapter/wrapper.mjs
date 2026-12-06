import app from './nav-app.mjs';
import {verifyRequest} from './signed-request.mjs';

const PUBLIC_HOST = 'nav.example.com';
const ANCHOR_HOST = 'cf-pages-nav-anchor.example.com';
export default {
  async fetch(request, env, ctx) {
    let canonical = request;
    const hostname = new URL(request.url).hostname;
    if (hostname === ANCHOR_HOST) {
      canonical = await verifyRequest(request, env.PAGES_ADAPTER_KEY, PUBLIC_HOST);
      if (!canonical) return new Response('Not found', {status: 404, headers: {'Cache-Control': 'no-store'}});
    } else if (hostname !== PUBLIC_HOST) {
      return new Response('Not found', {status: 404, headers: {'Cache-Control': 'no-store'}});
    }
    return app.fetch(canonical, env, ctx);
  },
};
