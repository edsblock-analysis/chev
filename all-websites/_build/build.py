"""Consolidated report of all 46 supplied site lists: the URLs of the list files (as given: every line counts as itself,
no de-duplication, no canonical merging) PLUS the pages of each list's website found beyond the list (link crawl,
sitemaps, site search, owner-domain check; own pages only, never another website; beyond.py). The final URL list is
both together. Websites that no list covers are reported apart (beyond.html) and are not added to any list.

Per list: platform and code base, brand look, Phase 1 or not, sign-in; URL status (report/url-status: live re-check
2026-11-30 for the 30 Phase 1 lists, 2026-12-02 for the other 16); and for the WORKING URLs: page templates, blocks (AEM
components), third-party integrations and forms with the system they post to.
Sources: report/url-status/csv/<list>.csv (status), report/chevron-phase1/list-analysis/<list>.csv (Phase 1 template and
blocks), _data/list-templates/<list>.json (template of every URL of the other 16 lists, no de-duplication,
list_templates.sh), report/chevron/<list>/data/{aem-inventory,pages}.json (+ the Phase 1 re-extraction and gap runs).
Writes report/all-websites/index.html, sites/<list>.html, csv/<list>.csv, csv/all-websites.csv, csv/all-urls.csv.
Run: python3 build.py (after report/url-status/_build/build.py)"""
import csv, html, json, os, re, sys, collections, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beyond as BY  # noqa: E402
sys.path.insert(0, f'{os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))}/delivery-plan/_build')
import repos as _RP  # noqa: E402  (four repositories: the track of each list)

REPO = '/backups/edsblock-analysis/eds-wag/repo'
R = f'{REPO}/report'
OUT = f'{R}/all-websites'
P1 = f'{R}/chevron-phase1'
US = f'{R}/url-status'
E = lambda s: html.escape(str(s if s is not None else ''))
for d in ('sites', 'csv'):
    os.makedirs(f'{OUT}/{d}', exist_ok=True)
FILES = sorted(f[:-4] for f in os.listdir(f'{REPO}/url/urls-by-site') if f.endswith('.txt'))
ident = lambda f: re.sub(r'[^a-z0-9]+', '-', f.lower()).strip('-')
SUMS = {x['s']: x for x in json.load(open(f'{US}/_data/summary.json'))}
FAM = json.load(open(f'{R}/chevron/storybook/config/families.json'))
SB = json.load(open(f'{R}/chevron/storybook/config/site-brands.json'))
P1SET = {s for f in FAM['families'] if f['repo'] == 'CP' for s in f['sites'] + f['childLists']}
LOOKS = {'chevron': 'Chevron Lubricants', 'texaco-lubricants': 'Texaco Lubricants', 'marine': 'Chevron Marine Products', 'oronite': 'Oronite', 'techron': 'Chevron with Techron (fuels)',
         'texaco-fuels': 'Texaco (fuels)', 'rewards': 'Chevron Texaco Rewards / ExtraMile', 'caltex-redesign': 'Caltex redesign', 'caltex-legacy': 'Caltex legacy', 'caltex-b2b': 'Caltex B2B', 'mixed': 'mixed (redesign and legacy pages)', 'none': '—'}
PARENTS = {c: next((s for s in FAM['families'][1]['sites'] if c.startswith(s + '-')), c) for c in FAM['families'][1]['childLists']}


def platform(s, group):
    if s in P1SET:
        return 'Chevron AEM platform (chevron-lubricants-redesign library + brand library); Edge Delivery repository ' + {'1': 'chevron (Pod 1)', '2': 'texaco (Pod 2)', '3': 'rewards (Pod 3)'}.get(_RP.track_of(s), '—')
    return {'caltex-com': 'Caltex AEM (global hub: redesign and legacy pages)', 'tr-texacolubricants-com': 'Not AEM: Bootstrap site of the Texaco licensee in Turkey (texacomadeniyaglar.com.tr)',
            'caltexlubricants-com': 'Redirects to caltex.com/sg (Caltex AEM)', 'chevronfuelsolutions-com': 'No answer (no working page)', 'texaco-com-ng': 'Chevron AEM load balancer, no page (404)'}.get(
        s, 'Caltex AEM, redesign (caltex-b2c library)' if group.startswith('Caltex redesign') else 'Caltex AEM, legacy (designs/caltex)' if group.startswith('Caltex legacy') else '—')


def look(s):
    b = (SB.get(s) or SB.get(PARENTS.get(s, s)) or {}).get('brand', '')
    return LOOKS.get(b.split('/')[-1], b.split('/')[-1] or '—')


SIGNIN = {}
for s in ('chevrontexacorewards-com', 'chevrontexacorewards-com-es-us', 'chevrontexacorewards-com-en-us-kiosk'):
    SIGNIN[s] = ('Own sign-in', 'Chevron Texaco Rewards account: sign-up and log-in with an SMS code, account pages (AUTH-01)')
for s in ('extramile-chevrontexacorewards-com', 'extramile-chevrontexacorewards-com-en-us-kiosk'):
    SIGNIN[s] = ('Own sign-in', 'ExtraMile Rewards: SMS-code sign-up and log-in, same account pages (AUTH-02)')
SIGNIN['chevronwithtechron-com'] = ('Password-protected area', 'Safeload / ULSD driver training behind a shared password (AUTH-12); app sign-up and card account links leave the site (AUTH-03)')
SIGNIN['chevronwithtechron-com-es-us'] = ('Links to a sign-in elsewhere', 'App sign-up and card account links leave the site (AUTH-03)')
SIGNIN['texaco-com'] = ('Links to a sign-in elsewhere', 'App sign-up and Texaco card account (Synchrony) links (AUTH-03)')
SIGNIN['oronite-com'] = ('Links to a sign-in elsewhere', 'Oronite Connect customer portal (Salesforce Experience Cloud + Okta) (AUTH-08)')
SIGNIN['chevronmarineproducts-com'] = ('Links to a sign-in elsewhere', 'LubeCharts, FAST, OnePort portals (AUTH-09)')
for s in ('caltex-com-hk-en', 'caltex-com-hk-zh', 'caltex-com-my', 'caltex-com-ph'):
    SIGNIN[s] = ('Own sign-in', 'Caltex Rewards (redesign): log-in, register with SMS code and email, password, profile, rewards summary (AUTH-04); CaltexGO app accounts (AUTH-06)')
SIGNIN['caltex-com-th'] = ('Own sign-in', 'Caltex Rewards (legacy): log-in, rewards summary, profile edit (AUTH-05)')
SIGNIN['caltex-com-sg'] = ('Links to a sign-in elsewhere', 'CaltexGO app, StarCard fleet portal, Plus! (AUTH-06, AUTH-07)')
SIGNIN['caltex-com'] = ('Links to a sign-in elsewhere', 'StarCard Online fleet portal, Retailer Gateway, Astron Energy B2B (AUTH-07)')
SIGNIN['caltex-com-au'] = ('Links to a sign-in elsewhere', 'StarCard Online fleet portal (AUTH-07)')
LUBE_NOTE = ('None (link to the PDS / SDS document app)', 'Links to the PDS / SDS app (cglapps.chevron.com), to be confirmed as public (AUTH-10)')


def form_system(f, page):
    a = (f.get('action') or '').strip()
    if f.get('kind') == 'search' or 'search' in a:
        return 'Site search'
    if not a or a == '(js-handled)':
        return 'Form handled in JavaScript'
    u = urllib.parse.urlsplit(urllib.parse.urljoin(page, a))
    h, p = u.netloc.lower(), u.path
    if 'form-processor' in p:
        return f'Salesforce Marketing Cloud CloudPages ({h})'
    if 'webto.salesforce' in h:
        return 'Salesforce Web-to-Case / Web-to-Lead'
    if 'sibforms' in h:
        return 'Brevo (Sendinblue)'
    if 'marketo' in h or 'mkto' in h:
        return 'Marketo'
    if 'servlet' in p or p.endswith('.json') or '/bin/' in p:
        return f'AEM servlet ({p[:60]})'
    if (f.get('method') or 'get').lower() == 'get' and h == urllib.parse.urlsplit(page).netloc.lower():
        return 'Locator / finder (GET to a page of the site)' if re.search(r'find|locator|station|distributor', p, re.I) else 'Same-site page (GET)'
    return f'Other ({h})'


def pages_data(s):
    out = {}
    for p in (f'{R}/chevron/{s}/data/pages.json', f'{P1}/_data/list-reextract/{s}/data/pages.json', f'{P1}/_data/gap/{s}/data/pages.json'):
        if os.path.exists(p):
            for x in json.load(open(p)):
                if x.get('status') == 200 or x['url'] not in out:
                    out[x['url']] = x
    return out


def components(s):
    out = {}
    for p in (f'{R}/chevron/{s}/data/aem-inventory.json', f'{P1}/_data/list-reextract/{s}/data/aem-inventory.json', f'{P1}/_data/gap/{s}/data/aem-inventory.json'):
        if os.path.exists(p):
            for x in json.load(open(p))['pages']:
                if x.get('components'):
                    out[x['url']] = sorted({c['name'] for c in x['components']})
    return out


CSS = open(f'{US}/index.html').read().split('<style>')[1].split('</style>')[0]
PAGE = lambda title, body, up='': f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{E(title)}</title><style>{CSS}</style></head><body><header class=top><b>All 46 websites · consolidated report</b> &nbsp; <a href='{up}index.html' style='color:#dfe8f7'>overview</a></header><main>{body}</main></body></html>"
tbl = lambda head, rows: '<table><tr>' + ''.join(f"<th{' class=n' if h_.startswith('#') else ''}>{E(h_.lstrip('#'))}</th>" for h_ in head) + '</tr>' + ''.join('<tr>' + ''.join(f"<td{' class=n' if head[i].startswith('#') else ''}>{c}</td>" for i, c in enumerate(r)) + '</tr>' for r in rows) + '</table>'
summary, all_urls = [], []
for f in FILES:
    s = ident(f)
    S = SUMS[s]
    status = [r for r in csv.DictReader(open(f'{US}/csv/{s}.csv')) if r.get('source', 'Your list') == 'Your list']   # the pages beyond the list are added below from beyond.py
    p1 = {r['url']: r for r in csv.DictReader(open(f'{P1}/list-analysis/{s}.csv'))} if os.path.exists(f'{P1}/list-analysis/{s}.csv') else {}
    tpl = json.load(open(f'{OUT}/_data/list-templates/{s}.json')) if not p1 and os.path.exists(f'{OUT}/_data/list-templates/{s}.json') else {}
    comp = components(s) if not p1 else {}
    pd = pages_data(s)
    T, B, I, F = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    analysed = 0
    rows = []
    for r in status:
        u = r['url']
        working = r['result'].startswith('Working')
        t = b = ''
        if p1:
            t, b = p1.get(u, {}).get('template', ''), p1.get(u, {}).get('blocks', '')
        else:
            t, b = tpl.get(u, ''), ', '.join(comp.get(u, []))
        x = pd.get(u) or {}
        integ = sorted(set(x.get('integrations') or [])) if x.get('status') == 200 else []
        forms = sorted({form_system(fm, u) for fm in (x.get('forms') or [])}) if x.get('status') == 200 else []
        if working:
            if t and (b or x.get('status') == 200):
                analysed += 1
            T[t or 'not classified'] += 1
            B.update(y for y in b.split(', ') if y)
            I.update(integ)
            F.update(forms)
        rows.append([u, r['http_status'], r['result'], t if working else '', b if working else '', ', '.join(integ) if working else '', ', '.join(forms) if working else '', r['note'], 'Your list'])
        all_urls.append([f] + rows[-1])
    nlist = len(rows)
    for x in BY.BEYOND.get(s, []):
        u = x['url']
        t, b = x['template'], ', '.join(x['blocks'])
        forms = sorted({form_system(fm, u) for fm in x['forms']})
        if t and (b or x['analysed']):
            analysed += 1
        T[t or 'not classified'] += 1
        B.update(x['blocks'])
        I.update(x['integrations'])
        F.update(forms)
        rows.append([u, '200', 'Working (200)', t, b, ', '.join(x['integrations']), ', '.join(forms), x['note'], f"Found beyond the list ({x['via']})"])
        all_urls.append([f] + rows[-1])
    nb = len(rows) - nlist
    sig = SIGNIN.get(s) or (LUBE_NOTE if s in P1SET and look(s) in ('Chevron Lubricants', 'Texaco Lubricants') else ('None', ''))
    rec = {'s': s, 'file': f, 'group': S['group'], 'phase1': s in P1SET, 'platform': platform(s, S['group']), 'look': look(s), 'signin': sig, 'urls': S['urls'], 'working': S['working'], 'broken': S['broken'],
           'away': S['away'], 'date': S['date'], 'analysed': analysed, 'beyond': nb, 'final': S['working'] + nb, 'migrate': _RP.PAGES_OF.get(s, 0) if _RP.track_of(s) else 0, 'cover': BY.COVER[s], 'templates': T, 'blocks': B, 'integrations': I, 'forms': F, 'c': S['c']}
    summary.append(rec)
    with open(f'{OUT}/csv/{s}.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['url', 'http_status', 'result', 'template', 'blocks', 'integrations', 'forms (posts to)', 'note', 'source'])
        w.writerows(rows)
    # ---------- per website ----------
    js = json.dumps(rows, ensure_ascii=False).replace('</', '<\\/')
    wk = S['working']
    res_rows = [[E(k), f'{v:,}'] for k, v in sorted(S['c'].items(), key=lambda kv: -kv[1])]
    body = f"""<p class=muted><a href='../index.html'>All 46 websites</a> · <a href='../csv/{s}.csv'>Download this website's CSV</a></p>
<h1>{E(f)}</h1>
<table><tr><th style='width:200px'>Group</th><td>{E(S['group'])}{' · <b>in Phase 1</b>' if s in P1SET else ''}</td></tr><tr><th>Platform / code base</th><td>{E(rec['platform'])}</td></tr><tr><th>Brand look</th><td>{E(rec['look'])}</td></tr>
<tr><th>Sign-in</th><td><b>{E(sig[0])}</b>{(' — ' + E(sig[1])) if sig[1] else ''}</td></tr><tr><th>URL status checked</th><td>{E(S['date'])} (live request of every URL of the list, following redirects)</td></tr>
<tr><th>Pages beyond the list</th><td>looked for on {E(rec['cover'][0])}: {E(rec['cover'][1])}; this website's own pages only (no other website, no documents or images). <a href='../beyond.html'>How</a></td></tr></table>
<div class=tiles><div class=tile><div class=v>{S['urls']:,}</div><div class=l>URLs in the list (as given)</div></div><div class=tile><div class=v>{wk:,}</div><div class=l>working (200)</div></div><div class=tile><div class=v>{S['broken']:,}</div><div class=l>broken</div></div>
<div class=tile><div class=v>{S['away']:,}</div><div class=l>redirect to another website</div></div><div class=tile><div class=v>{nb:,}</div><div class=l>pages found beyond the list (working)</div></div>
<div class=tile><div class=v>{wk + nb:,}</div><div class=l><b>final list: working addresses</b> (list + beyond)</div></div><div class=tile><div class=v>{rec['migrate']:,}</div><div class=l><b>pages to migrate</b>: each page once, at its official address (<a href='../index.html#pages'>why fewer</a>)</div></div><div class=tile><div class=v>{analysed:,} / {wk + nb:,}</div><div class=l>working pages with template and blocks analysed</div></div>
<div class=tile><div class=v>{len([k for k in T if k != 'not classified'])} · {len(B)}</div><div class=l>templates · blocks</div></div><div class=tile><div class=v>{len(I)} · {len([k for k in F if k != 'Site search'])}</div><div class=l>integrations · form systems</div></div></div>
<div class=two><div><h2>URL results (your list)</h2>{tbl(['Result', '#URLs'], res_rows)}</div><div><h2>Templates (working pages: list + beyond)</h2>{tbl(['Template', '#URLs'], [[E(k), f'{v:,}'] for k, v in T.most_common()])}</div></div>
<div class=two><div><h2>Blocks (AEM components, working URLs)</h2>{tbl(['Block', '#URLs'], [[E(k), f'{v:,}'] for k, v in B.most_common()]) if B else '<p>None found.</p>'}</div>
<div><h2>Integrations (working URLs)</h2>{tbl(['Integration', '#URLs'], [[E(k), f'{v:,}'] for k, v in I.most_common()]) if I else '<p>None found.</p>'}<h2>Forms and where they post</h2>{tbl(['Receiving system', '#URLs'], [[E(k), f'{v:,}'] for k, v in F.most_common()]) if F else '<p>No form.</p>'}</div></div>
<h2>Every URL: your list and the pages found beyond it</h2>
<div class=filters><select id=src><option value=''>List and beyond</option><option value=list>Your list only</option><option value=beyond>Found beyond the list only</option></select><select id=g><option value=''>All URLs</option><option value=working>Working only</option><option value=broken>Broken only</option></select>
<select id=k><option value=''>Any result</option>{''.join(f'<option>{E(k)}</option>' for k in sorted(S['c']))}</select><select id=t2><option value=''>Any template</option>{''.join(f'<option>{E(k)}</option>' for k in sorted(T))}</select>
<input id=q placeholder='Filter by URL, block, integration, form or note…'> <button id=dl type=button>Download these rows (CSV)</button> <span id=cnt class=muted></span></div>
<table id=t><thead><tr><th class=n>#</th><th>URL</th><th class=n>HTTP</th><th>Result</th><th>Template</th><th>Blocks</th><th>Integrations</th><th>Forms (posts to)</th><th>Note</th><th>Source</th></tr></thead><tbody></tbody></table>
<div class=pager><button id=prev type=button>‹ previous</button> <span id=pg></span> <button id=next type=button>next ›</button></div>
<script>const D={js};const $=(i)=>document.getElementById(i);const esc=(s)=>String(s).replace(/[&<>"]/g,(x)=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[x]);let rows=D,page=0;const PS=500;
const isW=(r)=>r[2].startsWith('Working'),isB=(r)=>!isW(r)&&!r[2].startsWith('Redirects');
function filt(){{const sr=$('src').value,g=$('g').value,k=$('k').value,t=$('t2').value,q=$('q').value.toLowerCase();rows=D.filter((r)=>{{if(sr==='list'&&r[8]!=='Your list')return false;if(sr==='beyond'&&r[8]==='Your list')return false;if(g==='working'&&!isW(r))return false;if(g==='broken'&&!isB(r))return false;if(k&&r[2]!==k)return false;if(t&&(r[3]||(isW(r)?'not classified':''))!==t)return false;if(q&&!(r.join(' ')).toLowerCase().includes(q))return false;return true;}});page=0;draw();}}
function draw(){{const n=Math.max(1,Math.ceil(rows.length/PS));if(page>=n)page=n-1;$('t').tBodies[0].innerHTML=rows.slice(page*PS,(page+1)*PS).map((r,i)=>'<tr><td class=n>'+(page*PS+i+1)+'</td><td><a href="'+esc(r[0])+'" target=_blank rel=noopener>'+esc(r[0])+'</a></td><td class=n><span class="tag '+(isW(r)?'ok':isB(r)?'r':'s')+'">'+esc(r[1])+'</span></td><td>'+esc(r[2])+'</td><td>'+esc(r[3])+'</td><td>'+esc(r[4])+'</td><td>'+esc(r[5])+'</td><td>'+esc(r[6])+'</td><td class=muted>'+esc(r[7])+'</td><td>'+(r[8]==='Your list'?'list':'<span class="tag s">'+esc(r[8])+'</span>')+'</td></tr>').join('');
$('cnt').textContent=rows.length.toLocaleString()+' of '+D.length.toLocaleString()+' URLs ({nlist:,} in your list, {nb:,} found beyond it)';$('pg').textContent='page '+(page+1)+' of '+n;$('prev').disabled=page===0;$('next').disabled=page>=n-1;}}
['src','g','k','t2'].forEach((i)=>$(i).addEventListener('change',filt));$('q').addEventListener('input',filt);$('prev').onclick=()=>{{page--;draw();}};$('next').onclick=()=>{{page++;draw();}};
$('dl').onclick=()=>{{const q=(v)=>'"'+String(v).replace(/"/g,'""')+'"';const t=['url,http_status,result,template,blocks,integrations,forms,note,source'].concat(rows.map((r)=>r.map(q).join(','))).join('\\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+t],{{type:'text/csv'}}));a.download='{s}-filtered.csv';a.click();}};filt();</script>"""
    open(f'{OUT}/sites/{s}.html', 'w').write(PAGE(f'{f} — consolidated', body, '../'))

# ---------- CSVs ----------
HDR = ['list', 'url', 'http_status', 'result', 'template', 'blocks', 'integrations', 'forms (posts to)', 'note', 'source']
with open(f'{OUT}/csv/all-urls.csv', 'w', newline='') as fh:          # the URLs of your lists only
    w = csv.writer(fh)
    w.writerow(HDR)
    w.writerows([r for r in all_urls if r[9] == 'Your list'])
with open(f'{OUT}/csv/final-url-list.csv', 'w', newline='') as fh:    # your lists + the pages found beyond them
    w = csv.writer(fh)
    w.writerow(HDR)
    w.writerows(all_urls)
with open(f'{OUT}/csv/final-working-pages.csv', 'w', newline='') as fh:   # the working pages of the final list
    w = csv.writer(fh)
    w.writerow(HDR)
    w.writerows([r for r in all_urls if r[3].startswith('Working')])
with open(f'{OUT}/csv/all-websites.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['list', 'group', 'in Phase 1', 'platform / code base', 'brand look', 'sign-in', 'sign-in detail', 'URLs', 'working (200)', 'broken', 'redirect to another website', '404', '5xx', 'soft 404',
                'pages found beyond the list', 'final list: working pages', 'working pages analysed', 'templates', 'blocks', 'integrations', 'form systems', 'status checked', 'pages beyond the list looked for',
                'pages to migrate (each page once, at its official address)'])
    for x in summary:
        c = x['c']
        w.writerow([x['file'], x['group'], 'yes' if x['phase1'] else 'no', x['platform'], x['look'], x['signin'][0], x['signin'][1], x['urls'], x['working'], x['broken'], x['away'], c.get('Not found (404)', 0), c.get('Server error (5xx)', 0), c.get('Soft 404 (200 "not found" page)', 0),
                    x['beyond'], x['final'], x['analysed'], '; '.join(f'{k} {v}' for k, v in x['templates'].most_common()), len(x['blocks']), '; '.join(f'{k} {v}' for k, v in x['integrations'].most_common()),
                    '; '.join(f'{k} {v}' for k, v in x['forms'].most_common() if k != 'Site search'), x['date'], f"{x['cover'][0]}: {x['cover'][1]}", x['migrate']])
UNL_HDR = ['website (not in any list)', 'url', 'found by', 'template', 'blocks', 'integrations', 'forms (posts to)', 'title', 'note', 'decision']
OUT_SITES = {'es.texacolubricants.com', 'rs.texacolubricants.com'}   # not in scope at this moment (2026-12-04)
_dec = lambda w: 'not in scope at this moment (2026-12-04)' if w in OUT_SITES else 'open: stays on AEM for now (Caltex Lubricants look, right-to-left Arabic)'
unl_rows = [[x['list'], x['url'], x['via'], x['template'], ', '.join(x['blocks']), ', '.join(x['integrations']), ', '.join(sorted({form_system(fm, x['url']) for fm in x['forms']})), x['title'], x['note'], _dec(x['list'])] for x in BY.UNLISTED]
with open(f'{OUT}/csv/not-in-any-list.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(UNL_HDR)
    w.writerows(unl_rows)

# ---------- overview ----------
ORDER = ['Phase 1 · Lubricants (Chevron, Texaco, Marine, Oronite)', 'Phase 1 · Fuels and Rewards', 'Caltex redesign (not in Phase 1)', 'Caltex legacy (not in Phase 1)', 'Outliers (not in Phase 1)', 'Other lists']
ov = []
for x in sorted(summary, key=lambda x: (ORDER.index(x['group']) if x['group'] in ORDER else 9, -x['urls'])):
    fs = ', '.join(sorted({k.split(' (')[0] for k in x['forms'] if k not in ('Site search', 'Form handled in JavaScript')})) or '—'
    ov.append({'row': [f"<a href='sites/{x['s']}.html'><b>{E(x['file'])}</b></a>", E(x['group'].split(' (')[0]), 'yes' if x['phase1'] else 'no', E(x['platform'].split(' (')[0].split(',')[0]), E(x['look']), f"{x['urls']:,}", f"{x['working']:,}", f"{x['broken']:,}", f"{x['away']:,}",
                          f"{x['beyond']:,}", f"{x['final']:,}", f"<b>{x['migrate']:,}</b>", f"{x['analysed']:,}", str(len([k for k in x['templates'] if k != 'not classified'])), str(len(x['blocks'])), str(len(x['integrations'])), E(fs), E(x['signin'][0])], 'g': x['group'], 'p': x['phase1'], 'si': x['signin'][0]})
head = ['Website (list)', 'Group', 'Phase 1', 'Platform', 'Brand look', '#URLs in list', '#Working in list', '#Broken', '#To another site', '#Found beyond list', '#Final: working addresses', '#Pages to migrate (each once)', '#Analysed', '#Templates', '#Blocks', '#Integrations', 'Forms post to', 'Sign-in']
trs = ''.join(f"<tr data-g='{E(o['g'])}' data-p='{'yes' if o['p'] else 'no'}' data-s='{E(o['si'])}'>" + ''.join(f"<td{' class=n' if head[i].startswith('#') else ''}>{c}</td>" for i, c in enumerate(o['row'])) + '</tr>' for o in ov)
A = summary
tot = lambda k: sum(x[k] for x in A)
allI = collections.Counter(); allF = collections.Counter(); allT = collections.Counter(); allB = collections.Counter()
for x in A:
    allI.update({k: 1 for k in x['integrations']}); allF.update({k.split(' (')[0]: 1 for k in x['forms'] if k != 'Site search'}); allT.update({k: 1 for k in x['templates'] if k != 'not classified'}); allB.update({k: 1 for k in x['blocks']})
sic = collections.Counter(x['signin'][0].split(' (')[0] for x in A)
body = f"""<h1>All 46 websites — consolidated report</h1>
<p class=lead>One row per supplied list: <b>the URLs of your list files</b> (every line counts as itself: these are addresses; the column <b>Pages to migrate</b> counts each page once, see <a href='#pages'>below</a>) <b>plus the pages of the same website found beyond the list</b> (link crawl, sitemaps, site search; the website's own pages only, never another website such as Facebook, YouTube or a partner site, and no documents or images). Together they are the <b>final list</b>. For every list: platform, brand look, Phase 1, sign-in, the live status of every URL, and for the working pages their templates, blocks, integrations and forms. Each website has a page with every URL, filters and a CSV.</p>
<div class=tiles><div class=tile><div class=v>46</div><div class=l>supplied lists (30 in Phase 1)</div></div><div class=tile><div class=v>{tot('urls'):,}</div><div class=l>URLs in your lists</div></div><div class=tile><div class=v>{tot('working'):,}</div><div class=l>working (200) in your lists</div></div>
<div class=tile><div class=v>{tot('broken'):,}</div><div class=l>broken in your lists</div></div><div class=tile><div class=v>{tot('beyond'):,}</div><div class=l>working pages found beyond the lists (<a href='beyond.html'>how</a>)</div></div><div class=tile><div class=v>{tot('final'):,}</div><div class=l><b>final list: working addresses</b> (lists + beyond)</div></div><div class=tile><div class=v>{sum(_RP.owned(k) for k in _RP.TRACKS):,}</div><div class=l><b>pages to migrate</b>, each page once</div></div>
<div class=tile><div class=v>{tot('analysed'):,}</div><div class=l>working pages with template and blocks</div></div><div class=tile><div class=v>{sic.get('Own sign-in', 0)}</div><div class=l>lists with their own sign-in; {sic.get('Password-protected area', 0)} with a password-protected area, {sic.get('Links to a sign-in elsewhere', 0)} linking to a sign-in elsewhere, {sic.get('None', 0)} without</div></div></div>
<p>Downloads: <a href='csv/final-url-list.csv'><b>final-url-list.csv</b></a> (every URL of the 46 lists and every page found beyond them: {len(all_urls):,} rows, with source, status, template, blocks, integrations and forms) · <a href='csv/final-working-pages.csv'><b>final-working-pages.csv</b></a> (only the working pages: {tot('final'):,}) · <a href='csv/all-websites.csv'><b>all-websites.csv</b></a> (one row per website) · <a href='csv/all-urls.csv'>all-urls.csv</a> (your list URLs only) · <a href='csv/not-in-any-list.csv'>not-in-any-list.csv</a> (websites no list covers). Pages beyond the lists in detail: <a href='beyond.html'><b>beyond.html</b></a>. URL status of your list URLs, with HTTP-code filters: <a href='../url-status/index.html'>report/url-status</a>.</p>
<div id=pages style='border:1px solid #c9d3e0;background:#f4f7fb;border-radius:6px;padding:4px 16px;margin:16px 0'><h3>Addresses and pages to migrate</h3><p>The numbers of this report count <b>addresses</b>, as listed. On the lubricants and Rewards websites one page answers at several addresses (its short address, <code>/content/chevron-lubricants/&lt;locale&gt;/…</code>, the same on other domains; on caltex.com http / https and with or without <code>.html</code>), and all of them show the same page with one official (canonical) address: checked live on 40 pages. The live sites also forward {sum(1 for _ in _RP.FORWARDED):,} listed addresses to another page of the lists (mostly caltex.com: /sg/en/… to /sg/…, /th/th/… to /th/…, /business-solutions/… to /business/… or /products/…; checked live on every address, 2026-12-04); those count as redirects too. <b>Pages to migrate</b> counts each page once, at its official address, on the website that owns it: {tot('final'):,} working addresses are {sum(_RP.owned(k) for k in _RP.TRACKS):,} pages to migrate , plus {sum(_RP.UNLISTED.values()):,} pages of websites not in scope (Middle East, Saudi Arabia, Spain, Serbia). Every other address redirects. Plan and per-website page lists: <a href='../chevron-delivery/index.html'>delivery folder</a>.</p></div>
<h2>Websites</h2><div class=filters><select id=fg><option value=''>All groups</option>{''.join(f'<option>{E(g)}</option>' for g in ORDER if any(x['group'] == g for x in A))}</select><select id=fp><option value=''>Phase 1 or not</option><option value=yes>In Phase 1</option><option value=no>Not in Phase 1</option></select>
<select id=fs><option value=''>Any sign-in</option>{''.join(f'<option>{E(k)}</option>' for k in sorted({x["signin"][0] for x in A}))}</select><input id=fq placeholder='Filter by website, platform, brand look, form system…'> <span id=fc class=muted></span></div>
<table id=ws><tr>{''.join(f"<th{' class=n' if h.startswith('#') else ''}>{E(h.lstrip('#'))}</th>" for h in head)}</tr>{trs}
<tr class=tot><td>Total, 46 lists</td><td></td><td></td><td></td><td></td><td class=n>{tot('urls'):,}</td><td class=n>{tot('working'):,}</td><td class=n>{tot('broken'):,}</td><td class=n>{tot('away'):,}</td><td class=n>{tot('beyond'):,}</td><td class=n>{tot('final'):,}</td><td class=n><b>{tot('migrate'):,}</b></td><td class=n>{tot('analysed'):,}</td><td class=n>{len(allT)}</td><td class=n>{len(allB)}</td><td class=n>{len(allI)}</td><td></td><td></td></tr></table>
<script>const $=(i)=>document.getElementById(i);function f(){{const g=$('fg').value,p=$('fp').value,s=$('fs').value,q=$('fq').value.toLowerCase();let n=0;document.querySelectorAll('#ws tr[data-g]').forEach((tr)=>{{const ok=(!g||tr.dataset.g===g)&&(!p||tr.dataset.p===p)&&(!s||tr.dataset.s===s)&&(!q||tr.innerText.toLowerCase().includes(q));tr.style.display=ok?'':'none';if(ok)n++;}});$('fc').textContent=n+' of 46 websites';}}['fg','fp','fs'].forEach((i)=>$(i).addEventListener('change',f));$('fq').addEventListener('input',f);f();</script>
<div class=two><div><h2>Integrations across the 46 lists</h2>{tbl(['Integration', '#Lists using it'], [[E(k), str(v)] for k, v in allI.most_common()])}</div><div><h2>Where the forms post</h2>{tbl(['Receiving system', '#Lists'], [[E(k), str(v)] for k, v in allF.most_common()])}<h2>Templates</h2>{tbl(['Template', '#Lists'], [[E(k), str(v)] for k, v in allT.most_common()])}</div></div>
<h2>How it was built</h2><ul><li><b>Your URLs:</b> the lines of the 46 list files in url/urls-by-site, each line as itself.</li>
<li><b>Pages beyond the lists:</b> pages of the same website that no list line points to, found by the link crawl, the sitemaps, the site-search index and the owner-domain check, and working today. Only the website's own pages: links to other websites (social networks, video, partner and other Chevron websites) are never followed or counted, nor documents and images. A page whose address, or the address it ends on, is already a list line is the same page and is not counted again. Details per list: <a href='beyond.html'>beyond.html</a>. Websites that no list covers ({len(BY.UNLISTED):,} pages on {len({x['list'] for x in BY.UNLISTED})} websites) are listed apart there and are not added to any list.</li>
<li><b>Status:</b> a live request of every URL, following redirects: 30 Phase 1 lists on 2026-11-30, the other 16 on 2026-12-02 (same tool); the pages beyond the lists on 2026-12-02. Working = answers 200 on the same website and is not a "not found" page. Details and HTTP-code filters: report/url-status.</li>
<li><b>Templates and blocks</b> of the working pages: Phase 1 lists from the list analysis (AEM components of every working URL, template with no de-duplication); the other 16 from the same template step (no de-duplication) and the AEM component inventory of each list; the pages beyond the lists with the same steps. A URL that started working after the first fetch has no page data and is not counted as analysed.</li>
<li><b>Integrations and forms:</b> found in the HTML of each working page when it was fetched (scripts, embeds, form actions). Forms of the Phase 1 lists in detail: report/chevron-phase1/forms.</li>
<li><b>Platform, brand look, sign-in:</b> from the stylesheets the pages load, the domain checks and the authenticated-areas analysis (AUTH-01 to AUTH-12).</li></ul>"""
open(f'{OUT}/index.html', 'w').write(PAGE('All 46 websites — consolidated report', body))

# ---------- pages beyond the lists ----------
TRK = lambda f: 'Track B · caltex' if f.startswith('caltex') else 'Track A · chevron-platform'
inlist_b = collections.defaultdict(set)
inlist_t = collections.defaultdict(set)
for r in all_urls:
    if r[9] == 'Your list' and r[3].startswith('Working'):
        inlist_b[TRK(r[0])].update(b for b in r[5].split(', ') if b)
        inlist_t[TRK(r[0])].add(r[4])
newb = collections.defaultdict(list)
newt = collections.defaultdict(list)
for x in A:
    for r in BY.BEYOND.get(x['s'], []):
        for b in r['blocks']:
            if b not in inlist_b[TRK(x['file'])]:
                newb[(TRK(x['file']), b)].append(r['url'])
        if r['template'] and r['template'] not in inlist_t[TRK(x['file'])]:
            newt[(TRK(x['file']), r['template'])].append(r['url'])
newrows = [[E(k[0]), f'<b>{E(k[1])}</b>', 'block (AEM component)', f'{len(v):,}', '<br>'.join(f"<a href='{E(u)}' target=_blank rel=noopener>{E(u)}</a>" for u in v[:3])] for k, v in sorted(newb.items(), key=lambda kv: (kv[0][0], -len(kv[1])))]
newrows += [[E(k[0]), f'<b>{E(k[1])}</b>', 'template', f'{len(v):,}', '<br>'.join(f"<a href='{E(u)}' target=_blank rel=noopener>{E(u)}</a>" for u in v[:3])] for k, v in sorted(newt.items())]
brow = []
for x in A:
    for r in BY.BEYOND.get(x['s'], []):
        brow.append([x['file'], r['url'], r['via'], r['template'], ', '.join(r['blocks']), ', '.join(r['integrations']), ', '.join(sorted({form_system(fm, r['url']) for fm in r['forms']})), r['title'], r['note']])
with open(f'{OUT}/csv/beyond-the-lists.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['list', 'url', 'found by', 'template', 'blocks', 'integrations', 'forms (posts to)', 'title', 'note'])
    w.writerows(brow)
via_c = collections.Counter(v.strip() for r in brow for v in r[2].split(','))
note_c = collections.Counter(n.split(':')[0] for r in brow for n in r[8].split('; ') if n)
tpl_c = collections.Counter(r[3] or 'not classified' for r in brow)
cov_rows = [[f"<a href='sites/{x['s']}.html'>{E(x['file'])}</a>", E(x['group'].split(' (')[0]), E(x['cover'][0]), E(x['cover'][1]), f"{x['working']:,}", f"{x['beyond']:,}", f"<b>{x['final']:,}</b>"] for x in sorted(A, key=lambda x: (-x['beyond'], x['file']))]
O = BY.STATS['others']
srch = O.get('search') or {}
js = json.dumps(brow, ensure_ascii=False).replace('</', '<\\/')
ujs = json.dumps(unl_rows, ensure_ascii=False).replace('</', '<\\/')
ucount = collections.Counter(x['list'] for x in BY.UNLISTED)
bbody = f"""<p class=muted><a href='index.html'>All 46 websites</a> · <a href='csv/beyond-the-lists.csv'>Download beyond-the-lists.csv</a> · <a href='csv/final-url-list.csv'>final-url-list.csv</a> · <a href='csv/not-in-any-list.csv'>not-in-any-list.csv</a></p>
<h1>Pages beyond the supplied lists</h1>
<p class=lead>Pages of the 46 lists' websites that <b>no line of any list points to</b>, found by crawling the websites, reading their sitemaps and querying their site-search index. They are now part of the final list and of the plan. <b>Only each website's own pages</b>: links to other websites (Facebook, Instagram, LinkedIn, YouTube, X, partner and other Chevron websites) are never followed or counted, nor documents and images (PDF, JPG…), /content/dam or /etc.</p>
<div class=tiles><div class=tile><div class=v>{tot('beyond'):,}</div><div class=l>working pages found beyond the lists, on {len([x for x in A if x['beyond']])} lists</div></div><div class=tile><div class=v>{tot('final'):,}</div><div class=l>final list: working pages (lists {tot('working'):,} + beyond {tot('beyond'):,})</div></div>
<div class=tile><div class=v>{sum(1 for r in brow if r[3]):,}</div><div class=l>of them analysed (template, blocks, integrations, forms)</div></div><div class=tile><div class=v>{len(BY.UNLISTED):,}</div><div class=l>pages on {len(ucount)} websites that no list covers (apart, below)</div></div></div>
<h2>How the pages were found</h2><ul>
<li><b>31 Chevron AEM platform lists</b> (the 30 Phase 1 lists and tr.texacolubricants.com), 2026-11-27/28: link crawl of every domain (every link of every page, also links written by JavaScript), owner-domain check (each page's path on the website that owns it) and the AEM site-search index (/bin/chevron/sitesearch, every locale). Status re-checked 2026-12-02: {BY.STATS['dropped'].get('answers 404 today', 0)} answer 404 today, {BY.STATS['dropped'].get('ends on another website today', 0)} end on another website and {BY.STATS['dropped'].get('same page as a list line (the URL a list line ends on)', 0)} are the page a list line redirects to; they are not counted.</li>
<li><b>12 caltex.com lists, caltexlubricants.com, chevronfuelsolutions.com, texaco.com.ng</b>, 2026-12-02: the sitemaps named in robots.txt ({(O.get('sitemaps') or {}).get('www.caltex.com', 0):,} caltex.com pages; the caltex.com sitemaps give every page on www.chevronlubricants.com, so each path was checked on www.caltex.com), the links of every list page and a link crawl of every page found ({O.get('checked') or 0:,} pages checked live), and the caltex.com site-search index ({len(srch.get('searchPages', []))} search pages, queried with common words of each language: {srch.get('distinctResults', 0):,} distinct results, {srch.get('added', 0):,} pages no crawl or sitemap had found). {O.get('aliases') or 0:,} addresses found are other addresses of a page already in a list and are not counted; {sum((O.get('notCounted') or {}).values()):,} do not work ({', '.join(f'{k}: {v}' for k, v in (O.get('notCounted') or {}).items())}). caltexlubricants.com redirects to caltex.com/sg, chevronfuelsolutions.com does not answer and texaco.com.ng has no page, so these three have no page beyond their list.</li>
<li><b>Which list a page belongs to:</b> its website (the domain that owns the page); on caltex.com its country and language section (/au, /hk/en, /hk/zh, /id/en, /id/id, /my, /ph, /pk, /sg, /th, /vn; /kh and the pages outside any country belong to the caltex.com list).</li>
<li><b>Analysis</b> of every page found: the same steps as the lists (fetch and extract, AEM component inventory, template step with no de-duplication).</li></ul>
<div class=two><div><h2>Found by</h2>{tbl(['Way', '#Pages'], [[E(k), f'{v:,}'] for k, v in via_c.most_common()])}<h2>Templates</h2>{tbl(['Template', '#Pages'], [[E(k), f'{v:,}'] for k, v in tpl_c.most_common()])}</div>
<div><h2>Pages to confirm before migrating</h2>{tbl(['Note', '#Pages'], [[E(k), f'{v:,}'] for k, v in note_c.most_common()]) if note_c else '<p>None.</p>'}<p class=muted>Flagged from the address and title; they are in the final list, filter by note to review them.</p></div></div>
<h2>Blocks and templates found only on these pages</h2><p>Not used by any working page of the supplied lists of the same track, so the lists alone missed them: they need a block (or a mapping onto an existing block) before these pages can be imported.</p>{tbl(['Track', 'Name', 'Kind', '#Pages beyond the lists', 'Example pages'], newrows) if newrows else '<p>None: every block and template of these pages is already used by the lists.</p>'}
<h2>Every list: pages beyond it</h2>{tbl(['List', 'Group', 'Looked for on', 'How', '#Working in list', '#Found beyond', '#Final: working pages'], cov_rows)}
<h2>Every page found beyond the lists</h2>
<div class=filters><select id=fl><option value=''>Any list</option>{''.join(f'<option>{E(x["file"])}</option>' for x in sorted(A, key=lambda x: x['file']) if x['beyond'])}</select><select id=fv><option value=''>Found by any way</option>{''.join(f'<option>{E(k)}</option>' for k in sorted(via_c))}</select>
<select id=ft><option value=''>Any template</option>{''.join(f'<option>{E(k)}</option>' for k in sorted(tpl_c))}</select><select id=fn><option value=''>Any note</option><option value=any>With a note</option>{''.join(f'<option>{E(k)}</option>' for k in sorted(note_c))}</select>
<input id=q placeholder='Filter by URL, title, block, integration…'> <button id=dl type=button>Download these rows (CSV)</button> <span id=cnt class=muted></span></div>
<table id=t><thead><tr><th class=n>#</th><th>List</th><th>URL</th><th>Found by</th><th>Template</th><th>Blocks</th><th>Integrations</th><th>Forms (posts to)</th><th>Title</th><th>Note</th></tr></thead><tbody></tbody></table>
<div class=pager><button id=prev type=button>‹ previous</button> <span id=pg></span> <button id=next type=button>next ›</button></div>
<h2>Websites that no list covers</h2>
<p>Found by the same crawl on the same platforms, but no supplied list covers these websites, so they are not in the final list of your lists: {', '.join(f'{E(k)} ({v:,})' for k, v in ucount.most_common())}. Your lists also hold copies of their pages at raw /content/chevron-lubricants/&lt;locale&gt;/ addresses on other domains (counted in those lists, as given); the copies redirect to the page on its own website. <b>Decision 2026-12-04:</b> es.texacolubricants.com and rs.texacolubricants.com are added to the plan in Pod 2 (Texaco), with their pages at their own address; me.caltexlubricants.com, ar.caltexlubricants.com and caltex.com.sa stay open (Caltex Lubricants look, right-to-left Arabic). Download: <a href='csv/not-in-any-list.csv'>not-in-any-list.csv</a> (with the decision per website).</p>
<table id=u><thead><tr><th class=n>#</th><th>Website</th><th>URL</th><th>Found by</th><th>Template</th><th>Title</th><th>Note</th><th>Decision</th></tr></thead><tbody></tbody></table>
<script>const D={js};const UL={ujs};const $=(i)=>document.getElementById(i);const esc=(s)=>String(s).replace(/[&<>"]/g,(x)=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[x]);let rows=D,page=0;const PS=500;
function filt(){{const l=$('fl').value,v=$('fv').value,t=$('ft').value,n=$('fn').value,q=$('q').value.toLowerCase();rows=D.filter((r)=>{{if(l&&r[0]!==l)return false;if(v&&!r[2].split(', ').includes(v))return false;if(t&&(r[3]||'not classified')!==t)return false;if(n==='any'&&!r[8])return false;if(n&&n!=='any'&&!r[8].includes(n))return false;if(q&&!(r.join(' ')).toLowerCase().includes(q))return false;return true;}});page=0;draw();}}
function draw(){{const n=Math.max(1,Math.ceil(rows.length/PS));if(page>=n)page=n-1;$('t').tBodies[0].innerHTML=rows.slice(page*PS,(page+1)*PS).map((r,i)=>'<tr><td class=n>'+(page*PS+i+1)+'</td><td>'+esc(r[0])+'</td><td><a href="'+esc(r[1])+'" target=_blank rel=noopener>'+esc(r[1])+'</a></td><td>'+esc(r[2])+'</td><td>'+esc(r[3])+'</td><td>'+esc(r[4])+'</td><td>'+esc(r[5])+'</td><td>'+esc(r[6])+'</td><td>'+esc(r[7])+'</td><td class=muted>'+esc(r[8])+'</td></tr>').join('');
$('cnt').textContent=rows.length.toLocaleString()+' of '+D.length.toLocaleString()+' pages';$('pg').textContent='page '+(page+1)+' of '+n;$('prev').disabled=page===0;$('next').disabled=page>=n-1;}}
['fl','fv','ft','fn'].forEach((i)=>$(i).addEventListener('change',filt));$('q').addEventListener('input',filt);$('prev').onclick=()=>{{page--;draw();}};$('next').onclick=()=>{{page++;draw();}};
$('dl').onclick=()=>{{const q=(v)=>'"'+String(v).replace(/"/g,'""')+'"';const t=['list,url,found by,template,blocks,integrations,forms,title,note'].concat(rows.map((r)=>r.map(q).join(','))).join('\\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+t],{{type:'text/csv'}}));a.download='beyond-the-lists-filtered.csv';a.click();}};filt();
$('u').tBodies[0].innerHTML=UL.map((r,i)=>'<tr><td class=n>'+(i+1)+'</td><td>'+esc(r[0])+'</td><td><a href="'+esc(r[1])+'" target=_blank rel=noopener>'+esc(r[1])+'</a></td><td>'+esc(r[2])+'</td><td>'+esc(r[3])+'</td><td>'+esc(r[7])+'</td><td class=muted>'+esc(r[8])+'</td><td>'+esc(r[9])+'</td></tr>').join('');</script>"""
open(f'{OUT}/beyond.html', 'w').write(PAGE('Pages beyond the supplied lists', bbody))
print(f"46 lists: {tot('urls'):,} URLs, {tot('working'):,} working, {tot('broken'):,} broken; beyond the lists {tot('beyond'):,}; final working pages {tot('final'):,}; analysed {tot('analysed'):,}; not in any list {len(BY.UNLISTED):,}; templates {len(allT)}, blocks {len(allB)}, integrations {len(allI)}")
for x in A:
    if x['analysed'] < x['final']:
        print(f"  {x['file']}: analysed {x['analysed']:,} of {x['final']:,} working")
