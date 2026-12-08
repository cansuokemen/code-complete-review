# Code review: S4.diff (Discount özelliği)

Diff altı dosyayı kapsıyor: yeni `DiscountsController`, iki DTO, `IDiscountService`, `DiscountService` ve `Program.cs`'teki DI kaydı. Satır numaraları yeni dosyadaki satırları gösteriyor. Yerel repo bağlamı olmadığı için `OrderService` ve `CartItems` gibi diff dışındaki parçalar hakkındaki çıkarımlar varsayım olarak işaretlendi.

---

## 🔴 Kritik / Doğruluk

### 1. Ödenecek tutar, üst sınır uygulanmamış indirimle hesaplanıyor
**Dosya:** `Services/Concrete/DiscountService.cs:65-67`
```csharp
decimal discount = subtotal * rule.Rate;
decimal payable = subtotal - discount;          // sınırsız indirimle hesaplanıyor
discount = Math.Min(discount, MaxDiscountAmount); // sınır sonradan uygulanıyor
```
**Sorun:** `payable`, `MaxDiscountAmount` sınırı uygulanmadan önce hesaplanıyor.
**Neden sorun:** Örneğin `SUMMER25` ve 4000 TL'lik sepet: dönen `Discount` 500 ama `Payable` 3000 oluyor, olması gereken 3500. Müşteriden 500 TL eksik tahsil edilir. Ayrıca `Subtotal - Discount != Payable` olduğu için yanıt kendi içinde tutarsız.
**Öneri:** Önce sınırı uygulayın, sonra `payable`'ı hesaplayın:
```csharp
var discount = Math.Min(Math.Round(subtotal * rule.Rate, 2, MidpointRounding.AwayFromZero), MaxDiscountAmount);
var payable = subtotal - discount;
```
Bu sınır davranışı için bir birim testi de ekleyin.

### 2. Statik ve thread-safe olmayan `Dictionary` ile kullanım sayacında race condition
**Dosya:** `Services/Concrete/DiscountService.cs:12`, `59-69`
**Sorun:** `RedemptionCounts` statik bir `Dictionary<string,int>`. Servis Scoped olsa da bu sözlüğü bütün istekler eşzamanlı paylaşıyor. Okuma (`TryGetValue`), limit kontrolü ve yazma (`[key] = redeemed + 1`) atomik değil.
**Neden sorun:**
- `Dictionary`'ye eşzamanlı yazmak iç yapıyı bozabilir. Bu durumda exception, kaybolan güncelleme, hatta sonsuz döngüde %100 CPU görülebilir.
- Check-then-act yarışı yüzünden `MaxRedemptions` limiti aşılabilir.
- Sayaç bellekte duruyor: uygulama yeniden başlayınca sıfırlanıyor. Birden fazla instance (load balancer veya scale-out) varsa her instance kendi sayacını tutuyor, limitin anlamı kalmıyor.

**Öneri:** Kullanımları veritabanında tutun (ör. bir `DiscountRedemptions` tablosu). Limit kontrolünü transaction ile, unique constraint ile ya da atomik bir `UPDATE ... WHERE Count < Max` sorgusuyla yapın. Geçici bir çözüm gerekiyorsa en azından `ConcurrentDictionary.AddOrUpdate` ve limit kontrolü için bir lock kullanın. Ama kalıcı çözüm bu değil.

### 3. `apply` çağrısı kodu "harcıyor", ama indirim siparişe bağlanmıyor
**Dosya:** `Services/Concrete/DiscountService.cs:69`, `Controllers/DiscountsController.cs:35-46`
**Sorun:** `ApplyAsync` her başarılı çağrıda sayacı artırıyor, ancak sonuç hiçbir yerde saklanmıyor. Sepete, siparişe ya da `OrderService`'e bağlanmıyor (diff'te böyle bir bağlantı görünmüyor).
**Neden sorun:**
- Aynı kullanıcı endpoint'i tekrar tekrar çağırarak kodun tüm kotasını sipariş vermeden tüketebilir. Bu, kampanyaya karşı kolay bir DoS.
- Kullanıcı başına kullanım sınırı yok. `WELCOME10` gibi bir "hoş geldin" kodu aynı kişi tarafından sınırsız kullanılabilir.
- İndirim gerçek ödemeye yansımıyorsa endpoint yalnızca hesaplama yapıyor, ama kotayı yine de düşürüyor.

**Öneri:** İşlemi ikiye ayırın. "Önizleme/doğrulama" yan etkisiz olsun. Kullanım sayımı sipariş oluşturulduğu anda, aynı transaction içinde yapılsın. Kullanıcı başına limit (`userId + code` unique) ekleyin.

---

## 🔴 Güvenlik

### 4. `UserId` istek gövdesinden alınıyor (IDOR) ve yetkilendirme yok
**Dosya:** `Dtos/DiscountApplyRequest.cs:8-9`, `Controllers/DiscountsController.cs:36-41`
**Sorun:** Kullanıcı kimliği client'ın gönderdiği `request.UserId` ile belirleniyor. Controller'da `[Authorize]` da yok.
**Neden sorun:** Herhangi biri başka bir kullanıcının ID'sini göndererek o kullanıcının sepet tutarını (`Subtotal`) öğrenebilir. Ayrıca başkası adına kod kotası tüketebilir.
**Öneri:** `[Authorize]` ekleyin ve `UserId`'yi kimliği doğrulanmış kullanıcının claim'lerinden alın (`User.FindFirstValue(ClaimTypes.NameIdentifier)`). `UserId` alanını DTO'dan kaldırın.

### 5. Tüm aktif promosyon kodları herkese açık listeleniyor
**Dosya:** `Controllers/DiscountsController.cs:18-27`
**Sorun:** `GET api/discounts/codes`, kimlik doğrulama olmadan tüm geçerli kodları döndürüyor.
**Neden sorun:** Promosyon kodları genelde gizli ya da hedefli dağıtılır. Bu endpoint kodların hepsini ifşa ediyor.
**Öneri:** Endpoint gerçekten gerekliyse yalnızca admin rolüne açın (`[Authorize(Roles = "Admin")]`). Gerekli değilse kaldırın.

---

## 🟠 Tasarım / Kod kalitesi

### 6. Arayüz değiştirilebilir bir `Dictionary` dışarı açıyor, iş mantığı controller'a taşmış
**Dosya:** `Services/Abstraction/IDiscountService.cs:9`, `Services/Concrete/DiscountService.cs:21-25`, `Controllers/DiscountsController.cs:22-24`
**Sorun:** `Rules`, `Dictionary<string, PromoRule>` olarak public. Controller bu sözlüğü doğrudan sorgulayıp "aktif kod" mantığını kendisi uyguluyor.
**Neden sorun:**
- Tüketen her kod kuralları ekleyebilir, silebilir, değiştirebilir. Bu kapsüllemeyi bozuyor.
- "Aktif" tanımı iki yerde tekrar ediyor ve iki yer birbiriyle tutarsız: controller `ExpiresOnUtc > now`, servis `UtcNow <= ExpiresOnUtc` kullanıyor, yani sınır anında farklı sonuç çıkıyor. Controller kotası dolmuş kodları da "aktif" sayıyor.

**Öneri:** Arayüze `IReadOnlyCollection<string> GetActiveCodes()` gibi bir metot ekleyin ve mantığı tek yerde, serviste toplayın. Gerekirse `IReadOnlyDictionary` döndürün.

### 7. Kurallar kod içine gömülü ve her istekte yeniden oluşturuluyor
**Dosya:** `Services/Concrete/DiscountService.cs:21-25`
**Sorun:** Kodlar, oranlar ve son kullanma tarihleri koda gömülü. `Rules` instance property olduğu için Scoped servis her istekte bu sözlüğü yeniden oluşturuyor.
**Neden sorun:** Kampanya eklemek ya da değiştirmek deploy gerektiriyor. Ayrıca gereksiz bellek tahsisi oluyor.
**Öneri:** Kuralları veritabanından ya da `IOptions<PromoOptions>` ile konfigürasyondan okuyun. Statik kalacaksa `static readonly` ve read-only yapın.

### 8. Servis içinde yakalanmayan `ArgumentException` 500'e dönüşüyor
**Dosya:** `Services/Concrete/DiscountService.cs:29-32`
**Sorun:** Boş kod gelirse `ArgumentException` fırlatılıyor ve controller bunu yakalamıyor. Bugün `[Required]` attribute'u bunu engelliyor, ama servis başka bir yerden çağrılırsa ya da validasyon değişirse istemci 500 alır.
**Öneri:** Diğer hatalarla tutarlı olarak `Rejected("Promosyon kodu boş olamaz.", 0m)` döndürün. Ya da global bir exception handler ile 400'e eşleyin.

### 9. Ucuz kod doğrulaması, veritabanı sorgusundan sonra yapılıyor
**Dosya:** `Services/Concrete/DiscountService.cs:34-51`
**Sorun:** Kodun geçerli olup olmadığı sepet sorgusundan sonra kontrol ediyor.
**Neden sorun:** Geçersiz kodlarla yapılan her istek gereksiz bir DB sorgusu tetikliyor. Bu, kaba kuvvetle kod denemeyi de ucuzlatıyor.
**Öneri:** `Trim`, `Rules.TryGetValue` ve süre kontrolünü sorgudan önce yapın. Sepet sorgusunu ancak bunlar geçerse çalıştırın. Bunun yanında rate limiting de eklemeyi düşünün.

### 10. `flag` değişken adı ve birleştirilmiş hata mesajı
**Dosya:** `Services/Concrete/DiscountService.cs:53-57`
**Sorun:** `flag` adı hiçbir şey anlatmıyor. İki farklı ret nedeni (süre dolmuş, tutar yetersiz) tek bir mesajda birleştirilmiş.
**Neden sorun:** Okunabilirliği düşürüyor. Kullanıcı neden reddedildiğini anlayamıyor; örneğin sepete ürün eklemesi gerektiğini bilemiyor.
**Öneri:** `isExpired` ve `meetsMinimum` diye iki ayrı kontrol yapın ve her biri için ayrı mesaj döndürün. Yetersiz tutar mesajında minimum tutarı da belirtin.

### 11. İndirim tutarı yuvarlanmıyor
**Dosya:** `Services/Concrete/DiscountService.cs:65`
**Sorun:** `subtotal * rule.Rate`, ikiden fazla ondalık basamak üretebilir (ör. 99.99 × 0.25 = 24.9975).
**Neden sorun:** Para tutarları istemcide, DB'de ve ödeme sağlayıcısında farklı yuvarlanabilir. Kuruş farkları ortaya çıkar.
**Öneri:** `Math.Round(..., 2, MidpointRounding.AwayFromZero)` kullanın veya projedeki yuvarlama politikasını uygulayın.

### 12. Değer tipinde `[Required]` etkisiz
**Dosya:** `Dtos/DiscountApplyRequest.cs:7-8`
**Sorun:** `int UserId` üzerindeki `[Required]` hiçbir şey yapmıyor. Alan gönderilmezse değer `0` olur ve validasyondan geçer.
**Öneri:** 4 numaralı maddeye göre bu alan zaten DTO'dan kaldırılmalı. Kalacaksa `int?` ile `[Required]` ya da `[Range(1, int.MaxValue)]` kullanın.

---

## 🟡 Küçük notlar

- **`Controllers/DiscountsController.cs:38-39`:** `[ApiController]` model validasyonunu zaten otomatik yapıp 400 döndürüyor, bu yüzden `if (!ModelState.IsValid)` kontrolü gereksiz.
- **`Controllers/DiscountsController.cs:24-27`:** Lazy bir LINQ sorgusu döndürülüyor. Bu sorgu statik olmayan bir sözlüğe bağlı olduğu için şu an güvenli. Yine de `.ToList()` ile materyalize etmek niyeti daha açık gösterir.
- **`Services/Concrete/DiscountService.cs:45`:** `c.Product` null olursa (ör. ilişki opsiyonelse ya da ürün silinmişse) `NullReferenceException` oluşur. İlişkinin zorunlu olduğundan emin olun. Ayrıca toplamı DB tarafında hesaplamak (`SumAsync`) `Include` ihtiyacını ortadan kaldırır.
- **`Program.cs:22`:** Kaydın kendisi doğru. Ancak servis Scoped olmasına rağmen statik paylaşılan bir state tutuyor (bkz. 2. madde). Bu, yaşam süresi beklentisiyle çelişiyor. Kaydın altındaki boş satırlar da temizlenebilir.
- **Testler:** Diff'te hiç test yok. En azından şu durumlar test edilmeli: sınır uygulanan indirim (1. madde), süre sınırı, minimum tutar, kullanım limiti ve boş sepet.

---

## Özet

| # | Önem | Konu |
|---|------|------|
| 1 | Kritik | `Payable` sınırsız indirimle hesaplanıyor, müşteriden eksik tahsilat |
| 2 | Kritik | Statik ve thread-safe olmayan sayaç: race condition, kalıcı değil, scale-out'ta çalışmaz |
| 3 | Kritik | `apply` kotayı yan etkiyle tüketiyor, kullanıcı başına limit yok |
| 4 | Güvenlik | `UserId` client'tan alınıyor (IDOR), `[Authorize]` yok |
| 5 | Güvenlik | Tüm promosyon kodları herkese açık listeleniyor |
| 6–12 | Orta | Kapsülleme, gömülü kurallar, hata yönetimi, sorgu sırası, adlandırma, yuvarlama, etkisiz `[Required]` |

**Öneri:** Bu haliyle birleştirilmemeli. Önce 1–5 numaralı maddeler düzeltilmeli.