# Code Review: S4.diff (İndirim / Promosyon Kodu Özelliği)

**Kapsam:** Yeni eklenen `DiscountsController`, `DiscountApplyRequest`, `DiscountResult`, `IDiscountService`, `DiscountService` ve `Program.cs`'teki DI kaydı. Yerel repo bağlamı yoktu, yorumlar yalnızca diff'e dayanıyor. Bu yüzden `CartItem`, `Product` gibi entity tanımlarıyla ilgili varsayımlar ayrıca belirtildi.

---

## 🔴 Kritik / Doğruluk Hataları

### 1. `Payable`, tavan uygulanmadan önce hesaplanıyor
**Dosya:** `Services/Concrete/DiscountService.cs:198-200`

```csharp
decimal discount = subtotal * rule.Rate;
decimal payable = subtotal - discount;          // tavansız indirimle hesaplanıyor
discount = Math.Min(discount, MaxDiscountAmount); // tavan sonradan uygulanıyor
```

**Sorun:** `payable`, 500 TL tavanı uygulanmadan önceki indirimle hesaplanıyor.

**Neden sorun:** Örneğin SUMMER25 ile 4.000 TL'lik sepette indirim 1.000 TL çıkıyor. Yanıtta `Discount = 500`, `Payable = 3000` dönüyor. Doğrusu 3.500 olmalı. Hem müşteriye fazla indirim yapılıyor hem de yanıt kendi içinde tutarsız (`Subtotal - Discount != Payable`). Bu doğrudan para kaybına yol açar.

**Öneri:**
```csharp
decimal discount = Math.Min(subtotal * rule.Rate, MaxDiscountAmount);
discount = Math.Round(discount, 2, MidpointRounding.AwayFromZero);
decimal payable = subtotal - discount;
```
`Subtotal - Discount == Payable` değişmezini doğrulayan bir birim testi de eklenmeli.

---

### 2. Kullanım sayacı static ve thread-safe olmayan bir `Dictionary`, kontrol ile artırma da atomik değil
**Dosya:** `Services/Concrete/DiscountService.cs:145`, `192-202`

**Sorun:** `RedemptionCounts` tüm isteklerin paylaştığı bir `static Dictionary`. Servis scoped olsa da alan static olduğu için eşzamanlı isteklerin hepsi aynı nesneye erişiyor.

**Neden sorun:**
- `Dictionary<TKey,TValue>` eşzamanlı yazmalara karşı güvenli değil. İç yapı bozulabilir, sonsuz döngü ya da `InvalidOperationException` görülebilir.
- `TryGetValue` (192) ile `RedemptionCounts[...] = redeemed + 1` (202) arasında yarış durumu (race condition) var. Aynı anda gelen N istek aynı `redeemed` değerini okur ve `MaxRedemptions` limiti aşılır. Sayaç da kayıp güncellemeler yüzünden eksik sayar.
- Veri bellekte tutuluyor. Uygulama yeniden başlayınca sayaç sıfırlanıyor, birden fazla instance çalışırsa (scale-out) her birinin ayrı sayacı oluyor. Limit pratikte uygulanmamış oluyor.

**Öneri:** Kullanımları veritabanında tutun, örneğin bir `PromoRedemptions` tablosu. Limit kontrolünü transaction ve uygun kilitleme/unique constraint ile ya da atomik bir `UPDATE ... WHERE Count < Max` ile yapın. Geçici çözüm gerekirse en azından `ConcurrentDictionary.AddOrUpdate` kullanın ve kontrol ile artırmayı tek atomik işlemde yapın. Yine de kalıcılık sorunu çözülmüş olmaz.

---

### 3. "Apply" uç noktası hiçbir şey kalıcı hale getirmeden kotayı tüketiyor
**Dosya:** `Services/Concrete/DiscountService.cs:202`, `Controllers/DiscountsController.cs:35-46`

**Sorun:** `ApplyAsync`, indirimi sepete ya da siparişe bağlamıyor, yalnızca hesaplama yapıp dönüyor. Buna rağmen her başarılı çağrıda kullanım sayacını artırıyor.

**Neden sorun:**
- Aynı kullanıcı endpoint'i art arda çağırarak (ya da sayfayı yenileyerek) kodun tüm global kotasını harcayabilir. Bu, kötü niyetli birinin kampanyayı kolayca bitirmesine (DoS) açık.
- Öte yandan sipariş aşamasında indirimin gerçekten uygulandığını gösteren bir kayıt yok. Sipariş servisi indirimi tekrar hesaplıyorsa sayaç ile gerçek kullanım birbirinden kopuyor.

**Öneri:** Önizleme/doğrulama (`validate`/`preview`, sayaca dokunmaz) ile gerçek kullanımı (sipariş oluşturma sırasında, sipariş ile aynı transaction içinde sayacı artırır) ayırın.

---

### 4. Kişi başı kullanım sınırı yok
**Dosya:** `Services/Concrete/DiscountService.cs:192-202`

**Sorun:** Sayaç yalnızca kod bazında tutuluyor, kullanıcı bazında bir kontrol yok.

**Neden sorun:** `WELCOME10` adından anlaşıldığı kadarıyla tek kullanımlık bir hoş geldin kodu. Şu haliyle aynı kullanıcı onu 1.000 kez kullanabilir.

**Öneri:** `PromoRule`'a `MaxRedemptionsPerUser` gibi bir alan ekleyin ve kullanımları `(UserId, Code)` bazında veritabanında takip edin.

---

### 5. Yetkilendirme yok, `UserId` istemciden geliyor (IDOR)
**Dosya:** `Dtos/DiscountApplyRequest.cs:61-62`, `Controllers/DiscountsController.cs:41`

**Sorun:** Controller'da `[Authorize]` yok ve `UserId` istek gövdesinden okunuyor.

**Neden sorun:** Herhangi bir istemci başka bir kullanıcının ID'sini gönderebilir. Böylece o kullanıcının sepet tutarını öğrenebilir (`Subtotal` yanıtta dönüyor) ve onun adına kod kotasını tüketebilir.

**Öneri:** Endpoint'e `[Authorize]` ekleyin. `UserId`'yi DTO'dan kaldırıp kimliği doğrulanmış kullanıcının claim'inden okuyun (`User.FindFirst(ClaimTypes.NameIdentifier)`).

---

## 🟠 Önemli Tasarım / Kalite Sorunları

### 6. Aktif promosyon kodlarının hepsi herkese açık listeleniyor
**Dosya:** `Controllers/DiscountsController.cs:24-33`

**Sorun:** `GET api/discounts/codes`, geçerli tüm promosyon kodlarını kimlik doğrulaması olmadan döndürüyor.

**Neden sorun:** Hedefli ya da gizli kampanya kodları da (örneğin yalnızca belirli müşterilere verilen kodlar) herkese ifşa oluyor. Kod tahmin etmeye bile gerek kalmıyor.

**Öneri:** Bu endpoint gerçekten gerekiyorsa admin rolüyle sınırlandırın (`[Authorize(Roles = "Admin")]`). Gerekmiyorsa kaldırın.

---

### 7. İş mantığı controller'a sızmış, interface değiştirilebilir bir `Dictionary` açığa çıkarıyor
**Dosya:** `Services/Abstraction/IDiscountService.cs:123`, `Controllers/DiscountsController.cs:27-30`

**Sorun:** Interface, `Dictionary<string, PromoRule> Rules` özelliğini doğrudan sunuyor. "Aktif kod" filtresi de controller'da yazılmış.

**Neden sorun:**
- Tüketiciler kural sözlüğünü değiştirebilir (`Rules["X"] = ...`, `Rules.Clear()`).
- "Aktif kod" kuralı iki yerde tanımlanmış ve iki tanım tutarsız (bkz. madde 8).
- Kurallar koda gömülü. Yeni bir kampanya için deploy gerekiyor.

**Öneri:** Interface'e `IReadOnlyCollection<string> GetActiveCodes()` gibi bir metot ekleyin ve filtreyi serviste yapın. `Rules`'u private yapın ya da `IReadOnlyDictionary` olarak sunun. Orta vadede kuralları veritabanına veya konfigürasyona taşıyın.

---

### 8. Son kullanma tarihi kontrolü iki yerde tutarsız
**Dosya:** `Controllers/DiscountsController.cs:29` ve `Services/Concrete/DiscountService.cs:186`

**Sorun:** Controller `ExpiresOnUtc > now` koşulunu kullanıyor, servis ise `UtcNow <= ExpiresOnUtc` koşulunu.

**Neden sorun:** Tam son kullanma anında kod listede görünmüyor ama uygulanabiliyor. Etkisi küçük olsa da madde 7'deki kural tekrarının somut bir sonucu.

**Öneri:** Kontrolü tek bir yerde tanımlayın, örneğin `PromoRule.IsActive(DateTime nowUtc)`. Test edilebilirlik için `DateTime.UtcNow` yerine `TimeProvider` enjekte edin.

---

### 9. `int` alan üzerindeki `[Required]` hiçbir şey yapmıyor
**Dosya:** `Dtos/DiscountApplyRequest.cs:61-62`

**Sorun:** `int` bir değer tipi ve hiçbir zaman null olmaz. Alan gönderilmezse değeri `0` olur ve `[Required]` doğrulamayı geçer.

**Neden sorun:** Geliştiriciye yanlış bir güvence veriyor, `UserId = 0` ile gelen istekler sessizce işleniyor.

**Öneri:** `[Range(1, int.MaxValue)]` kullanın ya da tipi `int?` yapıp `[Required]` ile birlikte kullanın. Ancak madde 5 uygulanırsa bu alan zaten kalkmalı.

---

### 10. Birleştirilmiş koşul ve belirsiz isimlendirme (`flag`)
**Dosya:** `Services/Concrete/DiscountService.cs:186-190`

**Sorun:** İki ayrı ret sebebi (süre dolmuş / tutar yetersiz) `flag` adlı anlamsız bir değişkende birleştirilmiş ve tek, belirsiz bir mesaj dönüyor.

**Neden sorun:** Okunabilirlik düşüyor. Kullanıcı da neden reddedildiğini anlayamıyor, örneğin "sepete ne kadar daha eklemeliyim?" sorusuna cevap alamıyor.

**Öneri:** İki kontrolü ayrı ayrı yazın ve ayrı mesajlar döndürün, örneğin `"Bu kod için minimum sepet tutarı {rule.MinSubtotal:C}."`. `flag` gibi isimlerden kaçının.

---

### 11. Tutarlar yuvarlanmıyor
**Dosya:** `Services/Concrete/DiscountService.cs:178`, `198`

**Sorun:** `subtotal * rule.Rate` sonucu birçok ondalık basamak içerebilir. Örneğin 0,10 oranında 3 basamak çıkabilir, farklı oranlarda daha fazlası.

**Neden sorun:** Kuruş altı değerler istemciye ve muhtemelen sipariş tarafına gidiyor, toplam ve fatura farklarına yol açabilir.

**Öneri:** Para tutarlarını belirlenmiş bir kuralla 2 basamağa yuvarlayın: `Math.Round(x, 2, MidpointRounding.AwayFromZero)`.

---

## 🟡 Küçük Sorunlar (Nit)

### 12. `c.Product` null olabilir
**Dosya:** `Services/Concrete/DiscountService.cs:170`, `178`

`Product` navigasyonu nullable ise (silinmiş ürün, opsiyonel FK) `c.Product.Price` satırında `NullReferenceException` oluşabilir. Entity tanımı diff'te yok, bu yüzden bu yalnızca olası bir risk. Ayrıca tüm `Product` entity'sini çekmek yerine toplamı veritabanında hesaplamak daha verimli olur:
```csharp
var subtotal = await _context.CartItems
    .Where(c => c.UserId == userId)
    .SumAsync(c => c.Product.Price * c.Quantity);
```
Boş sepet kontrolü için ayrıca `AnyAsync` kullanılabilir.

### 13. `ModelState.IsValid` kontrolü gereksiz
**Dosya:** `Controllers/DiscountsController.cs:38-39`

`[ApiController]` attribute'u geçersiz modelde otomatik olarak 400 döndürür. Bu kontrol ölü kod.

### 14. Serviste fırlatılan `ArgumentException` 500'e dönüşür
**Dosya:** `Services/Concrete/DiscountService.cs:162-165`

Model doğrulaması bu durumu şu an engelliyor. Ancak servis başka bir yerden çağrılırsa ya da doğrulama değişirse istemci 500 alır. Davranış diğer ret yollarıyla tutarlı olsun diye `Rejected(...)` döndürmek ya da global bir exception handler ile 400'e eşlemek daha uygun olur.

### 15. Kod ön işleme tutarsızlığı
**Dosya:** `Dtos/DiscountApplyRequest.cs:65`, `Services/Concrete/DiscountService.cs:180`

`StringLength(32, MinimumLength = 3)` trim'den önce uygulanıyor. Örneğin `"  A "` uzunluk kontrolünü geçiyor ama trim sonrası tek karakter kalıyor. Etkisi düşük, ama normalizasyon tek bir yerde yapılmalı.

### 16. Gereksiz boş satırlar
**Dosya:** `Program.cs:97-101`

DI kayıtları ile `AddControllers` arasında art arda 5 boş satır var. Bunlar önceden de vardı, düzenlenebilir.

---

## Özet

| # | Önem | Konu |
|---|------|------|
| 1 | 🔴 | `Payable` tavansız indirimle hesaplanıyor (para kaybı) |
| 2 | 🔴 | Static `Dictionary` sayacı: thread-safe değil, yarış durumu var, kalıcı değil |
| 3 | 🔴 | "Apply" hiçbir şey kalıcı yapmadan kotayı tüketiyor (DoS) |
| 4 | 🔴 | Kişi başı kullanım sınırı yok |
| 5 | 🔴 | Yetkilendirme yok, `UserId` gövdeden geliyor (IDOR) |
| 6 | 🟠 | Tüm promosyon kodları herkese açık listeleniyor |
| 7 | 🟠 | Değiştirilebilir `Rules` sunuluyor, iş mantığı controller'da |
| 8 | 🟠 | Son kullanma kontrolü iki yerde ve tutarsız |
| 9 | 🟠 | `int` üzerindeki `[Required]` etkisiz |
| 10 | 🟠 | `flag` isimlendirmesi ve birleştirilmiş ret mesajı |
| 11 | 🟠 | Para tutarları yuvarlanmıyor |
| 12–16 | 🟡 | Null riski, gereksiz kontrol, exception→500, trim tutarsızlığı, boş satırlar |

**Genel değerlendirme:** Bu haliyle merge edilmemeli. 1 numaralı hesaplama hatası doğrudan gelir kaybına yol açar. 2–5 numaralı maddeler ise kullanım limitlerini ve güvenliği fiilen geçersiz kılıyor. Asıl yapılması gereken: kullanım takibini veritabanına taşımak, önizleme ile gerçek kullanımı ayırmak ve kimliği doğrulanmış kullanıcıyı kullanmak. Hesaplama için (tavan, yuvarlama, sınır tarihleri) birim testleri de eklenmeli.