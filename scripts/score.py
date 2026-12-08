"""Yargıç çıktılarından sonuç tablosunu üretir.

usage: python3 -I scripts/score.py <run-label> [<run-label> ...]  > eval/results-<...>.md
Ölçüler (her koşu ve kol için):
  bulunan     : kasıtlı kusurlardan raporda yakalananlar (bug / quality ayrı)
  başlık      : yalnız skill kolu; bulunan kusurun "İlke" satırındaki alt başlık kabul kümesinde mi
  bulgu       : rapordaki toplam bulgu sayısı (gürültü göstergesi)
  temiz       : C* diff'lerindeki toplam bulgu (kusursuz diff'te yazılan her bulgu yanlış alarm adayıdır)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME2NUM = {}
for line in open(f"{ROOT}/eval/headings.txt", encoding="utf-8"):
    num, name = line.strip().split(" ", 1)
    NAME2NUM[re.sub(r"[^a-z0-9]", "", name.lower())] = num
ACC = json.load(open(f"{ROOT}/eval/keys/accept.json"))


def heading_of(ilke):
    """'İlke: Defensive Programming › Exceptions' → '8.4' (alt başlık adından)."""
    if "›" not in ilke:
        return None
    sub = ilke.split("›", 1)[1]
    sub = re.split(r"[,;(`*]", sub.strip().strip("`*"), maxsplit=1)[0]
    key = re.sub(r"[^a-z0-9]", "", sub.lower())
    if key in NAME2NUM:
        return NAME2NUM[key]
    cands = [n for k, n in NAME2NUM.items() if key and (k.startswith(key) or key.startswith(k))]
    return cands[0] if len(cands) == 1 else None


def load_keys():
    keys = {}
    for f in os.listdir(f"{ROOT}/eval/keys"):
        if re.fullmatch(r"[SC]\d+\.json", f):
            keys[f[:-5]] = {s["id"]: s for s in json.load(open(f"{ROOT}/eval/keys/{f}"))}
    return keys


def main():
    keys = load_keys()
    nseed = {c: sum(s["class"] == c for k in keys.values() for s in k.values()) for c in ("bug", "quality")}
    print("| Koşu | Kol | Bulunan bug | Bulunan quality | Bulunan toplam | Doğru başlık | Bulgu (kusurlu diff'ler) | Bulgu (temiz diff'ler) |")
    print("|---|---|---|---|---|---|---|---|")
    per_seed = {}
    unparsed = []
    for label in sys.argv[1:]:
        for arm in ("skill", "plain"):
            found = {"bug": 0, "quality": 0}; head_ok = 0; nf_seeded = 0; nf_clean = 0; missing = []
            for diff_id, seeds in sorted(keys.items()):
                p = f"{ROOT}/eval/judgments/{label}/{diff_id}-{arm}.json"
                if not os.path.exists(p):
                    missing.append(diff_id); continue
                j = json.load(open(p))
                if diff_id.startswith("C"):
                    nf_clean += j["total_findings"]; continue
                nf_seeded += j["total_findings"]
                for r in j["seeds"]:
                    s = seeds.get(r["id"])
                    if not s:
                        continue
                    per_seed.setdefault(r["id"], {})[f"{label}/{arm}"] = r["found"]
                    if r["found"]:
                        found[s["class"]] += 1
                        if arm == "skill":
                            h = heading_of(r.get("ilke_line", ""))
                            if h is None:
                                unparsed.append(f"{label} {r['id']}: {r.get('ilke_line','')!r}")
                            elif h in ACC.get(r["id"], {}).get("accepted", []):
                                head_ok += 1
            tot = found["bug"] + found["quality"]
            hd = f"{head_ok}/{tot}" if arm == "skill" else "-"
            miss = f" (eksik: {', '.join(missing)})" if missing else ""
            print(f"| {label}{miss} | {arm} | {found['bug']}/{nseed['bug']} | {found['quality']}/{nseed['quality']} | {tot}/{nseed['bug'] + nseed['quality']} | {hd} | {nf_seeded} | {nf_clean} |")
    cols = [f"{l}/{a}" for l in sys.argv[1:] for a in ("skill", "plain")]
    print("\n## Kusur bazında\n")
    print("| Kusur | Sınıf | Kabul kümesi | " + " | ".join(cols) + " |")
    print("|---|---|---|" + "---|" * len(cols))
    for diff_id, seeds in sorted(keys.items()):
        for sid, s in seeds.items():
            row = [("✓" if per_seed.get(sid, {}).get(c) else ("✗" if c in per_seed.get(sid, {}) else "?")) for c in cols]
            print(f"| {sid} | {s['class']} | {', '.join(ACC.get(sid, {}).get('accepted', []))} | " + " | ".join(row) + " |")
    if unparsed:
        print("\nİlke satırı ayrıştırılamayan eşleşmeler (başlık yanlış sayıldı):\n")
        for u in unparsed:
            print(f"- {u}")


if __name__ == "__main__":
    main()
