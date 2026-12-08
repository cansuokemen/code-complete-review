#!/bin/bash
# Test setindeki diff'lerin üretildiği kaynak projeleri, eval/keys/manifest.json'daki commit'lerde indirir.
# Review koşuları bu projelere ihtiyaç duymaz (yalnız diff okunur); diff'leri yeniden üretmek ya da
# derlemek isteyenler içindir.
# usage: scripts/fetch-sources.sh
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/eval/sources"
python3 -I -c "import json,sys
seen=set()
for m in json.load(open(sys.argv[1])):
  if m['repo'] not in seen:
    seen.add(m['repo']); print(m['repo'], m['base_commit'])" "$ROOT/eval/keys/manifest.json" |
while read -r repo sha; do
  dir="$ROOT/eval/sources/$repo"
  [ -d "$dir" ] || git clone -q "https://github.com/cansuokemen/$repo.git" "$dir"
  git -C "$dir" checkout -q "$sha"
  echo "$repo @ $sha"
done
