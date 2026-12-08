# Code Complete Review

Bir pull request'i, branch'i ya da diff'i Steve McConnell'in *Code Complete 2* (CC2) kitabındaki yazılım inşası ilkelerine göre inceleyen bir agent skill'i. Her bulgu kitaptaki bir bölüm ve alt başlığa adıyla bağlanır (ör. `Defensive Programming › Protecting Your Program from Invalid Inputs`). Böylece okuyan geliştirici bulgunun hangi ilkeye dayandığını görür. Rapor Türkçe yazılır, teknik terimler İngilizce kalır.

Skill Claude Code'da ve Codex'te aynı dosyalarla çalışır.

## English summary

An agent skill that reviews a pull request, branch or diff against the construction principles of *Code Complete 2*. Every finding is tied to a named chapter and section of the book, and the report is written in Turkish. An orchestrator picks the relevant chapters from the diff, runs one subagent per chapter group plus a correctness pass, then merges and filters the results.

**Does it work?** We measured it on 8 pull-request-sized diffs taken from three public C# projects. Six diffs contained 24 planted defects and two contained no planted defects. Each diff was reviewed twice by the skill and twice by a plain "review this diff" prompt, on the same model (Claude Opus) with the same tools.

- **Defects caught:** both arms caught almost all of them. The skill caught 22 and 23 of 24, the plain prompt 22 and 22. All 10 behaviour bugs were caught by both arms in every run. On this set the skill does not find more defects.
- **Noise:** the skill wrote about 40% fewer findings on the defective diffs (about 50 against 81 per run). On the two diffs without planted defects it wrote 2–3 findings per diff, the plain prompt about 12.
- **Book references:** 34 of the skill's 45 catches (76%) were tied to a section that independent judges also accepted.
- **Cost:** a skill run cost about 8 times as much as a plain run ($1.72 against $0.22 on average).

In short: the skill catches as much as a plain review, says it in far fewer findings, and anchors each one in the book, at roughly 8 times the cost. The test set is small, so read the limits below before relying on these numbers.

Written by Cansu Ökemen, released under the MIT licence.

## Kurulum

Claude Code (kullanıcı seviyesinde, her projede geçerli):

```bash
git clone https://github.com/cansuokemen/code-complete-review.git
cp -R code-complete-review/skill ~/.claude/skills/code-complete-review
```

Codex'te skill klasörü olarak `skill/` dizinini gösterin.

## Kullanım

Claude Code'da doğal dille isteyin:

- `PR 42'yi Code Complete'e göre review et`
- `bu branch'e main'e göre CC2 review yap`
- `şu diff dosyasını Code Complete'e göre incele: /tmp/degisiklik.diff`

Bölüm seçimini zorlamak için "sadece 8. bölüm" ya da "bütün bölümler" diyebilirsiniz. Skill salt okunur çalışır: repoda dosya değiştirmez, PR'a yorum yazmaz.

Bir koşu 3–8 paralel alt ajan başlatır. Bu yüzden sade bir review isteğinden birkaç kat fazla token harcar (aşağıdaki ölçümde yaklaşık 8 kat).

## Nasıl çalışır

1. **Diff alınır:** `gh pr diff`, `git diff <base>...<branch>` ya da hazır bir diff dosyası.
2. **Bölüm seçilir:** [`routing.md`](skill/routing.md) diff'teki sinyallere bakar. Örneğin `try/catch` görürse Defensive Programming'i, döngü görürse Controlling Loops'u, test dosyası görürse Developer Testing'i açar. Themes in Software Craftsmanship her zaman çalışır.
3. **Paralel ajanlar çalışır:** Seçilen bölümler gruplara ayrılır (tasarım, rutinler, savunmacı, veri, kontrol, test-refactoring, performans, yerleşim) ve her grup ayrı bir alt ajana gider. Her ajan yalnız kendi bölüm dosyalarını okur. Ayrıca ilkeden bağımsız gerçek hataları arayan bir doğruluk ajanı çalışır.
4. **Sonuçlar birleştirilir:** Aynı sorunu bulan ajanların bulguları teke indirilir, her bulguya tek bir birincil alt başlık verilir ve bulgular gürültü kurallarından geçirilir.
5. **Rapor yazılır:** Bulgular Kritik, Önemli, Öneri ve Soru olarak sıralanır ([`report-template.md`](skill/report-template.md)). Sonda hangi bölümün çalıştığını gösteren bir kapsam tablosu yer alır.

Gürültü kuralları skill'in en belirleyici parçasıdır ([`SKILL.md`](skill/SKILL.md), "Bulgu eşiği"):

- Bir bulgu, bu kodda neyin bozulacağını somut olarak söylemelidir. "Okunabilirlik azalır" gibi genel bir gerekçe yetmez.
- Diff'te test dosyası yoksa "test yok" yazılmaz.
- Raporda en fazla 3 Soru olur.
- Biçimle ilgili bir not, ancak okuru yanıltıyorsa ya da davranışı değiştiriyorsa bulgu sayılır.

Kapsanan bölümler (21): 5, 6, 7, 8, 10–19, 22, 24–26, 31, 32, 34. Diff'ten okunamayan süreç bölümleri (proje yönetimi, ön koşullar, kişisel karakter vb.) gerekçesiyle `routing.md`'de listelenir.

## Ölçüm: gerçekten işe yarıyor mu?

### Soru

Skill, aynı modele verilen sade bir "bu diff'i review et" isteğinden daha iyi bir review yapıyor mu? Üç şeye baktık: kasıtlı kusurları buluyor mu, ne kadar gürültü üretiyor ve bulguları doğru kitap başlığına bağlıyor mu.

### Test seti

Kaynak kod olarak üç public C# (ASP.NET Core, .NET 9) proje kullanıldı: [AutoPayOrganizer.API](https://github.com/cansuokemen/AutoPayOrganizer.API), [FashionStoreManagement.API](https://github.com/cansuokemen/FashionStoreManagement.API) ve [GameDeliveryPaaS.API](https://github.com/cansuokemen/GameDeliveryPaaS.API). Hangi diff'in hangi commit'ten üretildiği [`eval/keys/manifest.json`](eval/keys/manifest.json) dosyasında yazar.

| Diff | Proje | Değişiklik | Kasıtlı kusur |
|---|---|---|---|
| S1 | AutoPayOrganizer | Yaklaşan ödeme hatırlatmaları endpoint'i ve xUnit testleri | 4 |
| S2 | AutoPayOrganizer | Harcamaları CSV olarak dışa aktarma | 4 |
| S3 | FashionStore | Filtreli, sıralı ve sayfalı ürün arama | 4 |
| S4 | FashionStore | Sepette indirim kodu | 4 |
| S5 | GameDelivery | Oyun arama, en yüksek puanlılar, en çok oynananlar | 4 |
| S6 | GameDelivery | CSV satırlarından toplu oyun aktarma | 4 |
| C1 | FashionStore | Düşük stok raporu | 0 (temiz kontrol) |
| C2 | GameDelivery | Tür bazında istatistik | 0 (temiz kontrol) |

- **Kusurların dağılımı:** 24 kusurun 10'u davranış hatası (bug), örneğin `&&`/`||` önceliği, tam sayı bölmesi, yutulan exception, beklenmeyen `Task`, döngü sınırı. 14'ü davranışı bozmayan inşa kusuru (quality), örneğin yanıltıcı ad, kodla çelişen yorum, gereksiz iç içelik, tabloya çevrilmesi gereken if zinciri. Kusurlar 16 bölüme yayılıyor.
- **Diff'lerin hazırlanışı:** Kusurları yazan ajanın raporuna göre her diff kusurlar eklendikten sonra `dotnet build` ile hatasız derlendi. Her diff'in manifest'teki commit'e temiz uygulandığı `git apply --check` ile doğrulandı.
- **Önyargıyı azaltmak için:** Kusurları yazan ajana skill dosyalarını açması yasaklandı; ajan açmadığını bildirdi. Elinde yalnız kitabın içindekiler listesi ([`eval/headings.txt`](eval/headings.txt)) vardı. Amaç, skill'i kendi cevap kâğıdıyla sınamamaktı.
- **Cevap anahtarları:** [`eval/keys/`](eval/keys/) altında. Her kusur için yer, tarif, sınıf ve yazarın seçtiği başlıklar yazar.

**Kabul kümesi:** Bir kusur için tek bir doğru başlık yoktur. Bu yüzden her kusur için üç bağımsız oy toplandı: yazarın seçimi, bir Opus yargıcı ve bir Sonnet yargıcı. Yargıçlar yalnız diff'i, kusurun başlıksız tarifini ve içindekiler listesini gördü. En az iki oyda geçen başlıklar kabul kümesine girdi ([`eval/keys/accept.json`](eval/keys/accept.json)); bir kusur için ortalama 2,1 başlık.

### Yöntem

- Her diff iki kolda ikişer kez review edildi: `skill` (bu repodaki skill) ve `plain` (sade review istemi). Toplam 32 koşu yapıldı.
- İki kol aynı modeli (Claude Opus), aynı araç ayarlarını ve aynı girdiyi (yalnız diff, repo bağlamı yok) kullandı. Aralarındaki tek fark istemdi ([`scripts/run-review.sh`](scripts/run-review.sh)). `Bash` aracı kapatılmamıştı. Koşu kayıtlarına göre yalnız skill kolu, skill dosyalarını okumak için kullandı.
- **Yalıtım:** Koşularda kullanıcı ve proje ayarları, hook'lar, plugin'ler, MCP sunucuları ve `Skill` aracı kapalıydı. Bu sayede `plain` kolu kurulu skill'i kullanamadı.
- **Anahtar erişimi:** Cevap anahtarlarına okuma izni yasaklandı. Koşu kayıtlarındaki bütün dosya yolları ve komutlar tarandı: hepsi `skill/` ya da `eval/inputs/` altındaydı. Hiçbir koşu anahtarlara, çalışma kopyalarına ya da kaynak projelere erişmedi.
- **Bulma ölçüsü:** Bir LLM yargıcı ([`scripts/judge.py`](scripts/judge.py)) her kusur için raporda aynı kod parçasında aynı kusuru anlatan bir bulgu aradı. Eşleşen her bulgunun alıntısını da kaydetti ([`eval/judgments/`](eval/judgments/)); bir örneklem elle kontrol edildi.
- **Başlık ölçüsü:** Doğru başlık, yargıç tarafından değil script tarafından belirlendi. [`scripts/score.py`](scripts/score.py) eşleşen bulgunun `İlke` satırındaki alt başlığı okudu ve kabul kümesinde olup olmadığına baktı.

### Sonuçlar

| Koşu | Kol | Bulunan bug | Bulunan quality | Bulunan toplam | Doğru başlık | Bulgu (kusurlu 6 diff) | Bulgu (temiz 2 diff) |
|---|---|---|---|---|---|---|---|
| r1 | skill | 10/10 | 12/14 | 22/24 | 18/22 | 51 | 6 |
| r1 | plain | 10/10 | 12/14 | 22/24 | – | 81 | 24 |
| r2 | skill | 10/10 | 13/14 | 23/24 | 16/23 | 49 | 4 |
| r2 | plain | 10/10 | 12/14 | 22/24 | – | 82 | 25 |

Kusur bazında tablo [`eval/results.md`](eval/results.md) dosyasında. Ortalama maliyet bir skill koşusu için 1,72 $, bir plain koşusu için 0,22 $ (Claude Code'un bildirdiği API fiyatıyla). Skill koşusunun maliyetine, alt ajanlar bittikten sonraki fazladan turlar da dahil.

### Yorum

- **Bulmada fark yok.** İki kol da davranış hatalarının hepsini her koşuda buldu. Kaçanlar şunlar:
  - **S6-2:** CSV alanlarına adı olmayan sayısal indekslerle (`parts[3]`) erişilmesi. Hiçbir koşu bunu ayrı bir bulgu olarak yazmadı. Skill bir koşuda başka bir bulgunun içinde değindi.
  - **S5-4:** Üçü `bool` olan sekiz parametreli metot. Skill iki koşuda da yakaladı. Plain ikisinde de kaçırdı; bir koşuda yalnız başka bir bulgunun önerisinde boolean'lar yerine enum önerdi.
  - **S2-3:** Kullanıldığı yerden uzakta bildirilen değişkenler. Skill bir koşuda kaçırdı.

  Opus bu set üzerinde sade istemle de neredeyse tavana ulaşıyor. Skill'in bulma avantajını göstermek için daha ince kusurlar içeren bir set gerekir.
- **Gürültüde belirgin fark var.**
  - **Kusurlu diff'lerde:** Skill aynı kusurları yaklaşık %40 daha az bulguyla bildirdi.
  - **Temiz diff'lerde:** Skill 4 raporda toplam 10 bulgu yazdı, plain 49. Skill'in bulgularının çoğu iki kolun da yazdığı gerçek tasarım notlarıydı: raporun 200 satırda sessizce kesilmesi, koleksiyonun tamamının belleğe çekilmesi. Bu yüzden "temiz" diff'ler tamamen kusursuz değil.
  - **Plain'in fazladan bulguları:** Plain'in 49 bulgusundan 17'si "test yok", "varsayım", "doğrulanamadı", Swagger/ProblemDetails gibi küçük notlardı. Skill'in kuralları tam da bunları süzüyor.
- **Başlık eşleşmesi %76 (34/45).** Kabul kümesinin dışında kalan 11 başlığın çoğu yakın bir başlık:
  - Hiç başarısız olamayan test için Developer Testing › Typical Errors (iki koşu).
  - Beklenmeyen `Task` için High-Quality Routines › Special Considerations in the Use of Functions (iki koşu).
  - Elle yazılmış seçme sıralaması için Controlling Loops › Selecting the Kind of Loop (iki koşu). Kabul edilen başlık Code-Tuning Strategies › Introduction to Code Tuning idi.

  Bir koşuda null kontrolü eksikliği hiçbir başlığa bağlanmadan doğruluk bulgusu olarak yazıldı.

### Sınırlar

- **Set küçük ve koşu sayısı az:** 24 kusur, kol başına 2 koşu var. İki üç kusurluk fark gürültü içinde kalır.
- **Kusurlar yapay:** Kusurları bir LLM ajanı yerleştirdi ve diff başına 4 kusur var. Gerçek PR'lardaki hatalar daha seyrek ve daha incedir.
- **Yargıç kör değil:** Raporun biçimi hangi kola ait olduğunu belli ediyor. Bulma kararları bu yüzden kayıtlı alıntılarla birlikte tutuldu.
- **Tek model:** Ölçüm yalnız Claude Opus ile yapıldı. Codex'te ölçülmedi.
- **Toplam bulgu sayısı:** Yalnız gürültünün bir göstergesi. Plain'in fazladan bulgularının bir kısmı geçerli gözlemlerdir.

### Tekrar üretme

[Claude Code](https://docs.claude.com/en/docs/claude-code) ve `python3` gerekir. Bütün komutlar repo kökünden çalıştırılır.

```bash
# bir diff'i bir kolda koş (çıktı: eval/runs/<etiket>/<diff>-<kol>.md)
scripts/run-review.sh skill S3 r3
scripts/run-review.sh plain S3 r3

# raporları cevap anahtarıyla eşleştir, sonra tabloyu üret
python3 -I scripts/judge.py r3
python3 -I scripts/score.py r3
```

Kabul kümesini yeniden üretmek için `python3 -I scripts/accept-set.py` (önce `eval/keys/accept.json`'u silin). Diff'leri yeniden üretmek ya da derlemek için kaynak projeleri `scripts/fetch-sources.sh` indirir. Bu repodaki koşu raporları `eval/runs/r1` ve `eval/runs/r2` altındadır. Ham koşu kayıtları (`.jsonl`) yerel yol ve oturum bilgisi içerdiği için repoya konmadı.

## Klasör yapısı

```
skill/                    skill'in kendisi (~/.claude/skills altına kopyalanan klasör)
  SKILL.md                orkestratör süreci ve bulgu eşiği kuralları
  routing.md              değişiklik sinyali → bölüm tablosu
  agent-brief.md          alt ajanlara verilen talimatlar
  report-template.md      rapor biçimi
  chapters/               bölüm başına bir dosya: neye bakılır, C# sinyalleri, komşu başlıklardan ayrım
scripts/
  run-review.sh           bir diff'i skill ya da plain kolda koşar
  extract-report.py       koşu kaydından raporu çıkarır
  extract-agent-raw.py    koşu kaydından alt ajanların ham yanıtlarını çıkarır
  judge.py                raporu cevap anahtarıyla eşleştirir (LLM yargıç)
  accept-set.py           kusur başına kabul edilen başlıkları üç oyla belirler
  score.py                sonuç tablosunu üretir
  fetch-sources.sh        kaynak projeleri manifest'teki commit'lerde indirir
eval/
  inputs/                 8 diff
  keys/                   cevap anahtarları, manifest, kabul kümesi
  headings.txt            kitabın içindekiler listesi (bölüm ve alt başlık adları)
  runs/r1, runs/r2        koşu raporları
  judgments/              yargıç çıktıları
  results.md              sonuç tabloları
```

## Yazar ve lisans

Skill'i ve ölçüm düzeneğini [Cansu Ökemen](https://github.com/cansuokemen) yazdı. Repo [MIT lisansı](LICENSE) ile yayınlanıyor.

## Telif

Skill dosyalarına kitaptan cümle, alıntı ya da checklist kopyası girmedi. İlkeler kendi cümlelerimizle yazıldı. Yalnız bölüm ve alt başlık adları (içindekiler) referans olarak kullanıldı. *Code Complete 2* Steve McConnell'e ve Microsoft Press'e aittir. Bu proje onlarla bağlantılı değildir.
