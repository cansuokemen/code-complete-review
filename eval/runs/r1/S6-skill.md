Ajanların hepsi döndü, bulguları birleştirip raporu yazıyorum.

# Code Complete review: S6.diff (oyun içe aktarma uç noktası)

## Özet
- Bulgu sayısı: Kritik 1, Önemli 3, Öneri 1, Soru 1
- En önemli 3 bulgu:
  1. `InsertManyAsync` await edilmiyor. Yazma hatası kayboluyor ve istemciye yine de "N oyun eklendi" dönüyor (`Services/GameService.cs:245`).
  2. Veritabanındaki tekrar kontrolü yorum satırına alınmış. Aynı dosya iki kez yüklenirse oyunlar mükerrer eklenir ve hata listesi boş döner (`Services/GameService.cs:240-241`).
  3. `Split(',')` virgüllü açıklamayı sessizce kesiyor, fazla alanlar hata vermeden atılıyor (`Services/GameService.cs:212`).

## Bulgular

### [Kritik] `InsertManyAsync` beklenmiyor: yazma hatası yutuluyor, sonuç başarı bildiriyor
- **Yer:** `Services/GameService.cs:245`
- **İlke:** `High-Quality Routines › Special Considerations in the Use of Functions`
- **Ayrıca:** `Defensive Programming › Error-Handling Techniques`
- **Gördüğüm:** `_games.InsertManyAsync(accepted);` satırında `await` yok ve dönen `Task` atılıyor. Hemen ardından `return new GameImportResult(accepted.Count, errors);` geliyor (satır 248).
- **Neden sorun:** Bağlantı kopsa, yazma reddedilse ya da unique index çakışması olsa bile endpoint `200 OK` ve `Imported = N` döner. Exception hiçbir yerde gözlenmez. Yazma, yanıt gittikten sonra da sürebilir. Bu yüzden hemen ardından yapılan bir `GetAllGames` çağrısı eksik veri gösterebilir. Async metotta bu durum yalnızca CS4014 uyarısı üretir, derleme hatası vermez.
- **Öneri:** `await _games.InsertManyAsync(accepted);` yaz. Kısmi başarı raporlanacaksa `MongoBulkWriteException`'ı yakalayıp `Errors`'a işle ve `Imported`'ı gerçekten yazılan sayıdan hesapla.

### [Önemli] Parantezsiz `if` altında girinti, `name.Trim()` satırını koşula bağlıymış gibi gösteriyor
- **Yer:** `Services/GameService.cs:221-223`
- **İlke:** `General Control Issues › Compound Statements (Blocks)`
- **Gördüğüm:** `if (string.IsNullOrWhiteSpace(genre))` satırında süslü parantez yok. Altındaki `genre = DefaultGenre;` ile `name = name.Trim();` aynı girintide duruyor. Koşula yalnızca ilk satır bağlı.
- **Neden sorun:** Okuyan, `Trim` satırının yalnızca tür boşken çalıştığını sanır. Oysa her satırda çalışır. Koşula eklenecek bir sonraki satır da sessizce koşulun dışında kalır.
- **Öneri:**
  ```csharp
  string name = parts[0].Trim();
  string genre = parts[1];
  if (string.IsNullOrWhiteSpace(genre))
  {
      genre = DefaultGenre;
  }
  ```

### [Önemli] Veritabanına karşı tekrar kontrolü kapatılıp yorum olarak bırakılmış
- **Yer:** `Services/GameService.cs:240-241` (ilgili mesaj: `:227`)
- **İlke:** `Defensive Programming › Debugging Aids`
- **Ayrıca:** `Self-Documenting Code › Keys to Effective Comments`
- **Gördüğüm:** Koleksiyonda zaten bulunan adları eleyen `_games.Find(...)` ve `accepted.RemoveAll(...)` satırları yorum satırına alınmış. Tekrar kontrolü yalnızca aynı istekteki satırlar arasında yapılıyor (`seenNames`). Hata mesajı ise genel olarak "missing or duplicate game name" diyor.
- **Neden sorun:** Aynı CSV iki kez gönderilirse ya da koleksiyonda zaten olan bir ad gelirse kayıt mükerrer eklenir ve `Errors` boş döner. Yorumdaki kod hem okuru hem çağıranı kontrolün yapıldığına inandırıyor. Yorum kaldırılsa da kod yetersiz kalır. `seenNames.Contains` büyük/küçük harf duyarsız karşılaştırıcıyı Mongo sorgusuna taşımaz. `e.Name == g.Name` ise büyük/küçük harfe duyarlıdır, yani "Zelda" ile "zelda" ayrı kayıt olarak geçer.
- **Öneri:** Kontrol gerekiyorsa gerçek kod olarak yaz: mevcut adları `$in` ve büyük/küçük harf duyarsız collation ile çek, eşleşenleri `Errors`'a "already exists" diye ekle ve `accepted`'dan çıkar. Daha sağlam yol `Name` üzerinde unique index'tir. Kontrol istenmiyorsa iki satırı sil ve mesajı "duplicate in this import" olarak daralt.

### [Önemli] `Split(',')` virgüllü alanları kesiyor, fazla alanlar sessizce atılıyor
- **Yer:** `Services/GameService.cs:212`, `:235-236`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** HTTP gövdesinden gelen satır, tırnak ya da kaçış desteği olmadan `line.Split(',')` ile bölünüyor. Yalnızca `parts[0..3]` kullanılıyor ve dördüncüden sonraki parçalar hata üretmeden atılıyor.
- **Neden sorun:** `Zelda,Adventure,img.png,A long, epic quest` satırında açıklama `A long` olarak kaydedilir ve `epic quest` kaybolur. Adda virgül varsa (`Hades, Remastered`) alanlar kayar: tür yerine adın parçası, görsel yerine tür yazılır. Satır reddedilmediği için `Errors` boş kalır ve veri kaybı görünmez.
- **Öneri:** Açıklamanın geri kalanını korumak için `line.Split(',', 4)` kullan. Ad ya da tür virgül içerebilecekse bir CSV ayrıştırıcıya geç. Beklenmeyen alan sayısını `Errors`'a hata olarak yaz.

### [Öneri] Ham satır ayrıştırma ile kalıcılık aynı routine'de
- **Yer:** `Services/GameService.cs:204-238`
- **İlke:** `High-Quality Routines › Design at the Routine Level`
- **Gördüğüm:** `ImportGamesAsync` aynı gövdede `Split`, trim, varsayılan tür, indeksle alan eşleme (`parts[0..3]`), tekrar kontrolü ve veritabanına yazmayı yapıyor.
- **Neden sorun:** Bu alt başlık, iş adımlarının arasına ham string ayrıştırma girdiğinde soyutlama düzeyinin karıştığını söylüyor. Burada alan sırası ve varsayılan kuralları, import akışının ortasına gömülü duruyor.
- **Öneri:** Döngü gövdesindeki ayrıştırmayı `bool TryParseLine(string line, int lineNumber, out Game game, out string error)` gibi private bir metoda çıkar. `ImportGamesAsync` yalnızca döngüyü, tekrar kontrolünü ve insert'i yürütsün.

### [Soru] Tür alanı yoksa hata, boşsa varsayılan: bilinçli mi?
- **Yer:** `Services/GameService.cs:213-216`, `:220-222`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `Zelda` satırı "expected at least a name and a genre" hatasıyla reddediliyor. `Zelda,` ya da `Zelda, ` satırı ise hatasız kabul ediliyor ve türü `"Uncategorized"` oluyor.
- **Neden sorun:** Tür aynı biçimde eksik ama iki girdi farklı davranıyor. Tür zorunluysa sonu virgüllü satırlar hata vermeden varsayılan türle yüklenir. İsteğe bağlıysa tek alanlı satırın reddi yanlıştır.
- **Öneri:** Kuralı seç. Tür zorunluysa boş tür için de hata ver. İsteğe bağlıysa `parts.Length < 2` durumunda da `DefaultGenre` ata.

## İlkeye bağlanmayan doğruluk bulguları
Yok

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 2 |
| Defensive Programming | çalıştı | 3 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 0 |
| Unusual Data Types | atlandı: struct, static durum ya da global erişim yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | çalıştı | 0 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: eşleme zinciri ya da tablo yok | - |
| General Control Issues | çalıştı | 1 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol ya da büyük veri işlemi yok (girdi en fazla 500 satır) | - |
| Layout and Style | çalıştı | 0 |
| Self-Documenting Code | çalıştı | 0 |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.