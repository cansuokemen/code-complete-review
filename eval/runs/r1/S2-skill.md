# Code Complete review: S2.diff (gider CSV dışa aktarımı)

## Özet
- Bulgu sayısı: Kritik 2, Önemli 3, Öneri 4, Soru 2
- En önemli 3 bulgu:
  1. Veri okuma hatası yutuluyor. İstemci 200 ve yalnız başlık satırı olan bir CSV alıyor.
  2. `userId` sorgudan geliyor ve sahiplik kontrolü yok. Herkes başka bir kullanıcının giderlerini indirebiliyor.
  3. Satırlardaki tutar geçerli kültürle biçimleniyor. `tr-TR` gibi bir kültürde CSV sütunları kayıyor.

## Bulgular

### [Kritik] Repository hatası yutuluyor, hata "boş dışa aktarım" olarak dönüyor
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:35-42`
- **İlke:** `Defensive Programming › Exceptions`
- **Gördüğüm:** `GetAllByUserAsync` çağrısı `try { … } catch (Exception) { return Header; }` içinde. Hata loglanmıyor ve yeniden fırlatılmıyor.
- **Neden sorun:**
  - Veritabanı bağlantısı koptuğunda ya da sorgu hata verdiğinde `ExpensesController.Export` yine `200 OK` ve `expenses.csv` döndürüyor. Dosyada yalnız `Date,Category,Amount` var. `Total` satırı ve satır sonu da yok, yani başarılı yolun biçimiyle de uyuşmuyor.
  - Kullanıcı bunu "bu aralıkta harcamam yok" diye okur. Hata hiçbir yerde iz bırakmaz.
  - `catch (Exception)` istemcinin iptalinden gelen `OperationCanceledException`'ı da yutar. İptal edilen istek başarılı yanıtla biter.
- **Öneri:** `try`/`catch`'i kaldır ve hatayı global exception handler'a bırak. Yakalamak gerekiyorsa belirli bir tipi yakala, logla ve `throw;` ile yeniden fırlat. Ayrı `loaded` değişkenine de gerek kalmaz:
  ```csharp
  var expenses = (await _expenses.GetAllByUserAsync(userId, ct))
      .OrderBy(e => e.CreatedAtUtc).ToList();
  ```

### [Önemli] Tutar ve tarih CSV'ye geçerli kültürle yazılıyor
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:55` (karşılaştırma için :62)
- **İlke:** `Fundamental Data Types › Characters and Strings`
- **Gördüğüm:** Satır 55'te `expense.Amount.ToString("0.00")` ve `{expense.CreatedAtUtc:yyyy-MM-dd}` kültür verilmeden çağrılıyor. Aynı metodun 62. satırındaki toplam ise `CultureInfo.InvariantCulture` kullanıyor.
- **Neden sorun:**
  - Sunucu kültürü `tr-TR` ya da `de-DE` olduğunda satır `2025-01-05,Market,12,50` olur. Bu, 3 sütunlu başlığa karşı 4 alanlı bir satırdır ve alıcı tarafta tutar yanlış okunur.
  - `th-TH` kültüründe `yyyy` Budist takvimine göre yıl üretir (2569).
  - Toplam satırı noktalı yazıldığı için dosya kendi içinde de tutarsız olur.
- **Öneri:** Satırda da `expense.Amount.ToString("0.00", CultureInfo.InvariantCulture)` ve `expense.CreatedAtUtc.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)` kullan.

### [Önemli] Kullanıcının tüm gider geçmişi belleğe alınıp C# tarafında süzülüyor
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:37, 44-60`; `AutoPayOrganizer.API/Repositories/ExpenseRepository.cs:17-23`
- **İlke:** `Code-Tuning Strategies › Kinds of Fat and Molasses`
- **Gördüğüm:** Servis `GetAllByUserAsync` ile kullanıcının bütün kayıtlarını `ToListAsync` ile çekiyor. Tarih aralığı ve kategori filtresi bellekte döngüde uygulanıyor. Sıralama da filtrelemeden önce, tüm liste üzerinde yapılıyor.
- **Neden sorun:** Yıllardır kayıt giren bir kullanıcı tek bir ayı dışa aktardığında bile bütün geçmişi veritabanından okunur, belleğe alınır ve sıralanır. Maliyet seçilen aralıkla değil, kullanıcının toplam kayıt sayısıyla büyür.
- **Öneri:** Repository'ye `GetByUserInRangeAsync(userId, fromUtc, toUtc, category, ct)` ekle. `Where` (tarih ve kategori) ile `OrderBy` sorguda çalışsın. Servis yalnızca biçimlendirme yapsın.

### [Öneri] Filtre koşulları `foreach` içinde dört seviye iç içe
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:47-60`
- **İlke:** `General Control Issues › Taming Dangerously Deep Nesting`
- **Gördüğüm:** Üç `if` var: `>= fromUtc`, `< toUtc` ve kategori. Hiçbirinde `else` yok. Asıl iş dördüncü seviyede.
- **Neden sorun:** Üç koşul aynı kaydı süzen tek bir filtre. Alt başlık, `else`'i olmayan iç içe koşulların guard'a ya da tek koşula indirilmesini söylüyor. Aralık sınırı, iş satırından üç girinti uzakta okunuyor.
- **Öneri:**
  ```csharp
  if (expense.CreatedAtUtc < fromUtc || expense.CreatedAtUtc >= toUtc) continue;
  if (category is not null && !string.Equals(expense.Category, category, StringComparison.OrdinalIgnoreCase)) continue;
  builder.AppendLine(...);
  grandTotal += expense.Amount;
  ```

### [Öneri] `fromUtc`/`toUtc` adları UTC vaat ediyor ama değer normalize edilmiyor
- **Yer:** `AutoPayOrganizer.API/Controllers/ExpensesController.cs:21-22, 36`; `AutoPayOrganizer.API/Services/ExpenseExportService.cs:19`
- **İlke:** `The Power of Variable Names › Considerations in Choosing Good Names`
- **Gördüğüm:** Controller sorgudan gelen `DateTime from/to` değerlerini hiçbir dönüşüm yapmadan `fromUtc`/`toUtc` parametrelerine veriyor. Servis bunları `CreatedAtUtc` ile karşılaştırıyor.
- **Neden sorun:** İstemci `2025-03-01` gibi offset'siz bir değer gönderirse `Kind=Unspecified` olur ve olduğu gibi UTC sayılır. Kullanıcı yerel gün sınırını kastettiyse aralık saat dilimi farkı kadar kayar. Servisi okuyan biri, adın verdiği sözle normalizasyonun yapıldığını varsayar.
- **Öneri:** Controller'da UTC'ye normalize et (`DateTime.SpecifyKind(...)` / `ToUniversalTime()`). Normalize edilmeyecekse adlardaki `Utc` ekini kaldır.

### [Öneri] `_expenses` alanı gider değil, repository tutuyor
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:12, 37, 44`
- **İlke:** `The Power of Variable Names › Kinds of Names to Avoid`
- **Gördüğüm:** `_expenses` bir `IExpenseRepository`. Aynı metotta `expenses` (liste) ve `expense` (eleman) adları da var.
- **Neden sorun:** `_expenses.GetAllByUserAsync(...)` ile `foreach (var expense in expenses)` yan yana okununca, adlar yalnız alt çizgiyle ayrılıyor. Alan adı içeriğini yanlış söylüyor.
- **Öneri:** Alanı `_expenseRepository`, sıralı listeyi `orderedExpenses` olarak adlandır.

### [Öneri] `"0.00"` tutar biçimi iki yerde literal olarak yazılmış
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:55, 62`
- **İlke:** `Fundamental Data Types › Named Constants`
- **Gördüğüm:** Satır tutarı ve toplam aynı biçim dizgesini ayrı ayrı kullanıyor. `Header` için sabit tanımlanmış, tutar biçimi için tanımlanmamış.
- **Neden sorun:** Alt başlık, birlikte değişmesi gereken literal'in tek bir adla tanımlanmasını söylüyor. Biri değişip öteki kalırsa satırlar ile toplam farklı hassasiyette yazılır.
- **Öneri:** `private const string AmountFormat = "0.00";` tanımla ve iki yerde kullan.

### [Soru] `to` sınırı dahil mi, hariç mi?
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:49-51`; `AutoPayOrganizer.API/Controllers/ExpensesController.cs:31`
- **İlke:** `Using Conditionals › if Statements`
- **Gördüğüm:** Filtre `[from, to)` aralığını kullanıyor (`>= fromUtc`, `< toUtc`). Controller yalnız `to < from` durumunu reddediyor.
- **Neden sorun:** İstemci `to=2025-01-31` gibi yalnız tarih gönderirse değer gece yarısına ayrışır. 31 Ocak'ın tüm giderleri dışarıda kalır ve toplam eksik çıkar. `from == to` doğrulamadan geçer ama sonuç her zaman boştur. `to`'nun hariç tutulması amaçlanmışsa sorun yok. Amaç diff'ten çıkarılamıyor.
- **Öneri:** `to` hariç ise bunu adla ya da belgeyle söyle (`toExclusiveUtc`) ve doğrulamayı `to <= from` yap. Dahil ise üst sınırı `to.Date.AddDays(1)` ile hariç sınıra çevir.

## İlkeye bağlanmayan doğruluk bulguları

### [Kritik] Export endpoint'inde kimlik ve sahiplik kontrolü yok
- **Yer:** `AutoPayOrganizer.API/Controllers/ExpensesController.cs:18-38`
- **Gördüğüm:** `Export` action'ında `[Authorize]` yok. `userId` sorgu parametresinden alınıp doğrudan servise veriliyor. Tek kontrol `userId == Guid.Empty`. `Program.cs`'in diff'te görünen kısmında kimlik doğrulama middleware'i de yok.
- **Neden sorun:** Başka bir kullanıcının Guid'ini bilen herkes `GET /api/expenses/export?userId=<guid>&from=…&to=…` ile o kullanıcının gider geçmişini CSV olarak indirebilir.
- **Öneri:** Endpoint'e `[Authorize]` ekle. `userId`'yi sorgudan değil, oturumdaki kimlikten (`User.FindFirst(...)`) türet. Yönetici senaryosu gerekiyorsa ayrıca rol kontrolü yap.

### [Önemli] `Category` alanı CSV formül enjeksiyonuna açık
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:55, 66-70`
- **Gördüğüm:** `EscapeField` yalnız `,`, `"`, `\n` ve `\r` için tırnak ekliyor. `=`, `+`, `-`, `@` ile başlayan değerleri olduğu gibi bırakıyor.
- **Neden sorun:** Kategori kullanıcı girdisiyse `=HYPERLINK("http://…","…")` gibi bir değer, dosya Excel'de açıldığında formül olarak çalışır. Bu, kimlik avı bağlantısına ya da veri sızdırmaya yol açabilir.
- **Öneri:** Değer bu karakterlerden biriyle başlıyorsa başına `'` ekle, sonra mevcut tırnaklama kuralını uygula.

### [Soru] `Expense.Category` null olabilir mi?
- **Yer:** `AutoPayOrganizer.API/Services/ExpenseExportService.cs:55, 68`
- **Gördüğüm:** `EscapeField(expense.Category)` içinde `value.IndexOfAny(...)` null kontrolü olmadan çağrılıyor. Entity diff'te görünmüyor.
- **Neden sorun:** Kategori boş bırakılabiliyorsa, tek bir kayıt bütün dışa aktarımı `NullReferenceException` ile düşürür.
- **Öneri:** Alan zorunlu değilse `value ?? string.Empty` ile işle. Zorunluysa şemada `NOT NULL` olduğunu doğrula.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 0 |
| Defensive Programming | çalıştı | 1 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 2 |
| Fundamental Data Types | çalıştı | 2 |
| Unusual Data Types | atlandı: struct, statik değiştirilebilir durum ya da singleton yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 1 |
| Controlling Loops | çalıştı | 0 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: eşleme zinciri ya da tablosu yok | - |
| General Control Issues | çalıştı | 1 |
| Developer Testing | atlandı: diff test kodu içermiyor | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | çalıştı (birleştirmede başka bölüm notundan) | 1 |
| Code-Tuning Techniques | çalıştı | 0 |
| Layout and Style | çalıştı | 0 |
| Self-Documenting Code | atlandı: yorum ya da XML doc yok, karmaşık yorumsuz kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.