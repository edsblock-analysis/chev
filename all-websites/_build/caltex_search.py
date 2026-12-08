"""Site-search pass for the caltex.com lists (after discover_others.py). Every search-results page the Caltex pages use
(the search forms of the stored list pages) answers from the publish search index through
<search page>/jcr:content/par/searchresults.search.json?searchText=<word>&limit=<n>&from=0. "*" returns nothing, so
the index is read with common words of each language. Results that are pages of the lists' websites and not in the lists
(same rules as discover_others.py: own host only, no documents or images) are checked live and merged into
_data/beyond/others.json with "site search" as the way they were found.   Run: python3 caltex_search.py"""
import json, os, re, collections, urllib.parse as up, concurrent.futures as cf

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'discover_others.py')
exec(open(SRC).read().split('found = {}')[0])  # noqa: S102  (key, LISTKEY, scope, canon, get, NOTFOUND, OUT, REPO, TARGET)

WORDS = ['a', 'e', 'i', 'o', 'caltex', 'oil', 'delo', 'havoline', 'dan', 'yang', 'và', 'dầu', 'การ', 'น้ำมัน']
roots = set()
for s in TARGET:
    pj = f'{REPO}/report/chevron/{s}/data/pages.json'
    if not os.path.exists(pj):
        continue
    for x in json.load(open(pj)):
        for f in x.get('forms') or []:
            a = (f.get('action') or '').strip()
            if 'search-results' in a:
                p = up.urlsplit(up.urljoin(x['url'], a)).path
                if up.urlsplit(up.urljoin(x['url'], a)).netloc.lower() == 'www.caltex.com' and p.endswith('.html'):
                    roots.add(p[:-5])


def jget(u, n=5000000):
    """JSON answer of the search servlet (get() keeps only HTML, XML and text bodies)"""
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=70)
        return r.status, r.geturl(), r.read(n).decode('utf-8', 'ignore')
    except urllib.error.HTTPError as e:
        return e.code, u, ''
    except Exception as e:  # noqa: BLE001
        return 0, u, str(e)[:80]


def search(root, w):
    """every result of one word, read 100 at a time (a larger page times out)"""
    out, frm = [], 0
    while frm < 6000:
        u = f'https://www.caltex.com{root}/jcr:content/par/searchresults.search.json?searchText={up.quote(w)}&limit=100&from={frm}'
        st, fin, body = jget(u)
        try:
            j = json.loads(body)
        except ValueError:
            break
        res = j.get('results') or []
        out += [r['href'] for r in res if r.get('href')]
        if not res or not j.get('loadmore'):
            break
        frm += 100
    return out


hits = collections.defaultdict(set)
NOANSWER = []
for r in sorted(roots):          # one request at a time: the search servers are slow; a page that does not answer is skipped
    st, fin, body = jget(f'https://www.caltex.com{r}/jcr:content/par/searchresults.search.json?searchText=caltex&limit=5&from=0')
    try:
        json.loads(body)
    except ValueError:
        NOANSWER.append(f'{r} (HTTP {st})')
        print(r, 'search does not answer', st, flush=True)
        continue
    for w in WORDS:
        for h in search(r, w):
            hits[canon(up.urljoin('https://www.caltex.com/', h))].add(r)
    print(r, 'done, distinct results so far', len(hits), flush=True)
per_root = collections.Counter(r for rs in hits.values() for r in rs)
print('search pages', len(roots), '| distinct results', len(hits), flush=True)

D = json.load(open(f'{OUT}/others.json'))
bykey = {key(p['url']): p for p in D['pages']}
for p in D['pages']:
    for u in p['urls']:
        bykey.setdefault(key(u), p)
new, already, inlist = [], 0, 0
for u in hits:
    if not scope(u):
        continue
    if key(u) in LISTKEY:
        inlist += 1
    elif key(u) in bykey:
        already += 1
        if 'site search' not in bykey[key(u)]['via']:
            bykey[key(u)]['via'] = sorted(set(bykey[key(u)]['via']) | {'site search'})
    else:
        new.append(u)
print(f'results in the lists {inlist}, already found by sitemap or crawl {already}, new {len(new)}', flush=True)
added, nc = 0, collections.Counter()
with cf.ThreadPoolExecutor(8) as ex:
    for u, (st, fin, body) in zip(new, ex.map(get, new)):
        t = re.search(r'<title[^>]*>(.*?)</title>', body, re.S | re.I)
        title = html.unescape(t.group(1)).strip()[:160] if t else ''
        if st != 200:
            nc[str(st)] += 1
        elif not scope(fin) or up.urlsplit(fin).netloc.lower() != up.urlsplit(u).netloc.lower():
            nc['ends on another website'] += 1
        elif NOTFOUND.search(title):
            nc['soft 404'] += 1
        elif key(fin) in LISTKEY:
            nc['same page as a list URL'] += 1
        elif key(fin) in bykey:
            bykey[key(fin)]['via'] = sorted(set(bykey[key(fin)]['via']) | {'site search'})
        else:
            p = {'url': canon(fin), 'list': scope(fin), 'via': ['site search'], 'title': title, 'from': sorted(hits[u])[0] + '.html (site search)', 'urls': [u]}
            D['pages'].append(p)
            bykey[key(fin)] = p
            added += 1
D['pages'].sort(key=lambda p: (p['list'], p['url']))
D['search'] = {'searchPages': sorted(roots), 'noAnswer': NOANSWER, 'words': WORDS, 'distinctResults': len(hits), 'inLists': inlist, 'alreadyFound': already, 'added': added, 'notCounted': dict(nc)}
json.dump(D, open(f'{OUT}/others.json', 'w'), indent=1, ensure_ascii=False)
print('added by site search:', added, dict(nc), '| total missing pages', len(D['pages']), collections.Counter(p['list'] for p in D['pages']).most_common())
