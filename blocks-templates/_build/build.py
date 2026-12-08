"""Block and template development report for Phase 1 (Track A, chevron-platform) and Phase 2 (Track B, caltex).

One place for development: every block and every page template of both phases, built from EVERY working page of
the final list (the URLs of your lists + the pages found beyond them, report/all-websites/csv/final-working-pages.csv).
Per block: the name used by the stories, the AEM component it replaces, the proposed Edge Delivery block, what it is
(from its story), complexity and why, where and how much it is used (per website, per template, lists vs beyond),
its variations and theme options, the brand looks (themes) that use it with a screenshot per look, evidence URLs,
what changes per website and theme, and its development stories. Per template the same. Plus the themes of each
phase, the block x template and block x website mappings, the components that have no story yet, and every story of
each phase from setting up the environments to go-live (steps 0-12 of the delivery plan).

Sources: report/all-websites (final list, websites), report/chevron/_plan (block analysis packs, backlog),
report/delivery-plan (tracks, waves, Jira export with steps and acceptance criteria), report/chevron-phase1/style-baseline
(Phase 1 captures per brand look), report/chevron/storybook/captures/caltex (Phase 2 captures per Caltex look).
Screenshots are copied as small JPEGs into shots/ (the capture folders are not in the repository).
Writes report/blocks-templates/{index.html, phase-1.html, phase-2.html, stories-phase-1.html, stories-phase-2.html,
blocks/*.html, templates/*.html, shots/*.jpg, csv/*.csv}.   Run: python3 build.py"""
import csv, glob, html, json, os, re, subprocess, sys, collections

REPO = '/backups/edsblock-analysis/eds-wag/repo'
R = f'{REPO}/report'
OUT = f'{R}/blocks-templates'
for d_ in ('blocks', 'templates', 'shots', 'csv'):
    os.makedirs(f'{OUT}/{d_}', exist_ok=True)
E = lambda s: html.escape(str(s if s is not None else ''))
ident = lambda f: re.sub(r'[^a-z0-9]+', '-', f.lower()).strip('-')
SKIPT = {'not-found', 'soft-404', 'duplicate-url', 'redirect-alias', 'external-redirect', 'redirect-stub', 'form-endpoint', ''}

# ---------------- websites, phases, looks ----------------
WS = {r['list']: r for r in csv.DictReader(open(f'{R}/all-websites/csv/all-websites.csv'))}
DP = {r['list']: r for r in csv.DictReader(open(f'{R}/delivery-plan/websites.csv'))}
PHASE = {l: ('2' if r['track'] == '4' else '1') for l, r in DP.items() if r['track'] in ('1', '2', '3', '4') and l in WS}   # Phase 1 = Tracks 1-3 (chevron, texaco, rewards), Phase 2 = Pod 4 (caltex)
TRK = {l: r['track'] for l, r in DP.items()}
sys.path.insert(0, f'{R}/delivery-plan/_build')
import repos as RP  # noqa: E402
WAVE = {l: r['wave'] for l, r in DP.items()}
BF = {r['website'].replace('www.', ''): r['brand_file'] for r in csv.DictReader(open(f'{R}/chevron-phase1/backlog/websites.csv'))}


def brand_file(l):
    h = l.split('_')[0]
    return BF.get(h, '') if PHASE.get(l) == '1' else ('Caltex' if PHASE.get(l) == '2' else '')


LOOK = {l: WS[l]['brand look'] for l in WS}
PHN = {'1': 'Phase 1 · chevron-platform (Track A)', '2': 'Phase 2 · caltex (Track B)'}
REPO_OF = {'1': 'CP', '2': 'CX'}

# ---------------- every working page of the final list ----------------
PAGES = [r for r in csv.DictReader(open(f'{R}/all-websites/csv/final-working-pages.csv')) if r['list'] in PHASE]
USE = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))      # (phase, comp) -> list -> [in list, beyond]
TUSE = collections.defaultdict(collections.Counter)                                 # (phase, comp) -> template -> pages
EX = collections.defaultdict(dict)                                                  # (phase, comp) -> list -> example url
TPL = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))      # (phase, template) -> list -> [list, beyond]
TCOMP = collections.defaultdict(collections.Counter)                                # (phase, template) -> comp -> pages
TEX = collections.defaultdict(dict)
NONPAGE = collections.Counter()
NPL = collections.Counter(r['list'] for r in PAGES)
for r in PAGES:
    ph, l, t = PHASE[r['list']], r['list'], r['template']
    i = 0 if r['source'] == 'Your list' else 1
    comps = [x for x in r['blocks'].split(', ') if x]
    for c in comps:
        USE[(ph, c)][l][i] += 1
        TUSE[(ph, c)][t or 'not classified'] += 1
        EX[(ph, c)].setdefault(l, r['url'])
    if t in SKIPT:
        NONPAGE[(ph, t or 'not classified')] += 1
        continue
    TPL[(ph, t)][l][i] += 1
    TEX[(ph, t)].setdefault(l, r['url'])
    for c in comps:
        TCOMP[(ph, t)][c] += 1

# ---------------- block analysis packs and stories ----------------
PK = {}
for f in glob.glob(f'{R}/chevron/_plan/sources/*-blocks-*.json'):
    d_ = json.load(open(f))
    for b in d_['blocks']:
        PK[(d_['repo'], b['id'])] = b
BL = json.load(open(f'{R}/chevron/_plan/backlog.json'))['stories']
BYREF = {(s['repo'], s['ref']): s for s in BL}
BYKEY = {s['key']: s for s in BL}
J = {r['External Key']: r for r in csv.DictReader(open(f'{R}/delivery-plan/jira/all-stories.csv'))}
STEPNAME = {'0': 'Mobilise and decide', '1': 'Repository and platform configuration', '2': 'Foundations and brand themes', '3': 'Header, footer and page chrome', '4': 'Content and product blocks',
            '5': 'Interactive blocks: forms, locators, search, loyalty', '6': 'Page templates', '7': 'Integrations, tags, consent and security', '8': 'Sign-in and external portals',
            '9': 'Import tooling, URL map and pilots', '10': 'Quality baseline', '11': 'Production readiness', '12': 'Rollout: launch the websites one by one'}


def jinfo(k):
    r = J.get(k) or {}
    lab = r.get('Labels', '')
    st = (re.search(r'\bstep-(\d+)\b', lab) or [None, ''])[1]
    tr = (re.search(r'\btrack-([1-4s])\b', lab) or [None, ''])[1]
    desc = r.get('Description', '')
    return {'key': k, 'summary': ((BYKEY.get(k) or {}).get('summary') or r.get('Summary') or ''), 'step': st, 'track': tr, 'wave': r.get('Fix Version', ''),
            'story': desc.split('\n\n')[0].strip(), 'desc': desc, 'ac': r.get('Acceptance Criteria', ''), 'prio': r.get('Priority', '')}


def userstory(s):
    return jinfo(s['key'])['story'] if s else ''


# components without their own pack entry: what they become (from the stories and the pages that use them)
ROLE = {
    'CP': {'image': ('Default content', 'Image in the page text: Edge Delivery default content (picture), no block', []),
           'title': ('Default content', 'Heading: Edge Delivery default content (h1-h6), no block', []),
           'button': ('Default content', 'Link styled as a button: default content (button link), no block', []),
           'responsivegrid': ('Section layout', 'AEM layout container: becomes sections and section metadata', ['CP-E17-004']),
           'simple-panel': ('Section layout', 'Background container: becomes a section with section metadata for the background', ['CP-E17-004']),
           'ghost': ('Dropped at import', 'AEM placeholder of inherited / cancelled live-copy components: dropped by the importer', ['CP-E17-004']),
           'sticky-nav-anchor': ('Part of a block', 'Anchor targets of the sticky in-page navigation: part of the sticky-nav block', []),
           'navigation': ('Part of a block', 'Navigation inside the header and search pages: part of the header block (navigation fragment)', []),
           'load-more': ('Part of a block', '"Load more" button of the search results: part of the search-results block', []),
           'breadcrumb': ('Block (recount)', 'Page trail, built from the page path and titles', ['CP-E17-002']),
           'find-a-station-mx': ('Block (recount)', 'Station finder configured for Mexico: same block as find-a-station', ['CP-E17-003']),
           'training-login': ('Block (beyond the lists)', 'Password form of the Safeload / ULSD driver training (AEM login): needs a protection decision', ['CP-E17-001']),
           'fuelPortLocator': ('Block (beyond the lists)', 'Marine fuel ports map: the ports map of the Marine locator', ['CP-E15-006']),
           'textimage': ('Block (beyond the lists)', 'Text and image side by side (1 Marine page): becomes columns', ['CP-E17-004']),
           'image-tiles': ('Block (beyond the lists)', 'Tiles of images with links (1 page found beyond the lists)', []),
           'image-container-overlay': ('Part of a block', 'Image overlay of the video on the Oronite home page: part of the video block', []),
           'play-button': ('Part of a block', 'Play button of the video on the Oronite home page: part of the video block', []),
           'carousel-caption': ('Part of a block', 'Caption of the carousel on the bare texacolubricants.com domain page: part of the carousel block', []),
           'slider-wrapper': ('Part of a block', 'Slider container of the same carousel: part of the carousel block', [])},
    'CX': {'responsivegrid': ('Section layout', 'AEM layout container: becomes sections', ['CX-E11-004']),
           'grid-fluid': ('Section layout', 'Legacy grid container: becomes sections', ['CX-E11-004']), 'wrapper': ('Section layout', 'Legacy wrapper: becomes a section', ['CX-E11-004']),
           'main': ('Section layout', 'Main container: page structure, no block', ['CX-E11-004']), 'customcol': ('Section layout', 'Legacy custom columns container: sections or columns', ['CX-E11-004']),
           'caltex-content-container': ('Section layout', 'Content container: becomes a section', ['CX-E11-004']), 'with-border-bottom': ('Section layout', 'Container with a bottom border: section style', ['CX-E11-004']),
           'cpl': ('Section layout', 'Legacy CPL page container: becomes sections', ['CX-E11-004']),
           'experiencefragment': ('Fragment', 'AEM experience fragment: header / footer are removed by the transformers; other fragments become Edge Delivery fragments', ['CX-E11-004']),
           'detectorPrompt': ('Dropped at import', 'Geo "Welcome" country pop-up: removed by the page transformers', ['CX-E11-004']),
           'text': ('Default content', 'Rich text: Edge Delivery default content, no block', []), 'title': ('Default content', 'Heading: default content, no block', []),
           'textfield': ('Part of a block', 'Form field: part of the form block', []), 'textarea': ('Part of a block', 'Form field: part of the form block', []),
           'dropdown': ('Part of a block', 'Form field: part of the form block', []), 'checkbox': ('Part of a block', 'Form field: part of the form block', []),
           'submit': ('Part of a block', 'Form button: part of the form block', []), 'recaptcha': ('Part of a block', 'reCAPTCHA of the form: part of the form block', []),
           'fileUpload': ('Part of a block', 'File field: part of the form block', []),
           'article-details': ('Block (beyond the lists)', 'Article detail body found only on pages beyond the lists', []),
           'historydetail': ('Block (beyond the lists)', 'History / timeline detail found only on pages beyond the lists', []),
           'profile': ('Part of a block', 'Caltex Rewards profile form: part of the Caltex Rewards account stories', [])}}
BEYOND_STORY = {'CP': next((k for k in J if k.startswith('CP-E13-1') and 'Blocks found only' in J[k]['Summary']), None),
                'CX': next((k for k in J if k.startswith('CX-E13-1') and 'Blocks found only' in J[k]['Summary']), None)}
for rp, ks in (('CP', ['training-login', 'fuelPortLocator', 'textimage', 'image-tiles']), ('CX', ['article-details', 'historydetail'])):
    for k in ks:
        if BEYOND_STORY[rp]:
            ROLE[rp][k][2].append(BEYOND_STORY[rp])
for rp, k in (('CX', 'textfield'), ('CX', 'textarea'), ('CX', 'dropdown'), ('CX', 'checkbox'), ('CX', 'submit'), ('CX', 'recaptcha'), ('CX', 'fileUpload')):
    f_ = BYREF.get(('CX', 'form')) or BYREF.get(('CX', 'contact-us-form'))
    if f_:
        ROLE[rp][k][2].append(f_['key'])
PARENT = {('CP', 'sticky-nav-anchor'): 'sticky-nav', ('CP', 'navigation'): 'header', ('CP', 'load-more'): 'search-results', ('CP', 'image-container-overlay'): 'video', ('CP', 'play-button'): 'video',
          ('CP', 'carousel-caption'): 'carousel', ('CP', 'slider-wrapper'): 'carousel', ('CP', 'find-a-station-mx'): 'find-a-station'}
for (rp, c), p in PARENT.items():
    if BYREF.get((rp, p)):
        ROLE[rp][c][2].append(BYREF[(rp, p)]['key'])
for rp in ROLE:
    for c in ROLE[rp]:
        ROLE[rp][c] = (ROLE[rp][c][0], ROLE[rp][c][1], list(dict.fromkeys(ROLE[rp][c][2])))
GAP = {   # components used on live Phase 2 pages with no story yet: what they are and the suggested Edge Delivery block
    'deloproductcategory': ('Delo product category list on the Caltex legacy "lubricants for industries" pages: the products of one category as cards with links', 'cards (or the deloproductcategorylist block)'),
    'masthead-img': ('Legacy hero image (masthead) at the top of content pages', 'hero (banner)'),
    'html-container': ('Raw HTML container: markup or script pasted into the page (embeds, finders, custom layouts)', 'rebuild each instance as authored content or a block; embed for third-party widgets'),
    'recommended-section': ('Recommended products / content strip on legacy business and product pages', 'cards (or relatedproducts)'),
    'productlisting': ('Legacy product listing of a Havoline / Delo product range (engine oils, transmission fluids)', 'product-listing (cards)'),
    'sectionbanner': ('Section banner on the Havoline brand pages', 'hero / banner variant'),
    'productcategory': ('Product category tiles on the Havoline and Delo brand pages', 'cards'),
    'sitemap': ('HTML sitemap page of a country site', 'generated from the query index (or retired)'),
    'industrytitlelisting': ('List of industries with titles and links on the legacy business pages', 'cards (or columns)'),
    'customertestimonial': ('Customer testimonial quote on legacy industry pages', 'quote'),
    'customertestimoniallisting': ('List of customer testimonials', 'cards of quotes'),
    'cardDetailsSection': ('Caltex Rewards card details on the signed-in rewards summary (MY, PH); behind sign-in, no capture', 'part of the Caltex Rewards account block'),
    'notificationBar': ('Notification bar on the signed-in Caltex Rewards summary (MY, PH); behind sign-in, no capture', 'part of the Caltex Rewards account block'),
}
GAPSHOT = f'{OUT}/_data/gapshots'
LIVE_EX = {('1', 'utility-nav'): 'https://www.chevronlubricants.com/en_us/home.html', ('2', 'footer'): 'https://www.caltex.com/sg/en.html'}
CHROME = {'header', 'footer', 'utility-nav', 'location-selector', 'share-bar', 'chat', 'contact-us-tab', 'navigation', 'navigationloyalty', 'countrySelect', 'social-share-section', 'socialSharing'}

# ---------------- captures (screenshots per brand look) ----------------
SB = f'{R}/chevron-phase1/style-baseline'
SBS = f'{SB}/storybook-static'
LOOKS = ['chevron', 'texaco-lubricants', 'marine', 'oronite', 'techron', 'texaco-fuels', 'rewards']
IDX = {l: json.load(open(f'{SB}/src/generated/{l}/index.json')) for l in LOOKS if os.path.exists(f'{SB}/src/generated/{l}/index.json')}
OLD = f'{R}/chevron/storybook'
CXB = {}
for f in glob.glob(f'{OLD}/captures/caltex/blocks*.json'):
    CXB.update(json.load(open(f))['items'])
CXT = json.load(open(f'{OLD}/captures/caltex/templates.json'))['items']
CXLOOK = {'caltex-redesign': 'Caltex redesign', 'caltex-legacy': 'Caltex legacy', 'caltex-b2b': 'Caltex B2B'}


def thumb(src, name):
    """small JPEG for the report: 640 px wide, the top 1400 px, quality 55"""
    out = f'{OUT}/shots/{name}.jpg'
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        subprocess.run(['convert', src + '[0]', '-resize', '640x>', '-crop', 'x1400+0+0', '+repage', '-strip', '-quality', '55', out], check=True)
    return f'shots/{name}.jpg'


def block_shots(ph, comp, limit=8):
    """[(thumb, look, variation, site, url)] — one per brand look and variation"""
    out = []
    if ph == '1':
        for l, I in IDX.items():
            B = I['blocks'].get(comp)
            if not B:
                continue
            n = 0
            for vn, V in B['variations'].items():
                for site, S in V['sites'].items():
                    sh = (S.get('desktop') or {}).get('shot')
                    if sh and os.path.exists(f'{SBS}/{sh}') and n < 2 and len(out) < limit:
                        out.append((thumb(f'{SBS}/{sh}', f'p1-{ident(comp)}-{l}-{ident(vn)}'), I.get('lookTitle') or l, vn, site, S['url']))
                        n += 1
                        break
    else:
        for k, it in CXB.items():
            if it.get('block') != comp:
                continue
            for b, X in it.get('brands', {}).items():
                p = f"{OLD}/public/{X.get('shot')}" if X.get('shot') else ''
                if p and os.path.exists(p) and len(out) < limit:
                    out.append((thumb(p, f'p2-{ident(comp)}-{b}-{ident(it.get("variation") or "default")}'), CXLOOK.get(b, b), it.get('variation'), X.get('site'), X.get('url')))
    if not out and ph == '1' and comp in ('header', 'footer'):
        for l, I in IDX.items():
            for site, X in list(I['chrome'][comp].items())[:1]:
                d_ = X.get('desktop') or {}
                for rel, lab in ((d_.get('shot'), 'desktop'), ((d_.get('state') or {}).get('shot'), 'menu open')):
                    if rel and os.path.exists(f'{SBS}/{rel}') and len(out) < limit:
                        out.append((thumb(f'{SBS}/{rel}', f'p1-{comp}-{l}-{ident(lab)}'), I.get('lookTitle') or l, lab, site, X['url']))
    gs = next((g for g in (f'{GAPSHOT}/p{ph}-{comp}.jpg', f'{GAPSHOT}/{comp}.jpg') if os.path.exists(g)), None)
    if not out and gs:
        u = next(iter(EX.get((ph, comp), {}).values()), '') or LIVE_EX.get((ph, comp), '')
        out.append((thumb(gs, f'p{ph}-{ident(comp)}-live'), 'live page (2026-12-03)', 'as used', next(iter(EX.get((ph, comp), {})), ''), u))
    return out


def template_shots(ph, t):
    out = []
    if ph == '1':
        for l, I in IDX.items():
            T = I['templates'].get(t)
            if not T:
                continue
            for site, S in T['sites'].items():
                sh = (S.get('desktop') or {}).get('shot')
                if sh and os.path.exists(f'{SBS}/{sh}'):
                    out.append((thumb(f'{SBS}/{sh}', f'p1-tpl-{t}-{l}'), I.get('lookTitle') or l, T.get('label', t), site, S['url']))
                    break
    else:
        for k, it in CXT.items():
            tt, b = k.split('@')
            if tt == t and (it.get('desktop') or {}).get('shot'):
                p = f"{OLD}/public/{it['desktop']['shot']}"
                if os.path.exists(p):
                    out.append((thumb(p, f'p2-tpl-{t}-{b}'), CXLOOK.get(b, b), t, it.get('site'), it.get('url')))
    return out


# ---------------- page shell ----------------
CSS = """body{font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;color:#1d2433;background:#f6f7f9}header.top{background:#0b2d5b;color:#fff;padding:10px 24px}header.top a{color:#cfe0ff;margin-left:14px}
main{max-width:1400px;margin:0 auto;padding:18px 24px 60px}h1{font-size:24px;margin:8px 0 4px}h2{font-size:18px;margin:26px 0 8px;border-bottom:1px solid #d8dde6;padding-bottom:4px}h3{font-size:15px;margin:18px 0 6px}
table{border-collapse:collapse;width:100%;background:#fff;margin:6px 0 12px;font-size:13px}th,td{border:1px solid #e1e5ec;padding:5px 7px;text-align:left;vertical-align:top}th{background:#eef1f6;position:sticky;top:0}td.n,th.n{text-align:right;white-space:nowrap}
.lead{font-size:15px;color:#33405a;max-width:1100px}.muted{color:#6b7588}.tiles{display:flex;flex-wrap:wrap;gap:10px;margin:12px 0}.tile{background:#fff;border:1px solid #e1e5ec;border-radius:6px;padding:10px 14px;min-width:150px}.tile .v{font-size:22px;font-weight:600}.tile .l{color:#5b6680;font-size:12px}
.tag{display:inline-block;padding:1px 7px;border-radius:10px;font-size:12px;background:#e8eef9;color:#1d3f7a;margin:1px 2px}.tag.h{background:#fde8e8;color:#8a1f1f}.tag.m{background:#fff4dc;color:#7a5200}.tag.l{background:#e4f5e9;color:#1f6b3a}.tag.g{background:#eceff3;color:#4a5466}
.box{background:#fff;border-left:4px solid #3a6fd8;padding:10px 14px;margin:10px 0}.box.warn{border-color:#d88a1a}.shots{display:flex;flex-wrap:wrap;gap:12px}.shot{background:#fff;border:1px solid #e1e5ec;border-radius:6px;padding:6px;width:330px;font-size:12px}
.shot img{width:100%;height:auto;max-height:420px;object-fit:cover;object-position:top;border:1px solid #eef0f3;display:block}.thumb{width:110px;max-height:70px;object-fit:cover;object-position:top;border:1px solid #e1e5ec}
details{background:#fff;border:1px solid #e1e5ec;border-radius:4px;margin:4px 0;padding:4px 8px}details pre{white-space:pre-wrap;font-size:12px;background:#f8f9fb;padding:8px;margin:6px 0}summary{cursor:pointer}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}.filters input,.filters select{padding:5px 8px;border:1px solid #c9d0db;border-radius:4px}.mx td{text-align:center;font-size:12px}.mx td.z{color:#ccc}.mx th.r{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:500}"""
CX_TAG = lambda c: f"<span class='tag {'h' if c == 'High' else 'm' if c == 'Medium' else 'l' if c == 'Low' else 'g'}'>{E(c or 'not rated')}</span>"


def page(path, title, body, up=''):
    nav = f"<a href='{up}index.html'>overview</a><a href='{up}phase-1.html'>Phase 1</a><a href='{up}phase-2.html'>Phase 2</a><a href='{up}stories-phase-1.html'>Phase 1 stories</a><a href='{up}stories-phase-2.html'>Phase 2 stories</a>"
    open(f'{OUT}/{path}', 'w').write(f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{E(title)}</title><style>{CSS}</style></head>"
                                     f"<body><header class=top><b>Blocks and templates · Phase 1 and Phase 2</b>{nav}</header><main>{body}</main></body></html>")


tbl = lambda head, rows, cls='': (f"<table class='{cls}'><tr>" + ''.join(f"<th{' class=n' if h.startswith('#') else ''}>{E(h.lstrip('#'))}</th>" for h in head) + '</tr>'
                                  + ''.join('<tr>' + ''.join(f"<td{' class=n' if head[i].startswith('#') else ''}>{c}</td>" for i, c in enumerate(r)) + '</tr>' for r in rows) + '</table>')
storyrow = lambda k: (lambda j: [f'<b>{E(k)}</b>', E(j['summary']), E(j['step'] and f"{j['step']} · {STEPNAME.get(j['step'], '')}"), E(j['wave'])])(jinfo(k))


def story_details(keys):
    out = []
    for k in keys:
        j = jinfo(k)
        out.append(f"<details><summary><b>{E(k)}</b> {E(j['summary'])} <span class=muted>· step {E(j['step'])} · {E(j['wave'])} · {E(j['prio'])}</span></summary>"
                   f"<p><i>{E(j['story'])}</i></p><pre>{E(j['desc'])}</pre><pre>{E(j['ac'])}</pre></details>")
    return ''.join(out)


slink = lambda ph, c: f"blocks/p{ph}-{ident(c)}.html"
tlink = lambda ph, t: f"templates/p{ph}-{ident(t)}.html"

# ---------------- blocks ----------------
BLOCKS = {}
for ph in ('1', '2'):
    rp = REPO_OF[ph]
    comps = {c for (p, c) in USE if p == ph} | {i for (r_, i) in PK if r_ == rp}
    for c in comps:
        pk = PK.get((rp, c))
        st = BYREF.get((rp, c)) or BYREF.get((rp, {'notificationBar': 'cardDetailsSection'}.get(c, '')))
        role = ROLE[rp].get(c)
        use = USE.get((ph, c), {})
        nl, nb = sum(v[0] for v in use.values()), sum(v[1] for v in use.values())
        if pk:
            kind = 'Page chrome (every page)' if c in CHROME else 'Block'
        elif role:
            kind = role[0]
        elif st:
            kind = 'Block (new story)'
        else:
            kind = 'No block story yet'
        stories = ([st['key']] if st else []) + (role[2] if role else [])
        stories += [s['key'] for s in BL if s['repo'] == rp and s['key'] not in stories and s['epic'].endswith(('E11', 'E17')) and re.search(r'(?<![\w-])' + re.escape(c) + r'(?![\w-])', ' '.join(s.get('scope') or []))][:4]
        looks = collections.Counter()
        for l, v in use.items():
            looks[LOOK.get(l, '')] += v[0] + v[1]
        gap = GAP.get(c) if kind in ('No block story yet', 'Block (new story)') else None
        BLOCKS[(ph, c)] = {'ph': ph, 'id': c, 'name': (pk or {}).get('name') or (st or {}).get('summary', '').split(':')[0] or c, 'eds': re.sub(r'\s*\(.*\)$', '', (pk or {}).get('edsBlock') or '') or (('suggested: ' + gap[1]) if gap else ''),
                           'kind': kind, 'role': role[1] if role else (gap[0] if gap else ''), 'complexity': (pk or {}).get('complexity', ''), 'why': (pk or {}).get('complexityReason', ''), 'pk': pk, 'story': st,
                           'stories': list(dict.fromkeys(stories)), 'inlist': nl, 'beyond': nb, 'sites': use, 'templates': TUSE.get((ph, c)) or collections.Counter(), 'looks': looks,
                           'pattern': next((I['blocks'][c].get('pattern') for I in IDX.values() if c in I['blocks']), '') if ph == '1' else '',
                           'repos': ([RP.TRACKS[x][1] for x in ('1', '2', '3') if c in RP.BLOCKS[x]] if ph == '1' else ['caltex']),
                           'builder': (jinfo(st['key'])['track'] if st else '')}

STRUCT = ('Default content', 'Section layout', 'Dropped at import', 'Fragment', 'Part of a block')


def changes(b):
    """what has to change to support the different websites and themes"""
    out = []
    pk, ph = b['pk'] or {}, b['ph']
    looks = [k for k in b['looks'] if k]
    if len(looks) > 1:
        out.append(f"Used on {len(looks)} brand looks ({', '.join(looks)}): one block, the look comes from the brand file tokens (colour, type, spacing, radius). Compare each look with its screenshot below.")
    elif looks:
        out.append(f"Used on one brand look only ({looks[0]}).")
    vs = pk.get('variations') or []
    if len(vs) > 1:
        out.append(f"{len(vs)} variations: authored as block options (e.g. {', '.join(v['name'] for v in vs[:4])}).")
    th = collections.Counter()
    for v in vs:
        th.update({k: n for k, n in ((v.get('options') or {}).get('theme') or {}).items()})
    if th:
        out.append('Theme options seen on the live pages (become block variants or section styles): ' + ', '.join(f'{k} ({n})' for k, n in th.most_common(8)))
    only = []
    for v in vs:
        ts = [s for s, _ in v.get('topSites', [])]
        if len(ts) == 1:
            only.append(f"{v['name']} only on {ts[0]}")
    if only:
        out.append('Site-specific variations: ' + '; '.join(only[:6]))
    if ph == '2':
        brands = {x for v in vs for x in v.get('brandsCaptured', [])}
        if 'caltex-legacy' in brands:
            out.append('Used by Caltex legacy pages: map onto the redesign block set (design decision before Track B step 4), legacy markup is not kept.')
    st = b['story']
    if st:
        for x in st.get('scope') or []:
            if re.match(r'(Brands|Themes|Variations|Countries|Layouts)\s*:', x):
                out.append(x)
        for q in st.get('openQuestions') or []:
            out.append('Open question: ' + (q if isinstance(q, str) else q.get('text', '')))
    if b['beyond'] and not b['inlist']:
        out.append('Found only on pages beyond the supplied lists.')
    return out


def block_page(b):
    ph, c = b['ph'], b['id']
    shots = block_shots(ph, c)
    b['shot'] = shots[0][0] if shots else ''
    sites = sorted(b['sites'].items(), key=lambda kv: -(kv[1][0] + kv[1][1]))
    srows = [[f"<a href='../../all-websites/sites/{ident(l)}.html'>{E(l)}</a>", E(LOOK.get(l, '')), E(brand_file(l)), E(WAVE.get(l, '')), f'{v[0]:,}', f'{v[1]:,}',
              f"<a href='{E(EX[(ph, c)].get(l, ''))}' target=_blank rel=noopener>example</a>"] for l, v in sites]
    trows = [[(f"<a href='../{tlink(ph, t)}'>{E(t)}</a>" if t not in SKIPT and t != 'not classified' else E(t)), f'{n:,}'] for t, n in b['templates'].most_common()]
    vrows = [[E(v['name']), f"{v.get('pages') or 0:,}", E(', '.join(f'{k} {n}' for k, n in ((v.get('options') or {}).get('theme') or {}).items())), E(', '.join(v.get('brandsCaptured', []))),
              E(', '.join(f'{s} {n}' for s, n in (v.get('topSites') or [])))] for v in (b['pk'] or {}).get('variations', [])]
    st = b['story']
    desc = userstory(st) if st else ''
    body = f"""<p class=muted><a href='../phase-{ph}.html'>{E(PHN[ph])}</a> › blocks</p>
<h1>{E(b['name'])}</h1>
<table><tr><th style='width:220px'>Block name (stories)</th><td><b>{E(b['name'])}</b></td></tr><tr><th>AEM component it replaces</th><td><code>{E(c)}</code></td></tr>
<tr><th>Edge Delivery block (proposed)</th><td>{E(b['eds'] or '—')}</td></tr><tr><th>Kind</th><td>{E(b['kind'])}{(' — ' + E(b['role'])) if b['role'] else ''}</td></tr>
<tr><th>Repositories (four tracks)</th><td>{E(', '.join(b['repos']) or '—')}{(' — each of these repositories builds its own' if len(b['repos']) > 1 else '')}</td></tr>
<tr><th>Pattern</th><td>{E(b['pattern'] or '—')}</td></tr><tr><th>Complexity</th><td>{CX_TAG(b['complexity'])} {E(b['why'])}</td></tr>
<tr><th>What it is</th><td>{E(st['summary']) if st else E(b['role'] or '—')}{('<br><i>' + E(desc) + '</i>') if desc else ''}</td></tr>
<tr><th>Used on</th><td><b>{b['inlist'] + b['beyond']:,}</b> working pages ({b['inlist']:,} in your lists, {b['beyond']:,} found beyond them) on <b>{len(b['sites'])}</b> websites, {len([t for t in b['templates'] if t not in SKIPT])} templates</td></tr></table>
<h2>What changes to support the websites and themes</h2><ul>{''.join(f'<li>{E(x)}</li>' for x in changes(b)) or '<li>Nothing specific found.</li>'}</ul>
<h2>Screenshots per brand look (live site, desktop)</h2>{('<div class=shots>' + ''.join(f"<div class=shot><a href='../{E(s)}' target=_blank><img loading=lazy src='../{E(s)}' alt='{E(b['name'])} on {E(lk)}'></a><b>{E(lk)}</b> · {E(vn)}<br>{E(site)} · <a href='{E(u)}' target=_blank rel=noopener>live page</a></div>" for s, lk, vn, site, u in shots) + '</div>') if shots else '<p class=muted>No capture of this component (it renders inside another block or was not captured); use the live pages below.</p>'}
<h2>Development stories</h2>{tbl(['Key', 'Story', 'Plan step', 'Wave'], [storyrow(k) for k in b['stories']]) + story_details(b['stories']) if b['stories'] else "<div class='box warn'><b>No development story yet.</b> Add one before the websites that use it are migrated.</div>"}
<h2>Where it is used (websites)</h2>{tbl(['Website (list)', 'Brand look', 'Brand file', 'Wave', '#Pages in your list', '#Pages beyond the list', 'Evidence'], srows) if srows else '<p>Page chrome: on every page of its websites.</p>'}
<h2>Templates that use it</h2>{tbl(['Template', '#Pages'], trows) if trows else '<p>—</p>'}
<h2>Variations (block analysis)</h2>{tbl(['Variation', '#Pages', 'Theme options', 'Looks captured', 'Top websites'], vrows) if vrows else '<p>No variation analysis for this component.</p>'}"""
    page(slink(ph, c), f"{b['name']} — {PHN[ph]}", body, '../')


for b in BLOCKS.values():
    block_page(b)

# ---------------- templates ----------------
TEMPLATES = {}
TALIAS = {'product-detail': ['template-pdp'], 'lubricant-product': ['template-lubricant-pdp']}
for (ph, t), sites in TPL.items():
    rp = REPO_OF[ph]
    refs = TALIAS.get(t, []) + [f'template-{t}']
    st = next((BYREF[(rp, r_)] for r_ in refs if (rp, r_) in BYREF), None)
    mig = [s['key'] for s in BL if s['repo'] == rp and s['epic'].endswith('E11') and s['ref'].startswith('mig-') and s['ref'].endswith('-' + t)]
    keys = ([st['key']] if st else []) + mig
    qa = BYREF.get((rp, 'template-responsive-qa'))
    if qa:
        keys.append(qa['key'])
    TEMPLATES[(ph, t)] = {'ph': ph, 't': t, 'sites': sites, 'story': st, 'stories': list(dict.fromkeys(keys)), 'comps': TCOMP[(ph, t)],
                          'n': sum(v[0] + v[1] for v in sites.values()), 'nl': sum(v[0] for v in sites.values()), 'nb': sum(v[1] for v in sites.values())}


def template_page(T):
    ph, t = T['ph'], T['t']
    shots = template_shots(ph, t)
    T['shot'] = shots[0][0] if shots else ''
    looks = collections.Counter()
    for l, v in T['sites'].items():
        looks[LOOK.get(l, '')] += v[0] + v[1]
    srows = [[f"<a href='../../all-websites/sites/{ident(l)}.html'>{E(l)}</a>", E(LOOK.get(l, '')), E(WAVE.get(l, '')), f'{v[0]:,}', f'{v[1]:,}', f"<a href='{E(TEX[(ph, t)].get(l, ''))}' target=_blank rel=noopener>example</a>"]
             for l, v in sorted(T['sites'].items(), key=lambda kv: -(kv[1][0] + kv[1][1]))]
    crows = [[(f"<a href='../{slink(ph, c)}'>{E(BLOCKS[(ph, c)]['name'])}</a> <span class=muted>{E(c)}</span>" if (ph, c) in BLOCKS else E(c)), E(BLOCKS.get((ph, c), {}).get('kind', '')), CX_TAG(BLOCKS.get((ph, c), {}).get('complexity', '')),
              f'{n:,}', f"{100 * n / max(T['n'], 1):.0f}%"] for c, n in T['comps'].most_common()]
    st = T['story']
    body = f"""<p class=muted><a href='../phase-{ph}.html'>{E(PHN[ph])}</a> › templates</p><h1>Template: {E(t)}</h1>
<table><tr><th style='width:220px'>Template</th><td><b>{E(t)}</b></td></tr><tr><th>What it is</th><td>{E(st['summary']) if st else '—'}{('<br><i>' + E(userstory(st)) + '</i>') if st else ''}</td></tr>
<tr><th>Used on</th><td><b>{T['n']:,}</b> working pages ({T['nl']:,} in your lists, {T['nb']:,} found beyond them) on <b>{len(T['sites'])}</b> websites</td></tr>
<tr><th>Brand looks</th><td>{E(', '.join(f'{k} ({v:,})' for k, v in looks.most_common() if k))}</td></tr></table>
<h2>Screenshots per brand look (full page, desktop)</h2>{('<div class=shots>' + ''.join(f"<div class=shot><a href='../{E(s)}' target=_blank><img loading=lazy src='../{E(s)}' alt='{E(t)} on {E(lk)}'></a><b>{E(lk)}</b><br>{E(site)} · <a href='{E(u)}' target=_blank rel=noopener>live page</a></div>" for s, lk, _, site, u in shots) + '</div>') if shots else '<p class=muted>No full-page capture; use the example pages below.</p>'}
<h2>Development stories</h2>{tbl(['Key', 'Story', 'Plan step', 'Wave'], [storyrow(k) for k in T['stories']]) + story_details(T['stories']) if T['stories'] else "<div class='box warn'><b>No template story yet.</b></div>"}
<h2>Blocks on this template</h2><p class=muted>Every component found on the working pages of this template, and the share of the template's pages that use it.</p>{tbl(['Block', 'Kind', 'Complexity', '#Pages', '#Share'], crows)}
<h2>Websites</h2>{tbl(['Website (list)', 'Brand look', 'Wave', '#Pages in your list', '#Pages beyond the list', 'Evidence'], srows)}"""
    page(tlink(ph, t), f'Template {t} — {PHN[ph]}', body, '../')


for T in TEMPLATES.values():
    template_page(T)

# ---------------- themes ----------------
STORIES_PH = {'1': [], '2': [], 'S': []}
for k, r in J.items():
    if r['Issue Type'] == 'Epic':
        continue
    tr = jinfo(k)['track']
    STORIES_PH[{'1': '1', '2': '1', '3': '1', '4': '2', 's': 'S'}.get(tr, 'S')].append(k)


def theme_rows(ph):
    rows = []
    looks = collections.defaultdict(list)
    for l in PHASE:
        if PHASE[l] == ph:
            looks[LOOK.get(l, '')].append(l)
    for lk, ls in sorted(looks.items()):
        n = sum(NPL[l] for l in ls)
        bl = {c for (p, c), b in BLOCKS.items() if p == ph and b['kind'] in ('Block', 'Page chrome (every page)', 'Block (recount)', 'Block (beyond the lists)', 'Block (new story)', 'No block story yet') and any(l in b['sites'] for l in ls)}
        rows.append([f'<b>{E(lk)}</b>', E(', '.join(sorted({brand_file(l) for l in ls if brand_file(l)}))), E(', '.join(ls)), f'{n:,}', str(len(bl))])
    return rows


def theme_stories(ph):
    rp = REPO_OF[ph]
    return [s['key'] for s in BL if s['repo'] == rp and (s['epic'].endswith('E02') or s['ref'] in ('theme-governance', 'brand-assets-per-site', 'visual-regression-brand-block'))]


# ---------------- phase pages ----------------
def REPOTBL(ph):
    ts = ('1', '2', '3') if ph == '1' else ('4',)
    rows_ = [[f"<b>{E(RP.TRACKS[x][0])}</b>", f'<code>{E(RP.TRACKS[x][1])}</code>', E(RP.TRACKS[x][2]), f"{RP.owned(x):,}", str(len(RP.BLOCKS[x])), E(', '.join(RP.OWN_ONLY[x][:12]) + (' …' if len(RP.OWN_ONLY[x]) > 12 else '')), E(RP.LISTNAME[RP.PILOT[x]])] for x in ts]
    return ("<h2>Repositories (four tracks at the same time)</h2><p class=muted>A page is migrated once, by the track of the website that owns it; the blocks a repository needs are those of the pages it migrates. Each repository builds every block its pages use: nothing is copied or shared between the repositories. Pod 2 also migrates es. and rs.texacolubricants.com, added 2026-12-04 ({sum(RP.ADDED_N.values()):,} pages at their own address, not in a supplied list, so not in the page totals of this report). Plan: <a href='../delivery-plan/index.html'>development plan</a>.</p>"
            + tbl(['Track', 'Repository', 'Websites', '#Pages it migrates', '#Blocks it builds', 'Blocks only it uses', 'Pilot'], rows_))


NPLABEL = {'redirect-alias': 'Redirects to another page of the same website (URL map, no template)', 'duplicate-url': 'Copy of another page (URL map, no template)', 'not classified': 'Not classified'}
NPROWS = lambda ph: [['', f'<i>{E(NPLABEL.get(t_, t_))}</i>', f'{n:,}', f"{sum(1 for r in PAGES if PHASE[r['list']] == ph and (r['template'] or 'not classified') == t_ and r['source'] != 'Your list'):,}", str(len({r['list'] for r in PAGES if PHASE[r['list']] == ph and (r['template'] or 'not classified') == t_})), '—', '—'] for (p_, t_), n in sorted(NONPAGE.items()) if p_ == ph]
KINDORDER = ['Block', 'Block (recount)', 'Block (beyond the lists)', 'Block (new story)', 'No block story yet', 'Page chrome (every page)', 'Part of a block', 'Fragment', 'Section layout', 'Default content', 'Dropped at import']
CSVB = []
for ph in ('1', '2'):
    bs = sorted([b for (p, c), b in BLOCKS.items() if p == ph], key=lambda b: (KINDORDER.index(b['kind']) if b['kind'] in KINDORDER else 99, -(b['inlist'] + b['beyond'])))
    ts = sorted([T for (p, t), T in TEMPLATES.items() if p == ph], key=lambda T: -T['n'])
    lists = sorted(l for l in PHASE if PHASE[l] == ph)
    npages = sum(1 for r in PAGES if PHASE[r['list']] == ph)
    nbey = sum(1 for r in PAGES if PHASE[r['list']] == ph and r['source'] != 'Your list')
    real = [b for b in bs if b['kind'] in ('Block', 'Block (recount)', 'Block (beyond the lists)', 'Block (new story)', 'Page chrome (every page)')]
    gaps = [b for b in bs if b['kind'] == 'No block story yet']
    brow = [[(f"<img class=thumb loading=lazy src='{E(b['shot'])}' alt=''>" if b.get('shot') else ''), f"<a href='{slink(ph, b['id'])}'><b>{E(b['name'])}</b></a><br><span class=muted>{E(b['id'])}</span>",
             E(b['eds'] or '—'), E(b['kind']), CX_TAG(b['complexity']), f"{b['inlist'] + b['beyond']:,}", f"{b['beyond']:,}", str(len(b['sites'])), E(', '.join(k for k in b['looks'] if k)),
             E(', '.join(t for t, _ in b['templates'].most_common(4) if t not in SKIPT)), E(', '.join(b['repos'])), E(', '.join(b['stories'][:3])) or "<span class='tag h'>none</span>"] for b in bs]
    trow = [[(f"<img class=thumb loading=lazy src='{E(T['shot'])}' alt=''>" if T.get('shot') else ''), f"<a href='{tlink(ph, T['t'])}'><b>{E(T['t'])}</b></a>", f"{T['n']:,}", f"{T['nb']:,}", str(len(T['sites'])),
             str(len([c for c in T['comps'] if BLOCKS.get((ph, c), {}).get('kind', '').startswith('Block') or BLOCKS.get((ph, c), {}).get('kind') == 'No block story yet'])), E(', '.join(T['stories'][:3])) or "<span class='tag h'>none</span>"] for T in ts]
    # block x template matrix (blocks and recount blocks)
    tnames = [T['t'] for T in ts]
    mx = [[f"<a href='{slink(ph, b['id'])}'>{E(b['name'])}</a>"] + [(f"<td>{b['templates'].get(t, 0):,}</td>" if b['templates'].get(t) else "<td class=z>·</td>") for t in tnames]
          for b in bs if b['kind'] in ('Block', 'Block (recount)', 'Block (beyond the lists)', 'Block (new story)', 'No block story yet')]
    mxh = "<table class=mx><tr><th>Block</th>" + ''.join(f"<th class=r><a href='{tlink(ph, t)}'>{E(t)}</a></th>" for t in tnames) + '</tr>' + ''.join('<tr><td style="text-align:left">' + r[0] + '</td>' + ''.join(r[1:]) + '</tr>' for r in mx) + '</table>'
    th = theme_stories(ph)
    body = f"""<h1>{E(PHN[ph])}: blocks, templates and themes</h1>
<p class=lead>Every block and page template needed to migrate the {len(lists)} lists of {'Phase 1 (the 30 Phase 1 lists and texaco.com.ng, one chevron-platform repository)' if ph == '1' else 'Phase 2 (the 13 Caltex lists, one caltex repository)'}, from <b>every working page of the final list</b>: {npages:,} pages, of which {nbey:,} were found beyond your lists. Each block and template has its own page with what it is, where it is used, its complexity, screenshots per brand look, evidence links, what changes per website and theme, and its development stories.</p>
<div class=tiles><div class=tile><div class=v>{len(lists)}</div><div class=l>lists</div></div><div class=tile><div class=v>{npages:,}</div><div class=l>working pages ({nbey:,} beyond the lists)</div></div><div class=tile><div class=v>{len(real)}</div><div class=l>blocks to build (incl. page chrome)</div></div>
<div class=tile><div class=v>{len(gaps)}</div><div class=l>components with no block story yet</div></div><div class=tile><div class=v>{len(ts)}</div><div class=l>page templates</div></div><div class=tile><div class=v>{len({LOOK.get(l) for l in lists})}</div><div class=l>brand looks</div></div>
<div class=tile><div class=v>{len(STORIES_PH[ph])}</div><div class=l>development stories (<a href='stories-phase-{ph}.html'>setup to go-live</a>)</div></div></div>
<p>Downloads: <a href='csv/blocks-phase-{ph}.csv'>blocks-phase-{ph}.csv</a> · <a href='csv/block-website-phase-{ph}.csv'>block-website-phase-{ph}.csv</a> · <a href='csv/block-template-phase-{ph}.csv'>block-template-phase-{ph}.csv</a> · <a href='csv/templates-phase-{ph}.csv'>templates-phase-{ph}.csv</a></p>
{"<div class='box warn'><b>" + str(len(gaps)) + " components are used on live pages but have no block story yet</b> (at most a mention in a bulk-migration story): " + ', '.join(f"<a href='{slink(ph, b['id'])}'>{E(b['id'])}</a> ({b['inlist'] + b['beyond']:,} pages)" for b in gaps) + ". Each needs a block (or a mapping onto an existing block) and a story before its websites are migrated.</div>" if gaps else ''}
{REPOTBL(ph)}
<h2>Themes (brand looks)</h2><p class=muted>One theme structure per repository: shared tokens and a brand file per brand; a look is the brand file plus its variant. Theme stories: {E(', '.join(th))}.</p>{tbl(['Brand look', 'Brand file', 'Lists', '#Pages', '#Blocks used'], theme_rows(ph))}
<h2>Blocks</h2><div class=filters><input id=q placeholder='Filter by name, component, kind, look, template or story…'><select id=k><option value=''>Any kind</option>{''.join(f'<option>{E(k)}</option>' for k in KINDORDER if any(b['kind'] == k for b in bs))}</select> <span id=c class=muted></span></div>
<table id=bt><tr><th>Shot</th><th>Block</th><th>EDS block</th><th>Kind</th><th>Complexity</th><th class=n>Pages</th><th class=n>Beyond lists</th><th class=n>Websites</th><th>Brand looks</th><th>Main templates</th><th>Repositories</th><th>Stories</th></tr>
{''.join('<tr data-k="' + E(bs[i]['kind']) + '">' + ''.join(f"<td{' class=n' if j in (5, 6, 7) else ''}>{x}</td>" for j, x in enumerate(r)) + '</tr>' for i, r in enumerate(brow))}</table>
<script>const $=(i)=>document.getElementById(i);function f(){{const q=$('q').value.toLowerCase(),k=$('k').value;let n=0;document.querySelectorAll('#bt tr[data-k]').forEach((tr)=>{{const ok=(!k||tr.dataset.k===k)&&(!q||tr.innerText.toLowerCase().includes(q));tr.style.display=ok?'':'none';if(ok)n++;}});$('c').textContent=n+' components';}}$('q').addEventListener('input',f);$('k').addEventListener('change',f);f();</script>
<h2>Page templates</h2>{tbl(['Shot', 'Template', '#Pages', '#Beyond lists', '#Websites', '#Blocks', 'Stories'], trow + NPROWS(ph) + [['', '<b>Total</b>', f'<b>{npages:,}</b>', f'<b>{nbey:,}</b>', '', '', '']])}
<p class=muted>The total is the same number of working pages as the consolidated report, the URL status report and the plan. Working list URLs that redirect to another page of the same website are counted (every list line counts as itself) but need no template: the URL map redirects them.</p>
<h2>Block × template mapping</h2><p class=muted>Number of working pages of each template that use the block.</p>{mxh}"""
    page(f'phase-{ph}.html', PHN[ph], body)
    # CSVs
    with open(f'{OUT}/csv/blocks-phase-{ph}.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['phase', 'block name', 'AEM component', 'EDS block (proposed)', 'kind', 'role', 'complexity', 'complexity reason', 'pages', 'pages in lists', 'pages beyond lists', 'websites', 'brand looks', 'templates', 'variations', 'stories', 'changes per website / theme', 'screenshot'])
        for b in bs:
            w.writerow([ph, b['name'], b['id'], b['eds'], b['kind'], b['role'], b['complexity'], b['why'], b['inlist'] + b['beyond'], b['inlist'], b['beyond'], len(b['sites']), '; '.join(k for k in b['looks'] if k),
                        '; '.join(f'{t} {n}' for t, n in b['templates'].most_common()), '; '.join(v['name'] for v in (b['pk'] or {}).get('variations', [])), ' '.join(b['stories']), ' | '.join(changes(b)), b.get('shot', '')])
            CSVB.append([ph, b['name'], b['id'], b['kind'], b['complexity'], b['inlist'] + b['beyond'], ' '.join(b['stories'])])
    with open(f'{OUT}/csv/block-website-phase-{ph}.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['block name', 'AEM component', 'website (list)', 'brand look', 'brand file', 'wave', 'pages in list', 'pages beyond list', 'example url'])
        for b in bs:
            for l, v in sorted(b['sites'].items()):
                w.writerow([b['name'], b['id'], l, LOOK.get(l, ''), brand_file(l), WAVE.get(l, ''), v[0], v[1], EX[(ph, b['id'])].get(l, '')])
    with open(f'{OUT}/csv/block-template-phase-{ph}.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['block name', 'AEM component'] + tnames)
        for b in bs:
            w.writerow([b['name'], b['id']] + [b['templates'].get(t, 0) for t in tnames])
    with open(f'{OUT}/csv/templates-phase-{ph}.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['template', 'pages', 'pages in lists', 'pages beyond lists', 'websites', 'top blocks', 'stories', 'screenshot'])
        for T in ts:
            w.writerow([T['t'], T['n'], T['nl'], T['nb'], len(T['sites']), '; '.join(f'{c} {n}' for c, n in T['comps'].most_common(12)), ' '.join(T['stories']), T.get('shot', '')])

# ---------------- stories: setting up to go-live ----------------
for ph in ('1', '2'):
    keys = STORIES_PH[ph] + STORIES_PH['S']
    by = collections.defaultdict(list)
    for k in keys:
        by[jinfo(k)['step'] or '0'].append(k)
    secs = []
    for n in sorted(by, key=int):
        ks = sorted(by[n], key=lambda k: (jinfo(k)['track'] == 's', k))
        secs.append(f"<h2 id='step-{n}'>Step {n} · {E(STEPNAME.get(n, ''))} <span class=muted>({len(ks)} stories)</span></h2>" + tbl(['Key', 'Story', 'Plan step', 'Wave'], [storyrow(k) for k in ks]) + story_details(ks))
    body = (f"<h1>{E(PHN[ph])}: every story from setting up the environments to go-live</h1><p class=lead>{len(STORIES_PH[ph])} stories of the phase and {len(STORIES_PH['S'])} shared programme stories, in the 13 steps of the delivery plan. "
            f"Open a story for its description, scope and Given / When / Then acceptance criteria. Jira import files: <a href='../delivery-plan/jira/index.html'>delivery-plan/jira</a>.</p>"
            + '<p>' + ' · '.join(f"<a href='#step-{n}'>{n} {E(STEPNAME.get(n, ''))}</a>" for n in sorted(by, key=int)) + '</p>' + ''.join(secs))
    page(f'stories-phase-{ph}.html', f'{PHN[ph]} stories', body)

# ---------------- overview ----------------
def stat(ph):
    bs = [b for (p, c), b in BLOCKS.items() if p == ph]
    return (len([b for b in bs if b['kind'] in ('Block', 'Block (recount)', 'Block (beyond the lists)', 'Block (new story)', 'Page chrome (every page)')]), len([b for b in bs if b['kind'] == 'No block story yet']),
            len([1 for (p, t) in TEMPLATES if p == ph]), len({LOOK.get(l) for l in PHASE if PHASE[l] == ph}), sum(1 for r in PAGES if PHASE[r['list']] == ph), len(STORIES_PH[ph]))


s1, s2 = stat('1'), stat('2')
body = f"""<h1>Blocks and templates for development · Phase 1 and Phase 2</h1>
<p class=lead>The one reference for building the blocks, templates and themes of both phases, from setting up the environments to go-live. Built from <b>every working page of the final list</b> (your list URLs and the pages found beyond them), with the block names used by the stories, a short description, where and how much each block is used, its complexity, screenshots per brand look, evidence links, what changes per website and theme, and its stories.</p>
{tbl(['', 'Lists', '#Working pages', '#Blocks to build', '#Components with no block story', '#Templates', '#Brand looks', '#Stories', 'Open'],
     [[f'<b>{E(PHN["1"])}</b>', '31 lists (30 Phase 1 lists + texaco.com.ng)', f'{s1[4]:,}', str(s1[0]), str(s1[1]), str(s1[2]), str(s1[3]), str(s1[5]), "<a href='phase-1.html'>blocks and templates</a> · <a href='stories-phase-1.html'>stories</a>"],
      [f'<b>{E(PHN["2"])}</b>', '13 Caltex lists (12 caltex.com lists + caltexlubricants.com)', f'{s2[4]:,}', str(s2[0]), str(s2[1]), str(s2[2]), str(s2[3]), str(s2[5]), "<a href='phase-2.html'>blocks and templates</a> · <a href='stories-phase-2.html'>stories</a>"]])}
<h2>How to read it</h2><ul>
<li><b>Block name</b> is the name the stories use; the <b>AEM component</b> is what the live page has today; the <b>Edge Delivery block</b> is the proposed block it becomes.</li>
<li><b>Kind</b>: <i>Block</i> (has a block story), <i>Block (recount)</i>, <i>Block (beyond the lists)</i> or <i>Block (new story)</i> (found later, has a story), <i>No block story yet</i> (used on live pages, needs a block story), <i>Page chrome</i> (header, footer, … on every page), <i>Part of a block</i>, <i>Fragment</i>, <i>Section layout</i>, <i>Default content</i> and <i>Dropped at import</i> (no block of their own).</li>
<li><b>Complexity</b> comes from the block analysis (pages, sites, variations, theme options, interactive behaviour); the reason is on each block page.</li>
<li><b>Screenshots</b> are the live sites, one per brand look and variation (Phase 1: style-baseline captures of 2026-12-01; Phase 2: captures of the Caltex looks). Each links to the live page as evidence.</li>
<li><b>Stories</b> link the block or template to its development story, its plan step and wave; the stories pages list every story of the phase from step 0 (mobilise) to step 12 (rollout and go-live).</li>
<li>Not included: tr.texacolubricants.com and chevronfuelsolutions.com (decisions pending) and the websites that no list covers.</li></ul>
<p>Downloads: <a href='csv/blocks-all.csv'>blocks-all.csv</a> and the per-phase CSVs on each phase page. Related: <a href='../all-websites/index.html'>consolidated report</a> · <a href='../delivery-plan/index.html'>development plan</a> · <a href='../chevron-phase1/style-baseline/OPEN-STYLE-BASELINE.html'>Phase 1 style baseline (Storybook)</a>.</p>"""
page('index.html', 'Blocks and templates — Phase 1 and Phase 2', body)
with open(f'{OUT}/csv/blocks-all.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['phase', 'block name', 'AEM component', 'kind', 'complexity', 'pages', 'stories'])
    w.writerows(CSVB)
print('phase 1:', s1, '| phase 2:', s2, '| shots', len(os.listdir(f'{OUT}/shots')))
for ph in ('1', '2'):
    print('gaps', ph, [(b['id'], b['inlist'] + b['beyond']) for (p, c), b in BLOCKS.items() if p == ph and b['kind'] == 'No block story yet'])
