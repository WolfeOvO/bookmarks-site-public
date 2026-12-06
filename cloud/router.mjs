import assets from './static-assets.json' with {type: 'json'};

const REPO = '[A-Za-z0-9_.-]+';
const githubRoute = new RegExp(`^/(?:detail|repos)/${REPO}/${REPO}(?:/releases(?:/latest|/tags/[^/]+)?)?$`);

export function classify(path, method) {
  if (path.includes('..') || path.includes('%') || path.includes('\\')) return null;
  if (path.startsWith('/api/github/') && ['GET', 'HEAD'].includes(method)) {
    const suffix = path.slice('/api/github'.length);
    if (['/batch', '/assetcounts', '/healthz'].includes(suffix) || githubRoute.test(suffix)) {
      return {kind: 'github', path: suffix};
    }
  }
  if (path === assets.external_links.path && ['GET', 'HEAD'].includes(method)) {
    return {kind: 'static', path};
  }
  return null;
}
