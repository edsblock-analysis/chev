#!/bin/bash
# Consolidated report of the 46 lists: the same no-de-duplication template step for the 16 lists outside Phase 1
# (13 Caltex lists and the 3 outliers). Template of EVERY URL of the lists, with no de-duplication: the list analysis set aside raw /content/ copies and
# URLs whose canonical points elsewhere as "duplicate-url" and gave them no template. This runs the same template step
# (2-aggregate.js) on a temporary copy of the tools with the canonical-duplicate rule off and without the de-duplication
# file, then saves url -> template per list in _data/list-templates/<list>.json. The repository's tools are not changed.
R=/backups/edsblock-analysis/eds-wag/repo
T=/tmp/sa-nodedupe-46
OUT=$R/report/all-websites/_data/list-templates
mkdir -p "$OUT"
rm -rf "$T" && mkdir -p "$T"
(cd "$R/tools/site-analysis" && tar cf - --exclude=node_modules . | tar xf - -C "$T")
ln -s "$R/tools/site-analysis/node_modules" "$T/node_modules"
python3 - "$T" <<'PY'
import json, glob, sys
for f in glob.glob(f'{sys.argv[1]}/knowledge/site-profiles/*.json'):
    d = json.load(open(f))
    if d.get('duplicateByCanonical'):
        d['duplicateByCanonical'] = False
        json.dump(d, open(f, 'w'), indent=1)
PY
python3 -c "
import json
F=json.load(open('$R/report/chevron/storybook/config/families.json'))
print('\n'.join([s for f in F['families'] if f['repo']!='CP' for s in f['sites']+f['childLists']] + F['outliers']['sites']))" > "$T/lists.txt"
while read -r s; do
  f=$(python3 -c "import os,re;U='$R/url/urls-by-site';print(next(x for x in os.listdir(U) if re.sub(r'-+\$','',re.sub(r'[^a-z0-9]+','-',x[:-4].lower()))=='$s'))")
  o=$T/run/$s
  mkdir -p "$o/data"
  for x in "$R/report/chevron/$s/data/"*.json*; do [ "$(basename "$x")" = "dedupe-kinds.json" ] || cp "$x" "$o/data/"; done
  ln -sfn "$R/report/chevron/$s/pages" "$o/pages"
  ln -sfn "$R/report/chevron/$s/rendered" "$o/rendered"
  (cd "$R" && node "$T/2-aggregate.js" --urls "url/urls-by-site/$f" --out "$o" --slug "$s") > "$o/agg.log" 2>&1
  python3 -c "import json;x=json.load(open('$o/data/url-templates.json'));json.dump({r['url']:r['template'] for r in x},open('$OUT/$s.json','w'))"
  echo "$s done"
done < "$T/lists.txt"
