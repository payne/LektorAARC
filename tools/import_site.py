"""Convert the mirrored aarc.runasp.net HTML into Lektor content."""
import json, os, re, shutil, sys, html
from datetime import datetime
from bs4 import BeautifulSoup, NavigableString
from markdownify import MarkdownConverter

MIRROR, PROJECT = sys.argv[1], sys.argv[2]
CONTENT = os.path.join(PROJECT, 'content')

def soup(path):
    with open(os.path.join(MIRROR, path, 'index.html') if not path.endswith('.html') else os.path.join(MIRROR, path), encoding='utf-8') as f:
        return BeautifulSoup(f.read(), 'html.parser')

class Conv(MarkdownConverter):
    def convert_hN(self, n, el, text, parent_tags):
        out = super().convert_hN(n, el, text, parent_tags)
        if el.get('id'):
            out = out.rstrip('\n') + ' {#%s}\n\n' % el['id']
        return out
    def convert_p(self, el, text, parent_tags):
        if el.get('class') or el.find('a', class_=True):
            return '\n\n' + str(el) + '\n\n'
        return super().convert_p(el, text, parent_tags)
    def convert_a(self, el, text, parent_tags):
        if el.get('href'):
            el['href'] = el['href'].replace('(', '%28').replace(')', '%29')
        return super().convert_a(el, text, parent_tags)
    def convert_div(self, el, text, parent_tags):
        if el.get('class'):
            return '\n\n' + str(el) + '\n\n'
        return text

def md(el):
    if el is None:
        return ''
    if isinstance(el, str):
        el = BeautifulSoup(el, 'html.parser')
    out = Conv(heading_style='ATX', bullets='-', escape_underscores=False, escape_asterisks=False).convert_soup(el)
    out = re.sub(r'\n{3,}', '\n\n', out).strip()
    return out

def inner(el):
    return ''.join(str(c) for c in el.contents).strip() if el else ''

def text(el):
    return ' '.join(el.get_text(' ').split()) if el else ''

def lr_escape(v):
    v = str(v)
    # a line of only dashes would end the field
    return re.sub(r'^(-{3,})$', r'-\1', v, flags=re.M)

def write(path, fields):
    d = os.path.join(CONTENT, path)
    os.makedirs(d, exist_ok=True)
    parts = []
    for k, v in fields:
        if v is None:
            continue
        v = lr_escape(v)
        if '\n' in v:
            parts.append(f'{k}:\n\n{v}\n')
        else:
            parts.append(f'{k}: {v}')
    with open(os.path.join(d, 'contents.lr'), 'w', encoding='utf-8') as f:
        f.write('\n---\n'.join(parts) + '\n')

def flow(blocks):
    out = []
    for name, fields in blocks:
        out.append(f'#### {name} ####\n' + '\n---\n'.join(f'{k}: {v}' for k, v in fields))
    return '\n'.join(out)

def page_parts(s):
    main = s.find('main')
    head = main.find(class_='page-head')
    title = text(head.find('h1'))
    lede_el = head.find(class_='lede')
    return main, head, title, (md(inner(lede_el)) if lede_el else None)

def date_of(t):
    return datetime.strptime(t.strip(), '%B %d, %Y').date().isoformat()

# ---------- simple markdown pages ----------
for slug in ['about', 'activities', 'area-clubs', 'get-licensed', 'history', 'new-ham-faq']:
    s = soup(slug)
    main, head, title, lede = page_parts(s)
    body = md(inner(main.find('article')))
    write(slug, [('_model', 'page'), ('title', title), ('lede', lede), ('body', body)])

# ---------- HTML pages (join, eswap) ----------
for slug in ['join', 'eswap']:
    s = soup(slug)
    main, head, title, lede = page_parts(s)
    extra = [str(c) for c in head.find_all(recursive=False) if c.name not in ('h1',) and 'lede' not in (c.get('class') or [])]
    rest = [str(c) for c in head.find_next_siblings()]
    # Raw HTML can't use Lektor's URL resolver: make root links relative, and send
    # eSwap posting (a server feature) to the contacts page.
    def fix(h):
        h = h.replace('href="/eswap/new">List it here</a>', 'href="/contacts">Contact an officer</a> to list it')
        h = h.replace('href="/eswap/new"', 'href="/contacts"')
        return re.sub(r'href="/([a-z-]+)"', r'href="../\1/"', h)
    extra, rest = [fix(x) for x in extra], [fix(x) for x in rest]
    write(slug, [('_model', 'html-page'), ('title', title), ('lede', lede),
                 ('head_extra', '\n'.join(extra) or None), ('body', '\n\n'.join(rest))])

# ---------- home ----------
s = soup('index.html')
hero = s.find(class_='hero-copy')
quick = []
for a in s.select('.quick-card'):
    quick.append(('quick-link', [('title', text(a.strong)), ('text', text(a.span)), ('link', a['href'])]))
write('', [('_model', 'home'), ('title', 'Home'), ('eyebrow', text(hero.find(class_='eyebrow'))),
           ('headline', text(hero.h1)), ('lede', md(inner(hero.find(class_='lede')))),
           ('quick_links', flow(quick)), ('news_count', '2'), ('agenda_count', '6')])

# ---------- news ----------
s = soup('news')
main, head, title, lede = page_parts(s)
footer = main.select_one('.news-list > p.small')
write('news', [('_model', 'news'), ('title', title), ('footer', md(inner(footer)))])
for card in main.select('.news-card'):
    a = card.find('a')
    slug = a['href'].rstrip('/').split('/')[-1]
    summary = card.find('div').find_all('p')
    summary = text(summary[1]) if len(summary) > 1 else ''
    ps = soup(f'news/{slug}')
    pm = ps.find('main')
    meta = text(pm.find(class_='page-head').find(class_='meta'))
    pub = date_of(meta.split('·')[-1])
    passed = pm.find(class_='page-head').find(class_='callout')
    body = md(inner(pm.find('article')))
    event_date = None
    if passed:
        m = re.search(r'(January|February|March|April|May|June|July|August|September|October|November|December) (\d+), (\d{4})', body)
        event_date = date_of(m.group(0)) if m else pub
    write(f'news/{slug}', [('_model', 'news-post'), ('title', text(pm.h1)), ('pub_date', pub),
                           ('event_date', event_date), ('summary', summary), ('body', body)])

# ---------- events ----------
s = soup('events')
main, head, title, lede = page_parts(s)
write('events', [('_model', 'events'), ('title', title), ('lede', lede),
                 ('meeting_venue', 'American Red Cross'), ('meeting_address', '2912 S 80th Ave, Omaha, NE'),
                 ('meeting_note', 'Second Friday of every month.'),
                 ('footer', md(inner(main.select_one('.wrap > p.small'))))])
used = set()
def time_sort(t):
    m = re.match(r'(\d+)(?::(\d+))?\s*(AM|PM)', t or '')
    if not m: return ''
    h = int(m.group(1)) % 12 + (12 if m.group(3) == 'PM' else 0)
    return f'{h:02d}:{m.group(2) or "00"}'
for li in main.select('.agenda-item'):
    kind = [c[5:] for c in li['class'] if c.startswith('kind-')][0]
    date = li.time['datetime']
    h3 = li.h3
    a = h3.find('a')
    title_ = text(h3)
    link = a['href'] if a and a['href'] != '/events' else None
    meta = text(li.find(class_='meta'))
    time_, _, details = meta.partition(' · ')
    program = location = None
    if kind == 'meeting' and details != 'American Red Cross':
        program = details
    else:
        location = details
    slug = f'{date}-' + re.sub(r'[^a-z0-9]+', '-', title_.lower()).strip('-')
    while slug in used: slug += '-2'
    used.add(slug)
    write(f'events/{slug}', [('_model', 'event'), ('title', title_), ('kind', kind), ('date', date),
                             ('time', time_), ('time_sort', time_sort(time_)), ('link', link),
                             ('program', program), ('location', location)])

# ---------- contacts ----------
s = soup('contacts')
main, head, title, lede = page_parts(s)
blocks = []
for sec in main.select('.contact-groups section'):
    blocks.append(('contact-group', [('heading', text(sec.h2))]))
    for li in sec.select('li'):
        blocks.append(('contact', [('role', text(li.find(class_='role'))), ('call', text(li.find(class_='mono'))),
                                   ('email', text(li.find('a')))]))
note = ('## Send us a message {#message-title}\n\nQuestions about the club, getting licensed, or anything else? '
        'Email the officer who can help from the list above, or write to '
        '[board@aksarbenarc.org](mailto:board@aksarbenarc.org) if you are not sure who to ask.')
write('contacts', [('_model', 'contacts'), ('title', title), ('lede', lede), ('contacts', flow(blocks)), ('body', note)])

# ---------- past presidents ----------
s = soup('past-presidents')
main, head, title, lede = page_parts(s)
blocks = [('president', [('name', text(p.find(class_='plaque-name'))), ('call', text(p.find(class_='plaque-call'))),
                         ('years', text(p.find(class_='plaque-years')))]) for p in main.select('.plaque')]
write('past-presidents', [('_model', 'past-presidents'), ('title', title), ('lede', lede),
                          ('presidents', flow(blocks)), ('note', md(inner(main.find(class_='plaques-note'))))])

# ---------- videos ----------
s = soup('videos')
main, head, title, lede = page_parts(s)
blocks = []
for sec in main.select('.videos-page > section'):
    blocks.append(('video-section', [('heading', text(sec.h2)), ('anchor', sec['id'])]))
    for v in sec.select('li.video'):
        yid = re.search(r'v=([^&]+)', v.a['href']).group(1)
        blocks.append(('video', [('title', text(v.h3)), ('youtube_id', yid), ('meta', text(v.find(class_='meta')))]))
write('videos', [('_model', 'videos'), ('title', title), ('lede', lede), ('videos', flow(blocks))])

# ---------- repeaters ----------
s = soup('repeaters')
main, head, title, lede = page_parts(s)
bands = []
for h2 in main.select('h2[id^=band-]'):
    rows = []
    for tr in h2.find_next_sibling(class_='table-scroll').select('tbody tr'):
        td = [text(x) for x in tr.find_all('td')]
        rows.append(dict(output=td[0], offset=td[1], call=td[2], tone=td[3], sponsor=td[4], notes=td[5],
                         club='is-club' in (tr.get('class') or [])))
    bands.append(dict(id=h2['id'][5:], name=text(h2), repeaters=rows))
nets = []
for sec in main.select('.nets section'):
    nets.append(dict(day=text(sec.h3), nets=[dict(time=text(sp[0]), freq=text(sp[1]), name=text(sp[2]))
                                             for sp in (li.find_all('span') for li in sec.select('li'))]))
with open(os.path.join(PROJECT, 'databags', 'repeaters.json'), 'w') as f:
    json.dump(dict(bands=bands, nets=nets), f, indent=2, ensure_ascii=False)
nets_intro = main.find(id='nets').find_next_sibling('p')
write('repeaters', [('_model', 'repeaters'), ('title', title), ('lede', lede),
                    ('feature', str(main.find(class_='feature-repeater'))), ('nets_intro', md(str(nets_intro)))])

# ---------- ham hums ----------
s = soup('ham-hums')
main, head, title, lede = page_parts(s)
lede = re.sub(r' Search every page of\s+(\d+) issues, or browse by year\.', r' Browse all \1 issues by year.', lede)
write('ham-hums', [('_model', 'ham-hums'), ('title', title), ('lede', lede),
                   ('missing_note', md(inner(main.select_one('.hh > .callout'))))])
missing = []
for sec in main.select('.hh-year'):
    year = sec['id'][1:]
    ydir = os.path.join(CONTENT, 'ham-hums', year)
    write(f'ham-hums/{year}', [('_model', 'hh-year')])
    for a in sec.select('a'):
        href = a['href']
        fname = href.split('/')[-1]
        src = os.path.join(MIRROR, href.lstrip('/'))
        t, _, pages = html.unescape(a['title']).partition(' · ')
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(ydir, fname))
        else:
            missing.append(href)
        with open(os.path.join(ydir, fname + '.lr'), 'w') as f:
            f.write(f'title: {t}\n---\nlabel: {text(a)}\n---\npages: {pages.split()[0] if pages else ""}\n')
print('missing PDFs:', len(missing))
with open(os.path.join(MIRROR, '_missing_pdfs.txt'), 'w') as f:
    f.write('\n'.join(missing))

# ---------- photos ----------
s = soup('photos')
main, head, title, lede = page_parts(s)
write('photos', [('_model', 'photos'), ('title', title), ('lede', lede),
                 ('note', md(inner(main.select_one('.albums-page > .callout'))))])
photo_missing = []
for i, card in enumerate(main.select('.album-card')):
    slug = card['href'].rstrip('/').split('/')[-1]
    small = text(card.find(class_='small'))
    year = small.split(' · ')[0] if ' · ' in small else ''
    cover = card.img['src'].split('/')[-1] if card.img else ''
    album_html = os.path.join(MIRROR, 'photos', slug, 'index.html')
    if not os.path.exists(album_html):
        photo_missing.append(slug)
        continue
    am = BeautifulSoup(open(album_html, encoding='utf-8').read(), 'html.parser').find('main')
    if not year:
        meta = text(am.find(class_='page-head').find(class_='meta'))
        year = meta.split(' · ')[1] if ' · ' in meta else ''
    desc = am.select_one('.wrap > .prose') or None
    write(f'photos/{slug}', [('_model', 'album'), ('title', text(am.h1)), ('year', year),
                             ('sort_key', str((i + 1) * 10)), ('cover', cover),
                             ('description', md(inner(desc)) if desc else None)])
    adir = os.path.join(CONTENT, 'photos', slug)
    for j, li in enumerate(am.select('.gallery li')):
        href = li.a['href']
        src = os.path.join(MIRROR, href.lstrip('/'))
        fname = href.split('/')[-1]
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(adir, fname))
        else:
            photo_missing.append(href)
        with open(os.path.join(adir, fname + '.lr'), 'w', encoding='utf-8') as f:
            f.write(f'caption: {li.a.get("data-caption", "")}\n---\nsort_key: {(j + 1) * 10}\n')
print('missing photos/albums:', len(photo_missing))
