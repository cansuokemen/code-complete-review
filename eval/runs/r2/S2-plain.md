# Code review: S2.diff (AutoPayOrganizer – gider CSV dışa aktarma)

**Kapsam:** `ExpensesController.cs` (yeni), `ExpenseRepository.cs` (yeni), `ExpenseExportService.cs` (yeni), `IExpenseExportService.cs` (yeni), `Program.cs` (DI kaydı).
**Not:** Yerel repo bağlamı yok. `Expense`, `IExpenseRepository` ve `AppDbContext.Expenses` diff'te görünmüyor. Bu yüzden bu tiplerle ilgili varsayımları açıkça belirttim.

---

## 🔴 Kritik / Önemli

### 1. Her hata yutuluyor ve kullanıcıya "boş ama başarılı" bir CSV dönüyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:39-42` (diff satır 178-185)
```csharp
catch (Exception)
{
    return Header;
}
```
**Sorun:** Repository'den gelen her istisna (DB bağlantı hatası, timeout, mapping hatası) sessizce yutuluyor. Kullanıcıya `200 OK` ile yalnız başlık satırı dönüyor.
**Neden sorun:**
- Kullanıcı "bu aralıkta hiç gider yok" sanar. Bu sessiz bir veri kaybıdır ve gerçek hatadan ayırt edilemez.
- Hata loglanmadığı için olay operasyon tarafında da görünmez.
- `OperationCanceledException` da yakalanıyor. İstemci isteği iptal ettiğinde iptal yayılmıyor, gereksiz yere yanıt üretiliyor.
- Dönen içerik normal çıktıyla tutarlı değil: `AppendLine` olmadığı için sonda satır sonu yok, `Total` satırı da yok. Bu CSV'yi işleyen bir tüketici iki farklı format görür.

**Öneri:** `try/catch` bloğunu tamamen kaldırın ve hatanın global exception handler'a (ProblemDetails / 500) gitmesine izin verin. Burada yakalamak gerçekten gerekiyorsa `ILogger` ile loglayıp yeniden fırlatın, `OperationCanceledException`'ı da hariç tutun:
```csharp
catch (Exception ex) when (ex is not OperationCanceledException) { _logger.LogError(ex, ...); throw; }
```

### 2. Yetkilendirme yok; herhangi biri herhangi bir kullanıcının giderlerini indirebilir (IDOR)
**Konum:** `AutoPayOrganizer.API/Controllers/ExpensesController.cs:18-26` (diff satır 24-30)
**Sorun:** `userId` sorgu parametresinden alınıyor. Controller'da `[Authorize]` yok, çağıranın kimliğiyle `userId` arasında da bir kontrol yapılmıyor.
**Neden sorun:** Finansal veri içeren bir uç noktada, başka bir kullanıcının GUID'ini bilen (log, URL, paylaşım gibi yollarla ele geçiren) herkes o kişinin tüm gider geçmişini dışa aktarabilir. Bu doğrudan bir yetkisiz veri erişimi açığıdır.
**Öneri:** Uç noktayı `[Authorize]` ile koruyun. `userId` değerini sorgudan değil, kimliği doğrulanmış kullanıcının claim'inden alın (ör. `User.FindFirstValue(ClaimTypes.NameIdentifier)`). Yönetici senaryosu gerekiyorsa bunu ayrı bir policy ile açıkça yetkilendirin.

### 3. `Amount` kültüre bağlı biçimleniyor; Türkçe gibi kültürlerde CSV bozuluyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:56` (diff satır 198)
```csharp
{expense.Amount.ToString("0.00")}
```
**Sorun:** `ToString("0.00")` mevcut kültürü kullanıyor. `tr-TR` (ya da `de-DE` vb.) altında `12.50` değeri `12,50` olarak yazılıyor. Bu alan tırnaklanmadığı için virgül sütun ayırıcı gibi okunuyor ve satır 4 sütuna çıkıyor.
**Neden sorun:** Sunucunun kültür ayarına göre bozuk CSV üretiliyor. Hemen alttaki `Total` satırı (satır 63 / diff 205) ise `InvariantCulture` kullanıyor, yani aynı dosyada iki farklı ondalık formatı oluşabiliyor. Proje adına ve kullanıcının diline bakınca bu senaryo oldukça olası. Aynı şekilde `$"{expense.CreatedAtUtc:yyyy-MM-dd}"` interpolasyonu da mevcut kültürün takvimini kullanıyor. Örneğin `th-TH` kültüründe Budist takvimi yüzünden yıl farklı çıkar.
**Öneri:** Tüm biçimlendirmeyi kültürden bağımsız yapın:
```csharp
string.Create(CultureInfo.InvariantCulture,
    $"{expense.CreatedAtUtc:yyyy-MM-dd},{EscapeField(expense.Category)},{expense.Amount:0.00}")
```
Bu davranışı `tr-TR` kültüründe çalışan bir birim testiyle güvenceye alın.

### 4. Kullanıcının tüm giderleri belleğe çekilip filtreleme bellekte yapılıyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:38, 45-61` ve `Repositories/ExpenseRepository.cs:17-23` (diff satır 180, 187-203, 101-107)
**Sorun:** `GetAllByUserAsync` kullanıcının tüm gider kayıtlarını getiriyor. Tarih aralığı, kategori ve sıralama bundan sonra LINQ-to-Objects ile bellekte uygulanıyor.
**Neden sorun:** Kayıt sayısı arttıkça her export'ta gereksiz DB I/O, ağ trafiği ve bellek kullanımı oluşuyor. Sadece bir haftalık export bile yıllarca biriken veriyi okuyor. DB indeksleri de hiç kullanılamıyor.
**Öneri:** Repository'ye filtreli bir sorgu ekleyin ve filtreleme ile sıralamayı veritabanında yaptırın:
```csharp
Task<IReadOnlyList<Expense>> GetByUserInRangeAsync(Guid userId, DateTime fromUtc, DateTime toUtc, string? category, CancellationToken ct);
// .Where(e => e.UserId == userId && e.CreatedAtUtc >= fromUtc && e.CreatedAtUtc < toUtc)
// .OrderBy(e => e.CreatedAtUtc)
```
`(UserId, CreatedAtUtc)` üzerinde bir indeks olduğundan da emin olun.

### 5. `DateTime.Kind` doğrulanmıyor; UTC olmayan değerler yanlış sonuç veriyor
**Konum:** `AutoPayOrganizer.API/Controllers/ExpensesController.cs:27-28` ve `Services/ExpenseExportService.cs:19` (diff satır 27-28, 162)
**Sorun:** Parametre adları `fromUtc`/`toUtc`, ancak sorgu dizesinden bağlanan `DateTime` değerleri genelde `Kind=Unspecified` oluyor. Ofset içeren bir değer (`...+03:00`) ise `Local`'e dönüştürülüyor. `DateTime` karşılaştırması `Kind` alanını yok sayar.
**Neden sorun:**
- Sunucu UTC dışındaki bir saat diliminde çalışıyorsa ya da istemci ofsetli bir tarih gönderirse aralık saatlerce kayar ve sınırdaki kayıtlar yanlışlıkla dahil edilir veya dışarıda kalır.
- 4. maddedeki öneri uygulanıp filtre DB'ye taşındığında Npgsql 6+ `timestamptz` sütunlarında `Kind != Utc` için istisna fırlatır.

**Öneri:** `DateTimeOffset` kullanın ya da controller'da değerleri açıkça UTC'ye normalize edin (`DateTime.SpecifyKind` / `ToUniversalTime`). Bu dönüşümün kuralını API sözleşmesinde belgeleyin.

---

## 🟡 Orta

### 6. Bitiş tarihi dışlayıcı (`< toUtc`), ama controller bunu belirtmiyor; `from == to` her zaman boş sonuç veriyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:52` ve `Controllers/ExpensesController.cs:37` (diff satır 194, 37)
**Sorun:** Controller `to == from` değerine izin veriyor, ama servis `CreatedAtUtc < toUtc` kontrolü yaptığı için bu aralık hiçbir kaydı kapsamıyor. Kullanıcı `to=2026-01-31` gönderdiğinde 31 Ocak'ın tamamını beklerken o güne ait kayıtlar gelmiyor, çünkü değer `00:00` olarak yorumlanıyor.
**Neden sorun:** API'nin sözleşmesi belirsiz kalıyor ve "son günün giderleri eksik" türünden hata raporlarına yol açıyor.
**Öneri:** Yarı açık `[from, to)` aralığını koruyacaksanız bunu dokümante edin ve `to <= from` için 400 dönün. Gün bazlı bir API isteniyorsa `DateOnly` alıp `toExclusive = to.AddDays(1)` olarak hesaplayın.

### 7. CSV/formül enjeksiyonu
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:67-71` (diff satır 209-213)
**Sorun:** `EscapeField` yalnız virgül, tırnak ve satır sonlarını ele alıyor. `=`, `+`, `-`, `@`, `\t` veya `\r` ile başlayan kategori değerleri olduğu gibi yazılıyor.
**Neden sorun:** Kategori kullanıcı girdisiyse, dosya Excel veya LibreOffice'te açıldığında `=HYPERLINK(...)` gibi bir değer formül olarak çalışır (OWASP: CSV Injection).
**Öneri:** Bu karakterlerden biriyle başlayan değerlerin önüne `'` ekleyin ve alanı tırnaklayın.

### 8. `Category` null ise `NullReferenceException` oluşur
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:69` (diff satır 211)
**Sorun:** `value.IndexOfAny(...)` çağrısı null kontrolü olmadan yapılıyor. `Expense.Category` nullable ise (diff'ten doğrulanamıyor) veya DB'de null değer varsa export tamamen patlar. 1. maddedeki catch bu hatayı yakalamaz, çünkü catch bloğu yalnız repository çağrısını sarıyor.
**Öneri:** Entity'de `Category` alanının non-nullable olduğunu doğrulayın, ya da `EscapeField(string? value)` içinde `value ??= string.Empty;` kullanın.

### 9. "Total" satırı CSV şemasını bozuyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:63` (diff satır 205)
**Sorun:** `Date` sütununa `"Total"` yazılıyor.
**Neden sorun:** Dosyayı programatik olarak tüketen (içe aktarma, Excel'de tarih sütunu, pandas) her istemci son satırda tarih ayrıştırma hatası alır ya da toplamı da bir gider kaydı olarak sayar.
**Öneri:** Toplamı CSV'ye hiç koymayın, ya da opsiyonel bir parametreyle (`includeTotal`) ekleyin ve bu davranışı belgeleyin.

---

## 🟢 Küçük / Kod kalitesi

### 10. İç içe `if` blokları okunabilirliği düşürüyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:48-61` (diff satır 190-203)
**Sorun ve öneri:** Üç seviye iç içe `if` var. Tek bir `Where` ifadesi ya da guard'lı `continue` kullanmak daha okunur olur. 4. madde uygulanırsa bu blok zaten büyük ölçüde ortadan kalkar:
```csharp
var filtered = loaded.Where(e => e.CreatedAtUtc >= fromUtc && e.CreatedAtUtc < toUtc
                              && (category is null || string.Equals(e.Category, category, StringComparison.OrdinalIgnoreCase)))
                     .OrderBy(e => e.CreatedAtUtc);
```
Ayrıca `builder` ve `grandTotal` değişkenleri, kullanıldıkları yerden çok önce tanımlanmış. Bu tanımları kullanıldıkları yere yaklaştırın.

### 11. Boş `category` değeri hiçbir kaydı eşleştirmiyor
**Konum:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:54` (diff satır 196)
**Sorun:** `?category=` gönderildiğinde değer `""` olarak gelebiliyor. Bu durumda filtre "tümü" anlamına gelmiyor ve boş bir dosya dönüyor.
**Öneri:** Filtre kontrolünü `string.IsNullOrWhiteSpace(category)` ile yapın.

### 12. UTF-8 BOM yok; Excel Türkçe karakterleri bozuk gösterir
**Konum:** `AutoPayOrganizer.API/Controllers/ExpensesController.cs:43` (diff satır 43)
**Sorun:** `Encoding.UTF8.GetBytes` BOM eklemiyor ve content type'ta charset belirtilmemiş. Excel bu dosyayı ANSI olarak açar, bu yüzden "Ulaşım" gibi değerler bozuk görünür.
**Öneri:** Başa BOM ekleyin (`Encoding.UTF8.GetPreamble()`) ve content type'ı `"text/csv; charset=utf-8"` olarak verin. Büyük export'lar için ileride stream tabanlı yazmayı düşünün; şu an tüm içerik önce `string`, sonra `byte[]` olarak bellekte iki kez tutuluyor.

### 13. Doğrulama hem controller'da hem serviste tekrarlanıyor
**Konum:** `ExpensesController.cs:32-40` ile `ExpenseExportService.cs:21-29` (diff satır 32-40 / 164-172)
**Sorun:** Aynı kurallar iki yerde tanımlı ve 6. madde değişirse iki yerin senkron tutulması gerekecek.
**Öneri:** Servis kendi invariant'larını korumaya devam edebilir, ancak controller servisten gelen `ArgumentException`'ı 400'e eşleyebilir. Alternatif olarak kurallar tek bir validator'da toplanabilir.

### 14. Repository'de kullanılmayan ve tutarsız metotlar var
**Konum:** `AutoPayOrganizer.API/Repositories/ExpenseRepository.cs:25-52` (diff satır 109-136)
**Sorun:**
- `GetByIdAsync`, `AddAsync`, `UpdateAsync` ve `DeleteAsync` bu özellikte kullanılmıyor (YAGNI).
- `GetAllByUserAsync` `AsNoTracking` kullanırken `GetByIdAsync` tracking kullanıyor; tercih tutarsız.
- `GetByIdAsync` ve `DeleteAsync` kullanıcıya göre filtrelenmiyor. İleride bir controller bunlara doğrudan bağlanırsa 2. maddedeki IDOR riski tekrar ortaya çıkar.

**Öneri:** Kullanılmayan metotları bu PR'dan çıkarın ya da sahiplik kontrolüyle (`userId` parametresi) tasarlayın.

### 15. Arayüzlerin yerleşimi tutarsız
**Konum:** `AutoPayOrganizer.API/Services/IExpenseExportService.cs` (diff satır 215-226)
**Sorun:** Repository arayüzleri `AutoPayOrganizer.API.Interfaces` altında, yeni servis arayüzü ise `AutoPayOrganizer.API.Services` altında.
**Öneri:** Projedeki mevcut konvansiyona uyun ve servis arayüzünü de `Interfaces` altına taşıyın.

### 16. (Bu diff'ten önce de vardı) `Program.cs`'te tekrar eden `connectionString`
**Konum:** `AutoPayOrganizer.API/Program.cs:14, 18` (diff satır 67, 71)
**Sorun:** Üst seviyedeki `connectionString` değişkeni kullanılmıyor; lambda içinde aynı değer tekrar okunuyor. Bu diff'in getirdiği bir sorun değil, ama dokunulan dosyada temizlenebilir.

### 17. Test yok
**Sorun:** Yeni servis için hiç test eklenmemiş. Mantık ise sınır koşullarına ve kültüre duyarlı.
**Öneri:** En azından şu durumlar için birim testi ekleyin:
- aralık sınırları (`from` dahil, `to` hariç)
- kategori filtresinin büyük/küçük harfe duyarsız çalışması
- `tr-TR` kültüründe ondalık formatı
- virgül, tırnak ve formül karakteri içeren kategorilerin escape edilmesi
- repository hata verdiğinde istisnanın yukarı yayılması

---

## Özet

| # | Önem | Başlık |
|---|------|--------|
| 1 | 🔴 | Exception yutma ve sessiz boş CSV |
| 2 | 🔴 | Yetkilendirme yok (IDOR) |
| 3 | 🔴 | Kültüre bağlı `Amount` formatı CSV'yi bozuyor |
| 4 | 🔴 | Filtreleme DB yerine bellekte |
| 5 | 🔴 | `DateTime.Kind` / UTC belirsizliği |
| 6 | 🟡 | Dışlayıcı bitiş tarihi, `from == to` boş |
| 7 | 🟡 | CSV formül enjeksiyonu |
| 8 | 🟡 | Null `Category` → NRE |
| 9 | 🟡 | Total satırı şemayı bozuyor |
| 10-17 | 🟢 | Okunabilirlik, encoding, tekrar, YAGNI, tutarlılık, test |

**Genel değerlendirme:** Değişiklik bu haliyle merge edilmemeli. 1, 2 ve 3. maddeler sırasıyla sessiz veri kaybı, yetkisiz veri erişimi ve bozuk çıktı üretiyor. 4 ve 5. maddeler birlikte ele alınmalı: filtre veritabanına taşınırken UTC normalizasyonu da yapılmazsa Npgsql çalışma anında hata verir.