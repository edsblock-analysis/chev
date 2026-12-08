"""Pages beyond the supplied lists for the 15 lists the platform crawl did not cover: the 12 caltex.com lists,
caltexlubricants.com, chevronfuelsolutions.com and texaco.com.ng.

Sources: the sitemaps named in robots.txt (the caltex.com sitemaps write every <loc> on www.chevronlubricants.com; the
path is a caltex.com page, so the host is put back to www.caltex.com and the page is checked live there), the links of the
stored copy of every list page (report/chevron/<list>/pages) and a link crawl of every page found (breadth first).
Only the website's own pages count: links to any other host (social networks, partner sites, other Chevron sites) are
never followed or kept; documents and images (PDF, JPG, …), /content/dam, /etc, /bin, /services and /libs are left out.
A page counts as missing from the lists when it answers 200 on the same host, is not a "not found" page, and neither its
URL nor the URL it ends on is a line of any of the 46 lists (http/https, trailing slash and .html ignored).
Every page belongs to the list of its section: caltex.com/<country>[/<language>] → that country list, /kh and the pages
outside any country → the caltex.com list; countries no list covers (for example /za, /nz) are kept apart as
"not in any list". Writes _data/beyond/others.json.   Run: python3 discover_others.py"""
import json, os, re, sys, html, urllib.request, urllib.error, urllib.parse as up, concurrent.futures as cf, collections, time

REPO = '/backups/edsblock-analysis/eds-wag/repo'
OUT = f'{REPO}/report/all-websites/_data/beyond'
os.makedirs(OUT, exist_ok=True)
U = f'{REPO}/url/urls-by-site'
ident = lambda f: re.sub(r'[^a-z0-9]+', '-', f.lower()).strip('-')
FILES = sorted(f[:-4] for f in os.listdir(U) if f.endswith('.txt'))
LINES = {ident(f): [l.strip().rstrip(',') for l in open(f'{U}/{f}.txt') if l.strip()] for f in FILES}
TARGET = [s for s in LINES if s.startswith('caltex')] + ['chevronfuelsolutions-com', 'texaco-com-ng']
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'}
ASSET = re.compile(r'\.(pdf|jpe?g|png|gif|svg|webp|ico|zip|docx?|xlsx?|pptx?|mp[34]|mov|avi|css|js|json|xml|txt|woff2?|ttf|eot|csv)$', re.I)
SKIP = ('/content/dam/', '/etc/', '/etc.clientlibs/', '/bin/', '/services/', '/libs/', '/apps/', '/conf/', '/system/')
NOTFOUND = re.compile(r'not found|page not found|\b404\b|no encontrad|introuvable|halaman tidak|ไม่พบ|không tìm thấy|找不到', re.I)


def key(u):
    s = up.urlsplit(u.strip())
    h = s.netloc.lower().split(':')[0]
    h = h[4:] if h.startswith('www.') else h
    p = re.sub(r'/+', '/', s.path or '/')
    p = re.sub(r'\.html?$', '', p).rstrip('/') or '/'
    return h + p.lower()


LISTKEY = {}
for s, ls in LINES.items():
    for l in ls:
        LISTKEY.setdefault(key(l), s)
# the URL each list line ends on (url-status) is the same page as that line
import csv
for r in csv.DictReader(open(f'{REPO}/report/url-status/csv/all-46-lists.csv')):
    if r['final_url_if_redirected']:
        LISTKEY.setdefault(key(r['final_url_if_redirected']), ident(r['list']))

CX = [('/hk/en', 'caltex-com-hk-en'), ('/hk/zh', 'caltex-com-hk-zh'), ('/id/en', 'caltex-com-id-en'), ('/id/id', 'caltex-com-id-id'), ('/au', 'caltex-com-au'), ('/my', 'caltex-com-my'),
      ('/ph', 'caltex-com-ph'), ('/pk', 'caltex-com-pk'), ('/sg', 'caltex-com-sg'), ('/th', 'caltex-com-th'), ('/vn', 'caltex-com-vn'), ('/kh', 'caltex-com')]
HOSTS = {'caltex.com', 'caltexlubricants.com', 'chevronfuelsolutions.com', 'texaco.com.ng'}


def scope(u):
    """list id (or 'none:<section>') of a page of the 15 lists' websites, None for anything else"""
    s = up.urlsplit(u)
    if s.scheme not in ('http', 'https'):
        return None
    h = s.netloc.lower().split(':')[0]
    h = h[4:] if h.startswith('www.') else h
    p = s.path or '/'
    if h not in HOSTS or ASSET.search(p) or any(p.startswith(x) for x in SKIP):
        return None
    if h != 'caltex.com':
        return {'caltexlubricants.com': 'caltexlubricants-com', 'chevronfuelsolutions.com': 'chevronfuelsolutions-com', 'texaco.com.ng': 'texaco-com-ng'}[h]
    pl = p.lower()
    for pre, s_ in CX:
        if pl == pre or re.match(re.escape(pre) + r'([/._]|\d|$)', pl):
            return s_
    m = re.match(r'/([a-z]{2})([/.]|$)', pl)
    if m:
        return f'none:caltex.com/{m.group(1)}'
    return 'caltex-com'


def canon(u):
    s = up.urlsplit(u)
    h = s.netloc.lower()
    return up.urlunsplit(('https', h, re.sub(r'/+', '/', s.path or '/'), '', ''))


def get(u, n=400000):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40)
        ct = r.headers.get('content-type', '')
        b = r.read(n).decode('utf-8', 'ignore') if ('html' in ct or 'xml' in ct or 'text' in ct) else ''
        return r.status, r.geturl(), b
    except urllib.error.HTTPError as e:
        return e.code, u, ''
    except Exception as e:
        return 0, u, str(e)[:80]


HREF = re.compile(r'''href\s*=\s*["']([^"'#\s]+)''', re.I)


def links(base, body):
    out = set()
    for h in HREF.findall(body):
        h = html.unescape(h)
        if h.startswith(('mailto:', 'tel:', 'javascript:', 'data:')):
            continue
        try:
            a = up.urljoin(base, h)
        except ValueError:
            continue
        if scope(a):
            out.add(canon(a))
    return out


found = {}          # canonical url -> {via, list, from}
def add(u, via, frm=None):
    u = canon(u)
    sc = scope(u)
    if not sc:
        return
    e = found.setdefault(u, {'via': set(), 'list': sc, 'from': None})
    e['via'].add(via)
    if frm and not e['from']:
        e['from'] = frm


# 1. sitemaps (robots.txt of each host)
sm_count = collections.Counter()
for host in ('www.caltex.com', 'caltexlubricants.com', 'www.chevronfuelsolutions.com', 'www.texaco.com.ng'):
    st, fin, body = get(f'https://{host}/robots.txt')
    sms = re.findall(r'(?im)^\s*sitemap:\s*(\S+)', body) if st == 200 else []
    sms = sms or [f'https://{host}/sitemap.xml']
    seen = set()
    while sms:
        sm = sms.pop().rstrip(',')
        if sm in seen:
            continue
        seen.add(sm)
        st, fin, body = get(sm, 20000000)
        if st != 200:
            continue
        locs = [html.unescape(x) for x in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', body)]
        if '<sitemapindex' in body:
            sms += locs
            continue
        for l in locs:
            s_ = up.urlsplit(l)
            if host == 'www.caltex.com' and s_.netloc.lower() != 'www.caltex.com':  # caltex.com sitemaps write the wrong host
                l = up.urlunsplit(('https', 'www.caltex.com', s_.path, '', ''))
            if scope(l):
                add(l, 'sitemap', sm)
                sm_count[host] += 1
print('sitemaps:', dict(sm_count), flush=True)

# 2. links of the stored copy of every list page
for s in TARGET:
    d = f'{REPO}/report/chevron/{s}'
    pj = f'{d}/data/pages.json'
    if not os.path.exists(pj):
        continue
    for x in json.load(open(pj)):
        fn = re.sub(r'[^a-zA-Z0-9]+', '_', re.sub(r'^https?://', '', x['url'])).strip('_') + '.html'
        f = f'{d}/pages/{fn}'
        if os.path.exists(f):
            for l in links(x['url'], open(f, errors='ignore').read()):
                add(l, 'link crawl', x['url'])
print('after stored pages:', len(found), flush=True)

# 3. live check + link crawl of every page not already in the lists
checked = {}
SECTION_CAP = 400              # pages per section that no list covers (shown apart, not crawled in depth)
MAXN = 20000
t0 = time.time()
while True:
    todo = [u for u in found if u not in checked and key(u) not in LISTKEY]
    sec = collections.Counter(found[u]['list'] for u in checked if found[u]['list'].startswith('none:'))
    todo = [u for u in todo if not found[u]['list'].startswith('none:') or sec[found[u]['list']] < SECTION_CAP]
    if not todo or len(checked) >= MAXN:
        break
    with cf.ThreadPoolExecutor(8) as ex:
        for u, (st, fin, body) in zip(todo, ex.map(get, todo)):
            t = re.search(r'<title[^>]*>(.*?)</title>', body, re.S | re.I)
            checked[u] = {'status': st, 'final': fin, 'title': html.unescape(t.group(1)).strip()[:160] if t else ''}
            if st == 200 and body and scope(fin) and not NOTFOUND.search(checked[u]['title']):
                for l in links(fin, body):
                    add(l, 'link crawl', u)
    print(f'{time.time() - t0:.0f}s checked {len(checked)} found {len(found)}', flush=True)

# 4. decide
pages, aliases, broken = {}, 0, collections.Counter()
for u, e in found.items():
    if key(u) in LISTKEY:
        continue
    c = checked.get(u)
    if not c:
        continue
    fin = c['final']
    if c['status'] != 200:
        broken[str(c['status'])] += 1
        continue
    if not scope(fin) or up.urlsplit(fin).netloc.lower().removeprefix('www.') != up.urlsplit(u).netloc.lower().removeprefix('www.'):
        broken['ends on another website'] += 1
        continue
    if NOTFOUND.search(c['title']):
        broken['soft 404'] += 1
        continue
    if key(fin) in LISTKEY:
        aliases += 1
        continue
    fk = key(fin)
    p = pages.setdefault(fk, {'url': canon(fin), 'list': scope(fin), 'via': set(), 'title': c['title'], 'from': e['from'], 'urls': []})
    p['via'] |= e['via']
    p['urls'].append(u)
for p in pages.values():
    p['via'] = sorted(p['via'])
json.dump({'checked': len(checked), 'aliases': aliases, 'notCounted': dict(broken), 'sitemaps': dict(sm_count),
           'pages': sorted(pages.values(), key=lambda p: (p['list'], p['url']))}, open(f'{OUT}/others.json', 'w'), indent=1, ensure_ascii=False)
print('missing pages:', len(pages), collections.Counter(p['list'] for p in pages.values()).most_common(), '| aliases', aliases, '| not counted', dict(broken))
