import sys, os, re, time, urllib.request, urllib.parse
from html.parser import HTMLParser
BASE = "https://aarc.runasp.net"
OUT = sys.argv[1]
SKIP = re.compile(r'^/(admin|account|login|logout|identity|manage|api|signin|signout)', re.I)
class P(HTMLParser):
    def __init__(s): super().__init__(); s.links=[]
    def handle_starttag(s, t, a):
        for k, v in a:
            if k in ('href','src') and v: s.links.append(v)
            if k == 'srcset' and v: s.links += [x.strip().split()[0] for x in v.split(',') if x.strip()]
def local(url):
    p = urllib.parse.urlparse(url)
    path = p.path or '/'
    if path.endswith('/'): path += 'index.html'
    elif '.' not in os.path.basename(path): path += '/index.html'
    if p.query: path += '__q_' + re.sub(r'[^A-Za-z0-9=_-]', '_', p.query)
    return os.path.join(OUT, path.lstrip('/'))
seen=set(); queue=[BASE+'/']; log=open(os.path.join(OUT,'_crawl.tsv'),'w')
while queue and len(seen) < 1500:
    u = queue.pop(0)
    if u in seen: continue
    seen.add(u)
    try:
        req = urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0 (site-migration)'})
        r = urllib.request.urlopen(req, timeout=30); data = r.read(); ct = r.headers.get('Content-Type',''); code=r.status
    except urllib.error.HTTPError as e:
        code=e.code; data=e.read(); ct=e.headers.get('Content-Type','')
    except Exception as e:
        log.write(f"ERR\t{u}\t{e}\n"); continue
    log.write(f"{code}\t{ct}\t{u}\n"); log.flush()
    if code != 200: continue
    f = local(u); os.makedirs(os.path.dirname(f), exist_ok=True); open(f,'wb').write(data)
    if 'html' in ct or 'css' in ct:
        txt = data.decode('utf-8','replace')
        links = []
        if 'html' in ct:
            p=P(); p.feed(txt); links=p.links
        links += re.findall(r'url\(["\']?([^"\')]+)', txt)
        for l in links:
            a = urllib.parse.urljoin(u, l.replace('&amp;','&')).split('#')[0]
            pa = urllib.parse.urlparse(a)
            if pa.netloc != 'aarc.runasp.net' or pa.scheme not in ('http','https'): continue
            if SKIP.match(pa.path): continue
            a = 'https://aarc.runasp.net' + pa.path + (('?'+pa.query) if pa.query else '')
            if a not in seen: queue.append(a)
    time.sleep(0.5)
print(len(seen))
