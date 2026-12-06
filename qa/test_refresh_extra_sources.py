"""Read-only candidate monitoring regression tests (stdlib unittest)."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/refresh_extra_sources.py'

class MonitorTests(unittest.TestCase):
    def module(self):
        self.assertTrue(SCRIPT.exists(), 'candidate monitor implementation is missing')
        spec = importlib.util.spec_from_file_location('extra_monitor', SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_truthful_baseline_candidates_then_semantic_noop(self):
        m = self.module()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            records = [{'url': 'https://example.com/', 'title': 'Example', 'category': 'Tools'}]
            first = m.observe(root, 'example', 'https://source.test/', records, set())
            self.assertEqual(first['status'], 'baseline_established')
            self.assertEqual(len(first['review_required']), 1)
            self.assertEqual(first['review_required'][0]['details']['novel_urls'], ['https://example.com/'])
            again = m.observe(root, 'example', 'https://source.test/', records, set())
            self.assertEqual(again['status'], 'unchanged_since_last_observation')
            self.assertEqual(again['review_required'], [])
            self.assertTrue(Path(first['candidate_path']).is_file())

    def test_parsers_accept_data_only_and_ignore_volatile_fields(self):
        m = self.module()
        html = '<div class="sites-list"><i id="Tools"></i><a title="https://a.test" href="/sites/1.html"><strong>A</strong><p>Desc</p></a></div>'
        self.assertEqual(m.parse_mcnav(html)[0]['url'], 'https://a.test')
        ts = "export const NAV_DATA: NavData[] = [{title:'Tools',items:[{title:'A', link:'https://a.test',desc:'Hi',},],}]"
        self.assertEqual(m.parse_mcjpg(ts)[0]['category'], 'Tools')
        with self.assertRaises(ValueError):
            m.parse_mcjpg(ts.replace("'Hi'", "(()=>fetch('evil'))()"))
        a = [{'category':'Tools','sites':[{'name':'A','url':'https://a.test','views':1}]}]
        b = [{'category':'Tools','sites':[{'name':'A','url':'https://a.test','views':100}]}]
        self.assertEqual(m.parse_json_navigation(a), m.parse_json_navigation(b))

    def test_empty_drop_challenge_keep_previous_baseline(self):
        m = self.module()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            records=[{'title':str(i),'url':'https://a.test/'+str(i)} for i in range(10)]
            m.observe(root,'s','https://source.test',records,set())
            before=(root/'last-seen/s.json').read_bytes()
            for bad in [[],records[:1]]:
                with self.assertRaises(ValueError):
                    m.observe(root,'s','https://source.test',bad,set())
                self.assertEqual((root/'last-seen/s.json').read_bytes(),before)
            with self.assertRaises(ValueError):
                m.validate_body('<html><title>Just a moment...</title>cf-chl challenge-platform</html>')

    def test_offline_hash_changes_are_not_accepted_as_new_baseline(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); raw=root/'snapshot.html';raw.write_text('old')
            source={'id':'offline','pages':[], 'raw_paths':[{'path':str(raw),'sha256':m.hash_file(raw)}]}
            first=m.check_offline(root,source,root)
            self.assertEqual(first['files'][0]['status'],'verified')
            raw.write_text('new')
            for _ in range(2):
                changed=m.check_offline(root,source,root)
                self.assertEqual(changed['files'][0]['status'],'local_change')

    def test_storefront_identity_and_report_contract(self):
        m=self.module()
        self.assertEqual(m.app_identity('https://apps.apple.com/hk/app/name/id123?uo=4'),('123','hk'))
        with self.assertRaises(ValueError):
            m.app_identity('https://apps.apple.com/app/id123')
        with self.assertRaises(ValueError):
            m.parse_apple({'resultCount':1,'results':[{'trackId':456}]},'123')
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);docs=root/'docs';docs.mkdir()
            report=m.run(root/'stage',{'sources':[]},docs,{'entries':[]})
            self.assertEqual(report['outputs'],[])
            self.assertEqual(set(['errors','outputs','review_required','offline','sources'])-report.keys(),set())

    def test_real_world_challenge_is_rejected_not_vendor_link(self):
        m=self.module()
        text='<html><title>Checking your Browser ...</title><body>UAM_CHECKING SECURITY_VERIFICATION <a href="https://peekabo.io">Peekabo</a></body></html>'
        with self.assertRaises(ValueError):
            m.parse_reference(text,'https://www.haitunt.org/app.html')

    def test_internal_navigation_anchors_are_data_not_fetch_targets(self):
        m=self.module()
        data=[{'name':'Retired','url':'#'},{'name':'Tools','url':'#Tools'}]
        rows=m.parse_json_navigation(data,base_url='https://mcisee.top/')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['url'],'https://mcisee.top/#')
        self.assertEqual(rows[1]['url'],'https://mcisee.top/#Tools')

    def test_proxy_endpoints_are_independent_monitor_targets(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            source={'id':'proxy-catalog','pages':[],'upstream_urls':['https://one.test/','https://two.test/']}
            # Real parser and state machine; network injected at the transport boundary.
            def transport(url):
                if 'two.test' in url:
                    raise ValueError('challenge')
                text='<main><a href="https://app.test/">App</a></main>'
                return text,{'sha256':m.digest(text),'url':url}
            m.fetch=transport
            report=m.run(root,{'sources':[source]},root,{'entries':[]})
            self.assertEqual(len(report['sources']),2)
            self.assertEqual(len(report['errors']),1)
            self.assertEqual(len(report['review_required']),1)

    def test_dataset_drop_and_content_change_are_semantic(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);rows=[{'url':'https://a.test','title':' A   title ','category':'Tools'}]
            first=m.observe(root,'s','https://source.test',rows,set(),{'dataset_counts':{'small':10,'large':100}})
            same=m.observe(root,'s','https://source.test',[{'url':'https://a.test/','title':'A title','category':'Tools'}],set(),{'dataset_counts':{'small':10,'large':100}})
            self.assertEqual(same['review_required'],[])
            with self.assertRaises(ValueError):
                m.observe(root,'s','https://source.test',rows,set(),{'dataset_counts':{'small':1,'large':100}})
            changed=m.observe(root,'s','https://source.test',[rows[0]|{'content':'New semantic text'}],set(),{'dataset_counts':{'small':10,'large':100}})
            self.assertEqual(changed['status'],'semantic_change')

    def test_telegram_counters_and_page_chrome_do_not_change_records(self):
        m=self.module()
        text='<div class="tgme_widget_message" data-post="official/1"><div class="tgme_widget_message_text">Release 2.0</div><span class="tgme_widget_message_views">100</span></div>'
        self.assertEqual(m.parse_telegram(text),m.parse_telegram(text.replace('100','999')))
        self.assertEqual(m.parse_telegram(text)[0]['url'],'https://t.me/official/1')
        with self.assertRaises(ValueError):
            m.parse_telegram('<html><body>Join Telegram</body></html>')

    def test_quiet_observation_persists_latest_revision_without_candidate(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);rows=[{'url':'https://a.test','title':'A'}]
            m.observe(root,'s','https://source.test',rows,set(),{'revision':1})
            quiet=m.observe(root,'s','https://source.test',rows,set(),{'revision':2})
            self.assertEqual(quiet['review_required'],[])
            self.assertEqual(json.loads((root/'last-seen/s.json').read_text())['metadata']['revision'],2)

if __name__ == '__main__':
    unittest.main()
