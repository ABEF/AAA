"""Validate the single project Todo. Only the progress summary is generated."""
import argparse
import collections
import datetime
import json
from pathlib import Path
import re
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
STATUSES = ('To do', 'In progress', 'Implemented', 'Excluded')
SUMMARY = re.compile(r'^<!-- progress -->\n(?:\*\*[0-9]+ tasks\*\* · [^\n]*\n)?<!-- /progress -->$', re.M | re.S)
TASK = re.compile(r'\| <a id="task-([a-z0-9-]+)"></a>\[([^]|]+)\]\(([^)]+)\) '
                  r'\| ([^|]+) \| ([^|]+) \| ([^|]+) \|')
PACKAGE = re.compile(r'\| <a id="(p\d\d)"></a>\*\*(P\d\d)\*\* \[[^]|]+\]\([^)]+\) \| [^|]+ \|')
PACKAGES = {f'P{i:02}' for i in range(1, 24)}


def anchors(text):
    """IDs used by the task list and simple GitHub heading fragments."""
    result = set(re.findall(r'<a (?:id|name)="([^"]+)"', text))
    for title in re.findall(r'^#{1,6}\s+(.+)$', text, re.M):
        result.add(re.sub(r'[^\w -]', '', title.strip().lower()).replace(' ', '-'))
    return result


def verify_links(text, root):
    ids = {root / 'TODO.md': anchors(text)}
    for dest in re.findall(r'\]\(([^)\n]*)\)', text):
        if dest.startswith('https://'):
            continue
        path, _, fragment = dest.partition('#')
        target = (root / unquote(path or 'TODO.md')).resolve()
        if (not dest or not target.is_relative_to(root) or not target.is_file()
                or any(c in dest for c in '\r\n<> ')):
            raise ValueError(f'Invalid local link {dest!r}')
        if fragment:
            if target not in ids:
                ids[target] = anchors(target.read_text(encoding='utf-8-sig'))
            if unquote(fragment) not in ids[target]:
                raise ValueError(f'Missing section {dest}')


def render(text, root=ROOT):
    date = re.findall(r'\bReviewed (\d{4}-\d{2}-\d{2})\b', text)
    if len(date) != 1:
        raise ValueError('Expected a single project review date')
    datetime.date.fromisoformat(date[0])
    if (text.count('<!-- progress -->') != 1 or text.count('<!-- /progress -->') != 1
            or not SUMMARY.search(text)):
        raise ValueError('Expected a single bounded progress summary')
    counts = collections.Counter()
    ids, packages, used = set(), set(), set()
    for number, line in enumerate(text.splitlines(), 1):
        if '<a id="' not in line:
            continue
        package = PACKAGE.fullmatch(line)
        if package:
            slug, name = package.groups()
            if slug != name.lower() or name in packages:
                raise ValueError(f'Invalid or repeated package on line {number}')
            packages.add(name)
            continue
        task = TASK.fullmatch(line)
        if not task:
            raise ValueError(f'Malformed row on line {number}')
        key, title, href, status, refs, acceptance = task.groups()
        if (key in ids or status not in STATUSES or not title.strip() or not acceptance.strip()
                or href.startswith('https://')):
            raise ValueError(f'Invalid or repeated task {key}')
        tokens = refs.split()
        group = {ref for ref in PACKAGES if f'[{ref}](#{ref.lower()})' in tokens}
        if not group or len(group) != len(tokens):
            raise ValueError(f'Invalid package references for {key}')
        ids.add(key)
        used.update(group)
        counts[status] += 1
    if packages != PACKAGES or used != packages:
        raise ValueError('All 23 packages need definitions and task coverage')
    # The historical coverage proof only protects published anchors.
    # Current text, state and package assignments live solely in TODO.md.
    baseline = root / 'evidence/v12-audit-20261213/CHECKS.json'
    original = json.loads(baseline.read_text(encoding='utf-8'))['package_tasks']
    missing = set().union(*original.values()) - ids
    if missing:
        raise ValueError(f'Missing original task IDs {sorted(missing)}')
    verify_links(text, root)
    summary = ' · '.join(f'{counts[key]} {key.lower()}' for key in STATUSES)
    return SUMMARY.sub(f'<!-- progress -->\n**{len(ids)} tasks** · {summary}\n<!-- /progress -->', text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Validate without editing')
    args = parser.parse_args()
    path = ROOT / 'TODO.md'
    text = path.read_text(encoding='utf-8')
    try:
        checked = render(text)
    except ValueError as exc:
        parser.error(str(exc))
    if checked != text:
        if args.check:
            raise SystemExit('Todo summary is stale. Run python scripts/sync-project-todo.py')
        path.write_text(checked, encoding='utf-8', newline='\n')
    print('Project Todo verified.')


if __name__ == '__main__':
    main()
