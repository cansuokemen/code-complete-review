"""Bir review raporunu cevap anahtarıyla eşleştirir (LLM yargıç).

usage: python3 -I scripts/judge.py <run-label> [diff-id ...]
  eval/runs/<label>/<id>-<arm>.md raporlarını eval/keys/<id>.json ile karşılaştırır,
  sonucu eval/judgments/<label>/<id>-<arm>.json olarak yazar (varsa atlar).
Ortam: CCR_JUDGE_MODEL (varsayılan opus)

Yargıç her kasıtlı kusur için raporda aynı yeri ve aynı kusuru anlatan bir bulgu arar ve
eşleşen bulgunun başlığını ve "İlke" satırını aynen döner. Başlık eşleşmesi burada değil,
score.py'de İlke satırından script ile çıkarılır. Raporun biçimi kolu belli ettiği için
yargıç kör değildir.
"""
import json, os, subprocess, sys, tempfile, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("CCR_JUDGE_MODEL", "opus")

PROMPT = """Bir code review raporunu, diff'e bilerek yerleştirilmiş kusurların listesiyle karşılaştırıyorsun.

KUSURLAR (JSON):
{key}

RAPOR:
<<<RAPOR
{report}
RAPOR>>>

Görev:
1. Her kusur için raporda onu yakalayan bir bulgu var mı? Sayılması için bulgu aynı dosyada, aynı kod parçasında AYNI kusuru anlatmalı. Rapordaki satır numaraları dosyanın değil diff dosyasının satırı olabilir; numaraya değil, bulgunun alıntıladığı ya da tarif ettiği koda bak (sorunun özü aynı olmalı; aynı satıra başka bir sorun için yazılmış bulgu sayılmaz). Bir bulgu kusuru başka bir bulgunun "Ayrıca"/yan notu içinde, açıkça anlatıyorsa da sayılır.
2. Raporun toplam bulgu sayısı (her ayrı bulgu bir sayılır; özet tablosu, kapsam tablosu, "bulgu yok" satırları sayılmaz; Soru'lar sayılır).

Yalnızca şu JSON'u yaz, başka hiçbir şey yazma:
{{"seeds":[{{"id":"<kusur id>","found":true|false,"finding_title":"<eşleşen bulgunun başlık satırı, yoksa boş>","ilke_line":"<eşleşen bulgunun 'İlke' satırı aynen, yoksa boş>","evidence":"<rapordan eşleşmeyi gösteren en fazla 25 kelimelik alıntı, yoksa boş>"}}],"total_findings":<sayı>,"findings":[{{"title":"<her bulgunun başlık satırı>","location":"<dosya:satır>","matched_seed":"<kusur id ya da boş>"}}]}}
"""


def judge(label, diff_id, arm):
    rep_path = f"{ROOT}/eval/runs/{label}/{diff_id}-{arm}.md"
    out_dir = f"{ROOT}/eval/judgments/{label}"
    out_path = f"{out_dir}/{diff_id}-{arm}.json"
    if os.path.exists(out_path) or not os.path.exists(rep_path):
        return None
    report = open(rep_path, encoding="utf-8").read()
    if len(report) < 500:
        return f"SKIP {diff_id}-{arm}: rapor boş/başarısız"
    key = open(f"{ROOT}/eval/keys/{diff_id}.json", encoding="utf-8").read()
    key_for_judge = json.dumps([{k: s[k] for k in ("id", "file", "lines", "defect")} for s in json.loads(key)], ensure_ascii=False, indent=1)
    prompt = PROMPT.format(key=key_for_judge, report=report)
    with tempfile.TemporaryDirectory() as cwd:
        r = subprocess.run(["claude", "-p", prompt, "--model", MODEL, "--setting-sources", "",
                            "--settings", '{"disableAllHooks":true}', "--strict-mcp-config",
                            "--disallowedTools", "Skill", "--no-session-persistence"],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    txt = r.stdout.strip()
    s, e = txt.find("{"), txt.rfind("}")
    try:
        data = json.loads(txt[s:e + 1])
    except Exception:
        return f"FAIL {diff_id}-{arm}: JSON okunamadı: {txt[:200]}"
    os.makedirs(out_dir, exist_ok=True)
    json.dump(data, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return f"ok {diff_id}-{arm}: {sum(x['found'] for x in data['seeds'])}/{len(data['seeds'])} bulundu, {data['total_findings']} bulgu"


def main():
    label = sys.argv[1]
    ids = sys.argv[2:] or sorted({f.rsplit("-", 1)[0] for f in os.listdir(f"{ROOT}/eval/runs/{label}") if f.endswith(".md")})
    jobs = [(label, i, a) for i in ids for a in ("skill", "plain")]
    with cf.ThreadPoolExecutor(3) as ex:
        for msg in ex.map(lambda j: judge(*j), jobs):
            if msg:
                print(msg, flush=True)


if __name__ == "__main__":
    main()
