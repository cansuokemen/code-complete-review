# Code Complete review: S3.diff (ürün arama ve sayfalama)

## Özet
- Bulgu sayısı: Kritik 2, Önemli 6, Öneri 1, Soru 0
- En önemli 3 bulgu:
  - `Text` parametresi olmadan yapılan her arama `NullReferenceException` ile 500 dönüyor.
  - `TotalPages` tam sayı bölmesiyle aşağı yuvarlanıyor. Son kısmi sayfa sayılmıyor ve 20'den az sonuçta 0 dönüyor.
  - Arama metni kültüre bağlı `ToLower()` ile küçültülüyor. Türkçe kültürde "I" içeren aramalar veritabanındaki `LOWER` ile eşleşmiyor.

## Bulgular

### [Kritik] `Text` verilmeyen her aramada NullReferenceException
- **Yer:** `Services/Concrete/ProductService.cs:93`, `Dtos/ProductSearchQuery.cs:7`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Ayrıca:** `Fundamental Data Types › Characters and Strings`
- **Gördüğüm:** `Text`, `string?` olarak tanımlı ve varsayılan değeri yok. `SearchAsync` ise null kontrolü yapmadan `string text = query.Text.Trim().ToLower();` çağırıyor. Ne controller ne de `ValidateQuery` bu alana bakıyor.
- **Neden sorun:** `GET /products/search?categoryId=3` gibi yalnızca filtre ya da sıralama kullanan her istekte `Text` null kalır ve `Trim()` patlar, istek 500 döner. Bir sonraki satırdaki `text.Length > 0` kontrolüne hiç sıra gelmez.
- **Öneri:**
  ```csharp
  var text = query.Text?.Trim();
  if (!string.IsNullOrEmpty(text)) { ... }
  ```

### [Kritik] `TotalPages` yukarı yuvarlanmıyor
- **Yer:** `Services/Concrete/ProductService.cs:122`
- **İlke:** `Fundamental Data Types › Numbers in General`
- **Gördüğüm:** `int totalPages = totalCount / query.PageSize;`
- **Neden sorun:** 45 kayıt ve `PageSize = 20` için doğru sonuç 3, ama 2 dönüyor. 15 kayıt için doğru sonuç 1, ama 0 dönüyor. İstemci sayfalamayı bu değere göre çizerse son sayfadaki kayıtlara hiç ulaşamaz. Tek sayfalık sonuçta da "sayfa yok" görünür.
- **Öneri:** `int totalPages = (totalCount + query.PageSize - 1) / query.PageSize;` ya da `(int)Math.Ceiling(totalCount / (double)query.PageSize)`.

### [Önemli] Arama metni kültüre bağlı `ToLower()` ile küçültülüyor
- **Yer:** `Services/Concrete/ProductService.cs:93`, `Services/Concrete/ProductService.cs:96`
- **İlke:** `Fundamental Data Types › Characters and Strings`
- **Gördüğüm:** `query.Text.Trim().ToLower()` uygulamanın o anki kültürüyle çalışıyor. `p.Name.ToLower()` ise SQL'e `LOWER(...)` olarak çevriliyor ve kültürden bağımsız.
- **Neden sorun:** Sunucu `tr-TR` kültüründe çalışıyorsa (mesajlar Türkçe, bu yüzden olası) "IPHONE" aramasında C# tarafı `"ıphone"` üretir. Veritabanındaki `LOWER('IPHONE')` ise `'iphone'` olur. Büyük "I" içeren her arama sessizce boş sonuç döner.
- **Öneri:** C# tarafında `ToLowerInvariant()` kullan. Daha iyisi, iki taraftaki `ToLower`'ı kaldırıp kolonun büyük/küçük harfe duyarsız harmanlamasına (collation) güven ya da `EF.Functions.Like(p.Name, $"%{text}%")` kullan.

### [Önemli] Büyük `Page` değerinde `Skip` hesabı int taşması yapıyor
- **Yer:** `Services/Concrete/ProductService.cs:125`, `Services/Concrete/ProductService.cs:139-142`
- **İlke:** `Fundamental Data Types › Integers`
- **Ayrıca:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `ValidateQuery`, `PageSize` için hem alt hem üst sınır koyuyor, `Page` için yalnızca alt sınır (`< 1`). `Skip((query.Page - 1) * query.PageSize)` ifadesi `int` aritmetiğiyle hesaplanıyor.
- **Neden sorun:** `?page=30000000&pageSize=100` isteğinde çarpım `int.MaxValue`'yu aşar. Sonuç negatifse sorgu hata verir ve 500 döner. Pozitif bir değere sararsa ilgisiz bir sayfa sessizce döner. Değer doğrudan dış girdiden geliyor.
- **Öneri:** `Page` için bir üst sınır koy (DTO'da `[Range(1, 100_000)]` ya da `ValidateQuery` içinde) veya hesabı `long` ile yapıp sınır dışı sayfa için boş liste dön.

### [Önemli] Fiyat aralığı doğrulaması iki katmanda ve iki farklı tepkiyle yazılmış
- **Yer:** `Controllers/ProductsController.cs:32-33`, `Services/Concrete/ProductService.cs:134-137`
- **İlke:** `Defensive Programming › Barricade Your Program to Contain the Damage Caused by Errors`
- **Ayrıca:** `High-Quality Routines › Valid Reasons to Create a Routine`, `Design in Construction › Design Building Blocks: Heuristics`
- **Gördüğüm:** `MinPrice > MaxPrice` koşulu aynı Türkçe mesajla iki yerde var. Controller `BadRequest` dönüyor, servis `ArgumentException` fırlatıyor. Aynı servis metodu geçersiz `Page`/`PageSize` değerinde hata vermiyor, değeri sessizce düzeltiyor.
- **Neden sorun:** Bugün servisteki dal hiç çalışmıyor. Servisi controller kontrolü olmadan çağıran ilk yerde (başka bir action ya da arka plan işi) aynı geçersiz girdi 400 yerine yakalanmamış bir exception'a, yani 500'e döner. Kural ya da mesaj bir yerde değişip öbüründe unutulursa iki katman farklı karar verir. Tek bir istekte bir geçersiz değer hata üretiyor, bir diğeri ise sessizce başka bir değere çevriliyor.
- **Öneri:** Doğrulama sınırını tek yerde çiz. Fiyat aralığı, `Page` ve `PageSize` kurallarını DTO'da (`IValidatableObject` ya da attribute) ya da controller'da birlikte doğrula. Servisteki kopyayı kaldır ya da `Debug.Assert`'e çevir.

### [Önemli] `ValidateQuery` adı doğrulama diyor, ama girdiyi yerinde değiştiriyor
- **Yer:** `Services/Concrete/ProductService.cs:132-153` (çağrı: `:86`)
- **İlke:** `High-Quality Routines › Good Routine Names`
- **Ayrıca:** `High-Quality Routines › How to Use Routine Parameters`
- **Gördüğüm:** Metot fiyat aralığında exception fırlatıyor. `Page < 1`, `PageSize < 1` ve `PageSize > MaxPageSize` durumlarında ise çağıranın `query` nesnesine yeni değer atıyor.
- **Neden sorun:** `ValidateQuery(query);` satırını okuyan kişi bunu salt okunur bir kontrol sanır. Oysa 122-127. satırlar `query.Page` ve `query.PageSize` değerlerini bu çağrının değiştirdiği haliyle kullanıyor. Controller'ın elindeki DTO da değişmiş oluyor. `PageSize = 0` gönderen istemci hata almaz, 20 kayıt alır, ve bu davranış metodun adından anlaşılmaz.
- **Öneri:** Doğrulama ile normalleştirmeyi ayır. Örneğin `var (page, pageSize) = NormalizePaging(query);` gibi değerleri döndüren bir metot yaz ve `query`'yi değiştirme. Fiyat kontrolü önceki bulgudaki gibi tek katmana taşınsın.

### [Önemli] Varsayılan sayfa boyutu iki yerde ayrı literal olarak tanımlı
- **Yer:** `Dtos/ProductSearchQuery.cs:23`, `Services/Concrete/ProductService.cs:13`
- **İlke:** `Fundamental Data Types › Named Constants`
- **Gördüğüm:** DTO'da `PageSize { get; set; } = 20;` yazıyor. Serviste `private const int DefaultPageSize = 20;` var. İkisi birbirine bağlı değil.
- **Neden sorun:** Sabit 25'e çekilirse `pageSize` hiç gönderilmeyen istek 20 kayıt, `pageSize=0` gönderen istek 25 kayıt alır. Aynı "varsayılan" kavramı iki farklı değer üretir.
- **Öneri:** `DefaultPageSize` ve `MaxPageSize` değerlerini tek bir yerde tanımla (ör. `ProductSearchQuery` üzerinde `public const`). Property başlatması da servis de bu sabiti kullansın.

### [Öneri] `ApplySort` altı kollu bir eşleme zinciri; tanınmayan değer sessizce varsayılana düşüyor
- **Yer:** `Services/Concrete/ProductService.cs:157-170`, `Dtos/ProductSearchQuery.cs:19`
- **İlke:** `Table-Driven Methods › General Considerations in Using Table-Driven Methods`
- **Ayrıca:** `Fundamental Data Types › Enumerated Types`, `Using Conditionals › if Statements`
- **Gördüğüm:** Serbest bir `string?` olan `Sort`, altı literal ile `==` karşılaştırmasıyla bir `OrderBy` ifadesine eşleniyor. `"oldest"` dalı (167-168) ile son `else` (169-170) aynı ifadeyi döndürüyor.
- **Neden sorun:** `sort=price_ascending` gibi bir yazım hatası hata vermez, sonuç `Id` sırasına göre döner ve istemci listeyi fiyata göre sıralı sanır. `"oldest"` ile bilinmeyen değer kodda birbirinden ayırt edilemiyor. Bu düşüşün bilinçli olup olmadığı okunmuyor.
- **Öneri:** Eşlemeyi statik bir tabloya taşı. Eksik anahtar için ne olacağını açıkça seç: ya 400 ile reddet ya da açık bir varsayılan kullan. Alternatif olarak `Sort` alanını `ProductSortOrder` enum'una çevir; o zaman model bağlama geçersiz değeri kendisi reddeder.
  ```csharp
  private static readonly Dictionary<string, Func<IQueryable<Product>, IQueryable<Product>>> Sorts = new()
  {
      ["price_asc"]  = q => q.OrderBy(p => p.Price),
      ["price_desc"] = q => q.OrderByDescending(p => p.Price),
      ["name_asc"]   = q => q.OrderBy(p => p.Name),
      ["name_desc"]  = q => q.OrderByDescending(p => p.Name),
      ["newest"]     = q => q.OrderByDescending(p => p.Id),
      ["oldest"]     = q => q.OrderBy(p => p.Id),
  };
  ```

## İlkeye bağlanmayan doğruluk bulguları

### [Önemli] Eşit değerli sıralamada sayfalama deterministik değil
- **Yer:** `Services/Concrete/ProductService.cs:157-166`
- **Gördüğüm:** `price_asc`, `price_desc`, `name_asc` ve `name_desc` tek bir sıralama anahtarı kullanıyor, ikinci bir anahtar yok. Sonuç `Skip`/`Take` ile sayfalanıyor.
- **Neden sorun:** Veritabanı, eşit değerli satırların sırasını sorgudan sorguya aynı tutmak zorunda değil. Aynı fiyattaki ürünlerden biri hem 1. hem 2. sayfada çıkabilir, bir diğeri hiçbir sayfada görünmeyebilir. Ürün fiyatlarında eşitlik yaygın olduğu için bu sık yaşanır.
- **Öneri:** Her sıralamaya ikinci anahtar ekle, örneğin `.OrderBy(p => p.Price).ThenBy(p => p.Id)`.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 1 |
| Defensive Programming | çalıştı | 2 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 4 |
| Unusual Data Types | atlandı: struct, static değiştirilebilir durum ya da global erişim yok | - |
| Organizing Straight-Line Code | çalıştı | 0 |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | atlandı: diff'te döngü yok | - |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | çalıştı | 1 |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: kod taşıma ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol döngüsü ya da bellek içi büyük veri işlemi yok | - |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | atlandı: yorum eklenmemiş, karmaşık yorumsuz kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice, Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.