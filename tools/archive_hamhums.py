"""Move Ham Hum PDFs from content/ham-hums/<year>/ to the GitHub release archive.

For every PDF attached to a year page that is already in the release with the same
size, the issue is added to the year's ``archived`` flow (file, label, title, pages)
and the local PDF and its .pdf.lr file are deleted. PDFs not in the release are left
alone, so this is safe to run again.

Upload first:  gh release upload ham-hums-archive content/ham-hums/<year>/*.pdf
Then:          python3 tools/archive_hamhums.py [PROJECT_DIR]
"""
import json, os, subprocess, sys

TAG = 'ham-hums-archive'
project = sys.argv[1] if len(sys.argv) > 1 else '.'
root = os.path.join(project, 'content', 'ham-hums')

repo = json.loads(subprocess.check_output(['gh', 'repo', 'view', '--json', 'nameWithOwner'], cwd=project))['nameWithOwner']
assets = json.loads(subprocess.check_output(['gh', 'release', 'view', TAG, '--json', 'assets'], cwd=project))['assets']
in_release = {a['name']: a['size'] for a in assets}
archive_url = f'https://github.com/{repo}/releases/download/{TAG}/'


def read_lr(path):
    fields, key = {}, None
    if os.path.exists(path):
        for chunk in open(path, encoding='utf-8').read().split('\n---\n'):
            k, _, v = chunk.partition(':')
            fields[k.strip()] = v.strip()
    return fields


def read_archived(contents):
    """Existing archived blocks of a year page, as dicts."""
    blocks = []
    text = open(contents, encoding='utf-8').read() if os.path.exists(contents) else ''
    if 'archived:' not in text:
        return blocks
    body = text.split('archived:', 1)[1]
    for raw in body.split('#### hh-archived-issue ####')[1:]:
        b = {}
        for chunk in raw.strip().split('\n----\n'):
            k, _, v = chunk.partition(':')
            b[k.strip()] = v.strip()
        blocks.append(b)
    return blocks


moved = kept = 0
for year in sorted(os.listdir(root)):
    ydir = os.path.join(root, year)
    if not (year.isdigit() and os.path.isdir(ydir)):
        continue
    contents = os.path.join(ydir, 'contents.lr')
    blocks = read_archived(contents)
    known = {b['file'] for b in blocks}
    for name in sorted(f for f in os.listdir(ydir) if f.endswith('.pdf')):
        path = os.path.join(ydir, name)
        if in_release.get(name) != os.path.getsize(path):
            kept += 1
            continue
        meta = read_lr(path + '.lr')
        if name not in known:
            blocks.append({'file': name, 'label': meta.get('label', ''), 'title': meta.get('title', ''),
                           'pages': meta.get('pages', '')})
        os.remove(path)
        if os.path.exists(path + '.lr'):
            os.remove(path + '.lr')
        moved += 1
    flow = '\n'.join('#### hh-archived-issue ####\n' + '\n----\n'.join(
        f'{k}: {b.get(k, "")}' for k in ('file', 'label', 'title', 'pages')) for b in blocks)
    with open(contents, 'w', encoding='utf-8') as f:
        f.write('_model: hh-year\n' + (f'---\narchived:\n\n{flow}\n' if blocks else ''))

# point the archive page at the release
index = os.path.join(root, 'contents.lr')
text = open(index, encoding='utf-8').read()
if 'archive_url:' not in text:
    text = text.rstrip('\n') + f'\n---\narchive_url: {archive_url}\n'
    open(index, 'w', encoding='utf-8').write(text)
print(f'moved {moved} PDFs to the release; kept {kept} local PDFs (not in the release or size differs)')
