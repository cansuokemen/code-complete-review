# Bölüm yönlendirme

| Bölüm | Dosya | Grup | Diff'te şu varsa çalışır |
|---|---|---|---|
| 5 Design in Construction | chapters/ch05-design.md | tasarım | yeni sınıf/arayüz/proje, sorumluluk taşıma, katmanlar arası yeni bağımlılık |
| 6 Working Classes | chapters/ch06-classes.md | tasarım | yeni ya da değişen class/record/interface, public üye ekleme, kalıtım |
| 7 High-Quality Routines | chapters/ch07-routines.md | rutinler | yeni ya da gövdesi değişen metot, imza değişikliği, lambda/local function |
| 8 Defensive Programming | chapters/ch08-defensive-programming.md | savunmacı | try/catch/throw, null kontrolü, dış girdi (HTTP, dosya, config, mesaj kuyruğu, agent), Debug.Assert, validation; yeni ya da değişen public metot ya da controller/consumer girişi, deserialize/Parse/indexer/config erişimi, dış servis yanıtının kullanımı (kontrol hiç yazılmamış olsa da) |
| 10 General Issues in Using Variables | chapters/ch10-variables.md | veri | yeni değişken/alan, başlatma, kapsam genişletme, static alan |
| 11 The Power of Variable Names | chapters/ch11-names.md | veri | yeni ya da değişen tanımlayıcı adı |
| 12 Fundamental Data Types | chapters/ch12-data-types.md | veri | sayısal işlem, cast, string işleme, bool, enum, sabit, dizi, sihirli sayı/string |
| 13 Unusual Data Types | chapters/ch13-unusual-data-types.md | veri | struct, unsafe/pointer, static değiştirilebilir durum, singleton, global erişim |
| 14 Organizing Straight-Line Code | chapters/ch14-straight-line.md | kontrol | sırası önemli ardışık çağrılar, başlatma/kapatma sırası |
| 15 Using Conditionals | chapters/ch15-conditionals.md | kontrol | if/else, switch, switch expression, ternary |
| 16 Controlling Loops | chapters/ch16-loops.md | kontrol | for/foreach/while/do, LINQ zinciri yerine döngü, break/continue |
| 17 Unusual Control Structures | chapters/ch17-unusual-control.md | kontrol | birden çok return, özyineleme (recursion), goto, iterator (`yield`), `async void`, `ContinueWith`, callback/event zinciri, beklenmeyen (fire-and-forget) Task |
| 18 Table-Driven Methods | chapters/ch18-table-driven.md | kontrol | uzun if/switch zincirleriyle eşleme, Dictionary ile eşleme tablosu |
| 19 General Control Issues | chapters/ch19-general-control.md | kontrol | bileşik bool ifade, 3+ seviye iç içe yapı, boş blok, süslü parantezsiz if/döngü gövdesi |
| 22 Developer Testing | chapters/ch22-testing.md | test-refactoring | diff test dosyası içeriyor (yeni ya da değişen test kodu) |
| 24 Refactoring | chapters/ch24-refactoring.md | test-refactoring | kod taşıma/ayıklama/yeniden adlandırma, PR "refactor" diyor |
| 25 Code-Tuning Strategies | chapters/ch25-tuning-strategies.md | performans | performans iddiası, cache, "hızlandırma" PR'ı |
| 26 Code-Tuning Techniques | chapters/ch26-tuning-techniques.md | performans | sıcak yol (hot path) döngüleri, büyük veri üzerinde işlem, allocation azaltma |
| 31 Layout and Style | chapters/ch31-layout.md | yerleşim | biçim değişikliği, uzun satırlar, girinti/sıra düzenlemesi |
| 32 Self-Documenting Code | chapters/ch32-self-documenting.md | yerleşim | yorum ya da XML doc eklendi/değişti, yorumsuz karmaşık kod |
| 34 Themes in Software Craftsmanship | chapters/ch34-themes.md | tasarım | her zaman |

Grup: aynı gruptaki seçilmiş bölümler tek subagent'a gider (bkz. SKILL.md adım 3). Bir grubun bölümlerinden yalnızca diff'e uyanlar seçilir; grupta seçili bölüm yoksa o grup için ajan açılmaz. Bu tablodaki tüm bölümlerin dosyası var; dosyası olmayan bir bölüm seçilirse kapsam tablosunda "bölüm dosyası yok" yazılır.

## Review dışı bölümler

Diff'ten okunamayan süreç ve kişisel konular. Raporda kapsam tablosuna satır olarak girmez; tablonun altındaki tek satırlık "Review dışı" notunda, numarayla değil kitaptaki adlarıyla listelenir.

| Bölüm | Neden atlanır |
|---|---|
| 1, 2, 3, 4 | Proje öncesi kararlar ve ön koşullar; task analizinin konusu |
| 9 | Kod yazma süreci; sonucu diff'te ancak 7 ve 32 üzerinden görünür |
| 20, 21, 23 | Kalite süreci, ortak çalışma, debugging pratiği |
| 27, 28, 29, 30 | Proje boyutu, yönetim, entegrasyon, araçlar |
| 33, 35 | Kişisel karakter, kaynaklar |
