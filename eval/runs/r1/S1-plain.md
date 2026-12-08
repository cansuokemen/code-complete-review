# Code review: S1.diff (AutoPayOrganizer, ödeme hatırlatıcı özelliği)

**Özet:** Diff bir hatırlatma servisi, bir controller, bir repository ve testler ekliyor. Filtre koşulunda operatör önceliği hatası var. Bu yüzden servis ödenmiş ve vadesi geçmiş ödemeleri de döndürüyor. Bu hatayı yakalaması gereken test, her zaman geçen bir assert kullandığı için hatayı gizliyor. Bunlar dışında yorum ile sabit arasında tutarsızlık, olası yetkilendirme açığı ve performans sorunları var.

Satır numaraları, diff'teki yeni dosya satırlarına göre verildi. Repo bağlamı olmadığı için `Payment`, `IPaymentRepository` ve `AppDbContext.Payments` tanımlarının var olduğu varsayıldı.

---

## 🔴 Kritik

### 1. Filtre koşulunda operatör önceliği hatası
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:36`
```csharp
.Where(p => !p.IsPaid && p.DueDate.Date >= today || p.DueDate.Date <= horizon)
```
**Sorun:** C#'ta `&&`, `||`'den önce değerlendirilir. İfade şöyle çalışıyor: `(!IsPaid && Due >= today) || (Due <= horizon)`.

**Neden sorun:**
- **Ödenmiş** ödemeler, vadesi `horizon`'dan önceyse listeye giriyor.
- Vadesi geçmiş ödemelerin **hepsi** (ödenmiş olsalar da, yıllar önce olsalar da) listeye giriyor.
- Ödenmemiş ama `horizon`'dan sonraki ödemeler de listeye giriyor, yani gün penceresi tek başına hiçbir şeyi sınırlamıyor.
- Sonuç vadeye göre artan sıralandığı ve `Take(10)` uygulandığı için en eski geçmiş kayıtlar 10 slotu dolduruyor. Gerçekten yaklaşan ödemeler listeden atılıyor. Yani hatırlatma özelliği fiilen çalışmıyor.

**Öneri:**
```csharp
.Where(p => !p.IsPaid
         && p.DueDate.Date >= today
         && p.DueDate.Date <= horizon)
```
Vadesi geçmiş ödenmemiş kayıtlar da isteniyorsa (`BuildMessage`'daki `< 0` dalı bunu düşündürüyor), bu açıkça tasarlanıp ayrı bir koşulla ve parantezlerle yazılmalı: `!p.IsPaid && (p.DueDate.Date <= horizon)`.

### 2. Testin assert'i her zaman doğru, hatayı gizliyor
**Dosya:** `AutoPayOrganizer.API.Tests/PaymentReminderServiceTests.cs:42`
```csharp
Assert.True(result.Count >= 0);
```
**Sorun:** `Count` hiçbir zaman negatif olamaz, bu yüzden assert her durumda geçiyor.

**Neden sorun:** Testin adı `PaidPayments_AreNotReminded`, ama davranışı doğrulamıyor. 1. maddedeki hata yüzünden ödenmiş "Phone" ödemesi sonuçta dönüyor ve test yine de yeşil kalıyor. Testler sahte bir güven veriyor.

**Öneri:** `Assert.Empty(result);` kullanın. Bu değişiklikle test 1. maddedeki hatayı hemen yakalar.

---

## 🟠 Önemli

### 3. Yorum ile sabit birbirini tutmuyor
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:38-39` (sabit: satır 12)
```csharp
private const int MaxRemindersPerUser = 10;
...
// at most five reminders per user
.Take(MaxRemindersPerUser)
```
**Sorun:** Yorum 5 diyor, sabit 10.

**Neden sorun:** Hangisinin doğru iş kuralı olduğu belli değil. Bakım yapan kişi yanlış yöne düzeltebilir.

**Öneri:** Doğru değeri ürün kuralına göre netleştirin. Yorumu silin, çünkü sabitin adı zaten açıklayıcı. Ya da yorumu "en fazla `MaxRemindersPerUser` hatırlatma" şeklinde yazın. Sınırı doğrulayan bir test ekleyin.

### 4. `userId` istemciden alınıyor, olası yetkilendirme açığı (IDOR)
**Dosya:** `AutoPayOrganizer.API/Controllers/PaymentsController.cs:18`
```csharp
public async Task<IActionResult> GetReminders([FromQuery] Guid userId, ...)
```
**Sorun:** Endpoint'te `[Authorize]` yok. Kullanıcı kimliği sorgu parametresinden okunuyor.

**Neden sorun:** Herhangi bir istemci başka bir kullanıcının GUID'ini göndererek onun ödeme başlıklarını, tutarlarını ve vadelerini görebilir. Bunlar finansal veriler.

**Öneri:** Kimliği doğrulanmış kullanıcının ID'sini claim'den alın (`User.FindFirst(ClaimTypes.NameIdentifier)`) ve endpoint'e `[Authorize]` ekleyin. Projede henüz auth yoksa bunu bilinçli bir TODO/teknik borç olarak işaretleyin.

### 5. Filtreleme ve sınırlama bellekte yapılıyor
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:33-40`, `AutoPayOrganizer.API/Repositories/PaymentRepository.cs:17-23`

**Sorun:** `GetAllByUserAsync`, kullanıcının **tüm** ödeme geçmişini veritabanından çekiyor. `IsPaid`, tarih aralığı, `OrderBy` ve `Take` işlemleri bellekte yapılıyor.

**Neden sorun:** Ödeme geçmişi büyüdükçe her istek gereksiz veri taşıyor ve bellek kullanıyor. Çoğu kayıt sonunda atılıyor.

**Öneri:** Repository'ye filtrelemeyi veritabanında yapan bir metot ekleyin. Örneğin `GetUnpaidDueBetweenAsync(userId, from, to, take, ct)`, `Where/OrderBy/Take` işlemlerini SQL'e çevirir. `(UserId, IsPaid, DueDate)` üzerine bir index düşünülebilir.

### 6. Eksik test kapsamı
**Dosya:** `AutoPayOrganizer.API.Tests/PaymentReminderServiceTests.cs`

**Sorun:** Şu durumlar test edilmiyor:
- Gün penceresinin dışında kalan (horizon'dan sonraki) ödemenin dışlanması.
- Vadesi geçmiş ödemenin dışlanması.
- `MaxRemindersPerUser` sınırı.
- `daysAhead = 31` üst sınır hatası. `DaysAheadOutsideWindow_Throws` yalnızca `0` değerini deniyor.
- Birden fazla ödemenin vadeye göre sıralanması.
- `today` sınırı (`DaysLeft == 0`, mesaj "today").

**Neden sorun:** 1. maddedeki hata bu senaryoların hemen hepsinde ortaya çıkardı. Mevcut testler yalnızca hatanın etkilemediği durumları deniyor.

**Öneri:** `[Theory]` ile `0` ve `31` değerlerini deneyin. Pencere dışı, geçmiş ve limit senaryoları için ayrı `Fact`'ler ekleyin.

---

## 🟡 Orta / Düşük

### 7. `DateTime` Kind belirsizliği ve UTC varsayımı
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:30, 36, 47`; `AutoPayOrganizer.API/DTOs/PaymentReminderDto.cs:7`

**Sorun:** `today` UTC'ye göre hesaplanıyor. `payment.DueDate.Date` ise Kind'ı bilinmeyen bir `DateTime` (Local, Unspecified veya Utc olabilir).

**Neden sorun:**
- UTC dışındaki saat dilimlerinde (ör. Türkiye, UTC+3) gece yarısı civarında `DaysLeft` bir gün kayabilir. Bir ödeme "tomorrow" yerine "today" görünebilir.
- Npgsql 6+ `timestamptz` için Kind=Utc bekler.
- DTO'da `Unspecified` bir tarih JSON'a `Z` eki olmadan yazılır ve istemci onu yanlış yorumlar.

**Öneri:** Vade bir takvim günüyse `DateOnly` kullanın. Anlık bir zamansa `DateTimeOffset` kullanın. "Bugün"ün kullanıcının saat dilimine göre mi, UTC'ye göre mi hesaplanacağını açıkça belirleyin.

### 8. Vadesi geçmiş mesaj dalı ölü kod ve dilbilgisi hatalı
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:63-70`
```csharp
< 0 => $"{-daysLeft} days ago",
...
return $"{payment.Title} ({amount}) is due {when}";
```
**Sorun:**
- Filtre doğru yazıldığında (`>= today`) `daysLeft < 0` hiç oluşmaz, yani bu dal ölü kod olur.
- Dal çalışırsa "is due 3 days ago" gibi hatalı bir cümle üretir. "was due 3 days ago" veya "is overdue by 3 days" olmalı.
- Tekil/çoğul ayrımı yok: "1 days ago".

**Öneri:** Geçmiş ödemeler kapsam dışıysa dalı kaldırın. Kapsamdaysa mesajı "is overdue by N day(s)" biçiminde düzeltip test edin.

### 9. Aciliyet değerleri sihirli string ve geçmiş vadeler de "urgent"
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:48`
```csharp
string urgency = daysLeft <= 3 ? "urgent" : "normal";
```
**Sorun:** `3` sihirli bir sayı. `"urgent"` ve `"normal"` serbest string'ler. Gecikmiş ödemeler için ayrı bir seviye yok.

**Neden sorun:** İstemci string karşılaştırması yapmak zorunda kalır. Yazım hataları derleme zamanında yakalanmaz.

**Öneri:** Bir `enum ReminderUrgency { Normal, Urgent, Overdue }` tanımlayın, `JsonStringEnumConverter` ile serialize edin ve eşiği adlandırılmış bir sabit yapın (`UrgentThresholdDays`).

### 10. Sıralama deterministik değil
**Dosya:** `AutoPayOrganizer.API/Services/PaymentReminderService.cs:37`

**Sorun:** Aynı vadeli kayıtların sırası tanımsız. `Take` ile birlikte, sınırdaki kaydın dahil edilip edilmeyeceği istekten isteğe değişebilir.

**Öneri:** `.OrderBy(p => p.DueDate).ThenBy(p => p.Id)` kullanın.

### 11. Doğrulama iki yerde tekrarlanıyor
**Dosya:** `AutoPayOrganizer.API/Controllers/PaymentsController.cs:25-28` ve `AutoPayOrganizer.API/Services/PaymentReminderService.cs:25-28`

**Sorun:** Aynı aralık kontrolü hem controller'da hem serviste var. Controller ayrıca `IPaymentReminderService` arayüzü yerine somut `PaymentReminderService.MaxDaysAhead` sabitine bağımlı.

**Neden sorun:** Kural değişirse iki yer güncellenmeli. Controller arayüz soyutlamasını kısmen deliyor.

**Öneri:** Servisteki kontrolü korunma amaçlı bırakın. Controller'da ya `ArgumentOutOfRangeException`'ı `ProblemDetails`/400'e çeviren bir filtre veya middleware kullanın, ya da sabiti ortak bir `ReminderOptions` veya sabitler sınıfına taşıyın. `BadRequest(string)` yerine `ValidationProblem`/`ProblemDetails` dönmek API tutarlılığı açısından daha iyi olur.

### 12. Kullanılmayan, gölgelenen değişken (bu diff'ten önce de vardı)
**Dosya:** `AutoPayOrganizer.API/Program.cs:18` ve `:22`

**Sorun:** Dıştaki `connectionString` hiç kullanılmıyor. Lambda içinde aynı isimle tekrar tanımlanıyor.

**Öneri:** Dıştaki değişkeni lambda içinde kullanıp içtekini silin. Değer `null` ise açık bir hata fırlatın: `?? throw new InvalidOperationException(...)`.

### 13. Testte statik ve rastgele `UserId` (küçük)
**Dosya:** `AutoPayOrganizer.API.Tests/PaymentReminderServiceTests.cs:10`

**Sorun:** `Guid.NewGuid()` her çalıştırmada farklı bir değer üretir. Davranışı etkilemiyor, ama başarısız bir testi yeniden üretmeyi zorlaştırır.

**Öneri:** Sabit bir GUID kullanın, örneğin `new Guid("11111111-...")`. Ayrıca, `FakePaymentRepository.GetAllByUserAsync`'in userId'ye göre filtrelediğini doğrulayan bir "başka kullanıcının ödemesi dönmez" testi eklenebilir.

---

## Öncelik sırası
1. **#1** (filtre hatası) ve **#2** (her zaman geçen test) birlikte düzeltilmeli. Önce testi düzeltip kırmızıya düştüğünü görün, sonra filtreyi düzeltin.
2. **#4** (yetkilendirme) ve **#3** (5 mi 10 mu) netleştirilmeli.
3. **#5** ve **#6** (performans ve test kapsamı) merge öncesinde ya da hemen sonrasında ele alınmalı.
4. Diğerleri iyileştirme niteliğinde.