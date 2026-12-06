"""Real Chromium checks against intercepted fixture pages, never live downloads."""
import json
import os
from pathlib import Path
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = '''<!doctype html><html><head><title>External links fixture</title></head><body>
<a id="external" href="https://outside.example/read?keep=1#part">External fixture</a>
<a id="internal" href="/about/">Internal fixture</a>
<a id="anchor" href="#part">Anchor fixture</a>
<a id="mail" href="mailto:fixture@example.org">Mail fixture</a>
<a id="download" href="https://outside.example/file.zip" download>Download fixture</a>
<a id="custom" href="https://outside.example/custom" target="_self" rel="opener noreferrer nofollow ugc" referrerpolicy="origin">Custom fixture</a>
<div id="part">Fixture section</div>
<script src="/fixture-external-links.js"></script></body></html>'''


class ExternalLinksBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        override = os.environ.get('EXTERNAL_LINKS_SCRIPT')
        if override:
            cls.source = Path(override).read_text()
        else:
            manifest = json.loads((ROOT / 'cloud/static-assets.json').read_text())
            cls.source = (ROOT / 'docs' / manifest['external_links']['path'].lstrip('/')).read_text()
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        options = {'headless': True}
        if executable := os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH'):
            options['executable_path'] = executable
        cls.browser = cls.playwright.chromium.launch(**options)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.page_errors = []
        self.external_requests = []
        self.context.on('page', lambda page: page.on('pageerror', lambda error: self.page_errors.append(error)))
        self.context.set_default_timeout(5000)

        def route(request):
            url = urlsplit(request.request.url)
            if url.path == '/fixture-external-links.js':
                request.fulfill(status=200, content_type='application/javascript', body=self.source)
            elif url.hostname == 'outside.example':
                self.external_requests.append(request.request.all_headers())
                request.fulfill(status=200, content_type='text/html', body='<title>Outside fixture</title>')
            else:
                request.fulfill(status=200, content_type='text/html', body=HTML)

        self.context.route('**/*', route)
        self.page = self.context.new_page()
        self.page.goto('https://nav.example.com/', wait_until='networkidle')

    def test_root_links_and_dynamic_mutations_preserve_exceptions(self):
        self.assertEqual(self.page.locator('#external').get_attribute('target'), '_blank')
        self.assertEqual(self.page.locator('#external').get_attribute('rel'), 'noopener')
        for identifier in ['internal', 'anchor', 'mail', 'download']:
            self.assertIsNone(self.page.locator('#' + identifier).get_attribute('target'), identifier)
        self.assertEqual(self.page.locator('#external').get_attribute('href'),
                         'https://outside.example/read?keep=1#part')
        self.assertEqual(self.page.locator('#custom').get_attribute('referrerpolicy'), 'origin')
        self.assertEqual(set(self.page.locator('#custom').get_attribute('rel').split()),
                         {'noreferrer', 'nofollow', 'ugc', 'noopener'})
        self.page.evaluate('''() => {
          const a = document.createElement('a'); a.id = 'dynamic';
          a.href = 'https://outside.example/dynamic'; a.textContent = 'Dynamic fixture';
          document.body.append(a);
        }''')
        self.page.wait_for_function("document.querySelector('#dynamic').target === '_blank'")
        self.page.locator('#dynamic').evaluate("a => a.setAttribute('href', '/local/')")
        self.page.wait_for_function("!document.querySelector('#dynamic').hasAttribute('target')")
        self.assertIsNone(self.page.locator('#dynamic').get_attribute('rel'))
        self.page.locator('#dynamic').evaluate("a => a.href = 'https://outside.example/again'")
        self.page.wait_for_function("document.querySelector('#dynamic').target === '_blank'")
        self.page.locator('#dynamic').evaluate("a => a.setAttribute('download', '')")
        self.page.wait_for_function("!document.querySelector('#dynamic').hasAttribute('target')")
        self.page.locator('#custom').evaluate("a => a.href = '/local/'")
        self.page.wait_for_function("document.querySelector('#custom').target === '_self'")
        self.assertEqual(set(self.page.locator('#custom').get_attribute('rel').split()),
                         {'opener', 'noreferrer', 'nofollow', 'ugc'})
        self.assertFalse(self.page_errors, self.page_errors)

    def test_real_click_opens_new_tab_without_opener_or_url_rewrite(self):
        original = self.page.url
        with self.context.expect_page() as popup:
            self.page.locator('#external').click()
        child = popup.value
        child.wait_for_load_state()
        self.assertEqual(child.url, 'https://outside.example/read?keep=1#part')
        self.assertTrue(child.evaluate('window.opener === null'))
        self.assertEqual(self.page.url, original)
        self.assertEqual(self.external_requests[-1].get('referer'), 'https://nav.example.com/')
        child.close()
        self.assertFalse(self.page_errors, self.page_errors)

    def test_narrow_viewport_preserves_native_external_click(self):
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.assertEqual(self.page.locator('#external').get_attribute('target'), '_blank')
        with self.context.expect_page() as popup:
            self.page.locator('#external').click()
        child = popup.value
        child.wait_for_load_state()
        self.assertEqual(child.url, 'https://outside.example/read?keep=1#part')
        self.assertTrue(child.evaluate('window.opener === null'))
        child.close()
        self.assertFalse(self.page_errors, self.page_errors)

    def test_subpage_is_supported_but_other_hosts_are_not_modified(self):
        self.page.goto('https://nav.example.com/proxies/core/', wait_until='networkidle')
        self.assertEqual(self.page.locator('#external').get_attribute('target'), '_blank')
        self.page.goto('https://mc.example.com/gamelib/', wait_until='networkidle')
        self.assertIsNone(self.page.locator('#external').get_attribute('target'))
        self.assertFalse(self.page_errors, self.page_errors)


if __name__ == '__main__':
    unittest.main()
