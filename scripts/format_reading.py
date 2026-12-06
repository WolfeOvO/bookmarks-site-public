#!/usr/bin/env python3
"""Conservative reading markup, after generators and before other build passes.

Only generated provenance paragraphs and proxy-name-index metadata are eligible.
Upstream prose, list nesting, legacy HTML wrappers and code stay unchanged.
"""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path, PurePosixPath

SOURCE = re.compile(r"^\*(来源：.+)\*$")
ARCHIVE_SOURCE = re.compile(r"^> (原文：.+)$")
DATE_MARKER = re.compile(r"(?:抓取于|整理于|导入于) \d{4}-\d{2}-\d{2}")
ENTRY = re.compile(r"^(- \*\*\[.+\*\* — .+) `<([^`\n]+)>`$")
PLAIN_ESCAPES = str.maketrans({char: f"&#{ord(char)};" for char in "\\`*_[]!"})


def _protected_ranges(text: str) -> list[tuple[int, int]]:
    """Locate code, frontmatter and existing HTML without placeholders."""
    ranges = []
    lines = text.splitlines(keepends=True)
    offset = 0
    fence = None
    frontmatter = bool(lines and lines[0].strip() == "---")
    for number, line in enumerate(lines):
        end = offset + len(line)
        if frontmatter:
            ranges.append((offset, end))
            if number and line.strip() in {"---", "..."}:
                frontmatter = False
        elif fence:
            ranges.append((offset, end))
            if re.fullmatch(r"[ \t>]*" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*", line.rstrip("\r\n")):
                fence = None
        else:
            match = re.match(r"[ \t>]*(`{3,}|~{3,})", line)
            if match:
                fence = (match[1][0], len(match[1]))
                ranges.append((offset, end))
        offset = end
    # Conservative HTML protection deliberately includes old source wrappers.
    for pattern in [
        r"<!--.*?(?:-->|\Z)",
        r"<(div|aside|section|p|span|blockquote|pre|code|script|style)\b[^>]*>.*?(?:</\1\s*>|\Z)",
        r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)",
    ]:
        ranges.extend((m.start(), m.end()) for m in re.finditer(pattern, text, re.S | re.I))
    return sorted(ranges)


def format_page(text: str, relative_path: str) -> str:
    """Return presentation-only markup; paths are relative to the docs root."""
    path = PurePosixPath(str(relative_path).replace("\\", "/"))
    index = path.as_posix() == "proxies-index.md"
    if not index and (not path.parts or path.parts[0] not in {"imported", "more", "archive"}):
        return text
    protected = _protected_ranges(text)
    lines = text.splitlines(keepends=True)
    out = []
    offset = 0
    cursor = 0
    for number, line in enumerate(lines):
        while cursor < len(protected) and protected[cursor][1] <= offset:
            cursor += 1
        blocked = cursor < len(protected) and protected[cursor][0] <= offset < protected[cursor][1]
        body = line.rstrip("\r\n")
        newline = line[len(body):]
        if not blocked:
            if index:
                match = ENTRY.fullmatch(body)
                if match:
                    meta = html.escape(match[2], quote=False).translate(PLAIN_ESCAPES)
                    line = match[1] + (newline or "\n") + '    <span class="bmk-entry-meta">' + meta + '</span>' + newline
            else:
                pattern = ARCHIVE_SOURCE if path.parts[0] == "archive" else SOURCE
                match = pattern.fullmatch(body)
                standalone = (number == 0 or not lines[number - 1].strip() or lines[number - 1].strip() == "---") and (number + 1 == len(lines) or not lines[number + 1].strip())
                if match and standalone and DATE_MARKER.search(match[1]):
                    sep = newline or "\n"
                    line = '<div class="bmk-source" markdown="1">' + sep + match[1] + sep + '</div>' + newline
        out.append(line)
        offset += len(lines[number])
    return "".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs-dir", required=True, type=Path, help="live or staged docs root")
    parser.add_argument("--apply", action="store_true", help="write changes (default: dry-run)")
    args = parser.parse_args(argv)
    if not args.docs_dir.is_dir():
        parser.error(f"docs directory does not exist: {args.docs_dir}")
    changed = 0
    pages = sorted(args.docs_dir.rglob("*.md"))
    for page in pages:
        # Byte decoding avoids normalizing CRLF on otherwise untouched pages.
        before = page.read_bytes().decode("utf-8")
        relative = page.relative_to(args.docs_dir).as_posix()
        after = format_page(before, relative)
        if after != before:
            changed += 1
            print(f"{'FORMAT' if args.apply else 'WOULD_FORMAT'} {relative}")
            if args.apply:
                page.write_bytes(after.encode("utf-8"))
    print(f"READING_FORMAT scanned={len(pages)} changed={changed} mode={'apply' if args.apply else 'dry-run'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
