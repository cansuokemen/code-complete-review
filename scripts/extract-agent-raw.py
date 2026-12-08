# usage: python -I extract-agent-raw.py <run.jsonl> <out.md>
# Claude stream-json koşusundaki Agent çağrılarının ham yanıtlarını tek dosyaya yazar.
import json, sys
calls, results = {}, {}
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        o = json.loads(line)
    except Exception:
        continue
    if o.get("parent_tool_use_id"):
        continue  # subagent'ın kendi iç adımları
    m = o.get("message"); cs = m.get("content") if isinstance(m, dict) else None
    for c in cs if isinstance(cs, list) else []:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "tool_use" and c.get("name") in ("Agent", "Task"):
            calls[c["id"]] = c["input"].get("description", "")
        elif c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
            body = c.get("content")
            if isinstance(body, list):
                body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
            results[c["tool_use_id"]] = body or ""
with open(sys.argv[2], "w", encoding="utf-8") as f:
    for k, d in calls.items():
        f.write(f"# Ajan: {d}\n\n{results.get(k, '(yanıt yok)')}\n\n")
print(len(calls), "ajan,", len(results), "yanıt")
