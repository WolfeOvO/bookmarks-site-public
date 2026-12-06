import {onRequest} from '../../functions/_middleware.js';

export default {
  fetch(request, env, ctx) {
    if (new URL(request.url).pathname.startsWith('/__ts/')) {
      return new Response('Not found', {status: 404, headers: {'Cache-Control': 'no-store'}});
    }
    return onRequest({
      request, env,
      next: () => env.ASSETS.fetch(request),
      waitUntil: promise => ctx.waitUntil(promise),
    });
  },
};
