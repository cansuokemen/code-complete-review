# Code Review: S2.diff (Expense CSV Export)

**Kapsam:** `ExpensesController.cs`, `ExpenseRepository.cs`, `ExpenseExportService.cs`, `IExpenseExportService.cs` (hepsi yeni dosya) ve `Program.cs` (DI kayıtları).
**Not:** Yerel repo bağlamı yok, yalnız diff'e dayandım. Satır numaraları yeni dosyadaki satırlardır. Diff'te görünmeyen tiplere (`Expense`, `IExpenseRepository`, `AppDbContext.Expenses`) bağlı bulgular koşullu olarak belirtildi.

---

## 🔴 Kritik / Yüksek

### 1. `ExpenseExportService.cs:55`: `Amount` kültüre bağlı biçimleniyor, CSV kolonları kayıyor
- **Sorun:** `expense.Amount.ToString("0.00")` için `CultureInfo` verilmemiş. Total satırında (`:62`) ise `CultureInfo.InvariantCulture` kullanılmış, yani iki satır tutarsız.
- **Neden sorun:** Sunucu kültürü `tr-TR`, `de-DE` gibi virgülü ondalık ayırıcı olarak kullanan bir kültürse `12.50` değeri `12,50` olarak yazılır. Değer tırnak içinde olmadığı için CSV'de fazladan bir kolon oluşur: `2026-01-05,Market,12,50`. Dosyayı okuyan her araç veriyi yanlış parse eder. Bu, sessiz bir veri bozulmasıdır.
- **Öneri:** `expense.Amount.ToString("0.00", CultureInfo.InvariantCulture)` kullanın. Tarih alanını da `expense.CreatedAtUtc.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)` ile yazın. Interpolation da current culture'ı kullanır; Hicri veya Tay takvimli kültürlerde yıl farklı çıkabilir. Satırın tamamını `string.Create(CultureInfo.InvariantCulture, $"...")` ile üretmek de bir seçenek.

### 2. `ExpensesController.cs:20` (+ sınıf geneli): Yetkilendirme yok, IDOR riski
- **Sorun:** `userId` doğrudan query string'den alınıyor. Endpoint'te `[Authorize]` yok, çağıranın kimliğiyle `userId` karşılaştırılmıyor. `Program.cs`'in görünen kısmında da `AddAuthentication`/`UseAuthorization` yok.
- **Neden sorun:** Bir kullanıcının GUID'ini bilen herkes o kullanıcının tüm harcamalarını CSV olarak indirebilir. Bu bir finansal veri sızıntısı.
- **Öneri:** Endpoint'e `[Authorize]` ekleyin. `userId` değerini query'den değil kimlik bilgisinden alın (`User.FindFirstValue(ClaimTypes.NameIdentifier)`). Admin senaryosu gerekiyorsa ayrı bir yetki politikasıyla kontrol edin.

### 3. `ExpenseExportService.cs:35-42`: Tüm hatalar yutuluyor, istemciye "boş ama başarılı" yanıt dönüyor
- **Sorun:** `catch (Exception) { return Header; }`
- **Neden sorun:**
  - DB bağlantı hatası, timeout gibi her hata 200 OK ve boş bir CSV olarak dönüyor. Kullanıcı "hiç harcamam yok" sanar. Hata loglanmadığı için operasyon ekibi de durumu görmez.
  - `OperationCanceledException` da yutuluyor, iptal edilen istek başarılı gibi işleniyor.
  - Dönen değerin formatı normal çıktıyla uyumsuz: sonunda newline ve `Total` satırı yok. Tüketiciler iki farklı formatla karşılaşıyor.
- **Öneri:** try/catch'i tamamen kaldırın, hata global exception handler'a ulaşsın (500 / ProblemDetails). Mutlaka yakalanacaksa yalnız beklenen tipleri yakalayın, `ILogger` ile loglayın ve `OperationCanceledException`'ı yeniden fırlatın.

---

## 🟠 Orta

### 4. `ExpenseRepository.cs:17-23` + `ExpenseExportService.cs:37,44-60`: Filtreleme ve sıralama bellekte yapılıyor
- **Sorun:** `GetAllByUserAsync` kullanıcının tüm harcamalarını çekiyor. Tarih aralığı, kategori ve sıralama sonra bellekte uygulanıyor.
- **Neden sorun:** Kullanıcının kaydı arttıkça (yıllarca biriken otomatik ödemeler) her export'ta gereksiz veri DB'den çekilip RAM'e alınıyor. Tarih index'leri de kullanılamıyor.
- **Öneri:** Repository'ye filtreli bir metot ekleyin, örneğin `GetByUserInRangeAsync(userId, from, to, category, ct)`. `Where(e => e.CreatedAtUtc >= from && e.CreatedAtUtc < to)` ve `OrderBy` DB tarafında çalışsın. `(UserId, CreatedAtUtc)` için bir index düşünün.

### 5. `ExpensesController.cs:21-22` / `ExpenseExportService.cs:19`: `DateTime` Kind ve UTC varsayımı garanti edilmiyor
- **Sorun:** Parametre adları `fromUtc`/`toUtc`, ama controller'dan gelen `DateTime`'ın UTC olduğu garanti değil. ASP.NET Core model binding `...Z` ile biten bir değeri `Kind=Local`'a çevirir. Offset'siz değer `Unspecified` olur. `DateTime` karşılaştırması `Kind`'ı yok sayar.
- **Neden sorun:** Sunucu saat dilimi UTC değilse aralık birkaç saat kayar. Gün sınırındaki kayıtlar yanlış dahil edilir ya da dışarıda kalır.
- **Öneri:** `DateTimeOffset` alıp `.UtcDateTime` kullanın, ya da gelen değeri `ToUniversalTime()` / `DateTime.SpecifyKind(..., Utc)` ile normalize edin. Beklenen formatı API dokümantasyonuna yazın.

### 6. `ExpensesController.cs:21-22`: `from`/`to` zorunlu değil
- **Sorun:** Parametreler verilmezse `default(DateTime)` (`0001-01-01`) bind edilir. İkisi birden eksikse `to == from` olur ve validasyon geçer.
- **Neden sorun:** İstemci hatası 400 yerine sessizce boş bir CSV olarak döner.
- **Öneri:** `DateTime?` kullanıp null kontrolü yapın, ya da `[BindRequired]` ekleyin.

### 7. `ExpenseExportService.cs:51` + `ExpensesController.cs:31`: Aralık semantiği belirsiz (`to` hariç)
- **Sorun:** Filtre `>= from` ve `< to`, yani `to` hariç. Controller'daki `to < from` kontrolü `to == from` durumuna izin veriyor, ama bu durumda sonuç her zaman boş.
- **Neden sorun:** Kullanıcı `to=2026-01-31` gönderdiğinde büyük olasılıkla 31 Ocak'ın dahil olmasını bekler, oysa bu gün dışarıda kalır. Parametre adı ve davranış uyuşmuyor.
- **Öneri:** Semantiği açıkça belirleyin. Örneğin parametreleri `DateOnly` olarak alıp `to.AddDays(1)` ile hariç tutulan üst sınıra çevirin, ya da `toExclusive` gibi bir ad kullanın. Validasyonu `to <= from` olarak düzeltin.

### 8. `ExpenseExportService.cs:55,66-70`: CSV/Formula injection
- **Sorun:** `EscapeField` yalnız virgül, tırnak ve satır sonunu ele alıyor. `=`, `+`, `-`, `@`, `\t` ile başlayan değerler olduğu gibi yazılıyor.
- **Neden sorun:** `Category` kullanıcı girdisiyse (örneğin `=HYPERLINK(...)`), CSV Excel'de açıldığında formül olarak çalışabilir.
- **Öneri:** Bu karakterlerle başlayan alanların başına `'` ekleyin ve alanı tırnaklayın.

### 9. `ExpenseExportService.cs:68`: `Category` null olursa `NullReferenceException`
- **Sorun:** `value.IndexOfAny(...)` null kontrolü yapmıyor.
- **Neden sorun:** `Expense.Category` nullable ise, ya da DB'de null kayıt varsa, export tamamen patlar. Entity diff'te olmadığı için bu bulgu koşullu.
- **Öneri:** `EscapeField(string? value)` imzasını kullanın ve `if (string.IsNullOrEmpty(value)) return string.Empty;` ekleyin, ya da entity'de `Category`'nin non-null olduğunu garanti edin.

---

## 🟡 Düşük / Kod Kalitesi

### 10. `ExpenseExportService.cs:49-60`: İç içe `if` blokları (arrow code)
- **Sorun:** Üç seviye iç içe `if` var.
- **Neden sorun:** Okunabilirliği düşürüyor. Filtre mantığı yazdırma mantığıyla karışıyor.
- **Öneri:** Filtreyi tek bir `Where(...)` ile ifade edin. Bu, 4. madde uygulanırsa zaten DB'ye taşınır.

### 11. `ExpenseExportService.cs:21-29` ve `ExpensesController.cs:26-34`: Validasyon iki yerde tekrarlanıyor
- **Sorun:** Aynı kontroller, farklı mesajlarla hem controller'da hem serviste var.
- **Neden sorun:** Kurallar ileride ayrışabilir, örneğin biri `<=` olarak güncellenir, diğeri unutulur.
- **Öneri:** Servis guard'ları kalabilir. Controller'da validasyonu tek bir kaynaktan yapın (FluentValidation veya bir request DTO ile DataAnnotations), ya da servisteki `ArgumentException`'ı 400'e map eden bir handler kullanın.

### 12. `ExpenseExportService.cs:31-32`: Değişkenler kullanıldıkları yerden uzakta tanımlanmış
- **Sorun:** `builder` ve `grandTotal`, try/catch'ten önce tanımlanmış. Catch dalında bu değişkenler hiç kullanılmıyor.
- **Öneri:** Değişkenleri ilk kullanıldıkları yere yakın tanımlayın.

### 13. `ExpenseExportService.cs:46,62`: Satır sonları platforma bağlı, Total satırı veriyle karışık
- **Sorun:** `AppendLine` `Environment.NewLine` kullanıyor; Linux'ta `\n`, Windows'ta `\r\n` üretir. Ayrıca `Total,,...` satırı veri satırlarıyla aynı şemada değil ve Date kolonunda metin taşıyor.
- **Neden sorun:** RFC 4180 CRLF bekler. Makineyle okunan CSV'de özet satırı, tarih kolonunu parse eden tüketicileri bozar.
- **Öneri:** Satır sonunu açıkça `"\r\n"` olarak yazın. Total satırının gerekli olup olmadığını netleştirin, ya da bunu opsiyonel bir parametre yapın.

### 14. `ExpensesController.cs:37`: Encoding ve bellek kullanımı
- **Sorun:** BOM'suz UTF-8 kullanılıyor. Ayrıca tüm CSV önce `string`, sonra `byte[]` olarak bellekte tutuluyor, yani veri iki kopya halinde bellekte.
- **Neden sorun:** Excel BOM'suz UTF-8 CSV'de Türkçe karakterleri (ç, ş, ğ) bozuk gösterir. Büyük export'larda bellek kullanımı da gereksiz yere artar.
- **Öneri:** Hedef Excel ise UTF-8 preamble ekleyin. Büyük veri için yanıta stream üzerinden doğrudan yazmayı düşünün. `"text/csv; charset=utf-8"` da verilebilir.

### 15. `IExpenseExportService.cs`: Dosya konumu tutarsız
- **Sorun:** Diğer arayüzler (`IUserRepository`, `IExpenseRepository`) `AutoPayOrganizer.API.Interfaces` altında, bu arayüz ise `Services` namespace'inde.
- **Öneri:** Proje konvansiyonuna uyun, arayüzü `Interfaces` altına taşıyın.

### 16. `ExpenseRepository.cs:25-28, 42-52`: `GetByIdAsync` ve `DeleteAsync` kullanıcıya göre filtrelenmiyor
- **Sorun:** Bu metotlar yalnız `id` ile çalışıyor.
- **Neden sorun:** Şu an bir controller bu metotları kullanmıyor. İleride bir endpoint bunları doğrudan çağırırsa başka kullanıcının kaydı okunabilir ya da silinebilir (2. maddeyle aynı IDOR sınıfı).
- **Öneri:** Metotlara `userId` parametresi ekleyin: `Where(e => e.Id == id && e.UserId == userId)`. Ek not: `GetByIdAsync` tracking ile, `GetAllByUserAsync` `AsNoTracking` ile çalışıyor. Bu tutarsızlık bilinçli bir tercihse yorumla belirtin.

### 17. `ExpenseRepository.cs`: Diff'te görünmeyen bağımlılıklar
- **Sorun:** `IExpenseRepository`, `Expense` entity'si, `AppDbContext.Expenses` DbSet'i ve migration diff'te yok.
- **Öneri:** Bunlar repoda zaten yoksa build kırılır. PR'a eklendiklerini doğrulayın.

### 18. `Program.cs:17,21` (mevcut kod, bu diff'te değişmedi)
- **Sorun:** Üst seviyedeki `connectionString` değişkeni kullanılmıyor. Lambda içinde aynı isimle yeniden tanımlanıp gölgeleniyor.
- **Öneri:** Ayrı bir temizlik olarak dışarıdaki değişkeni kaldırın, ya da lambda içinde onu kullanın.

### 19. Test eksikliği
- **Sorun:** Diff'te test yok.
- **Öneri:** Şu senaryolar için birim testleri ekleyin:
  - Kültür bağımsızlığı (`tr-TR` altında çalıştırma)
  - Aralık sınırları (`from` dahil, `to` hariç)
  - Kategori filtresinin büyük/küçük harfe duyarsızlığı
  - Escape edilen alanlar (virgül, tırnak, satır sonu, `=` ile başlayan değer)
  - Boş sonuç durumunun formatı
  - Repository hatasının yukarı iletilmesi

---

## Özet

| Önem | Adet |
|---|---|
| 🔴 Kritik/Yüksek | 3 (kültüre bağlı CSV bozulması, yetkilendirme/IDOR, yutulan hatalar) |
| 🟠 Orta | 6 |
| 🟡 Düşük | 10 |

Birleştirmeden önce en az 1, 2 ve 3 numaralı bulguların düzeltilmesini öneririm. Bunların ardından en değerli iyileştirme, filtrelemeyi DB'ye taşımak (4. madde).