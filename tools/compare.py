import sys, os, difflib
from bs4 import BeautifulSoup
M, B = sys.argv[1], sys.argv[2]
pages = ['index.html'] + [p + '/index.html' for p in ['photos'] + ['photos/' + a for a in sorted(os.listdir(os.path.join(M, 'photos'))) if a not in ('files', 'index.html')] + ['about','activities','area-clubs','contacts','eswap','events','get-licensed','ham-hums','history','join','new-ham-faq','news','news/ares-skywarn','news/flea-esta-2026','news/market-to-market-relay-2026','news/market-to-market-thank-you','past-presidents','repeaters','videos']]
def words(path):
    s = BeautifulSoup(open(path, encoding='utf-8').read(), 'html.parser')
    m = s.find('main')
    for f in m.find_all('form'): f.decompose()
    return ' '.join(m.get_text(' ').split()).split(' ')
for p in pages:
    a, b = words(os.path.join(M, p)), words(os.path.join(B, p))
    d = [x for x in difflib.unified_diff(a, b, lineterm='', n=0) if not x.startswith(('---','+++','@@'))]
    print(f'{p}: {len(a)} vs {len(b)} words, {len(d)} diffs', ' '.join(d[:30]))
