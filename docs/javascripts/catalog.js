// 代理目录的浏览器层：过滤、排序、按需读取官方数据。
// 静态卡片由构建期 Hook 渲染（hooks/catalog.py），这里只做交互，不做水合。
import { configureLiveSource, getLiveDetails, liveSource, catalogDetails, filterLiveAssets } from './proxy_live.js'
import { renderReleaseNotes } from './release-notes.js'

configureLiveSource({ apiBase: '/api/github', rawProxyBase: '/api/github' })

const HISTORICAL = ['已归档', '停止维护']
const MAX_CONCURRENCY = 4
let active = 0
const waiters = []
const acquire = () => new Promise(resolve => {
  if (active < MAX_CONCURRENCY) { active++; resolve(); return }
  waiters.push(() => { active++; resolve() })
})
const release = () => {
  active = Math.max(0, active - 1)
  const next = waiters.shift()
  if (next) next()
}

const normalize = value => (value || '').normalize('NFKC').toLocaleLowerCase()
  .replace(/安卓/g, ' android ').replace(/鸿蒙/g, ' harmonyos ').replace(/苹果/g, ' apple ')
  .replace(/[^\p{L}\p{N}]+/gu, ' ').trim().replace(/\s+/g, ' ')
const compact = value => normalize(value).replace(/\s/g, '')
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
const safeUrl = value => /^https?:\/\//i.test(value || '') && !/[\s"'<>\\]/.test(value) ? value : ''
const link = (href, text, cls = 'detail-link') => safeUrl(href)
  ? `<a class="${cls}" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(text)} <span aria-hidden="true">↗</span></a>` : ''

const sourceButton = entry => liveSource(entry)?.kind === 'appstore' ? '应用商店' : entry.repository ? '官方仓库' : '官方来源'
const releaseButton = entry => liveSource(entry)?.kind === 'appstore' ? '商店详情' : '发布说明'
const iconDescription = entry => entry.icon_kind === 'project' ? '项目 / 开发者头像' : entry.icon_kind === 'site' ? '官方站点图标' : '官方仓库 / 应用商店图标'
const isHistorical = entry => HISTORICAL.includes(entry.status)
const sizeLabel = size => !size ? '' : size < 1024 ** 2 ? `${Math.ceil(size / 1024)} KB` : `${(size / 1024 ** 2).toFixed(1)} MB`

function architectureSummary(details) {
  const rows = new Map()
  for (const file of details.files || []) {
    if (!file.platform || !file.architectures?.length) continue
    if (!rows.has(file.platform)) rows.set(file.platform, new Set())
    file.architectures.forEach(a => rows.get(file.platform).add(a))
  }
  return [...rows].map(([platform, archs]) => `${platform} ${[...archs].join(' / ')}`)
}

function detailTime(details) {
  if (!details.fetchedAt) return ''
  return new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(details.fetchedAt)) + ' (UTC+8)'
}

function detailsMarkup(entry, details, { loading = false, error = false, platform = 'all' } = {}) {
  const pending = loading ? '正在读取…' : '尚未读取'
  const sourceLabel = loading ? '正在读取官方来源…' : details.sourceLabel
  const time = detailTime(details)
  const warnings = [...(details.warnings || [])]
  if (error) warnings.push('详情读取失败，请刷新重试或访问官方来源。')
  const minimums = (details.compatibility || []).filter(row => row.minimum)
  const arch = architectureSummary(details)
  const files = filterLiveAssets(details.files || [], platform)
  const notes = details.body
    ? `<section class="release-notes"><div class="detail-section-heading"><h3>本次发布说明</h3><span class="data-badge">${esc(details.version)}</span></div><div class="release-markdown">${renderReleaseNotes(details.body, entry.repository || details.sourceUrl || entry.url)}</div></section>`
    : ''
  const related = (entry.related_links || []).length
    ? `<div class="related-links">${entry.related_links.map(l => link(l.url, l.name)).join('')}</div>` : ''
  return `
  <div class="live-source-line" aria-live="polite">
    <div class="source-meta"><strong>${esc(sourceLabel)}</strong>${time ? `<span>${esc(time)}</span>` : ''}</div>
    ${liveSource(entry) ? `<button type="button" class="refresh-source"${loading ? ' disabled' : ''} data-action="refresh" aria-label="重新读取 ${esc(entry.name)} 的官方详情"><span aria-hidden="true">↻</span>${loading ? '读取中' : '刷新来源'}</button>` : ''}
  </div>
  ${warnings.length ? `<p class="source-warning">${esc(warnings.join(' '))}</p>` : ''}
  <div class="details-table-wrap"><table class="details-table" aria-label="${esc(entry.name)} 详细资料"><tbody>
    <tr><th scope="row">项目状态</th><td><div class="value-actions"><div class="field-value"><span>${esc(details.projectStatus || pending)}</span>${details.pushedAt ? `<small>仓库最近更新 ${esc(details.pushedAt)}</small>` : ''}${isHistorical(entry) ? '<small>使用前请核对后继项目及兼容性。</small>' : ''}</div>${link(details.sourceUrl, sourceButton(entry))}</div></td></tr>
    <tr><th scope="row">版本</th><td><div class="value-actions"><div class="field-value"><div class="value-badges"><strong>${esc(details.version || pending)}</strong>${details.prerelease ? '<span class="data-badge">预发布</span>' : ''}${details.releaseSource === 'live' ? '<span class="data-badge is-live">实时</span>' : ''}</div>${details.releaseDate ? `<small>发布于 ${esc(details.releaseDate)}</small>` : ''}</div>${link(details.releaseUrl, releaseButton(entry))}</div></td></tr>
    <tr><th scope="row">许可证</th><td>${esc(details.license || (loading ? '正在读取…' : '尚未读取'))}</td></tr>
    <tr><th scope="row">支持平台</th><td><div class="value-badges">${(details.supportedPlatforms || []).length ? details.supportedPlatforms.map(p => `<span class="data-badge">${esc(p)}</span>`).join('') : '<span>目录未标注</span>'}</div></td></tr>
    <tr><th scope="row">最低系统版本</th><td>${minimums.length
      ? `<div class="field-list">${minimums.map(row => `<div class="value-actions"><span class="field-value">${esc(row.minimum)}</span>${link(row.sourceUrl, '官方文档')}</div>`).join('')}</div>`
      : `<div class="value-actions"><span class="field-value muted">${esc(pending === '正在读取…' ? pending : '尚未读取官方最低系统版本')}</span>${link(entry.requirements_source_url || entry.requirements_doc_url || entry.source_url, '安装文档')}</div>`}</td></tr>
    <tr><th scope="row">发布包架构</th><td>${arch.length ? `<div class="field-value">${arch.map(row => `<span>${esc(row)}</span>`).join('')}<small>根据发布附件名称识别。</small></div>` : `<span class="muted">${esc(pending === '正在读取…' ? pending : '尚未读取发布包架构')}</span>`}</td></tr>
    ${(entry.aliases || []).length ? `<tr><th scope="row">别名</th><td>${esc(entry.aliases.join(' · '))}</td></tr>` : ''}
    <tr><th scope="row">图标来源</th><td><div class="value-actions"><span class="field-value">${esc(iconDescription(entry))}</span>${link(entry.icon_source, '查看来源')}</div></td></tr>
  </tbody></table></div>
  <section class="download-files" aria-label="${esc(entry.name)} 安装包">
    <div class="detail-section-heading"><h3>${platform === 'all' ? '官方安装包与附件' : `${esc(platform)} 安装包`}${files.length ? `<span class="file-count">${files.length}</span>` : ''}</h3>${link(details.releaseUrl, releaseButton(entry))}</div>
    <p class="download-note">${details.filesSource === 'live' ? '来自当前官方发布' : (loading ? '正在读取官方发布…' : '尚未读取官方发布包')}</p>
    ${files.length ? `<div class="packages-table-wrap"><table class="packages-table" aria-label="${esc(entry.name)} 发布附件"><thead><tr><th scope="col">文件</th><th scope="col">平台 / 架构</th><th scope="col">大小</th><th scope="col">下载</th></tr></thead><tbody>
      ${files.map(file => `<tr><td class="package-name" data-label="文件"><span>${esc(file.name)}</span></td><td class="package-platform" data-label="平台 / 架构"><div class="package-meta"><span>${esc(file.platform || '未注明平台')}</span>${file.architectures?.length ? `<small>${esc(file.architectures.join(' / '))}</small>` : ''}</div></td><td class="package-size" data-label="大小">${esc(sizeLabel(file.size) || '—')}</td><td class="package-action" data-label="下载">${link(file.url, '下载', 'detail-link download-button')}</td></tr>`).join('')}
    </tbody></table></div>` : `<p class="download-empty">${details.sourceKind === 'appstore' ? '通过应用商店安装此软件。' : (!details.hasLiveData ? (loading ? '正在读取官方发布…' : '尚未读取官方发布包') : '当前平台没有可读取的安装包，可访问官方发布页。')}</p>`}
  </section>
  ${notes}
  ${related}`
}

function setupCatalog(root) {
  const dataEl = root.querySelector('script[data-role="catalog-data"]')
  const entries = new Map((JSON.parse(dataEl?.textContent || '[]')).map(e => [e.id, e]))
  const cards = [...root.querySelectorAll('.catalog-entry')]
  const groups = [...root.querySelectorAll('.catalog-group')]
  const controls = {
    query: root.querySelector('[data-filter="query"]'),
    platform: root.querySelector('[data-filter="platform"]'),
    group: root.querySelector('[data-filter="group"]'),
    family: root.querySelector('[data-filter="family"]'),
    sort: root.querySelector('[data-filter="sort"]'),
    historical: root.querySelector('[data-filter="historical"]'),
  }
  const countEl = root.querySelector('[data-role="visible"]')
  const emptyEl = root.querySelector('.catalog-empty')
  const shortcuts = root.querySelector('.category-shortcuts')
  const scopeNote = root.querySelector('[data-role="scope"]')
  const defaultGroup = root.dataset.group || 'all'
  const total = cards.length
  const cache = new Map()
  cards.forEach((card, index) => { card.dataset.index = String(index) })
  const detailOf = id => cache.get(id)?.details || catalogDetails(entries.get(id) || {})
  const loadingOf = id => !!cache.get(id)?.loading

  const apply = () => {
    const query = normalize(controls.query?.value || '')
    const compactQuery = compact(query)
    const platform = controls.platform?.value || 'all'
    const group = controls.group?.value || defaultGroup
    const family = controls.family?.value || 'all'
    const hideHistorical = !!controls.historical?.checked
    let visible = 0
    for (const card of cards) {
      const hit = (!compactQuery || card.dataset.compact.includes(compactQuery)) ||
        query.split(' ').every(term => card.dataset.search.includes(term))
      const ok = hit
        && (platform === 'all' || card.dataset.platforms.split('|').includes(platform))
        && (group === 'all' || card.dataset.group === group || matchesGroupCard(card, group))
        && (family === 'all' || card.dataset.family === family)
        && (!hideHistorical || !HISTORICAL.includes(card.dataset.status))
      card.hidden = !ok
      if (ok) visible++
    }
    for (const section of groups) {
      const shown = [...section.querySelectorAll('.catalog-entry')].filter(c => !c.hidden).length
      section.hidden = shown === 0
      const badge = section.querySelector('.group-count')
      if (badge) badge.textContent = `${shown} 项`
    }
    if (countEl) countEl.textContent = String(visible)
    if (emptyEl) emptyEl.hidden = visible !== 0
    if (shortcuts) shortcuts.hidden = visible !== total
    if (scopeNote) {
      const filtering = !!query || platform !== 'all' || family !== 'all' || hideHistorical || group !== defaultGroup
      scopeNote.hidden = true
      if (filtering) { scopeNote.hidden = false; scopeNote.textContent = `${visible} / ${total} 个独立项目符合当前筛选。` }
    }
    sortCards()
  }

  // 与 hooks/catalog.py 的 matchesGroup 保持一致（分类页按平台归属，跨分类客户端也会出现）
  const matchesGroupCard = (card, group) => {
    const platforms = card.dataset.platforms.split('|')
    const category = card.dataset.group
    const clients = ['desktop', 'android', 'apple', 'special', 'tunnel']
    if (!clients.includes(category)) return category === group
    if (group === 'android') return platforms.includes('Android')
    if (group === 'desktop') return platforms.some(p => ['Windows', 'macOS', 'Linux'].includes(p))
    if (group === 'apple') return platforms.some(p => ['iOS', 'iPadOS', 'macOS', 'tvOS'].includes(p))
    if (group === 'special') return platforms.some(p => ['HarmonyOS NEXT', 'SteamOS'].includes(p))
    return category === group
  }

  const sortCards = () => {
    const mode = controls.sort?.value || 'default'
    if (mode === 'default') { applyOrder(cards); return }
    const by = mode === 'name'
      ? (a, b) => (a.querySelector('.entry-name')?.textContent || '').localeCompare(b.querySelector('.entry-name')?.textContent || '', 'zh-CN')
      : (a, b) => (b.dataset.date || '').localeCompare(a.dataset.date || '')
    for (const section of groups) {
      const list = section.querySelector('.catalog-list')
      if (!list) continue
      const items = [...list.children].sort(by)
      items.forEach(item => list.appendChild(item))
    }
  }
  const applyOrder = list => {
    const byIndex = (a, b) => Number(a.dataset.index) - Number(b.dataset.index)
    for (const section of groups) {
      const ul = section.querySelector('.catalog-list')
      if (!ul) continue
      [...ul.children].sort(byIndex).forEach(item => ul.appendChild(item))
      void list
    }
  }

  async function load(card, force = false) {
    const id = card.dataset.id
    const entry = entries.get(id)
    if (!entry) return
    const mount = card.querySelector('.details-mount')
    if (!mount) return
    const state = cache.get(id)
    if (!force && state?.done && state.details.hasLiveData) return
    if (state?.loading) return
    cache.set(id, { ...(state || {}), loading: true, done: false, details: state?.details || catalogDetails(entry) })
    mount.innerHTML = detailsMarkup(entry, cache.get(id).details, { loading: true, platform: controls.platform?.value })
    await acquire()
    try {
      const result = await getLiveDetails(entry, { force })
      cache.set(id, { loading: false, done: true, details: result })
      mount.innerHTML = detailsMarkup(entry, result, { platform: controls.platform?.value })
      mount.dataset.loaded = '1'
    } catch (error) {
      cache.set(id, { loading: false, done: false, details: catalogDetails(entry) })
      mount.innerHTML = detailsMarkup(entry, cache.get(id).details, { error: true, platform: controls.platform?.value })
    } finally {
      release()
      syncCardFacts(card, cache.get(id)?.details)
    }
  }

  function syncCardFacts(card, details) {
    if (!details) return
    const version = card.querySelector('.entry-version')
    const pending = card.querySelector('.version-pending')
    if (details.version && version) {
      version.textContent = details.version + (details.prerelease ? ' · 预发布' : '')
      version.hidden = false
      if (pending) pending.hidden = true
    }
    const dateFact = card.querySelector('.fact-date')
    if (details.releaseDate && dateFact) {
      dateFact.hidden = false
      const time = dateFact.querySelector('time')
      if (time) time.textContent = details.releaseDate
    }
    const licenseFact = card.querySelector('.fact-license')
    if (details.license && licenseFact) { licenseFact.hidden = false; licenseFact.textContent = details.license }
    const hint = card.querySelector('.fact-hint')
    if (hint && details.hasLiveData) hint.hidden = true
  }

  for (const card of cards) {
    const details = card.querySelector('.entry-details')
    if (!details) continue
    details.addEventListener('toggle', () => {
      if (!details.open) return
      const mount = card.querySelector('.details-mount')
      if (mount?.dataset.loaded === '1') return
      void load(card)
    })
    card.querySelector('.details-mount')?.addEventListener('click', event => {
      const button = event.target.closest('[data-action="refresh"]')
      if (!button) return
      event.preventDefault()
      void load(card, true)
    })
  }

  for (const el of Object.values(controls)) {
    if (!el) continue
    el.addEventListener(el.type === 'search' ? 'input' : 'change', () => {
      apply()
      syncUrl()
      if (el === controls.platform) refreshOpen()
    })
  }
  const clear = () => {
    if (controls.query) controls.query.value = ''
    if (controls.platform) controls.platform.value = 'all'
    if (controls.group) controls.group.value = 'all'
    if (controls.family) controls.family.value = 'all'
    if (controls.sort) controls.sort.value = 'default'
    if (controls.historical) controls.historical.checked = false
    apply(); syncUrl()
  }
  root.querySelectorAll('[data-role="clear"], [data-role="clear-empty"]').forEach(button => button.addEventListener('click', clear))

  const refreshOpen = () => {
    for (const card of cards) {
      const details = card.querySelector('.entry-details')
      if (!details?.open) continue
      const mount = card.querySelector('.details-mount')
      if (!mount || !mount.dataset.loaded) continue
      const entry = entries.get(card.dataset.id)
      const state = cache.get(card.dataset.id)
      if (entry && state?.details) mount.innerHTML = detailsMarkup(entry, state.details, { platform: controls.platform?.value })
    }
  }

  const syncUrl = () => {
    const params = new URLSearchParams(window.location.search)
    const setOrDelete = (key, value, isDefault) => value && !isDefault ? params.set(key, value) : params.delete(key)
    setOrDelete('q', controls.query?.value || '', false)
    setOrDelete('platform', controls.platform?.value || 'all', 'all')
    setOrDelete('family', controls.family?.value || 'all', 'all')
    setOrDelete('category', controls.group?.value || defaultGroup, defaultGroup === 'all' ? 'all' : defaultGroup)
    const query = params.toString()
    history.replaceState(null, '', query ? `${window.location.pathname}?${query}` : window.location.pathname)
  }

  const params = new URLSearchParams(window.location.search)
  if (controls.query) controls.query.value = params.get('q') || ''
  if (controls.platform) {
    const platform = params.get('platform') || 'all'
    controls.platform.value = [...controls.platform.options].some(o => o.value === platform) ? platform : 'all'
  }
  if (controls.family) {
    const family = params.get('family') || 'all'
    controls.family.value = [...controls.family.options].some(o => o.value === family) ? family : 'all'
  }
  if (controls.group) {
    const group = params.get('category') || 'all'
    controls.group.value = [...controls.group.options].some(o => o.value === group) ? group : 'all'
  }
  apply()
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.proxy-catalog').forEach(setupCatalog)
})
