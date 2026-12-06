import MarkdownIt from 'markdown-it'
import sanitizeHtml from 'sanitize-html'

const markdown = new MarkdownIt({ html: true, linkify: true, breaks: true })
markdown.renderer.rules.table_open = () => '<div class="md-table-scroll"><table>\n'
markdown.renderer.rules.table_close = () => '</table></div>\n'

function resolveLink(value, baseUrl) {
  if (!value) return ''
  try {
    const url = new URL(value, `${baseUrl.replace(/\/$/, '')}/`)
    return ['https:', 'http:', 'mailto:'].includes(url.protocol) ? url.href : ''
  } catch {
    return ''
  }
}

export function renderReleaseNotes(body, baseUrl = 'https://github.com') {
  if (!body?.trim()) return ''
  return sanitizeHtml(markdown.render(body), {
    allowedTags: [...sanitizeHtml.defaults.allowedTags, 'details', 'summary', 'img', 'del', 'kbd', 'samp'],
    allowedAttributes: {
      a: ['href', 'title', 'target', 'rel'],
      img: ['src', 'alt', 'title', 'loading', 'decoding'],
      code: ['class'],
      div: ['class'],
      details: ['open'],
      th: ['colspan', 'rowspan'],
      td: ['colspan', 'rowspan']
    },
    allowedClasses: { div: ['md-table-scroll'], code: [/^language-[\w-]+$/] },
    allowedSchemes: ['http', 'https', 'mailto'],
    allowProtocolRelative: false,
    nonTextTags: ['script', 'style', 'textarea', 'option', 'iframe'],
    transformTags: {
      a: (tagName, attrs) => {
        const href = resolveLink(attrs.href, baseUrl)
        return href
          ? { tagName: 'a', attribs: { href, title: attrs.title || '', target: '_blank', rel: 'noopener noreferrer' } }
          : { tagName: 'span', attribs: {} }
      },
      img: (tagName, attrs) => {
        const src = resolveLink(attrs.src, baseUrl)
        return /^https?:/.test(src)
          ? { tagName: 'img', attribs: { src, alt: attrs.alt || '', title: attrs.title || '', loading: 'lazy', decoding: 'async' } }
          : { tagName: 'span', attribs: {} }
      }
    }
  })
}
