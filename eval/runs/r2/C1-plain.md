# Code review: C1.diff (Low Stock Report özelliği)

**Kapsam:** Diff'te 4 yeni dosya var (`StockReportsController`, `LowStockItemDto`, `ILowStockReportService`, `LowStockReportService`) ve `Program.cs`'e bir DI kaydı eklenmiş. Yerel repo bağlamı yoktu; değerlendirme yalnızca diff'e dayanıyor. Entity şeması, nullability ayarları, auth politikası ve test projesi görülemedi; bunlara dayanan bulgular "doğrulanamadı" diye işaretlendi.

**Genel değerlendirme:** Kod temiz ve okunaklı. Sorgu doğru kurulmuş: `AsNoTracking` var, projeksiyon sunucu tarafında yapılıyor, sıralama deterministik, `CancellationToken` sonuna kadar iletiliyor, sihirli sayılar sabitlere alınmış. Ciddi bir doğruluk hatası bulunmadı. Bulguların çoğu sözleşme, tasarım ve bakım kolaylığıyla ilgili.

---

## Orta önem

### 1. Sonuç 200 satırda sessizce kesiliyor
**Dosya:** `Services/Concrete/LowStockReportService.cs:166` (`.Take(MaxRows)`)

**Sorun:** Eşiğin altında 200'den fazla ürün-beden kaydı varsa API ilk 200'ünü döner. İstemciye listenin eksik olduğu hiçbir şekilde bildirilmez: ne toplam sayı, ne "truncated" bayrağı, ne de sayfalama var.

**Neden sorun:** Bu bir "düşük stok raporu". Kullanıcı gelen listeyi tam liste sanıp yalnızca o ürünleri sipariş edebilir. Sıralama `StockQuantity` artan olduğu için kesilenler görece yüksek stoklu olanlardır, ama `threshold=1000` gibi geniş bir eşikte (ya da büyük bir katalogda) eşiğin altındaki pek çok kayıt fark edilmeden kaybolur. Bu, verinin sessizce eksik gelmesi anlamına gelir.

**Öneri:**
- Sayfalama ekleyin (`page`/`pageSize` ya da cursor) ve yanıta `totalCount` koyun. Yanıt tipini bir zarf DTO'ya çevirin, örneğin `LowStockReportDto(IReadOnlyList<LowStockItemDto> Items, int TotalCount, bool IsTruncated)`.
- Ya da en azından `Take(MaxRows + 1)` ile bir fazla kayıt çekip kesilme olduğunu tespit edin ve bunu yanıtta (gövdede veya bir header'da) bildirin.

### 2. Controller somut servis sınıfına bağımlı
**Dosya:** `Controllers/StockReportsController.cs:9, 27, 31, 33`

**Sorun:** Controller, interface (`ILowStockReportService`) üzerinden enjekte ediliyor. Ama varsayılan değer ve doğrulama sınırları için `using ...Services.Concrete;` ile `LowStockReportService.DefaultThreshold`, `MinThreshold` ve `MaxThreshold` sabitlerine doğrudan erişiyor.

**Neden sorun:** Interface'in getirdiği soyutlama boşa gidiyor. Implementasyon değişir ya da başka bir implementasyon (mock, cache'li sürüm vb.) eklenirse controller yine eski somut sınıfa bağlı kalır. Ayrıca iş kuralları (eşik sınırları) bir implementasyon detayının içinde saklanmış oluyor.

**Öneri:** Sabitleri ayrı bir yere taşıyın, örneğin `LowStockReportLimits` adında bir `static class` (Dtos ya da Abstraction katmanında) veya `IOptions<LowStockReportOptions>`. Controller ile servis aynı kaynağı kullansın ve controller'daki `Services.Concrete` using'i kaldırılsın.

### 3. Doğrulama iki yerde tekrarlanıyor ve hata sözleşmesi tutarsız
**Dosya:** `Controllers/StockReportsController.cs:31-39` ve `Services/Concrete/LowStockReportService.cs:145-151`

**Sorun:**
- Eşik kontrolü hem controller'da hem serviste yazılmış. Mesajlar bile farklı ("threshold must be..." / "Threshold must be...").
- Controller, `[ApiController]` kullanılmasına rağmen `BadRequest(string)` döndüğü için düz metin gövde üretiyor. Model binding hataları (ör. `threshold=abc`) ise framework tarafından `ValidationProblemDetails` (JSON) olarak dönüyor. Sonuçta aynı endpoint iki farklı formatta 400 dönebiliyor.
- `categoryId` kontrolü yalnızca controller'da var. Servis `categoryId <= 0` için bir guard içermiyor.

**Neden sorun:** Kural değiştiğinde iki yerin birlikte güncellenmesi gerekiyor ve bu kolayca unutulur. İstemciler tutarsız hata formatlarını ayrıştırmak zorunda kalır. Servis başka bir yerden çağrılırsa `categoryId` doğrulaması devre dışı kalır.

**Öneri:**
- Sınır doğrulamasını tek kaynağa bağlayın. Örneğin parametrelere `[Range(LowStockReportLimits.Min, LowStockReportLimits.Max)]` ekleyip `[ApiController]`'ın otomatik doğrulamasına bırakın. Ya da controller'da `ModelState.AddModelError(...)` ve ardından `ValidationProblem()` kullanın.
- Servisteki guard savunma amaçlı kalabilir, ama `categoryId` için de aynı guard'ı ekleyin ve mesajları ortak sabitlerden üretin.

---

## Düşük önem / sorular

### 4. Var olmayan `categoryId` boş liste dönüyor
**Dosya:** `Controllers/StockReportsController.cs:36-41`, `LowStockReportService.cs:157-160`

**Sorun:** Var olmayan bir kategori ID'si (ör. `categoryId=99999`) 200 ve `[]` döner.

**Neden sorun:** İstemci "bu kategoride düşük stok yok" ile "böyle bir kategori yok" durumlarını ayırt edemez. Bu da yanlış bir güven duygusu yaratabilir.

**Öneri:** Kategori yoksa 404 dönün (ör. `ICategoryService` veya `AnyAsync` ile kontrol edin). Ya da bu davranışın bilinçli olduğunu API dokümantasyonunda belirtin.

### 5. Projeksiyonda null-forgiving (`!`) kullanımı
**Dosya:** `Services/Concrete/LowStockReportService.cs:159, 169, 171`

**Sorun:** `ps.Product!.Name` ve `ps.Size!.Name` ifadeleri non-nullable `string` alanlara yazılıyor.

**Neden sorun:** EF, bu ifadeleri SQL'e LEFT JOIN olarak çevirebilir. İlişki opsiyonelse ya da yetim kayıt varsa, `null` değer sessizce non-nullable `ProductName`/`SizeName` alanına girer ve `!` bu durumu gizler. (Doğrulanamadı: FK'lerin required olup olmadığı diff'te görünmüyor.)

**Öneri:** FK'ler required ise sorun yok, ama bunu teyit edin. Değilse `ps.Product != null ? ps.Product.Name : string.Empty` gibi açık bir fallback kullanın ya da DTO alanlarını `string?` yapın.

### 6. Endpoint'te yetkilendirme yok
**Dosya:** `Controllers/StockReportsController.cs:14-16`

**Sorun:** Controller'da `[Authorize]` bulunmuyor.

**Neden sorun:** Stok seviyeleri ticari açıdan hassas, iç operasyonel bir veri. (Doğrulanamadı: projede global bir authorization politikası olup olmadığı ve diğer controller'ların durumu görülemiyor.)

**Öneri:** Projenin konvansiyonuna göre `[Authorize]` ekleyin, tercihen admin/personel rolüyle sınırlandırın. Ya da global politikanın bu endpoint'i kapsadığını teyit edin.

### 7. Inaktif veya silinmiş ürünler rapora girebilir (soru)
**Dosya:** `Services/Concrete/LowStockReportService.cs:153-155`

**Sorun:** Sorgu hiçbir aktiflik ya da soft-delete filtresi uygulamıyor.

**Neden sorun:** Satıştan kaldırılmış ürünler stokları 0 olduğu için raporun en üstünü doldurabilir. Bu hem raporu gürültülü yapar hem de 200 satır limitini boşa harcar. (Doğrulanamadı: `Product` entity'sinde `IsActive`/`IsDeleted` alanı ya da global query filter olup olmadığı bilinmiyor.)

**Öneri:** Böyle bir alan varsa `Where` koşuluna ekleyin.

### 8. Test yok
**Dosya:** Diff genelinde

**Sorun:** Yeni servis ve endpoint için hiç test eklenmemiş.

**Neden sorun:** Sınır değerleri (0, 1000, -1, 1001), `categoryId` filtresi, sıralama, `IsOutOfStock` hesabı (negatif stok dahil) ve 200 satır kesilmesi regresyona açık kalıyor.

**Öneri:** InMemory/SQLite provider ile servis testleri, `WebApplicationFactory` ile de 400 ve 200 senaryolarını kapsayan entegrasyon testleri ekleyin.

---

## Nit'ler

- **`StockReportsController.cs:25-26`:** `[ProducesResponseType(StatusCodes.Status200OK)]` ve `[ProducesResponseType(StatusCodes.Status400BadRequest)]` eklenirse Swagger dokümantasyonu doğru üretilir.
- **`Program.cs:79-84`:** Yeni kayıt alfabetik sıradaki listenin sonuna eklenmiş. Altındaki 5 boş satır önceden de vardı, ama bu değişiklikte temizlenebilir. Kaydı sıralı konumuna (`ICategoryService`'ten sonraya) almak da okunabilirliği artırır.
- **`LowStockReportService.cs:131`:** `OutOfStockQuantity` sabiti yerinde. `<= 0` karşılaştırması negatif stoğu da "tükendi" sayıyor, ki bu doğru. Ancak negatif stok bir veri hatasının işareti olabilir; raporda ayrıca işaretlenmesi düşünülebilir.

---

## Özet

| # | Önem | Konu |
|---|------|------|
| 1 | Orta | 200 satırda sessiz kesilme, sayfalama veya toplam sayı yok |
| 2 | Orta | Controller somut servis sınıfının sabitlerine bağımlı |
| 3 | Orta | Doğrulama tekrarı ve tutarsız 400 formatı |
| 4 | Düşük | Var olmayan kategori için 404 yerine boş liste |
| 5 | Düşük | Projeksiyonda `!` ile null riski gizleniyor |
| 6 | Düşük | `[Authorize]` yok (doğrulanamadı) |
| 7 | Düşük | Inaktif ürün filtresi yok (soru) |
| 8 | Düşük | Test yok |

**Önerilen karar:** Bloklayıcı bir hata yok. Merge'den önce 1. madde (kesilmenin bildirilmesi) ile 2. ve 3. maddeler (sabitlerin ve doğrulamanın tek kaynağa alınması) düzeltilmeli. Diğer maddeler takip işi olarak ele alınabilir.