# usage: python3 -I scripts/extract-report.py <run.jsonl> <out.md>
# Claude stream-json kaydından raporu çıkarır. Arka plan ajanları bitince oturum fazladan
# tur atabilir ve son yanıt yalnız "ajanlar bitti" notu olabilir; bu yüzden son yanıt yerine
# ana oturumun (alt ajan değil) en uzun metin mesajı rapor sayılır.
import json, sys

best = ""
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get("parent_tool_use_id"):
        continue
    if o.get("type") == "result":
        cand = [o.get("result") or ""]
    elif o.get("type") == "assistant":
        cs = (o.get("message") or {}).get("content") or []
        cand = ["".join(c.get("text", "") for c in cs if isinstance(c, dict) and c.get("type") == "text")]
    else:
        continue
    for t in cand:
        if len(t) > len(best):
            best = t
open(sys.argv[2], "w", encoding="utf-8").write(best)
