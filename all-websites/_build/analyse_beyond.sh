#!/bin/bash
# Analysis of the pages found beyond the 15 lists the platform crawl did not cover (discover_others.py →
# _data/beyond/others.json): the same steps as the lists (fetch + extract, AEM component inventory, template step with no
# de-duplication, as list_templates.sh). Output: _data/beyond/analysis/<list>/data/{pages,aem-inventory,url-templates}.json.
# The Phase 1 pages beyond the lists were analysed the same way earlier (report/chevron-phase1/_build/extra_pages.sh).
R=/backups/edsblock-analysis/eds-wag/repo
B=$R/report/all-websites/_data/beyond
T=/tmp/sa-nodedupe-beyond
LOG=$B/analysis.log; : > "$LOG"
rm -rf "$T" && mkdir -p "$T"
(cd "$R/tools/site-analysis" && tar cf - --exclude=node_modules . | tar xf - -C "$T")
ln -s "$R/tools/site-analysis/node_modules" "$T/node_modules"
python3 - "$T" "$B" <<'PY'
import json, glob, sys, os, collections
for f in glob.glob(f'{sys.argv[1]}/knowledge/site-profiles/*.json'):
    d = json.load(open(f))
    if d.get('duplicateByCanonical'):
        d['duplicateByCanonical'] = False
        json.dump(d, open(f, 'w'), indent=1)
by = collections.defaultdict(list)
for p in json.load(open(f'{sys.argv[2]}/others.json'))['pages']:
    if not p['list'].startswith('none:'):
        by[p['list']].append(p['url'])
os.makedirs(f'{sys.argv[2]}/analysis/lists', exist_ok=True)
for s, us in by.items():
    open(f'{sys.argv[2]}/analysis/lists/{s}.txt', 'w').write('\n'.join(us) + '\n')
PY
cd "$R" || exit 1
for f in "$B"/analysis/lists/*.txt; do
  s=$(basename "$f" .txt); out=$B/analysis/$s
  {
    node "$T/1-fetch-extract.js" --urls "$f" --out "$out" --slug "$s" --concurrency 6 &&
    node "$T/aem-inventory.js" --out "$out" --urls "$f" &&
    node "$T/2-aggregate.js" --urls "$f" --out "$out" --slug "$s"
  } >> "$LOG.detail" 2>&1
  echo "$(date +%T) $s rc=$? pages=$(grep -c . "$f")" >> "$LOG"
done
echo DONE >> "$LOG"
