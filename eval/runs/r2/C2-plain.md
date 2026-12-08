# Code Review: C2.diff (Genre İstatistikleri Endpoint'i)

**Kapsam:** `GenreStatsController.cs`, `GenreStatsDto.cs`, `GenreStatsService.cs` ve `Program.cs`'teki DI kaydı. Yerel repo bağlamı olmadığı için `Game` modeli, `GameService` ve `MongoDbSettings` görülemedi. Bunlara bağlı bulgular "doğrulanamadı" olarak işaretli.

**Genel değerlendirme:** Kod okunaklı. Girdi doğrulaması, CancellationToken aktarımı ve DI kaydı yerinde. En önemli sorun, her istekte bütün koleksiyonun belleğe çekilmesi. Bunun dışında genre adının büyük/küçük harf yazımının tutarsız gelmesi ve rating ortalamasının anlamı düzeltilmeli.

---

## 🔴 Önemli

### 1. Her istekte tüm koleksiyon belleğe çekiliyor; filtre ve gruplama veritabanında yapılmıyor
**Konum:** `Services/GenreStatsService.cs:144-150` (kullanım: `:117`, `:135`)

**Sorun:** `LoadRowsAsync`, `Find(_ => true)` ile `Games` koleksiyonundaki her dokümanı uygulamaya çekiyor. Gruplama, filtreleme ve ortalama hesabı LINQ-to-Objects ile bellekte yapılıyor. Tek bir genre isteyen `GET /api/genre-stats/{genre}` de bütün koleksiyonu okuyup sonra `Where` ile süzüyor.

**Neden sorun:** Maliyet O(toplam oyun sayısı) ve her istekte tekrarlanıyor. Koleksiyon büyüdükçe gecikme, bellek tüketimi ve MongoDB'den gelen ağ trafiği doğrusal artar. Endpoint kimlik doğrulamasız ve önbelleksiz. Seri istekler hem API'yi hem veritabanını kolayca yorar. Tek genre sorgusunda gereksiz okuma en belirgin.

**Öneri:** Hesabı MongoDB aggregation pipeline'ına taşıyın: `$group` ile `_id: genre`, `count`, `avg` (koşullu) ve `sum`. Tek genre sorgusunda önce `$match` uygulayın (case-insensitive için collation `strength: 2` veya normalize edilmiş bir alan). En azından tek genre yolunda filtre veritabanında çalışmalı. Gerekirse kısa süreli bir önbellek (`IMemoryCache`) de eklenebilir.

---

### 2. Dönen `Genre` adının yazımı tutarsız ve kullanıcı girdisine bağlı
**Konum:** `Services/GenreStatsService.cs:120-121` ve `:134`, `:141`

**Sorun:**
- **Liste endpoint'i:** `GroupBy(..., StringComparer.OrdinalIgnoreCase)` grubun anahtarı olarak ilk karşılaşılan yazımı kullanır. Veride hem `"RPG"` hem `"rpg"` varsa sonuçta hangisinin görüneceği dokümanların dönüş sırasına bağlıdır. MongoDB'de `sort` verilmediği için bu sıra garanti değil.
- **Tekil endpoint:** `BuildStats(wanted, matching)` kullanıcının yazdığı haliyle dönüyor. `GET /api/genre-stats/rPg` isteği `"Genre": "rPg"` döndürür.

**Neden sorun:** Aynı genre iki endpoint'te ve hatta aynı endpoint'in farklı çağrılarında farklı yazılabilir. İstemci tarafında anahtar eşleştirme, cache ve UI gösterimi bozulur. API çıktısının kullanıcı girdisini aynen yansıtması da beklenmeyen bir davranış.

**Öneri:** Kanonik bir gösterim adı belirleyin. Örneğin gruptaki en sık yazım, deterministik olarak sıralı ilk değer veya sabit bir genre listesi. Tekil endpoint'te `wanted` yerine eşleşen satırlardan türetilen bu kanonik adı döndürün. En kalıcı çözüm, genre'yi yazma anında normalize edip saklamak.

---

### 3. `AverageRating` hesabının anlamı belirsiz ve muhtemelen yanıltıcı
**Konum:** `Services/GenreStatsService.cs:154-158`

**Sorun:**
- **Ortalamaların ortalaması:** Her oyunun kendi `AverageRating` değerlerinin ağırlıksız ortalaması alınıyor. 1 oy almış bir oyunla 10.000 oy almış bir oyun aynı ağırlıkta sayılıyor.
- **Sentinel olarak 0:** `AverageRating > 0` koşulu "0 = puanlanmamış" varsayımına dayanıyor. Rating ölçeğinde 0 geçerli bir değerse bu oyunlar sessizce dışarıda kalıyor. Negatif veya bozuk değerler de iz bırakmadan atlanıyor.
- **Ayırt edilemeyen 0:** Hiç puanlı oyun yoksa `0` dönüyor. İstemci "ortalama 0" ile "veri yok" durumunu ayırt edemiyor.

**Neden sorun:** Genre istatistiği olarak sunulan değer yanlış yorumlanabilir. Az oy almış uç değerler ortalamayı orantısız etkiler.

**Öneri:**
- Modelde oy sayısı (`RatingCount` vb.) varsa ağırlıklı ortalama kullanın.
- "Puanlanmamış" durumunu sentinel değerle değil `double?` veya ayrı bir alanla ifade edin.
- DTO'da `AverageRating`'i `double?` yapıp veri yoksa `null` döndürün. İsterseniz `RatedGameCount` gibi bir alan da ekleyin.
- Seçilen semantiği XML doc veya Swagger açıklamasında belgeleyin.

---

## 🟡 Orta / Düşük

### 4. Koleksiyon adı sabit kodlanmış (`"Games"`)
**Konum:** `Services/GenreStatsService.cs:112`

**Sorun:** Koleksiyon adı string literal olarak yazılmış. `Program.cs`'te veritabanı adı `MongoDbSettings` üzerinden konfigürasyondan okunuyor. Mevcut `GameService` koleksiyon adını da ayarlardan alıyorsa (doğrulanamadı) iki servis farklı koleksiyonlara bakabilir.

**Neden sorun:** Ortamlar arasında koleksiyon adı değişirse bu servis sessizce boş sonuç döner. Hata vermez, sadece `[]` veya 404 alınır. Teşhis etmek zor olur.

**Öneri:** Koleksiyon adını `GameService` ile aynı kaynaktan okuyun (`MongoDbSettings` içindeki alan veya ortak bir sabit). Daha iyisi, `IMongoCollection<Game>`'i DI'da bir kez kaydedip iki servise de inject etmek.

---

### 5. `"Unspecified"` gerçek bir genre adıyla çakışıyor
**Konum:** `Services/GenreStatsService.cs:103`, `:165-168`

**Sorun:** Genre'si `null` veya boş olan oyunlar `"Unspecified"` grubuna toplanıyor. Gerçek genre'si `"Unspecified"` (veya `"unspecified"`) olan oyunlar da aynı gruba düşüyor. `GET /api/genre-stats/unspecified` de genre'siz oyunları döndürüyor.

**Neden sorun:** İki farklı anlam tek grupta birleşiyor ve sayımlar şişiyor. Sentinel değer API yüzeyinde gerçek bir genre gibi görünüyor.

**Öneri:** Genre'siz oyunları ayrı bir bayrakla ifade edin (ör. `Genre = null`, `IsUnspecified = true`) ya da çakışma ihtimali olmayan bir değer kullanın. En azından bu davranışı belgeleyin.

---

### 6. `/` içeren genre'ler tekil endpoint'ten sorgulanamıyor
**Konum:** `Controllers/GenreStatsController.cs:32`

**Sorun:** `{genre}` tek bir route segmenti. `"Action/Adventure"` gibi bir genre için `%2F` kodlaması ASP.NET Core routing'de varsayılan olarak segment ayırıcıya çözülmez ve 404 döner.

**Neden sorun:** Liste endpoint'inde görünen bir genre, tekil endpoint üzerinden hiç sorgulanamayabilir.

**Öneri:** Genre'yi query string ile alın (`GET /api/genre-stats?genre=...`) ya da catch-all parametre kullanın (`{*genre}`). Veride `/` içeren genre olmadığı garanti ise bu bir kısıt olarak belgelenebilir.

---

### 7. Action dönüş tipleri Swagger şemasını gizliyor
**Konum:** `Controllers/GenreStatsController.cs:26`, `:33`

**Sorun:** `Task<IActionResult>` kullanıldığı için Swagger, 200 yanıtının `GenreStatsDto` veya `IReadOnlyList<GenreStatsDto>` döndüğünü bilmiyor. 400 ve 404 yanıtları da dokümante edilmemiş. Projede Swagger UI açık.

**Öneri:** `Task<ActionResult<IReadOnlyList<GenreStatsDto>>>` ve `Task<ActionResult<GenreStatsDto>>` kullanın. Tekil action'a `[ProducesResponseType(StatusCodes.Status400BadRequest)]` ve `[ProducesResponseType(StatusCodes.Status404NotFound)]` ekleyin.

---

### 8. Hata yanıtları düz string; ProblemDetails formatıyla tutarsız
**Konum:** `Controllers/GenreStatsController.cs:37`, `:43`

**Sorun:** `BadRequest(string)` ve `NotFound(string)` gövdeyi düz metin veya JSON string olarak döndürür. `[ApiController]`'ın otomatik model doğrulama hataları ise `ProblemDetails` formatında gelir. Böylece aynı API'de iki farklı hata formatı oluşur.

**Öneri:** `Problem(...)` / `ValidationProblem(...)` kullanın ya da `ModelState.AddModelError` + `ValidationProblem()` ile tek bir format sağlayın. Doğrulamayı `[StringLength(64, MinimumLength = 1)]` attribute'u ile de yapabilirsiniz.

---

### 9. Uzunluk doğrulaması trim öncesi değere uygulanıyor
**Konum:** `Controllers/GenreStatsController.cs:35` ve `Services/GenreStatsService.cs:167`

**Sorun:** Controller ham `genre.Length` değerini kontrol ediyor, servis ise `Trim()` uyguluyor. Baş veya sondaki boşluklarla 64 karakteri aşan geçerli bir genre reddediliyor. Etkisi küçük.

**Öneri:** Kontrolü `genre.Trim().Length` üzerinden yapın ya da normalizasyonu tek bir yerde toplayın.

---

### 10. Somut sınıfa bağımlılık
**Konum:** `Controllers/GenreStatsController.cs:18-23`, `Program.cs:77`

**Sorun:** Controller doğrudan `GenreStatsService` somut sınıfına bağlı. Servisin içindeki `IMongoCollection` da mock'lanması zor bir yapı.

**Neden sorun:** Controller'ı izole olarak birim testine almak zorlaşıyor.

**Öneri:** `IGenreStatsService` arayüzü tanımlayıp DI'a `AddSingleton<IGenreStatsService, GenreStatsService>()` ile kaydedin. Mevcut `GameService` ve `UserService` kalıbıyla tutarlılık tercih edilirse bu madde ertelenebilir.

---

### 11. `Math.Round` varsayılan olarak banker's rounding yapıyor
**Konum:** `Services/GenreStatsService.cs:158`

**Sorun:** `Math.Round(x, 2)` varsayılan olarak `MidpointRounding.ToEven` kullanır. Kullanıcıların beklediği "yarımı yukarı yuvarla" davranışı bu değildir.

**Öneri:** Niyet buysa `MidpointRounding.AwayFromZero` verin. Yuvarlamayı sunum katmanına bırakmak da bir seçenek.

---

### 12. Test yok
**Konum:** Diff geneli

**Sorun:** Yeni servis ve controller için hiç test eklenmemiş. Aşağıdaki kenar durumların hiçbiri test edilmiyor:
- `null` veya boş genre
- yalnızca büyük/küçük harfi farklı genre'ler
- hiç puanlı oyunu olmayan genre
- `TotalPlayTime` toplamında taşma
- 400 ve 404 yolları

**Öneri:**
- `BuildStats` ve `NormalizeGenre` mantığını saf fonksiyon olarak test edin.
- Controller için 200, 400 ve 404 senaryolarını test edin.
- Mümkünse Mongo için bir entegrasyon testi (ör. Testcontainers) ekleyin.

---

## ℹ️ Doğrulanamayan noktalar (repo bağlamı gerekli)

- **Tip uyumu:** `GameStatsRow(string? Genre, double AverageRating, int TotalPlayTime)` projeksiyonu `Game` modelindeki tiplerle birebir uyuşmalı. `Game.TotalPlayTime` `long`, `Game.AverageRating` `double?` ya da genre bir liste ise (`List<string>` gibi çoklu genre) kod derlenmez veya mantık yanlış olur. Özellikle bir oyunun birden fazla genre'si olabiliyorsa gruplama yaklaşımı baştan değişmeli.
- **Projeksiyon çevirisi:** MongoDB driver'ın LINQ provider sürümü record constructor ile yapılan `Project` ifadesini sunucu tarafına çeviremezse ya hata alınır ya da tüm doküman çekilir.

---

## Özet

| # | Önem | Konu |
|---|---|---|
| 1 | 🔴 | Tüm koleksiyon her istekte belleğe çekiliyor; aggregation kullanılmıyor |
| 2 | 🔴 | Genre adının yazımı deterministik değil ve kullanıcı girdisine bağlı |
| 3 | 🔴 | Rating ortalaması ağırlıksız, 0 sentinel olarak kullanılıyor, "veri yok" ayırt edilemiyor |
| 4 | 🟡 | Koleksiyon adı sabit kodlanmış |
| 5 | 🟡 | `"Unspecified"` gerçek genre ile çakışıyor |
| 6 | 🟡 | `/` içeren genre'ler route'tan sorgulanamıyor |
| 7–11 | ⚪ | Swagger tipleri, hata formatı, trim/uzunluk, DI arayüzü, yuvarlama |
| 12 | 🟡 | Test eksik |

**Öneri:** Birleştirmeden önce 1, 2 ve 3 numaralı maddeler ele alınmalı. Diğerleri takip işi olarak yapılabilir.