# Code Complete review: C1.diff (düşük stok raporu)

## Özet
- Bulgu sayısı: Kritik 0, Önemli 1, Öneri 2, Soru 0
- En önemli 3 bulgu:
  1. Önemli: Rapor 200 satırda kesiliyor ve istemciye kesildiği söylenmiyor (`LowStockReportService.cs:51`).
  2. Öneri: Controller servisi interface üzerinden kullanıyor, ama sınır sabitlerini somut `LowStockReportService` sınıfından okuyor (`StockReportsController.cs:3`).
  3. Öneri: `MaxRows` yalnız sınıf içinde kullanılıyor, ama `public` (`LowStockReportService.cs:14`).

## Bulgular

### [Öneri] Controller, interface'i kullanırken somut servis sınıfına da bağlanıyor
- **Yer:** `Controllers/StockReportsController.cs:3`, `:21`, `:25`, `:27`
- **İlke:** `Design in Construction › Key Design Concepts`
- **Ayrıca:** `Working Classes › Beyond Classes: Packages`
- **Gördüğüm:** Controller servisi `ILowStockReportService` üzerinden enjekte ediyor. Ama `using ...Services.Concrete;` ile somut sınıfı da içeri alıyor ve `LowStockReportService.DefaultThreshold`, `MinThreshold`, `MaxThreshold` sabitlerini doğrudan o sınıftan okuyor.
- **Neden sorun:** DI kaydı farklı sınırlarla çalışan başka bir `ILowStockReportService` uygulamasına çevrilirse controller yine eski sınıfın sınırlarıyla doğrular. Controller geçerli bir isteği 400 ile reddeder; ya da servisin reddedeceği bir isteği geçirir ve sonuç 400 yerine `ArgumentOutOfRangeException` (500) olur. Aralık kuralı interface sözleşmesinde görünmüyor, yalnız tek bir uygulamada duruyor.
- **Öneri:** Sabitleri `Services.Abstraction` altında küçük bir tipe taşı (ör. `static class LowStockReportLimits`). Controller ve servis ikisi de oradan okusun; controller'daki `using ...Services.Concrete;` satırı silinsin.

### [Öneri] `MaxRows` gereksiz yere public
- **Yer:** `Services/Concrete/LowStockReportService.cs:14`
- **İlke:** `Working Classes › Good Class Interfaces`
- **Gördüğüm:** `public const int MaxRows = 200;` yalnız aynı sınıftaki `Take(MaxRows)` çağrısında (`:51`) kullanılıyor. Öbür üç sabit controller'da kullanıldığı için public; bu ise dışarıdan hiç okunmuyor.
- **Neden sorun:** Bu bölüm, yalnız sınıf içinde kullanılan bir üyenin `public` yapılmasını doğrudan sinyal olarak sayıyor. Bu dört sabitte okuyan, `MaxRows`'un da öbürleri gibi çağıranlara açık bir sözleşme olduğunu varsayar; oysa bu sınırı hiçbir çağıran bilmiyor ya da kullanmıyor (aşağıdaki doğruluk bulgusuna bakın).
- **Öneri:** `private const int MaxRows = 200;` yap. Sınır istemciye duyurulacaksa önceki bulgudaki limit tipine taşı ve API yanıtında ya da belgesinde açıkça belirt.

## İlkeye bağlanmayan doğruluk bulguları

### [Önemli] Sonuç 200 satırda sessizce kesiliyor
- **Yer:** `Services/Concrete/LowStockReportService.cs:51` (sabit `:14`), dönüş `Controllers/StockReportsController.cs:36`
- **Gördüğüm:** Sorgu `.Take(MaxRows)` ile en çok 200 satır döndürüyor, eşik ise 1000'e kadar çıkabiliyor. Yanıtta toplam sayı, "kesildi" bayrağı ya da sayfalama parametresi yok. Controller listeyi olduğu gibi `Ok(items)` ile dönüyor.
- **Neden sorun:** Eşiğin altında 200'den fazla ürün-beden kaydı varsa rapor eksik çıkar. Bu, özellikle kategori filtresi olmadan ya da `threshold=50` gibi bir değerle kolayca olur. İstemci 200 satırın tamamı olduğunu varsayar. Sıralama stoğa göre artan olduğu için daha yüksek stoklu ama yine eşiğin altındaki kayıtlar hiçbir istekle görülemez. Uç nokta eşiğin altındaki kayıtları raporlama amacına sessizce ulaşamıyor.
- **Öneri:** `skip`/`take` ile sayfalama ekle. Alternatif olarak `Take(MaxRows + 1)` ile bir satır fazla çekip kesildiğini anla ve yanıtı `{ Items, Truncated }` biçiminde ya da bir `X-Truncated` başlığıyla dön.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 1 |
| Working Classes | çalıştı | 1 |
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
| Table-Driven Methods | atlandı: eşleme zinciri ya da tablosu yok | - |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff'te test kodu yok | - |
| Refactoring | atlandı: taşıma ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası ya da cache yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol döngüsü ya da allocation çalışması yok | - |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | atlandı: yorum eklenmemiş, karmaşık kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.