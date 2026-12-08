# Code Complete review: S6.diff

## Özet
- Bulgu sayısı: Kritik 1, Önemli 3, Öneri 0, Soru 0
- En önemli 3 bulgu:
  1. `InsertManyAsync` await edilmiyor. Yazma hatası kayboluyor ve kayıtlar yazılmadan "başarılı" yanıtı dönüyor.
  2. Parantezsiz `if` altındaki `name = name.Trim();` girintisi yüzünden koşulun içindeymiş gibi okunuyor.
  3. Veritabanındaki mevcut adlarla tekrar kontrolü yorum satırına alınmış. Aynı import tekrarlanınca kayıtlar çoğalıyor.

## Bulgular

### [Kritik] `InsertManyAsync` await edilmiyor, kayıtlar yazılmadan başarı dönüyor
- **Yer:** `Services/GameService.cs:245`
- **İlke:** `High-Quality Routines › Special Considerations in the Use of Functions`
- **Ayrıca:** `Defensive Programming › Error-Handling Techniques`
- **Gördüğüm:** `_games.InsertManyAsync(accepted);` satırında dönen `Task` ne await ediliyor ne de bir yere atanıyor. Hemen ardından `return new GameImportResult(accepted.Count, errors);` çalışıyor (satır 248).
- **Neden sorun:** Bağlantı kopması, duplicate key ya da başka bir yazma hatası kimsenin izlemediği bir Task içinde kalıyor. İstemci yine `200 OK` ve `Imported = N` alıyor, oysa hiçbir kayıt yazılmamış olabilir. Hata, yanlış bir başarı verisine dönüşüyor. Ayrıca yanıt yazma bitmeden dönüyor. Hemen ardından gelen bir `GET api/games` isteği yeni kayıtları görmeyebilir. Metotta başka `await` olmadığı için derleyici zaten CS1998/CS4014 uyarısı veriyor olmalı.
- **Öneri:** `await _games.InsertManyAsync(accepted);` yaz. Yazma hatasının istemciye nasıl döneceğine karar ver: exception yukarı çıkıp 500 dönsün ya da hata `Errors` listesine eklensin.

### [Önemli] Parantezsiz `if` altında girintiyle yanıltan satır
- **Yer:** `Services/GameService.cs:221-223`
- **İlke:** `General Control Issues › Compound Statements (Blocks)`
- **Gördüğüm:** `if (string.IsNullOrWhiteSpace(genre))` parantezsiz yazılmış ve altında iki satır girintili. Yalnızca `genre = DefaultGenre;` koşula bağlı. `name = name.Trim();` her satırda çalışıyor ama `if` gövdesinin parçasıymış gibi girintilenmiş.
- **Neden sorun:** Kodu okuyan kişi, adın yalnızca genre boşken kırpıldığını sanır. Biri bu bloğu süslü parantezle "düzeltirse", genre dolu satırlarda ad kırpılmaz. O zaman `"Halo "` ile `"Halo"` farklı ad sayılır, `seenNames` tekrarı yakalamaz ve aynı oyun iki kez eklenir.
- **Öneri:** `if` gövdesini süslü parantezle yaz. Daha iyisi, adı okurken kırp: `string name = parts[0].Trim();`. Böylece 223. satıra gerek kalmaz.

### [Önemli] Mevcut kayıtlarla tekrar kontrolü yorum satırına alınıp bırakılmış
- **Yer:** `Services/GameService.cs:240-241`
- **İlke:** `Self-Documenting Code › Keys to Effective Comments`
- **Gördüğüm:** Veritabanında zaten var olan adları eleyecek iki satır (`existing` sorgusu ve `RemoveAll`) yorum olarak duruyor. Tekrar kontrolü yalnızca aynı istekteki satırlar arasında yapılıyor (`seenNames`). Hata mesajı ise genel bir "duplicate game name" kuralı varmış gibi okunuyor.
- **Neden sorun:** Aynı 10 satırlık liste ikinci kez gönderilirse 10 kayıt daha eklenir ve `Errors` boş döner. Yorum satırları okura kontrolün var olduğu izlenimini veriyor, ama kontrol çalışmıyor. Yorumdaki sürüm açılsa bile iki eksiği var:
  - Karşılaştırma büyük/küçük harfe duyarlı (`e.Name == g.Name`), `seenNames` ise duyarsız.
  - Elenen satırlar `errors` listesine yazılmıyor.
- **Öneri:** Yorum satırlarını sil. Kural isteniyorsa gerçek kod olarak yaz: mevcut adları `await` ile ve aynı harf duyarlılığıyla sorgula (ya da `Name` üzerinde unique index kur), çakışan satırları satır numarasıyla `errors` listesine ekle. Kural istenmiyorsa hata mesajını "duplicate within this request" diye daralt.

### [Önemli] Fazla alan içeren satır sessizce kesiliyor ya da alanlar kayıyor
- **Yer:** `Services/GameService.cs:212`, `Services/GameService.cs:236`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** HTTP'den gelen satır tırnak ya da kaçış desteği olmadan `line.Split(',')` ile bölünüyor. Yalnızca en az iki alan olup olmadığı kontrol ediliyor. `parts[3]` sonrasındaki parçalar atılıyor.
- **Neden sorun:** İki örnek:
  - `Celeste,Platformer,img.png,Zor, ama adil` satırında açıklama `"Zor"` olarak kaydedilir, `" ama adil"` kısmı kaybolur.
  - Adında virgül olan `Hades, Lord of the Dead,Action` satırında ad `"Hades"`, genre `"Lord of the Dead"` olarak kaydedilir.

  İki durumda da `Errors` boş döner ve veri sessizce bozulur.
- **Öneri:** `parts.Length > 4` olan satırı satır numarasıyla `errors` listesine yaz. Açıklamada virgüle izin verilecekse `line.Split(',', 4)` kullan. Adda virgül desteklenecekse tırnaklı alanları tanıyan bir CSV ayrıştırıcısına geç.

## İlkeye bağlanmayan doğruluk bulguları
Yok

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 1 |
| Defensive Programming | çalıştı | 1 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 0 |
| Unusual Data Types | atlandı: struct, static değiştirilebilir durum ya da global erişim yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı ya da başlatma/kapatma sırası yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | çalıştı | 0 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: uzun if/switch eşlemesi ya da eşleme tablosu yok | - |
| General Control Issues | çalıştı | 1 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: kod taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası ya da cache yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol ya da büyük veri işlemi yok (girdi 500 satırla sınırlı) | - |
| Layout and Style | çalıştı | 0 |
| Self-Documenting Code | çalıştı | 1 |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction; Metaphors for a Richer Understanding of Software Development; Measure Twice, Cut Once: Upstream Prerequisites; Key Construction Decisions; The Pseudocode Programming Process; The Software-Quality Landscape; Collaborative Construction; Debugging; How Program Size Affects Construction; Managing Construction; Integration; Programming Tools; Personal Character; Where to Find More Information.