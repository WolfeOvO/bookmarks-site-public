import {classify} from '../cloud/router.mjs';
import archiveRedirects from '../data/archive-redirects.json';

const retired = ['/new', '/bookmarks/new', '/gamelib/new'];
const archive = new Map(Object.entries(archiveRedirects).flatMap(([path, row]) =>
  [path, path.replace(/\/$/, ''), path + 'index.html'].map(alias => [alias.toLowerCase(), row.url])));
const mcPages = {
  '': '', download: 'launchers/', official: 'guide/official/', wiki: 'guide/wiki/',
  mods: 'guide/mods/', tools: 'guide/tools/', clients: 'guide/clients/',
  server: 'guide/server/', find: 'guide/find/', dev: 'guide/dev/',
  community: 'guide/community/', videos: 'guide/videos/',
};

export async function onRequest(context) {
  const {request, env} = context;
  const url = new URL(request.url);
  if (retired.some(prefix => url.pathname === prefix || url.pathname.startsWith(prefix + '/'))) {
    return new Response('Not found', {status: 404, headers: {'Cache-Control': 'no-store'}});
  }
  let decoded;
  try { decoded = decodeURIComponent(url.pathname); }
  catch { return new Response('Invalid path', {status: 400}); }
  const destination = archive.get(decoded.toLowerCase());
  if (destination) return Response.redirect(destination, 301);
  const game = decoded.match(/^\/games(?:\/([^/]*))?\/?$/);
  if (game && Object.hasOwn(mcPages, game[1] || '')) {
    return Response.redirect('https://mc.example.com/' + mcPages[game[1] || ''] + url.search, 301);
  }
  const route = classify(url.pathname, request.method);
  if (!route) {
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/__ts/') || url.pathname.startsWith('/site-assets/')) {
      return new Response('Not found', {status: 404, headers: {'Cache-Control': 'no-store'}});
    }
    return context.next();
  }
  if (route.kind === 'static') return context.next();
  if (!env.SITE_ORIGIN_KEY) {
    return new Response('Dynamic origin not configured', {status: 503, headers: {'Cache-Control': 'no-store'}});
  }
  const upstream = new URL('https://sites-origin.example.com/nav/' + route.kind + route.path);
  upstream.search = url.search;
  const headers = new Headers();
  for (const name of ['accept', 'accept-language', 'content-type', 'user-agent', 'cookie', 'origin', 'referer']) {
    if (request.headers.has(name)) headers.set(name, request.headers.get(name));
  }
  headers.set('X-Site-Origin-Key', env.SITE_ORIGIN_KEY);
  headers.set('X-Site-Client-IP', request.headers.get('CF-Connecting-IP') || '');
  const response = await fetch(upstream, {
    method: request.method, headers, redirect: 'manual',
    body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body,
  });
  const result = new Response(response.body, response);
  result.headers.set('Cache-Control', 'private, no-store, max-age=0');
  result.headers.set('Vary', 'Cookie');
  result.headers.delete('Access-Control-Allow-Origin');
  return result;
}
