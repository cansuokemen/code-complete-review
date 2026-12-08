#!/bin/bash
# Bir diff'i iki koldan birinde review ettirir:
#   skill : bu repodaki skill/SKILL.md uygulanır
#   plain : skill'siz, sade bir review istemi (karşılaştırma kolu)
# İki kol aynı modeli ve aynı araç listesini kullanır; yalnız istem farklıdır.
# Yalıtım: kullanıcı/proje ayarları, hook'lar, plugin'ler, MCP sunucuları ve Skill aracı kapalı;
# cevap anahtarları (eval/keys) Read izniyle yasaklı.
#
# usage: scripts/run-review.sh <skill|plain> <diff-id> <run-label>
#   ör.  scripts/run-review.sh skill S1 r1
# Çıktı: eval/runs/<run-label>/<diff-id>-<arm>.md  (+ .jsonl ham kayıt, git'e girmez)
# Ortam: CCR_MODEL (varsayılan opus)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ARM="$1"; ID="$2"; LABEL="$3"
DIFF="$ROOT/eval/inputs/$ID.diff"
[ -f "$DIFF" ] || { echo "diff yok: $DIFF"; exit 2; }
OUTDIR="$ROOT/eval/runs/$LABEL"; mkdir -p "$OUTDIR"
OUT="$OUTDIR/$ID-$ARM.md"

COMMON="Review edilecek diff dosyası: $DIFF. Yerel repo bağlamı yok; yalnız diff'e dayan. Hiçbir dosya yazma ya da değiştirme; raporun tamamını son yanıt olarak ver."
if [ "$ARM" = skill ]; then
  P="Şu skill'i uygula: $ROOT/skill/SKILL.md (önce SKILL.md'yi oku, sonra gösterdiği dosyaları). $COMMON"
else
  P="Bu diff için bir code review yap. Kod kalitesi ve doğruluk sorunlarını bul; her bulgu için dosya:satır, sorun, neden sorun olduğu ve öneriyi yaz. Raporu Türkçe yaz. $COMMON"
fi

SETTINGS=$(printf '{"disableAllHooks":true,"permissions":{"deny":["Read(/%s/eval/keys/**)","Read(/%s/eval/runs/**)","Read(/%s/eval/work/**)"]}}' "$ROOT" "$ROOT" "$ROOT")

RUNCWD="$(mktemp -d)"
cd "$RUNCWD"
claude -p "$P" \
  --model "${CCR_MODEL:-opus}" \
  --setting-sources "" \
  --settings "$SETTINGS" \
  --strict-mcp-config \
  --disallowedTools "Skill" \
  --allowedTools "Read" "Grep" "Glob" "Agent" \
  --no-session-persistence \
  --output-format stream-json --verbose < /dev/null > "$OUT.jsonl" 2> "$OUT.err"
RC=$?
python3 -I "$ROOT/scripts/extract-report.py" "$OUT.jsonl" "$OUT"
rm -rf "$RUNCWD"
BYTES=$(wc -c < "$OUT" | tr -d ' ')
STATUS=ok; [ "$RC" -ne 0 ] || [ "$BYTES" -lt 500 ] && STATUS=FAILED
echo "$STATUS claude-exit=$RC $BYTES bytes -> $OUT"
