# Code Complete review: ProductsController arama endpoint'i (S3.diff)

## Özet
- Bulgu sayısı: Kritik 2, Önemli 5, Öneri 2, Soru 0
- En önemli 3 bulgu:
  1. `text` parametresi gönderilmeyen her arama `query.Text.Trim()` satırında NullReferenceException atıyor ve 500 dönüyor.
  2. `totalPages` tam sayı bölmesiyle aşağı yuvarlanıyor. 21 kayıt ve 20'lik sayfada 1 sayfa, 15 kayıtta 0 sayfa bildiriliyor.
  3. `(Page - 1) * PageSize` için üst sınır yok. Büyük `page` değerinde `int` taşıyor ve `Skip` negatif oluyor.

## Bulgular

### [Kritik] `Text` null gelince `Trim()` NullReferenceException atıyor
- **Yer:** `Services/Concrete/ProductService.cs:93` (kaynak: `Dtos/ProductSearchQuery.cs:7`)
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Ayrıca:** `Fundamental Data Types › Characters and Strings`
- **Gördüğüm:** `ProductSearchQuery.Text` `string?` tipinde ve varsayılanı yok. `SearchAsync` önce null kontrolü yapmadan `string text = query.Text.Trim().ToLower();` çağırıyor. Controller da `Text` için bir kontrol içermiyor.
- **Neden sorun:** `GET /products/search?categoryId=3` gibi `text` içermeyen her istekte `Text` null kalıyor ve istek 500 ile düşüyor. Filtrelerin hepsi isteğe bağlı. Bu yüzden yalnız kategori, marka ya da fiyatla yapılan arama, yani endpoint'in en olağan kullanımı çalışmıyor.
- **Öneri:** `string text = (query.Text ?? string.Empty).Trim();` yazın ya da filtreyi `if (!string.IsNullOrWhiteSpace(query.Text))` bloğuna alın.

### [Kritik] `totalPages` yukarı yuvarlanmıyor
- **Yer:** `Services/Concrete/ProductService.cs:122`
- **İlke:** `Fundamental Data Types › Numbers in General`
- **Gördüğüm:** `int totalPages = totalCount / query.PageSize;`
- **Neden sorun:** Tam sayı bölmesi kalanı atıyor. 21 ürün ve `PageSize = 20` için `TotalPages = 1` dönüyor, 21. ürünün bulunduğu 2. sayfa bildirilmiyor. 15 ürün için `TotalPages = 0` dönüyor, yani sonuç varken istemci "0 sayfa" görüyor. Sayfalamayı `TotalPages` ile kuran istemci son sayfaya hiç gidemiyor.
- **Öneri:** `int totalPages = (totalCount + query.PageSize - 1) / query.PageSize;` yazın. `PageSize` 1 ile 100 arasına kırpıldığı için sıfıra bölme riski yok.

### [Önemli] `(Page - 1) * PageSize` int taşıyor, `Page` için üst sınır yok
- **Yer:** `Services/Concrete/ProductService.cs:125` (sınır kontrolü: `:139`)
- **İlke:** `Fundamental Data Types › Integers`
- **Ayrıca:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `ValidateQuery` `Page` için yalnız alt sınırı (`< 1`) kontrol ediyor. Ardından `.Skip((query.Page - 1) * query.PageSize)` unchecked `int` aritmetiğiyle hesaplanıyor.
- **Neden sorun:** `?page=2147483647&pageSize=100` gibi bir istekte çarpım taşıyor ve negatif bir `Skip` değeri çıkıyor. Sorgu veritabanı tarafında hata veriyor ve geçersiz girdi 400 yerine anlaşılmaz bir 500'e dönüşüyor. Bunu dışarıdan herhangi bir istemci tetikleyebilir.
- **Öneri:** `Page`'e `[Range(1, 1_000_000)]` gibi bir üst sınır koyun ve girişte reddedin. Ya da offset'i `long` ile hesaplayıp `int` sınırını aşan değer için boş sayfa dönün.

### [Önemli] Aynı doğrulama iki katmanda, iki farklı tepkiyle yazılmış
- **Yer:** `Controllers/ProductsController.cs:32-33`, `Services/Concrete/ProductService.cs:134-152`
- **İlke:** `Defensive Programming › Barricade Your Program to Contain the Damage Caused by Errors`
- **Ayrıca:** `High-Quality Routines › Valid Reasons to Create a Routine`, `Fundamental Data Types › Named Constants`
- **Gördüğüm:**
  - `MinPrice > MaxPrice` kontrolü ve `"Minimum fiyat maksimum fiyattan büyük olamaz."` mesajı iki yerde birebir yazılmış. Controller'da `BadRequest` dönüyor, serviste `ArgumentException` fırlatıyor.
  - `Page` ve `PageSize` yalnız serviste kontrol ediliyor. Geçersiz değer hata vermeden 1, 20 ya da 100 yapılıyor.
- **Neden sorun:** Doğrulama sınırı belli değil.
  - HTTP yolunda servisteki fiyat kontrolüne hiç ulaşılmıyor. Kural değişirse (ör. eşitlik ya da null işleme) iki kopyadan biri kolayca unutulur.
  - Aynı istekte fiyat hatası 400 alırken `page=-5` sessizce 1. sayfaya çevriliyor. İstemci hangi girdisinin kabul edildiğini bilemiyor.
- **Öneri:** Kuralları girişte tek yerde toplayın. Fiyat sırası `IValidatableObject` ile, `Page` ve `PageSize` aralıkları `[Range]` ile DTO'ya taşınsın ve controller'daki `ModelState` kontrolü tek tepkiyi versin. Servis doğrulanmış sorguyu varsaysın, mesaj tek bir sabitte dursun.

### [Önemli] `ValidateQuery` doğruluyor gibi görünüyor ama girdiyi yerinde değiştiriyor
- **Yer:** `Services/Concrete/ProductService.cs:132` (değişiklik blokları `:139-152`, çağrı `:86`)
- **İlke:** `High-Quality Routines › Good Routine Names`
- **Ayrıca:** `Organizing Straight-Line Code › Statements That Must Be in a Specific Order`, `High-Quality Routines › How to Use Routine Parameters`
- **Gördüğüm:** Ad yalnız doğrulamayı anlatıyor. Metot ise `query.Page` ve `query.PageSize` değerlerini çağıranın nesnesi üzerinde yeniden yazıyor ve `void` dönüyor. `SearchAsync` 122. ve 125. satırlarda bu düzeltilmiş değerleri okuyor.
- **Neden sorun:** `SearchAsync`'i okuyan biri 122. ve 125. satırlardaki `query.PageSize` değerini istemcinin gönderdiği değer sanıyor. `pageSize=500` isteyen istemci 100 kayıt alıyor, ama `PagedResult` `PageSize` döndürmediği için bunu göremiyor. Sıra bağımlılığı da imzada görünmüyor. Çağrı satırı silinir ya da aşağı taşınırsa derleme yine geçer, ama `pageSize=0` isteği 122. satırda `DivideByZeroException` atar.
- **Öneri:** Kırpmayı `NormalizePaging(query)` gibi açık adlı bir metoda ayırın. Bu metot `(int page, int pageSize)` döndürsün ve aşağıdaki hesaplar bu yerel değerleri kullansın. `PagedResult`'a `PageSize` ekleyin ki istemci uygulanan değeri görsün.

### [Önemli] Arama metni kültüre bağlı `ToLower()` ile küçültülüyor
- **Yer:** `Services/Concrete/ProductService.cs:93`, `:96`
- **İlke:** `Fundamental Data Types › Characters and Strings`
- **Gördüğüm:** Arama metni uygulamada `Trim().ToLower()` ile, yani sunucunun geçerli kültürüyle küçültülüyor. `p.Name.ToLower()` ise EF üzerinden veritabanında küçültülüyor.
- **Neden sorun:** Uygulama Türkçe. Sunucu kültürü `tr-TR` ise `"ISPARTA"` uygulamada `"ısparta"` oluyor, veritabanındaki küçültme ise collation'a göre `"isparta"` üretebiliyor. Bu durumda büyük `I` içeren aramalarda eşleşme kaçıyor ve aynı arama sunucu ayarına göre farklı sonuç veriyor.
- **Öneri:** `ToLowerInvariant()` kullanın. Daha iyisi, karşılaştırmayı veritabanı collation'ına bırakıp `p.Name.Contains(text)` ya da `EF.Functions.Like` yazın.

### [Öneri] `ApplySort` uzun bir `if/else if` eşleme zinciri, `"oldest"` dalı `else` ile aynı
- **Yer:** `Services/Concrete/ProductService.cs:155-171`
- **İlke:** `Table-Driven Methods › General Considerations in Using Table-Driven Methods`
- **Ayrıca:** `Fundamental Data Types › Enumerated Types`, `Using Conditionals › if Statements`
- **Gördüğüm:** `sort` string'i 6 `else if` dalı ve bir `else` ile bir sıralama ifadesine eşleniyor. `"oldest"` dalı (`OrderBy(p => p.Id)`) son `else` ile birebir aynı. Seçenekler ham string literaller.
- **Neden sorun:** Zincir bir anahtar-değer eşlemesi ve beş dalı aşıyor. `"oldest"` ile varsayılanın aynı olması, okuyanın bunun bilinçli mi yoksa kopya mı olduğunu çözememesine yol açıyor. `"price_ascc"` gibi bir yazım hatası da hata vermeden Id sırasına düşüyor.
- **Öneri:** Davranışı değiştirmeyen switch expression:
  ```csharp
  return sort switch
  {
      "price_asc"  => products.OrderBy(p => p.Price),
      "price_desc" => products.OrderByDescending(p => p.Price),
      "name_asc"   => products.OrderBy(p => p.Name),
      "name_desc"  => products.OrderByDescending(p => p.Name),
      "newest"     => products.OrderByDescending(p => p.Id),
      _            => products.OrderBy(p => p.Id), // "oldest" ve bilinmeyen değerler
  };
  ```
  Geçersiz değerin 400 ile reddedilmesi istenirse `Sort` bir `ProductSortOrder` enum'una çevrilebilir.

### [Öneri] Varsayılan sayfa boyutu iki yerde ayrı yazılmış
- **Yer:** `Dtos/ProductSearchQuery.cs:23`, `Services/Concrete/ProductService.cs:13`
- **İlke:** `Fundamental Data Types › Named Constants`
- **Gördüğüm:** DTO'da `PageSize { get; set; } = 20` literali var, serviste aynı değer `DefaultPageSize = 20` sabiti olarak ayrıca tanımlanmış.
- **Neden sorun:** Sabit örneğin 25 yapılır da DTO 20 kalırsa, `pageSize` hiç gönderilmeyen istek 20, `pageSize=0` gönderen istek 25 kayıt alır. Bu durumda aynı "varsayılan" iki farklı değere düşer.
- **Öneri:** Sabiti ortak bir yere alın ve DTO başlatıcısında `= DefaultPageSize` olarak kullanın.

## İlkeye bağlanmayan doğruluk bulguları

### [Önemli] Sıralamada eşitliği bozan anahtar yok, sayfalar tutarsız dönüyor
- **Yer:** `Services/Concrete/ProductService.cs:157-164`
- **Gördüğüm:** `price_*` ve `name_*` dalları yalnız `Price` ya da `Name` ile sıralıyor. Ardından `Skip/Take` geliyor.
- **Neden sorun:** Fiyatı ya da adı aynı olan ürünlerin sırası SQL'de garanti değil. Aynı sorgunun ardışık sayfaları bir ürünü iki kez döndürebilir ya da hiç döndürmeyebilir. Bir mağaza kataloğunda aynı fiyatlı çok sayıda ürün olması beklenen bir durum.
- **Öneri:** Bu dallara `.ThenBy(p => p.Id)` ekleyin, ör. `products.OrderBy(p => p.Price).ThenBy(p => p.Id)`.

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
| Developer Testing | atlandı: diff'te test dosyası yok | - |
| Refactoring | atlandı: taşıma ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol döngüsü ya da allocation çalışması yok | - |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | atlandı: yorum eklenmedi ya da değişmedi | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice, Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.