"""Her kasıtlı kusur için kabul edilen Code Complete alt başlıklarını (kabul kümesi) üretir.

usage: python3 -I scripts/accept-set.py
Üç oy: cevap anahtarındaki yazar seçimi ("headings"), bağımsız bir Opus yargıcı ve bağımsız
bir Sonnet yargıcı. Yargıçlar yalnız diff'i, kusurun başlıksız tarifini ve başlık listesini
(eval/headings.txt, yalnız içindekiler) görür; skill dosyalarını görmez.
Kabul kümesi: en az iki oyun içinde geçen başlıklar. Çıktı: eval/keys/accept.json
"""
import json, os, subprocess, tempfile, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADINGS = open(f"{ROOT}/eval/headings.txt", encoding="utf-8").read()

PROMPT = """Aşağıdaki diff'te bir kusur var. Code Complete 2 içindekilerinden bu kusuru en iyi tarif eden alt başlığı seç.

ALT BAŞLIKLAR:
{headings}

KUSUR: {file} satır {lines}: {defect}

DIFF:
{diff}

Yalnızca şu JSON'u yaz: {{"best":"<n.m>","fits":["<n.m>", ...]}}
"best" en iyi uyan tek alt başlık; "fits" best dahil bu kusura açıkça uyan alt başlıklar (en fazla 3).
"""


def vote(model, seed, diff):
    prompt = PROMPT.format(headings=HEADINGS, diff=diff, **{k: seed[k] for k in ("file", "lines", "defect")})
    with tempfile.TemporaryDirectory() as cwd:
        r = subprocess.run(["claude", "-p", prompt, "--model", model, "--setting-sources", "",
                            "--settings", '{"disableAllHooks":true}', "--strict-mcp-config",
                            "--disallowedTools", "Skill", "--no-session-persistence"],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    t = r.stdout
    d = json.loads(t[t.find("{"):t.rfind("}") + 1])
    return sorted(set([d["best"]] + d["fits"]))


def main():
    out = f"{ROOT}/eval/keys/accept.json"
    res = json.load(open(out)) if os.path.exists(out) else {}
    tasks = []
    for f in sorted(os.listdir(f"{ROOT}/eval/keys")):
        if not (f.startswith("S") and f.endswith(".json")):
            continue
        diff = open(f"{ROOT}/eval/inputs/{f[:-5]}.diff", encoding="utf-8").read()
        for s in json.load(open(f"{ROOT}/eval/keys/{f}", encoding="utf-8")):
            if s["id"] not in res:
                tasks.append((s, diff))

    def one(t):
        s, diff = t
        o, so = vote("opus", s, diff), vote("sonnet", s, diff)
        votes = [set(s["headings"]), set(o), set(so)]
        allh = sorted(set().union(*votes), key=lambda h: [int(x) for x in h.split(".")])
        acc = [h for h in allh if sum(h in v for v in votes) >= 2] or [s["headings"][0]]
        return s["id"], {"author": s["headings"], "opus": o, "sonnet": so, "accepted": acc}

    with cf.ThreadPoolExecutor(3) as ex:
        for sid, r in ex.map(one, tasks):
            res[sid] = r
            print(sid, r["accepted"], flush=True)
    json.dump(dict(sorted(res.items())), open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
