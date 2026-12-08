# Code Review: C2.diff (Genre istatistikleri endpoint'i)

**Kapsam:** `GenreStatsController.cs`, `GenreStatsDto.cs`, `GenreStatsService.cs` ve `Program.cs` içindeki DI kaydı. Yerel repo yoktu, yalnızca diff'e baktım. `Game` modelinin alanları ve mevcut `GameService` diff'te olmadığından bunlara dayanan yorumlar varsayım içeriyor; ilgili yerlerde belirttim.

Genel olarak kod okunaklı. Girdi doğrulama, iptal (cancellation) desteği ve null genre'lerin ele alınması düşünülmüş. Asıl sorun veri erişim yaklaşımında: her istekte koleksiyonun tamamı belleğe yükleniyor. Bunun dışında birkaç tutarlılık ve anlam sorunu var.

---

## Önemli

### 1. Her istekte tüm koleksiyon belleğe çekiliyor
**Dosya:** `Services/GenreStatsService.cs:144-150` (ayrıca `:115-125`, `:127-142`)

**Sorun:** `LoadRowsAsync`, `Find(_ => true)` ile `Games` koleksiyonundaki her dokümanı uygulamaya çekiyor. Gruplama, filtreleme ve ortalama hesabı LINQ-to-Objects ile bellekte yapılıyor.

**Neden sorun:**
- Bellek kullanımı, ağ trafiği ve gecikme oyun sayısıyla doğrusal büyüyor. Sayfalama, limit ya da önbellek yok.
- En kötü durum tek genre sorgusu (`GetGenreStatsAsync(string genre, ...)`). Tek bir genre için bile bütün koleksiyon okunup bellekte filtreleniyor. Veritabanı tarafında indeks kullanma imkânı tamamen kayboluyor.
- Endpoint kimlik doğrulamasız görünüyor. Bu durumda pahalı bir sorgu herkese açık. Sık çağrılırsa hem API sunucusunu hem MongoDB'yi zorlar.

**Öneri:** Hesabı MongoDB aggregation pipeline'a taşıyın: `$match` (tek genre için), `$group` ile `count`, `sum(TotalPlayTime)` ve `avg` (yalnız `AverageRating > 0` olanlar için koşullu `$avg` / `$cond`), ardından `$sort`. Büyük/küçük harf duyarsız eşleşme için genre alanını normalize edilmiş biçimde saklayın (örn. `GenreNormalized`, indeksli) ya da case-insensitive bir collation kullanın. Gerekirse sonucu kısa süreli `IMemoryCache` ile önbelleğe alın.

### 2. Gruplanan genre adının yazımı belirsiz (nondeterministik)
**Dosya:** `Services/GenreStatsService.cs:120`

**Sorun:** `GroupBy(..., StringComparer.OrdinalIgnoreCase)` grubun `Key` değeri olarak o gruba ait ilk elemanın yazımını alır. `Find` sıralamasız çağrıldığı için ilk dokümanın sırası garanti değil. Veritabanında hem `"Action"` hem `"action"` varsa yanıtta hangisinin döneceği çalıştırmadan çalıştırmaya değişebilir.

**Neden sorun:** API yanıtı kararsız olur. İstemci tarafında önbellek ve karşılaştırma bozulabilir, testler zaman zaman başarısız olabilir (flaky). `ThenBy(stats => stats.Genre)` sıralaması da bu yüzden etkilenir.

**Öneri:** Kanonik bir görünen ad belirleyin. Örneğin gruptaki en sık yazımı seçin, ya da veritabanında kanonik bir genre alanı tutun. En azından `Find` sorgusuna sabit bir `Sort` ekleyin.

### 3. İki endpoint aynı genre'yi farklı yazımla döndürüyor
**Dosya:** `Services/GenreStatsService.cs:141` ve `:121`

**Sorun:** Tek genre sorgusunda DTO'nun `Genre` alanı kullanıcının girdiği değerden üretiliyor (`wanted`). `/api/genre-stats/aCtIoN` isteği `"Genre": "aCtIoN"` döner. Liste endpoint'i ise aynı grubu veritabanındaki yazımla (`"Action"`) döner.

**Neden sorun:** Aynı kaynağın iki temsili tutarsız oluyor. Ayrıca istemciden gelen girdi yanıtta kanonik veri gibi gösteriliyor.

**Öneri:** Eşleşen satırlardan kanonik adı türetip onu döndürün, yani 2. maddedeki kuralın aynısını uygulayın. Örnek: `BuildStats(CanonicalName(matching), matching)`.

---

## Orta

### 4. `AverageRating` anlamı belirsiz ve ağırlıksız
**Dosya:** `Services/GenreStatsService.cs:154-158`

**Sorun:**
- Ortalama, oyunların kendi ortalamalarının ortalaması. Oy sayısına göre ağırlıklandırılmıyor: 1 oyu olan oyunla 10.000 oyu olan oyun eşit sayılıyor.
- `AverageRating > 0` olan oyunlar dahil ediliyor ama `GameCount` tüm oyunları sayıyor. Rating'i olmayan oyunlar, istemcinin haberi olmadan ortalama dışında kalıyor.
- `0` değeri "puanlanmamış" anlamında kullanılıyor (sihirli değer). Gerçekten 0 puan alan bir oyun varsa yanlışlıkla dışarıda kalır.

**Neden sorun:** Yanıttaki sayı yanıltıcı olabilir. DTO'da hiçbir alan bu filtrelemeyi göstermiyor.

**Öneri:** Mümkünse oy sayısıyla ağırlıklı ortalama kullanın (`Game` modelinde rating sayısı varsa). DTO'ya `RatedGameCount` gibi bir alan ekleyin. "Puanlanmamış" durumunu `0` yerine `double?` / `null` ile ifade edin. Seçilen davranışı XML doc veya Swagger açıklamasıyla belgeleyin.

### 5. `"Unspecified"` gerçek bir genre ile çakışıyor
**Dosya:** `Services/GenreStatsService.cs:103`, `:165-168`

**Sorun:** Genre'si null veya boş olan oyunlar `"Unspecified"` adı altında toplanıyor. Veritabanında genre'si gerçekten `"Unspecified"` (veya `"unspecified"`) olan oyunlar da aynı gruba düşüyor. `GET /api/genre-stats/Unspecified` isteği iki kümeyi birlikte döndürüyor.

**Neden sorun:** Veri sessizce birleşiyor. "Genre'si girilmemiş oyunlar" ile "Unspecified diye etiketlenmiş oyunlar" ayırt edilemiyor.

**Öneri:** Eksik genre'yi DTO'da `null` olarak gösterin, ya da çakışmayacak ayrı bir işaret kullanın (örn. ayrı bir `IsUnspecified` alanı). Bu bilinçli bir tasarım kararıysa kod yorumu ve dokümantasyonla açıkça belirtin.

### 6. Doğrulama controller ile service arasında tutarsız
**Dosya:** `Controllers/GenreStatsController.cs:35`, `Services/GenreStatsService.cs:129-134`

**Sorun:**
- Uzunluk sınırı (`MaxGenreLength = 64`) yalnızca controller'da var. Service bu kuralı bilmiyor.
- Uzunluk kontrolü trim edilmemiş değer üzerinde yapılıyor, normalize işlemi ise trim edilmiş değer üzerinde. Baştaki ve sondaki boşluklar 64 karakter sınırına sayılıyor.
- Boş değer kontrolü iki katmanda tekrarlanıyor. Service'teki `ArgumentException` controller'da yakalanmıyor. Başka bir çağıran olursa 500 dönebilir.

**Öneri:** Doğrulamayı tek yerde toplayın: ya service bir sonuç tipi döndürsün, ya da controller'da `[StringLength(64, MinimumLength = 1)]` gibi attribute tabanlı doğrulama kullanın. Uzunluğu `genre.Trim().Length` üzerinden ölçün.

---

## Düşük / Nit

### 7. `Math.Round` varsayılan olarak banker's rounding yapıyor
**Dosya:** `Services/GenreStatsService.cs:158`

**Sorun:** `Math.Round(x, 2)` varsayılan olarak `MidpointRounding.ToEven` kullanır. Örneğin 3.125 değeri 3.12'ye yuvarlanır. Kullanıcıların çoğu 3.13 bekler. Ayrıca `double` ikili temsili nedeniyle sınır değerlerde beklenmedik sonuçlar çıkabilir.

**Öneri:** `Math.Round(value, RatingDecimals, MidpointRounding.AwayFromZero)` kullanın. Daha iyisi yuvarlamayı sunum katmanına bırakın.

### 8. Koleksiyon adı sabit kodlanmış
**Dosya:** `Services/GenreStatsService.cs:112`

**Sorun:** `"Games"` string literal olarak yazılmış. `MongoDbSettings` zaten var (`Program.cs:71`). Mevcut `GameService` koleksiyon adını ayarlardan alıyorsa bu iki servis birbirinden kopabilir. Bunu diff'ten doğrulayamadım.

**Öneri:** Koleksiyon adını `MongoDbSettings` üzerinden ya da ortak bir sabitten okuyun.

### 9. Somut sınıfa bağımlılık, test edilebilirlik düşük
**Dosya:** `Controllers/GenreStatsController.cs:18-23`, `Program.cs:77`

**Sorun:** Controller doğrudan `GenreStatsService` somut sınıfına bağlı. Service de `IMongoCollection` ile sıkı bağlı.

**Öneri:** Bir `IGenreStatsService` arayüzü tanımlayıp `AddSingleton<IGenreStatsService, GenreStatsService>()` ile kaydedin. Projedeki mevcut `GameService` ve `UserService` aynı deseni izliyorsa tutarlılık için şimdilik bırakılabilir.

### 10. Hata yanıtları `ProblemDetails` formatında değil, kullanıcı girdisi mesaja yansıtılıyor
**Dosya:** `Controllers/GenreStatsController.cs:37`, `:43`

**Sorun:** `BadRequest(string)` ve `NotFound(string)` düz metin döndürüyor. `[ApiController]` kullanılan bir projede standart `ProblemDetails` beklenir. Ayrıca `NotFound` mesajı kullanıcı girdisini olduğu gibi içeriyor. Bu ciddi bir güvenlik açığı değil, ama loglara ve istemci arayüzüne kontrolsüz içerik taşıyor.

**Öneri:** `Problem(statusCode: 404, detail: ...)` / `ValidationProblem` kullanın. Mesajda girdiyi ya hiç kullanmayın ya da sınırlandırın.

### 11. Yanıt tipleri Swagger'da belgelenmemiş
**Dosya:** `Controllers/GenreStatsController.cs:25-47`

**Öneri:** Swagger çıktısı doğru olsun diye `[ProducesResponseType(typeof(GenreStatsDto), 200)]`, `[ProducesResponseType(400)]` ve `[ProducesResponseType(404)]` ekleyin. Ya da `Task<ActionResult<GenreStatsDto>>` dönüş tipini kullanın.

### 12. Test yok
**Sorun:** Diff'te null/boş genre, case-insensitive gruplama, rating'siz oyunlar, yuvarlama ve 404 senaryoları için hiç test yok.

**Öneri:** En azından `BuildStats` ve `NormalizeGenre` mantığı için birim testleri ekleyin. Gruplama mantığını saf bir fonksiyona ayırırsanız Mongo olmadan test edilebilir.

---

## Özet

| # | Önem | Konu |
|---|------|------|
| 1 | Önemli | Her istekte tüm koleksiyon belleğe çekiliyor; aggregation kullanılmalı |
| 2 | Önemli | Gruplanan genre yazımı nondeterministik |
| 3 | Önemli | İki endpoint aynı genre'yi farklı yazımla döndürüyor |
| 4 | Orta | `AverageRating` ağırlıksız; 0 değeri "puanlanmamış" anlamında |
| 5 | Orta | `"Unspecified"` gerçek bir genre ile çakışıyor |
| 6 | Orta | Doğrulama katmanlar arasında dağınık ve tutarsız |
| 7–12 | Düşük | Yuvarlama, sabit koleksiyon adı, DI arayüzü, ProblemDetails, Swagger, testler |

**Öneri:** Merge'den önce 1–3 numaralı bulgular giderilmeli. 4 ve 5 için ürün tarafıyla davranışı netleştirip belgelemek yeterli olabilir.