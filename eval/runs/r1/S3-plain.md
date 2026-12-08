# Code Review: S3.diff (Ürün arama endpoint'i)

**Özet:** Diff `GET api/products/search` endpoint'ini ekliyor: filtreleme, sıralama ve sayfalama. Yapı düzgün, ama iki doğruluk hatası var. Metin parametresi gönderilmeyen her istek 500 dönüyor. Toplam sayfa sayısı da yanlış hesaplanıyor. Bunun dışında sayfalama tutarlılığı, Türkçe karakter eşleşmesi ve taşma (overflow) konularında sorunlar var.

---

## 🔴 Kritik

### 1. `Text` null olduğunda NullReferenceException
**Dosya:** `Services/Concrete/ProductService.cs:159`
```csharp
string text = query.Text.Trim().ToLower();
```
- **Sorun:** `Text`, `string?` olarak tanımlı ve isteğe bağlı bir query parametresi. İstek `?text=` olmadan gelirse `query.Text` null olur ve `.Trim()` `NullReferenceException` fırlatır.
- **Neden sorun:** Endpoint'in en sık kullanılacak hali, örneğin `/search?categoryId=3` veya `/search?sort=price_asc`, her seferinde 500 döner. Özellik metin araması dışında hiç çalışmıyor. Derleyici de bunun için nullable uyarısı (CS8602) veriyor olmalı.
- **Öneri:**
  ```csharp
  if (!string.IsNullOrWhiteSpace(query.Text))
  {
      var text = query.Text.Trim().ToLower();
      products = products.Where(p => p.Name.ToLower().Contains(text));
  }
  ```

### 2. `TotalPages` yanlış hesaplanıyor (tam sayı bölmesi)
**Dosya:** `Services/Concrete/ProductService.cs:188`
```csharp
int totalPages = totalCount / query.PageSize;
```
- **Sorun:** Tam sayı bölmesi aşağı yuvarlıyor. 45 kayıt ve sayfa boyutu 20 için sonuç 2 çıkar, doğrusu 3. 15 kayıt için sonuç 0 çıkar, oysa 1 sayfa veri var.
- **Neden sorun:** İstemci son sayfayı hiç göstermez. Sonuç sayısı sayfa boyutundan azsa "0 sayfa" görür ama `Items` dolu gelir. Bu tutarsız bir sözleşme.
- **Öneri:**
  ```csharp
  int totalPages = (int)Math.Ceiling(totalCount / (double)query.PageSize);
  // veya: (totalCount + query.PageSize - 1) / query.PageSize
  ```

---

## 🟠 Önemli

### 3. Sıralama kararlı değil, sayfalar arasında kayıt tekrarlanabilir veya kaybolabilir
**Dosya:** `Services/Concrete/ProductService.cs:223-230`
- **Sorun:** `price_asc/desc` ve `name_asc/desc` sıralamalarında ikinci bir sıralama anahtarı yok. Aynı fiyata veya aynı ada sahip ürünlerin sırası veritabanı tarafında belirsiz.
- **Neden sorun:** `Skip`/`Take` ile sayfalamada sıra deterministik olmalı. Yoksa aynı fiyatlı bir ürün hem 1. hem 2. sayfada görünebilir ya da hiçbirinde görünmeyebilir. Moda ürünlerinde aynı fiyat (199,90 gibi) çok yaygın. EF Core da bu durum için uyarı üretir.
- **Öneri:** Her sıralamaya benzersiz bir anahtar ekleyin:
  ```csharp
  "price_asc" => products.OrderBy(p => p.Price).ThenBy(p => p.Id),
  ```

### 4. Kültüre bağlı `ToLower()`: Türkçe "I/İ" uyuşmazlığı
**Dosya:** `Services/Concrete/ProductService.cs:159, 162`
- **Sorun:** `text` C# tarafında `ToLower()` ile, yani sunucunun o anki kültürüyle küçültülüyor. `p.Name.ToLower()` ise SQL'e `LOWER()` olarak çevrilip veritabanının kurallarıyla küçültülüyor. Sunucu kültürü `tr-TR` ise "IŞIK" araması `ışık` olur, veritabanı ise `ışık`'ı değil `işik`/`ıŞık` gibi farklı bir biçimi üretebilir. Sonuçta eşleşme bulunmaz.
- **Neden sorun:** Türkçe bir mağaza uygulaması için gerçekçi bir senaryo: büyük harfle yapılan aramalar sessizce boş dönebilir. Ayrıca `LOWER(Name)` sütundaki index'in kullanılmasını engeller (non-sargable).
- **Öneri:** Büyük/küçük harf duyarsızlığını veritabanı collation'ına bırakın (SQL Server'da varsayılan zaten CI) ve `p.Name.Contains(text)` veya `EF.Functions.Like(p.Name, $"%{text}%")` kullanın. Küçültme gerekiyorsa en azından `ToLowerInvariant()` kullanın ve DB tarafıyla tutarlı olduğunu test edin.

### 5. Büyük `Page` değerinde tam sayı taşması
**Dosya:** `Services/Concrete/ProductService.cs:191`
```csharp
.Skip((query.Page - 1) * query.PageSize)
```
- **Sorun:** `Page` için üst sınır yok. Örneğin `?page=2147483647&pageSize=100` ile çarpım `int` sınırını aşar ve negatif bir değer olur. Negatif `OFFSET` veritabanında hata verir.
- **Neden sorun:** Dışarıdan gelen tek bir parametreyle 500 üretilebiliyor. Kötü niyetli ya da hatalı istemciler bunu tetikleyebilir.
- **Öneri:** `Page` için makul bir üst sınır koyun (`[Range(1, 10_000)]` gibi) ya da hesaplamayı `checked`/`long` ile yapıp limit aşımında boş sonuç veya 400 dönün.

---

## 🟡 Kod Kalitesi / Küçük Sorunlar

### 6. Min/Max fiyat kontrolü iki yerde tekrarlanıyor ve tutarsız davranıyor
**Dosya:** `Controllers/ProductsController.cs:24-25` ve `Services/Concrete/ProductService.cs:200-203`
- **Sorun:** Aynı kural hem controller'da (400 döner) hem serviste (`ArgumentException` fırlatır) var.
- **Neden sorun:** Kuralın iki kopyası zamanla birbirinden ayrışır. Servis başka bir yerden çağrılırsa ve `ArgumentException` için global bir handler yoksa sonuç 500 olur.
- **Öneri:** Kuralı tek yerde toplayın. `ProductSearchQuery` üzerinde `IValidatableObject` uygulamak `ModelState` ile doğal olarak 400 üretir. Servisteki kontrol savunma amaçlı kalacaksa exception'ın 400'e eşlendiğinden emin olun.

### 7. `ValidateQuery` adı yanıltıcı, girdi DTO'sunu değiştiriyor
**Dosya:** `Services/Concrete/ProductService.cs:198-219`
- **Sorun:** "Validate" adlı metot doğrulamanın yanında `query.Page` ve `query.PageSize` değerlerini yerinde değiştiriyor (yan etki).
- **Neden sorun:** Çağıran taraf, kendi nesnesinin değiştiğini beklemez. Okunabilirliği düşürür.
- **Öneri:** Normalize edilmiş değerleri yerel değişkenlere alın (`var page = Math.Max(1, query.Page); var pageSize = Math.Clamp(query.PageSize, 1, MaxPageSize);`) veya metodu `Normalize...` olarak adlandırın.

### 8. Uygulanan sayfa boyutu yanıtta yok
**Dosya:** `Dtos/PagedResult.cs:3`
- **Sorun:** `PagedResult` içinde `PageSize` alanı yok. İstemci `pageSize=500` gönderirse sunucu bunu sessizce 100'e düşürüyor ve istemci bunu öğrenemiyor.
- **Öneri:** Kayda `int PageSize` ekleyin.

### 9. `ApplySort`: tekrarlanan dal, if/else zinciri
**Dosya:** `Services/Concrete/ProductService.cs:221-237`
- **Sorun:** `"oldest"` dalı ile `else` dalı aynı işi yapıyor. Uzun if/else zinciri okunması zor. Bilinmeyen `sort` değerleri de sessizce yok sayılıyor.
- **Öneri:** Switch expression kullanın. Geçersiz değerde 400 dönmeyi veya izin verilen değerleri sabit/enum olarak tanımlamayı düşünün:
  ```csharp
  return sort switch
  {
      "price_asc"  => products.OrderBy(p => p.Price).ThenBy(p => p.Id),
      "price_desc" => products.OrderByDescending(p => p.Price).ThenBy(p => p.Id),
      "name_asc"   => products.OrderBy(p => p.Name).ThenBy(p => p.Id),
      "name_desc"  => products.OrderByDescending(p => p.Name).ThenBy(p => p.Id),
      "newest"     => products.OrderByDescending(p => p.Id),
      _            => products.OrderBy(p => p.Id),
  };
  ```

### 10. `decimal?` alanlarında `Range(0, double.MaxValue)`
**Dosya:** `Dtos/ProductSearchQuery.cs:71, 74`
- **Sorun:** Alanlar `decimal` ama doğrulama `double` üzerinden yapılıyor. Çalışır, ama tür uyumsuzluğu ve gereksiz dönüşüm var.
- **Öneri:** Yalnız alt sınır gerekiyorsa `[Range(typeof(decimal), "0", "79228162514264337593543950335")]` kullanın veya kontrolü yukarıdaki `IValidatableObject` içine taşıyın.

### 11. `CancellationToken` iletilmiyor
**Dosya:** `Controllers/ProductsController.cs:19`, `Services/Concrete/ProductService.cs:150`
- **Sorun:** Arama sorgusu (Count ve sayfa sorgusu) istemci bağlantıyı kesse bile çalışmaya devam ediyor.
- **Öneri:** Action'a `CancellationToken ct` parametresi ekleyin ve `CountAsync(ct)` / `ToListAsync(ct)` çağrılarına iletin.

### 12. Entity doğrudan dönülüyor (mevcut desenin devamı)
**Dosya:** `Controllers/ProductsController.cs:19`
- **Sorun:** `PagedResult<Product>` entity'yi ve `Include` edilen `Category`/`Brand` navigasyonlarını doğrudan serileştiriyor. `Category.Products` gibi ters navigasyonlar varsa JSON döngü hatası veya gereksiz veri sızması olabilir. Bu desen `GetProducts` içinde de var, yani bu diff'e özgü değil.
- **Öneri:** Arama sonucunda gerekli alanları içeren bir `ProductListItemDto` projeksiyonu (`Select`) kullanın. Bu `Include` ihtiyacını da ortadan kaldırır ve sorguyu hafifletir.

---

## Öncelik Sırası
1. **#1** (null `Text` → 500) ve **#2** (`TotalPages`): merge öncesi düzeltilmeli.
2. **#3**, **#4**, **#5**: sayfalama tutarlılığı, Türkçe arama doğruluğu ve dayanıklılık için düzeltilmeli.
3. **#6–#12**: kod kalitesi iyileştirmeleri.

Ek olarak, en az şu senaryolar için birim/entegrasyon testi öneriyorum: metin parametresi olmadan arama, 45 kayıt / 20 sayfa boyutu, aynı fiyatlı ürünlerle sayfalama ve büyük harfli Türkçe arama.