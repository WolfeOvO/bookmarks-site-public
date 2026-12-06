#!/usr/bin/env python3
"""Reject navigation pruning or missing native branch toggles on any page."""
import argparse
import json
import time
from html.parser import HTMLParser
from pathlib import Path


class Branches(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.branches = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = a.get('class', '').split()
        if tag == 'li':
            row = None
            if 'md-nav__item--nested' in classes:
                row = {'pruned': 'md-nav__item--pruned' in classes,
                       'input': None, 'labels': [], 'nav': False,
                       'links': 0, 'icons': 0}
                self.branches.append(row)
            self.stack.append(row)
        row = self.stack[-1] if self.stack else None
        if row is not None:
            if tag == 'input' and 'md-nav__toggle' in classes:
                row['input'] = a.get('id')
            if tag == 'label' and 'md-nav__link' in classes:
                row['labels'].append(a.get('for'))
            if tag == 'nav' and 'data-md-level' in a:
                row['nav'] = True
            if tag == 'a' and 'md-nav__link' in classes:
                row['links'] += 1
            if 'md-nav__icon' in classes:
                row['icons'] += 1

    def handle_endtag(self, tag):
        if tag == 'li' and self.stack:
            self.stack.pop()


def verify(tree):
    tree = Path(tree)
    files = sorted(tree.rglob('*.html'))
    rows = []
    failures = []
    for p in files:
        parser = Branches()
        parser.feed(p.read_text())
        # Upstream index-only sections intentionally have no children or arrow.
        # They are plain links, unlike pruned branches which still show an icon.
        def bad_branch(r):
            index_only = (not r['pruned'] and not r['nav'] and not r['labels']
                          and r['links'] == 1 and r['icons'] == 0)
            return not index_only and (r['pruned'] or not r['nav']
                                      or not r['input'] or r['input'] not in r['labels'])
        bad = [r for r in parser.branches if bad_branch(r)]
        row = {'path': p.relative_to(tree).as_posix(),
               'branches': len(parser.branches), 'bad': len(bad)}
        rows.append(row)
        if bad:
            failures.append({**row, 'examples': bad[:3]})
    return {'expected': len(files), 'verified': len(rows), 'rows': rows,
            'failures': failures, 'success': bool(files) and not failures,
            'finished': time.time()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('tree')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    report = verify(args.tree)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ('rows', 'failures')}
                     | {'failure_count': len(report['failures']),
                        'examples': report['failures'][:2]}, ensure_ascii=False))
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
