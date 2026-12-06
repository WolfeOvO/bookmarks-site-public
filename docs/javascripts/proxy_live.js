const inflight = new Map()
// 浏览器直连 api.github.com 时，未认证额度仅 60 次/小时/IP，卡片一多必然 403。
// 线上把读取切到本站同源代理 /api/github/（服务端凭据，无缓存），默认值仅供 Node 测试使用。
let apiBase = 'https://api.github.com'
let rawProxyBase = ''
export function configureLiveSource(options = {}) {
  if (typeof options.apiBase === 'string' && options.apiBase) apiBase = options.apiBase.replace(/\/+$/, '')
  if (typeof options.rawProxyBase === 'string') rawProxyBase = options.rawProxyBase.replace(/\/+$/, '')
}
const OS = ['Windows', 'macOS', 'Linux', 'Android', 'iOS', 'iPadOS', 'tvOS', 'HarmonyOS NEXT', 'SteamOS', 'FreeBSD', 'OpenWrt', 'Asuswrt-Merlin', 'Android Root', 'Web', 'Chrome', 'Firefox', 'Edge']
const ignoredAsset = /(?:\.zsync$|\.dgst$|\.sha(?:1|256|512)(?:sum)?$|checksums?|\.sig$|\.asc$|symbols?\.zip$|^(?:latest|update)[^/]*\.(?:json|ya?ml)$)/i
const invalidURL = /[\s"'<>\\]/
const safeURL = value => {
  if (typeof value !== 'string' || invalidURL.test(value)) return ''
  try { const u = new URL(value); return ['https:', 'http:'].includes(u.protocol) ? value : '' } catch { return '' }
}
function repository(entry) {
  for (const value of [entry.repository, entry.url]) {
    if (!safeURL(value)) continue
    const url = new URL(value)
    const [owner, repo] = url.pathname.split('/').filter(Boolean)
    if (url.hostname === 'github.com' && /^[\w-]+$/.test(owner || '') && /^[\w.-]+$/.test(repo || '')) return `${owner}/${repo.replace(/\.git$/, '')}`
  }
  return ''
}
export function liveSource(entry) {
  const repo = repository(entry)
  if (repo) return { kind: 'github', url: `${apiBase}/repos/${repo}/releases?per_page=5`, repoUrl: `${apiBase}/repos/${repo}`, label: 'GitHub Releases' }
  for (const value of [entry.app_store_url, entry.url]) {
    if (!safeURL(value)) continue
    const u = new URL(value), id = u.pathname.match(/\/id(\d+)(?:\/|$)/)?.[1]
    if (u.hostname === 'apps.apple.com' && id) {
      const country = u.pathname.split('/')[1]
      return { kind: 'appstore', url: `https://itunes.apple.com/lookup?id=${id}&country=${/^[a-z]{2}$/.test(country) ? country : 'us'}`, label: 'Apple App Store' }
    }
  }
  return null
}
export function selectRelease(releases) {
  if (!Array.isArray(releases)) throw new Error('发布接口格式异常')
  const rows = releases.filter(r => r && !r.draft)
  const stable = rows.filter(r => !r.prerelease)
  const named = stable.filter(r => !/^(?:rolling|autobuild|latest|nightly)$/i.test(r.tag_name || ''))
  const candidates = named.length ? named : stable.length ? stable : rows
  return [...candidates].sort((a,b) => String(b.published_at || '').localeCompare(String(a.published_at || '')))[0] || null
}
function plainText(text) {
  return String(text || '').replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '').replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, '')
    .replace(/<\/(?:p|li|tr|h[1-6]|div|section)>|<br\s*\/?\s*>/gi, '\n').replace(/<[^>]*>/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g,'').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/(?<!\w)[*_]|[*_](?!\w)|`/g, '').replace(/&nbsp;|&#160;/g, ' ').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
}
function architectures(text, platform) {
  const result = []
  const tokens = String(text).match(/arm64-v8a|armeabi-v7a|x86_64|x86-64|amd64|aarch64|arm64|armv7|armhf|x64|i[3-6]86|x86|ia32|riscv64|loong64|mips64|mips|intel|apple(?: silicon)?|universal/gi) || []
  for (let token of tokens) {
    token = token.toLowerCase()
    let value = token
    if (['amd64','x86_64','x86-64','x64','intel'].includes(token)) value = platform === 'Android' && token === 'x86_64' ? 'x86_64' : 'x64'
    if (['aarch64','arm64','apple','apple silicon'].includes(token)) value = 'arm64'
    if (['armhf','armv7'].includes(token)) value = 'armv7'
    if (/^i[3-6]86$/.test(token) || token === 'ia32') value = 'x86'
    if (token === 'universal') value = '通用包'
    if (!result.includes(value)) result.push(value)
  }
  return result
}
const osName = {Windows:'Windows',macOS:'(?:macOS|MacOS|Mac OS(?: X)?)',Linux:'(?:Linux|Debian|Ubuntu|Fedora|Redhat|RHEL|CentOS|glibc)',Android:'Android',iOS:'iOS',iPadOS:'iPadOS',tvOS:'tvOS',FreeBSD:'FreeBSD',OpenWrt:'OpenWrt'}
export function extractRequirements(text, allowed = OS) {
  const source = plainText(text), result = []
  for (const platform of allowed) {
    if (!osName[platform]) continue
    const name = osName[platform]
    const minimumPattern = new RegExp(`(${name})\\s*(?:>=|≥)?\\s*(\\d+(?:[.]\\d+)*)\\s*(?:[+]|及以上|及更高|以上|and later|and above|or later|or higher)`, 'gi')
    const minima = []
    for (const line of source.split('\n')) {
    if (/recommend|建议|推荐|build dependency/i.test(line)) continue
      const unsupportedWindows=line.match(/Windows\s*7[^\n]{0,80}(?:no longer supports?|not supported|不再支持)/i)
      if(platform==='Windows' && unsupportedWindows) {
        const target=line.match(/(?:upgrade|升级至)\s*(?:Windows\s*)?(10|11)(?:\s*[/／]\s*(?:Windows\s*)?(\d+))?/i)
        minima.push(`Windows ${target?.[1] || '10'}+`)
      }
      for (const match of line.matchAll(minimumPattern)) {
        const label = platform === 'Linux' ? match[1] : platform
        const value = `${label} ${match[2]}+`
        if (!minima.includes(value)) minima.push(value)
      }
    }
    const segments = []
    for (const line of source.split('\n')) {
      for (const match of line.matchAll(new RegExp(`\\b${name}\\b`, 'gi'))) {
        const tail = line.slice(match.index + match[0].length)
        const end = tail.search(/\bWindows\b|\bmacOS\b|\bLinux\b|\bAndroid\b|\biOS\b|\btvOS\b/i)
        segments.push(tail.slice(0, end < 0 ? undefined : end))
      }
    }
    if (allowed.length === 1 && platform === 'Android') segments.push(...source.split('\n').filter(line=>/Architecture|架构/.test(line)))
    const arch = architectures(segments.join(' '), platform)
    if (minima.length || arch.length) result.push({platform,minimum:minima.join('；'),architectures:arch})
  }
  return result
}
function filePlatform(name) {
  if (/openwrt|luci-|[.]ipk$/i.test(name)) return 'OpenWrt'
  if (/android|[.]apk$|[.]aab$/i.test(name)) return 'Android'
  if (/windows|win32|win64|[.]exe$|[.]msi$|[.]msix$/i.test(name)) return 'Windows'
  if (/macos|darwin|osx|[.]dmg$|[.]pkg$|[.]app[.]tar[.](?:gz|xz|zst)$/i.test(name)) return 'macOS'
  if (/freebsd|fbsd/i.test(name)) return 'FreeBSD'
  if (/linux|[.]deb$|[.]rpm$|[.]appimage(?:[.]tar[.](?:gz|xz|zst))?$|[.]pkg[.]tar/i.test(name)) return 'Linux'
  if (/[.]ipa$|iphoneos/i.test(name)) return 'iOS'
  if (/[.]hap$/i.test(name)) return 'HarmonyOS NEXT'
  return ''
}
function fileInfo(file) {
  const platform = filePlatform(file.name), arch = architectures(file.name, platform)
  if (!arch.length && /(?:^|[-_.])(?:x86[_-]?64|amd64|64)(?:[-_.]|$)/i.test(file.name) && !/(?:arm64|aarch64|loong64|riscv64|mips64)/i.test(file.name)) arch.push('x64')
  if (!arch.length && /(?:^|[-_.])(?:i386|i686|x86|86|32)(?:[-_.]|$)/i.test(file.name)) arch.push('x86')
  return {...file,platform,architectures:arch}
}
export function assetCompatibility(files) {
  const map = new Map()
  for (const input of files || []) {
    const info = fileInfo(typeof input === 'string' ? {name:input} : input)
    if (!info.platform) continue
    if (!map.has(info.platform)) map.set(info.platform,new Set())
    for (const arch of info.architectures) map.get(info.platform).add(arch)
  }
  return [...map].map(([platform,arch])=>({platform,architectures:[...arch]}))
}
export function filterLiveAssets(files, platform = 'all') {
  const rows = (files || []).filter(f => f?.name && safeURL(f.url) && !ignoredAsset.test(f.name)).map(fileInfo)
  if (platform === 'all') return rows
  const alias = {iPadOS:'iOS',SteamOS:'Linux','Android Root':'Android'}[platform] || platform
  return rows.filter(f=>f.platform === alias || !OS.includes(platform))
}
// 页面不在任何时刻展示“预存数据”：未读取成功之前，版本/日期/许可证/安装包/兼容性一律为空，
// 由界面显示“尚未读取”；只有请求真正返回后才呈现官方数据。
export function catalogDetails(entry) {
  return {
    live:false,hasLiveData:false,sourceKind:'none',sourceLabel:'尚未读取',sourceUrl:entry.source_url || entry.url,
    releaseUrl:entry.release_url || entry.download_url || '',fetchedAt:'',
    version:'',releaseDate:'',prerelease:false,
    body:'',projectStatus:'',license:'',homepage:entry.homepage || '',pushedAt:'',files:[],
    filesSource:'none',releaseSource:'none',repoSource:'none',compatibility:[],requirementsSource:'none',
    minimumSystemRequirements:[],supportedPlatforms:entry.platforms || [],warnings:[]
  }
}
const viaRawProxy = url => rawProxyBase ? `${rawProxyBase}/raw?url=${encodeURIComponent(url)}` : url
const httpHint = status => status === 403 ? '接口限流或拒绝访问' : status === 404 ? '资源不存在' : status === 429 ? '请求过多' : status >= 500 ? '上游服务异常' : ''
async function request(fetchImpl,url,json=true,force=false) {
  const response = await fetchImpl(url,{headers:{Accept:json?'application/json':'text/plain'},credentials:'omit',cache:force?'no-store':'default',signal:AbortSignal.timeout(20000)})
  if(!response.ok) {
    let cause=''
    try { const body = json ? await response.json() : await response.text(); cause = typeof body==='string' ? body : (body?.message || '') } catch {}
    const hint=httpHint(response.status)
    throw new Error(`HTTP ${response.status}${hint?` · ${hint}`:''}${cause?`（${String(cause).slice(0,90)}）`:''}`)
  }
  return json ? response.json() : response.text()
}
function rawReadme(entry,repo) {
  const value=entry.requirements_raw_url || entry.requirements_doc_url || entry.requirements_source_url
  if(safeURL(value)) {
    const url=new URL(value)
    if(url.hostname==='github.com' && url.pathname.startsWith('/wiki/')) return value.replace('github.com/wiki/','raw.githubusercontent.com/wiki/')
    return value
  }
  const sourceValue=entry.source_url
  if(safeURL(sourceValue)) {
    const u=new URL(sourceValue), parts=u.pathname.split('/').filter(Boolean)
    if(u.hostname==='github.com' && parts[2]==='blob' && /readme[^/]*[.]md$/i.test(parts.at(-1))) return `https://raw.githubusercontent.com/${parts[0]}/${parts[1]}/${parts.slice(3).join('/')}`
  }
  return repo?.default_branch ? `https://raw.githubusercontent.com/${repository(entry)}/${repo.default_branch}/README.md` : ''
}
const message = (part,error) => `${part}读取失败（${error.message || '网络错误'}）。`
async function githubDetails(entry,source,fetchImpl,now,force) {
  const snap=catalogDetails(entry), [releaseResult,repoResult] = await Promise.allSettled([request(fetchImpl,source.url,true,force),request(fetchImpl,source.repoUrl,true,force)])
  let release=null,repo=null;const warnings=[]
  try { if(releaseResult.status==='rejected') throw releaseResult.reason; release=selectRelease(releaseResult.value) } catch(e) { warnings.push(message('最新发行',e)) }
  if(repoResult.status==='fulfilled' && !Array.isArray(repoResult.value)) repo=repoResult.value
  else warnings.push(message('仓库状态',repoResult.reason || new Error('返回格式异常')))
  if(!release && releaseResult.status==='fulfilled') warnings.push('此仓库当前没有公开发行。')
  const raw=rawReadme(entry,repo)
  let compatibility=snap.compatibility,requirementsSource='snapshot'
  if(raw) {
    try {
      const text=await request(fetchImpl,viaRawProxy(raw),false,force)
      const extracted=extractRequirements(text,entry.platforms || [])
      if(extracted.length) {
        compatibility=extracted.map(c=>({...c,sourceUrl:entry.requirements_source_url || raw,live:true}))
        requirementsSource='live'
      }
    } catch(e) { if(!/HTTP 404/.test(String(e?.message||''))) warnings.push(message('兼容性文档',e)) }
  }
  const files = release ? filterLiveAssets((release.assets || []).map(a=>({name:a.name,url:a.browser_download_url,size:a.size}))) : snap.files
  const hasLiveData=!!repo || releaseResult.status==='fulfilled' || requirementsSource==='live'
  return {...snap,live:hasLiveData && !warnings.length,hasLiveData,sourceKind:'github',sourceLabel:warnings.length?'部分实时 · 目录回退':'GitHub 官方仓库',
    sourceUrl:repo?.html_url || entry.repository || entry.url,releaseUrl:safeURL(release?.html_url) || snap.releaseUrl,
    version:release?.tag_name || (releaseResult.status==='rejected'?snap.version:''),
    releaseDate:release?.published_at?.slice(0,10) || (releaseResult.status==='rejected'?snap.releaseDate:''),prerelease:release?!!release.prerelease:snap.prerelease,
    body:release?.body || '',projectStatus:repo?repo.archived?'已归档':(['已归档'].includes(entry.status)?'公开仓库':entry.status):snap.projectStatus,
    license:repo?(repo.license?.spdx_id && repo.license.spdx_id!=='NOASSERTION'?repo.license.spdx_id:'未声明标准许可证'):snap.license,
    homepage:safeURL(repo?.homepage)||snap.homepage,pushedAt:repo?.pushed_at?.slice(0,10)||'',files,
    releaseSource:release?'live':'snapshot',filesSource:release?'live':'snapshot',repoSource:repo?'live':'snapshot',
    compatibility,minimumSystemRequirements:compatibility.filter(c=>c.minimum).map(c=>c.minimum),requirementsSource,
    fetchedAt:hasLiveData?new Date(now()).toISOString():'',warnings}
}
async function appleDetails(entry,source,fetchImpl,now,force) {
  const payload=await request(fetchImpl,source.url,true,force),id=new URL(source.url).searchParams.get('id')
  const app=payload.results?.find(a=>String(a.trackId)===id)
  if(!app) throw new Error('商店未找到对应应用')
  const platform=app.kind==='mac-software'?'macOS':'iOS',minimum=app.minimumOsVersion?`${platform} ${app.minimumOsVersion}+`:''
  const sourceUrl=safeURL(app.trackViewUrl)||entry.url
  return {...catalogDetails(entry),live:true,hasLiveData:true,sourceKind:'appstore',sourceLabel:'Apple App Store',sourceUrl,releaseUrl:sourceUrl,
    version:app.version||'',releaseDate:(app.currentVersionReleaseDate||'').slice(0,10),body:app.releaseNotes||'',prerelease:false,
    projectStatus:'商店在架',fetchedAt:new Date(now()).toISOString(),files:[],filesSource:'live',releaseSource:'live',
    compatibility:minimum?[{platform,minimum,architectures:[],sourceUrl,live:true}]:[],
    minimumSystemRequirements:minimum?[minimum]:[],requirementsSource:'live',warnings:[]}
}
export async function getLiveDetails(entry,options={}) {
  const source=liveSource(entry),snap=catalogDetails(entry),now=options.now||Date.now,fetchImpl=options.fetchImpl||globalThis.fetch
  if(!source) return {...snap,warnings:['此条目从官网或发布频道收录；暂不支持自动读取，使用官方入口查看更新。']}
  const key=`proxy-live-v2:${entry.id}:${source.url}`
  if(inflight.has(key)) return inflight.get(key)
  const task=(async()=>{
    try {
      const value=source.kind==='github'?await githubDetails(entry,source,fetchImpl,now,!!options.force):await appleDetails(entry,source,fetchImpl,now,!!options.force)
      return {...value,fromCache:false}
    } catch(e) {
      return {...snap,live:false,hasLiveData:false,sourceLabel:'读取失败',warnings:[message('实时来源',e)],fromCache:false}
    }
  })()
  inflight.set(key,task)
  try{return await task}finally{if(inflight.get(key)===task)inflight.delete(key)}
}
