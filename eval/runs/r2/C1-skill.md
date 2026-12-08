# Code Complete review: C1.diff (düşük stok raporu)

## Özet
- Bulgu sayısı: Kritik 0, Önemli 1, Öneri 1, Soru 0
- En önemli bulgular:
  1. [Önemli] Rapor 200 satırda kesiliyor ve istemci bunu fark edemiyor (`LowStockReportService.cs:51`).
  2. [Öneri] Controller interface'i atlayıp somut `LowStockReportService` sınıfının sabitlerine bağlanıyor (`StockReportsController.cs:3`).

## Bulgular

### [Öneri] Controller, soyutlamayı atlayıp somut servis sınıfına bağlanıyor
- **Yer:** `Controllers/StockReportsController.cs:3`, `:21`, `:25`, `:27`
- **İlke:** `Design in Construction › Key Design Concepts`
- **Ayrıca:** `Working Classes › Beyond Classes: Packages`
- **Gördüğüm:** Controller servisi `ILowStockReportService` üzerinden kullanıyor. Yine de `using FashionStoreManagement.API.Services.Concrete;` satırını ekliyor. Varsayılan parametre değeri, aralık kontrolü ve hata mesajı için `LowStockReportService.DefaultThreshold`, `MinThreshold` ve `MaxThreshold` sabitlerini doğrudan somut sınıftan okuyor.
- **Neden sorun:** Eşik sınırları interface'te tanımlı değil. Controller bu sınırları somut sınıftan alıyor. DI'da `ILowStockReportService` için başka bir implementasyon kaydedilirse controller yine `LowStockReportService`'in sınırlarıyla 400 döner, yeni servis ise kendi sınırlarıyla exception fırlatır. İki doğrulama bu durumda birbirinden kopar. Ayrıca API katmanı, DI ile gizlenmesi beklenen `Concrete` namespace'ine derleme düzeyinde bağlı kalıyor.
- **Öneri:** Sınırları interface'in yanında tarafsız bir yere taşı, örneğin `Services/Abstraction` altında bir `LowStockReportLimits` static sınıfına. Controller ve servis aynı sabitleri buradan okusun, controller'daki `using ...Services.Concrete;` satırı da kaldırılsın.

## İlkeye bağlanmayan doğruluk bulguları

### [Önemli] Rapor 200 satırda kesiliyor ve istemci bunu fark edemiyor
- **Yer:** `Services/Concrete/LowStockReportService.cs:51` (`.Take(MaxRows)`; sabit `:14`), `Controllers/StockReportsController.cs:41-42`
- **Gördüğüm:** Sorgu `StockQuantity` değerine göre artan sırada sıralanıyor ve `Take(200)` ile kesiliyor. Controller sonucu doğrudan `Ok(items)` olarak dönüyor. Yanıtta toplam sayı, kesildiğini gösteren bir alan ya da sayfalama parametresi yok. Bu arada `threshold` için 1000'e kadar değer kabul ediliyor.
- **Neden sorun:** Eşiğin altında 200'den fazla ürün-beden kaydı varsa liste eksik dönüyor. Bu, yüksek eşikle ya da kategori filtresi olmadan çok olası. İstemci gelen listeyi düşük stoklu kalemlerin tamamı sanır ve 201. kalemden sonrakiler hiç görünmez. Stoğu sıfır olan kalemler listenin başında yer aldığı için genellikle kaybolmaz. Asıl kaybolan, eşiğe yakın kalemler. Bu kayıp ne yanıtta ne de API sözleşmesinde görünüyor.
- **Öneri:** İki yoldan biri seçilebilir:
  - Sayfalama: `skip`/`take` parametreleri ekle ve yanıtta toplam sayıyı dön.
  - Kesildiğini bildirmek: `MaxRows + 1` satır çek. 200'den fazla satır geldiyse fazlasını at ve yanıtta `Truncated = true` ile toplam sayıyı ver. Bu, listeyi saran bir yanıt tipi gerektirir.

  Hangisi seçilirse seçilsin, 200 sınırı sözleşmenin parçası olarak interface'te ya da yanıt tipinde görünmeli.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 1 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 0 |
| Defensive Programming | çalıştı | 0 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 0 |
| Unusual Data Types | atlandı: struct, static değiştirilebilir durum ya da global erişim yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | atlandı: diff'te döngü yok | - |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: eşleme zinciri ya da tablo yok | - |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol ya da allocation odaklı değişiklik yok | - |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | atlandı: yorum eklenmemiş, karmaşık kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.