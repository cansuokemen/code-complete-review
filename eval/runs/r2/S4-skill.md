# Code Complete review: S4.diff (indirim kodu uygulama)

## Özet
- Bulgu sayısı: Kritik 3, Önemli 3, Öneri 5, Soru 0
- En önemli 3 bulgu:
  1. `payable`, 500 TL'lik indirim tavanı uygulanmadan hesaplanıyor. Tavanı aşan sepette müşteri indirimin tamamını alıyor; örneğin 4000 TL'de 3500 yerine 3000 TL ödüyor.
  2. Static `RedemptionCounts` sözlüğü kilitsiz okunup yazılıyor. Eşzamanlı isteklerde sözlük bozulabilir ve `MaxRedemptions` aşılabilir.
  3. Sayaç her `apply` çağrısında artıyor ve bir siparişe ya da kullanıcıya bağlı değil. Tek bir istemci kodun kotasını sipariş vermeden bitirebilir.

## Bulgular

### [Kritik] `discount` iki anlam taşıyor, `payable` tavansız değerle hesaplanıyor
- **Yer:** `Services/Concrete/DiscountService.cs:65-67`
- **İlke:** `General Issues in Using Variables › Using Each Variable for Exactly One Purpose`
- **Ayrıca:** `Organizing Straight-Line Code › Statements That Must Be in a Specific Order`
- **Gördüğüm:** Sıra şöyle: `discount = subtotal * rule.Rate;` → `payable = subtotal - discount;` → `discount = Math.Min(discount, MaxDiscountAmount);`. Aynı değişken önce ham indirimi, sonra tavanlı indirimi tutuyor ve `payable` ham değerle hesaplanıyor.
- **Neden sorun:** Tavan devreye girdiği her sepette sonuç yanlış. `SUMMER25` ile 4000 TL'lik sepette ham indirim 1000, dönen `Discount` 500 olur, ama `Payable` 3000 çıkar (doğrusu 3500). Müşteriye 500 TL fazla indirim yapılmış olur, yanıtta da `Subtotal - Discount != Payable` olur. Yani `MaxDiscountAmount` ödenecek tutara hiç yansımıyor.
- **Öneri:** Her değeri tek amaçla ve doğru sırada hesaplayın:
  ```csharp
  decimal discount = Math.Min(subtotal * rule.Rate, MaxDiscountAmount);
  decimal payable = subtotal - discount;
  ```

### [Kritik] Static `RedemptionCounts` kilitsiz paylaşılıyor, kontrol ile artırım arasında yarış var
- **Yer:** `Services/Concrete/DiscountService.cs:12`, `:59-60`, `:69`
- **İlke:** `Unusual Data Types › Global Data`
- **Gördüğüm:** `private static readonly Dictionary<string, int> RedemptionCounts`. `readonly` yalnızca referansı sabitliyor, içerik değiştirilebilir. Servis scoped ama alan static, dolayısıyla tüm eşzamanlı istekler aynı sözlüğü kullanıyor. Okuma (`TryGetValue`), limit kontrolü (`redeemed >= rule.MaxRedemptions`) ve yazma (`RedemptionCounts[normalizedCode] = redeemed + 1`) ayrı adımlar ve aralarında kilit ya da atomik işlem yok.
- **Neden sorun:** `Dictionary` eşzamanlı yazmaya dayanıklı değil. Aynı anda gelen iki yazma iç yapıyı bozabilir, exception fırlatabilir ya da bir artırımı kaybedebilir. Limit sınırında iki istek aynı `redeemed = 249` değerini okursa ikisi de kontrolü geçer ve `SUMMER25` 250 limitini aşar.
- **Öneri:** Kontrol ile artırmayı tek bir `lock` içine alın ya da `ConcurrentDictionary` ile atomik bir "limit altındaysa artır" işlemi yazın. Limit kalıcı olacaksa sayacı veritabanında `UPDATE ... SET Count = Count + 1 WHERE Code = @c AND Count < @max` ile tutun (bkz. sıradaki Önemli bulgu).

### [Önemli] `Rules`, servisin değiştirilebilir iç sözlüğünü arayüzden dışarı açıyor
- **Yer:** `Services/Abstraction/IDiscountService.cs:9`, `Services/Concrete/DiscountService.cs:21-25`, `Controllers/DiscountsController.cs:22-24`
- **İlke:** `Working Classes › Good Class Interfaces`
- **Ayrıca:** `Table-Driven Methods › Direct Access Tables`
- **Gördüğüm:** Arayüz `Dictionary<string, PromoRule> Rules { get; }` sunuyor. Controller bu sözlüğün `Key` ve `Value.ExpiresOnUtc` alanlarını doğrudan sorguluyor. Sabit bir kural tablosu olduğu halde instance başlatıcısıyla kuruluyor, bu yüzden scoped kayıtla her istekte yeniden oluşuyor.
- **Neden sorun:** Arayüzü kullanan her kod `Rules.Add`, `Rules.Remove` ya da `Rules["X"] = ...` çağırabilir. Bunu yaptığı istekte `ApplyAsync` uydurma bir kodu kabul eder ya da geçerli bir kodu reddeder. Servis kendi kural kümesini koruyamıyor. Controller da servisin iç temsiline (sözlük, büyük/küçük harf duyarsız karşılaştırıcı, `PromoRule` alanları) bağlanmış oluyor.
- **Öneri:** Tabloyu serviste `private static readonly` ve değişmez tutun (`FrozenDictionary` ya da `IReadOnlyDictionary`). Arayüzde sözlük yerine `IReadOnlyCollection<string> GetActiveCodes(DateTime nowUtc)` gibi bir işlem sunun.

### [Önemli] Kullanım limiti yalnızca süreç belleğinde tutuluyor
- **Yer:** `Services/Concrete/DiscountService.cs:12`, `:59`, `:69`
- **İlke:** `General Issues in Using Variables › Persistence`
- **Gördüğüm:** `MaxRedemptions` limitini denetleyen sayaç yalnızca bellekteki static sözlükte duruyor. Kalıcı bir karşılığı yok.
- **Neden sorun:** Uygulama yeniden başlatılınca ya da yeniden yüklenince sayaçlar sıfırlanır ve limiti dolmuş `WELCOME10` yeniden 1000 kez kullanılabilir. Birden çok örnek (instance) çalışıyorsa her örnek kendi sayacını tutar, gerçek limit örnek sayısıyla çarpılır.
- **Öneri:** Sayacı veritabanında, kod başına bir satırda tutun ve koşullu artırın. Süreç içi sayaç bilinçli bir tercihse, limitin örnek başına ve yeniden başlatmaya kadar geçerli olduğunu belgeleyin.

### [Öneri] "Kod aktif mi" kararı iki yerde, farklı sınırla yazılmış
- **Yer:** `Controllers/DiscountsController.cs:23`, `Services/Concrete/DiscountService.cs:53`
- **İlke:** `Design in Construction › Design Building Blocks: Heuristics`
- **Gördüğüm:** Controller aktif kodları `r.Value.ExpiresOnUtc > now` ile listeliyor. Servis kodu `DateTime.UtcNow <= rule.ExpiresOnUtc` ile kabul ediyor.
- **Neden sorun:** Son kullanma anında `GET codes` kodu listelemiyor ama `POST apply` kabul ediyor. Aynı iş kuralının iki kopyası şimdiden birbirinden ayrışmış. Kural değişirse (ör. gün sonuna kadar geçerli) iki yerin de güncellenmesi gerekecek.
- **Öneri:** Kontrolü serviste tek bir metotta toplayın (`IsActive(PromoRule rule, DateTime nowUtc)`). Hem `GetActiveCodes` hem `ApplyAsync` bu metodu kullansın.

### [Öneri] Kampanya kuralları ve indirim tavanı koda gömülü
- **Yer:** `Services/Concrete/DiscountService.cs:10`, `:21-25`
- **İlke:** `General Issues in Using Variables › Binding Time`
- **Gördüğüm:** Kodlar, oranlar, minimum tutarlar, son kullanma tarihleri (`2027-06-30`, `2027-12-31`), limitler ve `MaxDiscountAmount = 500m` kaynak kodda literal olarak yazılmış.
- **Neden sorun:** Yeni kampanya eklemek, `SUMMER25`'in tarihini uzatmak ya da limiti değiştirmek için derleme ve dağıtım gerekiyor. Bu değerler iş tarafının sık değiştirdiği değerler.
- **Öneri:** Kuralları `IOptions<PromoOptions>` üzerinden config'den ya da veritabanından okuyun. Kodda kalacaksa en azından tek bir değişmez static tabloda toplayın.

### [Öneri] `flag` adı koşulun ne sorduğunu söylemiyor
- **Yer:** `Services/Concrete/DiscountService.cs:53-54`
- **İlke:** `The Power of Variable Names › Naming Specific Types of Data`
- **Gördüğüm:** `bool flag = DateTime.UtcNow <= rule.ExpiresOnUtc && subtotal >= rule.MinSubtotal;` ve hemen ardından `if (!flag)`.
- **Neden sorun:** `!flag` dalını okuyan biri neyin yanlış olduğunu anlamak için bir önceki satırdaki ifadeyi çözmek zorunda kalıyor. Bool değişkenin adı doğru olduğunda neyin geçerli olduğunu söylemeli.
- **Öneri:** `bool isEligible` (ya da `isActiveAndAboveMinimum`) adını kullanın. Süre ve tutar kontrollerini ayırırsanız kullanıcıya hangi nedenle reddedildiğini de söyleyebilirsiniz.

### [Öneri] `int UserId` üzerindeki `[Required]` hiçbir zaman başarısız olmuyor
- **Yer:** `Dtos/DiscountApplyRequest.cs:7-8`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `[Required(ErrorMessage = "Kullanıcı ID boş bırakılamaz.")] public int UserId`.
- **Neden sorun:** `int` null olamaz. Gövdede `userId` yoksa değer 0 olur, `-5` gelirse o da geçer. İstek 400 yerine "Sepet boş." mesajıyla 422 alır ve tanımlanan hata mesajı hiçbir zaman üretilmez.
- **Öneri:** `[Range(1, int.MaxValue)]` ekleyin ya da `int? UserId` ile `[Required]` kullanın. Daha iyisi, kullanıcıyı gövdeden değil kimlik bilgisinden alın (bkz. doğruluk bulgusu).

### [Öneri] `[ApiController]` varken elle yazılmış `ModelState` kontrolü hiç çalışmıyor
- **Yer:** `Controllers/DiscountsController.cs:32-33`
- **İlke:** `Defensive Programming › Being Defensive About Defensive Programming`
- **Gördüğüm:** Sınıf `[ApiController]` ile işaretli (satır 8). `Apply` yine de `if (!ModelState.IsValid) return BadRequest(ModelState);` ile başlıyor.
- **Neden sorun:** `[ApiController]`, model geçersizse 400 yanıtını action çalışmadan döndürür, yani bu dal hiçbir istekte çalışmıyor. Okuyan kişi doğrulama yanıtının bu satırda üretildiğini sanır.
- **Öneri:** Satır 32-33'ü silin.

## İlkeye bağlanmayan doğruluk bulguları

### [Kritik] Kullanım her `apply` çağrısında sayılıyor, siparişe ya da kullanıcıya bağlı değil
- **Yer:** `Services/Concrete/DiscountService.cs:69`, `Controllers/DiscountsController.cs:35`
- **Gördüğüm:** Her başarılı `ApplyAsync` çağrısı sayacı artırıyor. Sonuç yalnızca bir hesap yanıtı; indirim bir siparişe yazılmıyor ve kullanıcı başına kullanım kontrolü yok.
- **Neden sorun:** Aynı kullanıcı aynı sepetle `POST api/discounts/apply` isteğini tekrar tekrar gönderip `WELCOME10`'un 1000'lik kotasını hiç sipariş vermeden tüketebilir. Kod herkes için kullanılamaz hale gelir. Aynı kullanıcı bir kodu sınırsız kez de kullanabilir.
- **Öneri:** `apply` bir önizlemeyse sayacı burada artırmayın. Kullanımı sipariş oluşturulurken, `(UserId, Code)` üzerinde tekil bir kayıtla ve aynı transaction içinde artırın.

### [Önemli] `UserId` istek gövdesinden alınıyor, kodlar kimlik sorulmadan listeleniyor
- **Yer:** `Controllers/DiscountsController.cs:18-27`, `:35`; `Dtos/DiscountApplyRequest.cs:8`
- **Gördüğüm:** Controller'da `[Authorize]` yok. `Apply`, istemcinin gönderdiği `request.UserId` ile çalışıyor. `GetActiveCodes`, minimum tutar şartı olanlar dahil tüm aktif kodları döndürüyor.
- **Neden sorun:** Global bir yetkilendirme politikası olsa bile, giriş yapmış her kullanıcı başka birinin `UserId`'sini göndererek onun sepet tutarını (`Subtotal`) görebilir ve onun adına kod kotası tüketebilir. Henüz duyurulmamış kodlar da herkese açık.
- **Öneri:** `[Authorize]` ekleyin, `userId`'yi `User` claim'inden alıp DTO'dan çıkarın. `codes` uç noktasını yetkiyle sınırlayın ya da kaldırın.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 1 |
| Working Classes | çalıştı | 1 |
| High-Quality Routines | çalıştı | 0 |
| Defensive Programming | çalıştı | 2 |
| General Issues in Using Variables | çalıştı | 3 |
| The Power of Variable Names | çalıştı | 1 |
| Fundamental Data Types | çalıştı | 0 |
| Unusual Data Types | çalıştı | 1 |
| Organizing Straight-Line Code | çalıştı | 0 |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | atlandı: diff'te döngü yok | - |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | çalıştı | 0 |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff test kodu içermiyor | - |
| Refactoring | atlandı: taşıma/yeniden adlandırma yok, yeni özellik | - |
| Code-Tuning Strategies | atlandı: performans iddiası yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol ya da büyük veri işlemi yok | - |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | atlandı: yorum eklenmemiş, karmaşık kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction; Metaphors for a Richer Understanding of Software Development; Measure Twice, Cut Once: Upstream Prerequisites; Key Construction Decisions; The Pseudocode Programming Process; The Software-Quality Landscape; Collaborative Construction; Debugging; How Program Size Affects Construction; Managing Construction; Integration; Programming Tools; Personal Character; Where to Find More Information.