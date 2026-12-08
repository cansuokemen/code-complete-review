# Code Review: S3.diff (ürün arama ve sayfalama özelliği)

**Özet:** Diff, `GET api/products/search` endpoint'ini ekliyor. Bu endpoint metin, kategori, marka ve fiyat aralığıyla filtreleme, sıralama ve sayfalama yapıyor. Genel yapı düzgün: `AsNoTracking`, filtreler `IQueryable` üzerinde koşullu ekleniyor, sayfa boyutuna üst sınır var. Ancak en sık kullanılacak çağrıyı (`Text` olmadan arama) çökerten bir hata ve sayfa sayısını yanlış hesaplayan bir mantık hatası var. Bu ikisi merge öncesi düzeltilmeli.

Satır numaraları, diff'teki hunk başlıklarına göre hesaplanmış yeni dosya satırlarıdır.

---

## 🔴 Kritik

### 1. `Services/Concrete/ProductService.cs:93`: `Text` null olduğunda NullReferenceException
```csharp
string text = query.Text.Trim().ToLower();
```
- **Sorun:** `ProductSearchQuery.Text` nullable (`string?`) ve opsiyonel. İstekte `text` parametresi yoksa (ör. `/api/products/search?categoryId=3`) `query.Text` null olur ve `.Trim()` NullReferenceException fırlatır.
- **Neden sorun:** Yalnız kategori, fiyat ya da sıralama ile yapılan her arama 500 döner. Bu, endpoint'in büyük ölçüde kullanılamaz olması demek. Derleyici de bu satırda nullable uyarısı (CS8602) verir.
- **Öneri:**
  ```csharp
  if (!string.IsNullOrWhiteSpace(query.Text))
  {
      var text = query.Text.Trim().ToLowerInvariant();
      products = products.Where(p => p.Name.ToLower().Contains(text));
  }
  ```

### 2. `Services/Concrete/ProductService.cs:122`: `TotalPages` tamsayı bölmesiyle yanlış hesaplanıyor
```csharp
int totalPages = totalCount / query.PageSize;
```
- **Sorun:** Tamsayı bölmesi aşağı yuvarlar. 25 ürün ve `PageSize = 20` için sonuç 1 çıkar, doğrusu 2. 5 ürün için 0 çıkar, ama 1 sayfa veri dönülüyor.
- **Neden sorun:** İstemci sayfalama bileşeni son sayfayı hiç göstermez, yani kayıtlar erişilemez hale gelir. `Page=1` ile `TotalPages=0` gibi kendi içinde çelişen bir cevap da dönebilir.
- **Öneri:**
  ```csharp
  int totalPages = (int)Math.Ceiling(totalCount / (double)query.PageSize);
  // veya: (totalCount + query.PageSize - 1) / query.PageSize;
  ```

---

## 🟠 Önemli

### 3. `Services/Concrete/ProductService.cs:157-170`: Benzersiz olmayan alanla sıralamada sayfalama deterministik değil
- **Sorun:** `price_asc`, `price_desc`, `name_asc` ve `name_desc` yalnız `Price` veya `Name` ile sıralıyor. Aynı fiyatlı ya da aynı isimli ürünlerin sırası veritabanı tarafından garanti edilmiyor.
- **Neden sorun:** `Skip`/`Take` ile sayfalamada aynı ürün iki sayfada birden görünebilir ya da hiçbir sayfada görünmeyebilir. Ürün listesinde aynı fiyat çok yaygın olduğu için bu pratikte sık yaşanır.
- **Öneri:** Her sıralamaya benzersiz bir tie-breaker ekleyin: `products.OrderBy(p => p.Price).ThenBy(p => p.Id)`.

### 4. `Services/Concrete/ProductService.cs:93`: `ToLower()` kültüre duyarlı (Türkçe "I" sorunu)
- **Sorun:** `string.ToLower()` mevcut thread kültürünü kullanır. Sunucu kültürü `tr-TR` ise `"IPHONE".ToLower()` sonucu `"ıphone"` (noktasız ı) olur. Veritabanı tarafındaki `p.Name.ToLower()` ise SQL `LOWER()`'a çevrilir ve `"iphone"` üretir.
- **Neden sorun:** Projenin Türkçe olduğu düşünülürse bu senaryo gerçekçi. Büyük "I" içeren aramalar sessizce sonuçsuz döner.
- **Öneri:** `ToLowerInvariant()` kullanın. Daha iyisi, veritabanı collation'ı zaten büyük/küçük harfe duyarsızsa iki taraftaki `ToLower` çağrısını da kaldırın. Böylece `LOWER(Name)` yüzünden indeks kullanılamaması sorunu da ortadan kalkar. Alternatif olarak `EF.Functions.Like` veya uygun bir collation kullanılabilir.

### 5. `Services/Concrete/ProductService.cs:125` / `Dtos/ProductSearchQuery.cs:21`: `Page` için üst sınır yok, taşma riski var
- **Sorun:** `(query.Page - 1) * query.PageSize` `int` aritmetiğiyle hesaplanıyor. `Page=2147483647&PageSize=100` gibi bir değerde çarpım taşar ve negatif bir `Skip` değeri oluşur.
- **Neden sorun:** Negatif `OFFSET` veritabanı hatasına, yani 500'e yol açar. Kullanıcı girdisi doğrudan sunucu hatası üretiyor.
- **Öneri:** DTO'ya `[Range(1, int.MaxValue)]` yerine makul bir üst sınır koyun (ör. `[Range(1, 10_000)]`) ya da hesabı `long` ile yapıp sınırlayın. `PageSize` için de `[Range(1, 100)]` ekleyip kuralı DTO'da görünür kılmak tutarlı olur.

---

## 🟡 Kod Kalitesi / Tasarım

### 6. `Services/Concrete/ProductService.cs:132-153`: `ValidateQuery` hem doğruluyor hem de girdiyi değiştiriyor
- **Sorun:** Metodun adı "Validate", ama `query.Page` ve `query.PageSize` değerlerini yerinde değiştiriyor, yani çağıranın nesnesine yan etki yapıyor.
- **Neden sorun:** Adı yanıltıcı. Çağıran taraf aynı DTO'yu sonra kullanırsa değerlerin değiştiğini fark etmeyebilir.
- **Öneri:** Doğrulamayı (exception) ve normalizasyonu ayırın. Normalize edilmiş değerleri yerel değişkenlere alın, ör. `var page = Math.Max(1, query.Page); var pageSize = Math.Clamp(query.PageSize, 1, MaxPageSize);`. Bu durumda `PageSize < 1` için sessizce `DefaultPageSize`'a dönmek yerine 400 dönmek de düşünülebilir.

### 7. `Controllers/ProductsController.cs:32` ve `Services/Concrete/ProductService.cs:134`: Min/max fiyat kontrolü iki yerde tekrarlanıyor
- **Sorun:** Aynı kural ve aynı mesaj hem controller'da hem serviste var. Serviste `ArgumentException` fırlatılıyor, bu exception global bir handler yoksa 500'e dönüşür.
- **Neden sorun:** Kural değiştiğinde iki yerin senkron tutulması gerekir. Servis başka bir yerden çağrılırsa davranış farklı olur.
- **Öneri:** Kuralı tek yerde toplayın. Örneğin DTO'ya `IValidatableObject` uygulayın; böylece hata `ModelState` üzerinden 400 olarak döner. Servisteki kontrol savunma amaçlı kalacaksa exception'ın 400'e eşlendiğinden emin olun.

### 8. `Services/Concrete/ProductService.cs:155-170`: `ApplySort` if/else zinciri ve tanımsız değerler
- **Sorun:** `"oldest"` dalı ile `else` dalı aynı. Geçersiz bir `sort` değeri sessizce varsayılana düşüyor ve "magic string"ler DTO'da belgelenmemiş.
- **Öneri:** `switch` expression kullanın. `Sort` için bir enum (`ProductSort`) ya da izin verilen değerler listesi tanımlayın, geçersiz değerde 400 dönün. Kod hem kısalır hem de API sözleşmesi (Swagger) netleşir.

### 9. `Controllers/ProductsController.cs:27`: Entity doğrudan API yanıtı olarak dönüyor
- **Sorun:** `PagedResult<Product>` entity'yi `Category` ve `Brand` navigasyonlarıyla birlikte serialize ediyor.
- **Neden sorun:** Navigasyonlarda ters ilişki varsa (ör. `Category.Products`) JSON döngüsü riski doğar. İç model de dışarı sızıyor. Mevcut `GetProducts` de aynı şekilde çalıştığı için bu yeni bir sorun değil, ama yeni endpoint bu deseni çoğaltıyor.
- **Öneri:** Mümkünse `ProductListItemDto` gibi bir DTO'ya `Select` ile projeksiyon yapın. Bu ayrıca `Include` ihtiyacını kaldırır ve sorguyu hafifletir.

---

## ⚪ Küçük Notlar (nit)

- **`Controllers/ProductsController.cs:29`:** Controller'da `[ApiController]` attribute'u varsa `ModelState.IsValid` kontrolü gereksizdir, çünkü otomatik 400 döner. Diff'ten bu görünmüyor, kontrol edilmeli.
- **`Dtos/ProductSearchQuery.cs:13,16`:** `decimal?` üzerinde `Range(0, double.MaxValue)` çalışır, ama double/decimal dönüşümüne dayanır. Yalnız alt sınır gerekiyorsa `Range(typeof(decimal), "0", "79228162514264337593543950335")` ya da özel bir doğrulama daha açık olur.
- **`Services/Concrete/ProductService.cs`:** Yeni kod `ArgumentException` (`System`), `IQueryable`/`Where` (`System.Linq`) ve `Math` kullanıyor. Görünen `using` listesinde `System` ve `System.Linq` yok. Projede `ImplicitUsings` açık değilse derleme hatası verir. `Dtos/PagedResult.cs:3` için de aynısı geçerli: `IReadOnlyList<T>`, `System.Collections.Generic` gerektiriyor.
- **Genel:** Async zincirine `CancellationToken` geçirilmiyor. Arama gibi sık ve iptal edilebilir isteklerde `HttpContext.RequestAborted` token'ını `CountAsync` ve `ToListAsync`'e geçirmek iyi olur.
- **`Services/Concrete/ProductService.cs:121-122`:** `DefaultPageSize = 20` sabiti DTO'daki `= 20` varsayılanıyla tekrarlanıyor; tek bir kaynakta tutulmalı.

---

## Sonuç

**Değişiklik istenir.** Önce #1 (null `Text` ile çökme) ve #2 (yanlış `TotalPages`) düzeltilmeli. Sonra #3 (deterministik sıralama), #4 (kültüre bağlı `ToLower`) ve #5 (`Page` taşması) ele alınmalı. Kalanlar kod kalitesi iyileştirmeleri. Testlerde şunlar kapsanmalı:
- `Text` olmadan arama
- `TotalCount` sayfa boyutunun katı olmadığında `TotalPages`
- Aynı fiyatlı ürünlerle sayfalama
- Büyük "I" içeren arama metni