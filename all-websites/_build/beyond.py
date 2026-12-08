"""Pages found beyond the 46 supplied lists, each one assigned to the list of its website (imported by build.py).

Where they come from
  * The 31 lists of the Chevron AEM platform (30 Phase 1 lists + tr.texacolubricants.com): the platform discovery of
    2026-11-27/28 (report/chevron-platform: link crawl of every domain, JavaScript links, owner-domain check and the AEM
    site-search index; one page per content path, physical.json). A page counts when no URL of it is in any list.
  * The 15 other lists (12 caltex.com lists, caltexlubricants.com, chevronfuelsolutions.com, texaco.com.ng):
    discover_others.py (sitemaps, link crawl) and caltex_search.py (site search), 2026-12-02 → _data/beyond/others.json.
Only each website's own pages: no other host (social networks, partner sites, other Chevron websites), no documents or
images. Status of the platform pages re-checked 2026-12-02 (_data/beyond/status.json); the caltex.com pages were checked
live when found. A page whose URL, or the URL it ends on, is a line of a list (or where a list line ends) is the same
page and does not count.
Analysis of every page found (template, blocks = AEM components, integrations, forms): the Phase 1 pages from
report/chevron-phase1/_data/extra-pages, the five platform websites outside the lists from report/chevron-platform/unlisted,
the caltex.com pages from _data/beyond/analysis (analyse_beyond.sh)."""
import csv, json, os, re, glob, collections, urllib.parse as up

REPO = '/backups/edsblock-analysis/eds-wag/repo'
R = f'{REPO}/report'
B = f'{R}/all-websites/_data/beyond'
U = f'{REPO}/url/urls-by-site'
ident = lambda f: re.sub(r'[^a-z0-9]+', '-', f.lower()).strip('-')
FILES = sorted(f[:-4] for f in os.listdir(U) if f.endswith('.txt'))
LINES = {ident(f): [l.strip().rstrip(',') for l in open(f'{U}/{f}.txt') if l.strip()] for f in FILES}


def key(u):
    s = up.urlsplit(u.strip())
    h = s.netloc.lower().split(':')[0]
    h = h[4:] if h.startswith('www.') else h
    p = re.sub(r'\.html?$', '', re.sub(r'/+', '/', s.path or '/')).rstrip('/') or '/'
    return h + p.lower()


LISTKEY = {}
for s, ls in LINES.items():
    for l in ls:
        LISTKEY.setdefault(key(l), s)
for r in csv.DictReader(open(f'{R}/url-status/csv/all-46-lists.csv')):
    if r['final_url_if_redirected']:
        LISTKEY.setdefault(key(r['final_url_if_redirected']), ident(r['list']))

bare = lambda h: h.lower()[4:] if h.lower().startswith('www.') else h.lower()
MAIN = {}
for s, ls in LINES.items():
    h = bare(up.urlsplit(ls[0]).netloc)
    if ident(h) == s:
        MAIN[h] = s
MAIN['texacomadeniyaglar.com.tr'] = 'tr-texacolubricants-com'      # tr.texacolubricants.com redirects to this website
SUB = [('chevrontexacorewards.com', '/en_us/kiosk', 'chevrontexacorewards-com-en-us-kiosk'), ('chevrontexacorewards.com', '/es_us', 'chevrontexacorewards-com-es-us'),
       ('extramile.chevrontexacorewards.com', '/en_us/kiosk', 'extramile-chevrontexacorewards-com-en-us-kiosk'), ('chevronwithtechron.com', '/es_us', 'chevronwithtechron-com-es-us')]
UNLISTED_SITES = {'me.caltexlubricants.com', 'ar.caltexlubricants.com', 'es.texacolubricants.com', 'rs.texacolubricants.com', 'caltex.com.sa'}
HOW = {'crawl': 'link crawl', 'search': 'site search', 'probe': 'owner-domain check', 'sitemap': 'sitemap', 'link crawl': 'link crawl', 'site search': 'site search'}


def flags(u, title):
    p = up.urlsplit(u).path.lower()
    segs = [x for x in re.split(r'[/.]', p) if x]
    out = []
    if any('unpublished' in x for x in segs) or 'unpublished' in title.lower():
        out.append('in an "unpublished pages" folder: confirm it should be migrated')
    if any(x in ('error-pages', 'errors', '404', '500') for x in segs):
        out.append('error page: becomes the 404 page of the new site, not a page')
    if any(re.fullmatch(r'(test|tests|testing|demo|temp|tmp|sample|dummy)([-_].*|\d*)', x) for x in segs):
        out.append('looks like a test or demo page: confirm')
    if any(re.search(r'(^|[-_])(backup|bkp|old|copy)([-_]|$)|_v2$|^v2$', x) for x in segs):
        out.append('looks like a backup or older copy: confirm')
    return '; '.join(out)


# ---------- analysis data of every page found ----------
ANA = {}
for d in glob.glob(f'{R}/chevron-phase1/_data/extra-pages/*/data') + glob.glob(f'{R}/chevron-platform/unlisted/*/data') + glob.glob(f'{B}/analysis/*/data'):
    tpl = {x['url']: x.get('template') for x in json.load(open(f'{d}/url-templates.json'))} if os.path.exists(f'{d}/url-templates.json') else {}
    comp = {}
    if os.path.exists(f'{d}/aem-inventory.json'):
        for x in json.load(open(f'{d}/aem-inventory.json'))['pages']:
            if x.get('components'):
                comp[x['url']] = sorted({c['name'] for c in x['components']})
    for x in json.load(open(f'{d}/pages.json')) if os.path.exists(f'{d}/pages.json') else []:
        ANA[x['url']] = {'template': tpl.get(x['url']) or '', 'blocks': comp.get(x['url']) or sorted((x.get('blocks') or {}).keys()),
                         'integrations': sorted(set(x.get('integrations') or [])), 'forms': x.get('forms') or [], 'status': str(x.get('status'))}


def row(url, lst, via, status, result, final, title, frm):
    a = ANA.get(url) or {}
    return {'url': url, 'list': lst, 'via': ', '.join(sorted({HOW.get(v, v) for v in via})), 'status': status, 'result': result, 'final': final if final and final != url else '',
            'title': title, 'template': a.get('template', ''), 'blocks': a.get('blocks', []), 'integrations': a.get('integrations', []), 'forms': a.get('forms', []),
            'analysed': bool(a), 'note': flags(url, title), 'from': frm or ''}


BEYOND = collections.defaultdict(list)     # list id -> working pages found beyond that list
UNLISTED = []                              # working pages of websites that no list covers
DROPPED = collections.Counter()            # found, but not a working page today / same page as a list line

# 1. platform discovery
PH = json.load(open(f'{R}/chevron-platform/_data/physical.json'))
ST = json.load(open(f'{B}/status.json'))
for p in PH['pages']:
    if 'list' in p['source']:
        continue
    u = p['example']
    if key(u) in LISTKEY:
        DROPPED['same page as a list line (the URL a list line ends on)'] += 1
        continue
    st = ST.get(u, {})
    code, fin, title = st.get('status'), st.get('final', u), st.get('title') or p.get('title') or ''
    if code != 200:
        DROPPED[f'answers {code} today'] += 1
        continue
    if bare(up.urlsplit(fin).netloc) != bare(up.urlsplit(u).netloc):
        DROPPED['ends on another website today'] += 1
        continue
    o = p['owner']
    lst = next((s for h, pre, s in SUB if o == h and up.urlsplit(u).path.lower().startswith(pre)), None) or MAIN.get(o)
    r = row(u, lst or o, p['source'], 200, 'Working (200)', fin, title, '')
    if o in UNLISTED_SITES or not lst:
        r['list'] = o
        UNLISTED.append(r)
    else:
        BEYOND[lst].append(r)

# 2. the 15 other lists (sitemaps, link crawl, site search)
OT = json.load(open(f'{B}/others.json')) if os.path.exists(f'{B}/others.json') else {'pages': []}
for p in OT['pages']:
    r = row(p['url'], p['list'], p['via'], 200, 'Working (200)', '', p.get('title', ''), p.get('from'))
    if p['list'].startswith('none:'):
        r['list'] = p['list'][5:]
        UNLISTED.append(r)
    else:
        BEYOND[p['list']].append(r)
for v in BEYOND.values():
    v.sort(key=lambda r: r['url'])
UNLISTED.sort(key=lambda r: (r['list'], r['url']))

COVER = {}       # how each list was checked for pages beyond it
_crawled = {bare(h) for h in json.load(open(f'{R}/chevron-platform/_data/full-crawl.json'))}
_searched = {k.split('|')[0] for k in json.load(open(f'{R}/chevron-platform/_data/search-discovery.json'))['queries']}
for s, ls in LINES.items():
    h = bare(up.urlsplit(ls[0]).netloc)
    if h in _crawled:
        COVER[s] = ('2026-11-27/28', 'link crawl, JavaScript links, owner-domain check' + (', site search' if h in _searched else ''))
    else:
        COVER[s] = ('2026-12-02', 'sitemaps, link crawl' + (', site search' if h == 'caltex.com' else ''))
STATS = {'beyond': sum(len(v) for v in BEYOND.values()), 'unlisted': len(UNLISTED), 'dropped': dict(DROPPED),
         'others': {k: OT.get(k) for k in ('checked', 'aliases', 'notCounted', 'sitemaps', 'search')}}

if __name__ == '__main__':
    print(STATS)
    print(sorted(((k, len(v)) for k, v in BEYOND.items()), key=lambda x: -x[1]))
    print(collections.Counter(r['list'] for r in UNLISTED))
    print('analysed', sum(r['analysed'] for v in BEYOND.values() for r in v), 'of', STATS['beyond'])
