# Code Complete review: S4.diff (indirim kodu özelliği)

## Özet
- Bulgu sayısı: Kritik 2, Önemli 3, Öneri 2, Soru 2
- En önemli 3 bulgu:
  - `payable`, indirim 500'e kırpılmadan önce hesaplanıyor. Müşteri sınırın üzerinde indirim alıyor ve yanıttaki tutarlar birbirini tutmuyor.
  - `RedemptionCounts` kilitsiz bir `static Dictionary`. Eşzamanlı isteklerde `MaxRedemptions` aşılabilir ve sözlük bozulabilir.
  - Her başarılı `Apply` çağrısı, sipariş verilmeden global kullanım hakkı tüketiyor. Kodun limiti satın alma yapılmadan bitirilebilir.

## Bulgular

### [Kritik] İndirim üst sınırı `payable` hesaplandıktan sonra uygulanıyor
- **Yer:** `Services/Concrete/DiscountService.cs:65-67`
- **İlke:** `Organizing Straight-Line Code › Statements That Must Be in a Specific Order`
- **Ayrıca:** `General Issues in Using Variables › Using Each Variable for Exactly One Purpose`
- **Gördüğüm:** Kod `discount = subtotal * rule.Rate;`, sonra `payable = subtotal - discount;`, en son `discount = Math.Min(discount, MaxDiscountAmount);` sırasıyla çalışıyor. `discount` önce sınırsız, sonra sınırlı indirimi tutuyor. `payable` ise sınırsız değerden hesaplanıyor.
- **Neden sorun:** 10.000 TL'lik sepette `SUMMER25` ile yanıt `Discount = 500`, `Payable = 7500` olur. Doğrusu 9500'dür, yani müşteri 2000 TL fazla indirim alır. Bu durum, indirimin 500 TL'yi geçtiği her sepette çıkar: `SUMMER25` ile 2000 TL üstü, `WELCOME10` ile 5000 TL üstü. `Subtotal - Discount != Payable` olduğu için yanıt kendi içinde de tutarsızdır. İki satırın yeri değişse derleme yine geçer, yani bu sıra bağımlılığı koddan görünmüyor.
- **Öneri:** Önce indirimi sınırlayın, sonra ödenecek tutarı hesaplayın. Değişkeni yeniden atamayın:
  ```csharp
  decimal discount = Math.Min(subtotal * rule.Rate, MaxDiscountAmount);
  decimal payable = subtotal - discount;
  ```

### [Kritik] Kullanım sayacı kilitsiz, süreç içinde tutulan bir static `Dictionary`
- **Yer:** `Services/Concrete/DiscountService.cs:12`, `:59-60`, `:69`
- **İlke:** `Unusual Data Types › Global Data`
- **Gördüğüm:** `private static readonly Dictionary<string, int> RedemptionCounts` tüm istekler arasında paylaşılıyor. Kod önce `TryGetValue` ile okuyor, sonra `redeemed >= rule.MaxRedemptions` kontrolünü yapıyor, en son `RedemptionCounts[normalizedCode] = redeemed + 1` ile yazıyor. Arada `lock`, `Interlocked` ya da `ConcurrentDictionary` yok.
- **Neden sorun:**
  - Eşzamanlı iki `Apply` aynı `redeemed` değerini okur. Böylece `SUMMER25`'in 250 hakkı 250'den fazla kez kullanılır ve sayaç eksik artar.
  - Standart `Dictionary`'ye eşzamanlı yazmak iç yapıyı bozabilir. Sonuç bir istisna ya da istek thread'inin sonsuz döngüye girmesi olabilir.
  - Sayaç yalnız bellekte duruyor. Uygulama yeniden başlayınca sıfırlanır. Birden çok örnek çalışıyorsa her örnek kendi sayacını tutar ve limit fiilen uygulanmaz.
- **Öneri:** Sayacı veritabanında tutun ve tek bir atomik koşullu güncellemeyle artırın (`UPDATE ... SET Redeemed = Redeemed + 1 WHERE Code = @c AND Redeemed < @max`). Sayaç geçici olarak bellekte kalacaksa kontrol ile artırmayı tek bir `lock` içinde yapın.

### [Önemli] Servis değiştirilebilir kural sözlüğünü dışarı açıyor, "aktif kod" kuralı iki yerde yazılmış
- **Yer:** `Services/Abstraction/IDiscountService.cs:9`, `Services/Concrete/DiscountService.cs:21-25`, `:53`, `Controllers/DiscountsController.cs:21-24`
- **İlke:** `Working Classes › Good Class Interfaces`
- **Ayrıca:** `Working Classes › Class Foundations: Abstract Data Types (ADTs)`
- **Gördüğüm:**
  - Arayüz servisin iç tablosunu `Dictionary<string, PromoRule> Rules { get; }` olarak açıyor.
  - `GetActiveCodes`, bir kodun aktif olup olmadığına controller'da kendisi karar veriyor (`r.Value.ExpiresOnUtc > now`).
  - `ApplyAsync` aynı kararı ayrıca ve farklı bir karşılaştırmayla veriyor (`DateTime.UtcNow <= rule.ExpiresOnUtc`).
  - `GetActiveCodes` `MaxRedemptions` limitine hiç bakmıyor.
- **Neden sorun:**
  - Limiti dolmuş bir kod `GET codes` listesinde görünür, ama `Apply` onu "Kod kullanım limitine ulaştı." diye reddeder.
  - Son kullanma anında iki endpoint birbirine zıt cevap verir: `>` ile `<=` farkı yüzünden kod listede yoktur ama uygulanabilir.
  - Arayüzü kullanan her kod `Rules["X"] = ...` ya da `Rules.Clear()` ile kuralları değiştirebilir.
- **Öneri:** `Rules`'ı arayüzden kaldırın ve servise `IReadOnlyCollection<string> GetActiveCodes()` ekleyin. Aktiflik koşulunu `PromoRule.IsActive(DateTime nowUtc, int redeemed)` gibi tek bir yerde tanımlayın: süre, limit ve sınır karşılaştırması burada olsun. Hem `ApplyAsync` hem `GetActiveCodes` bunu kullansın. Tabloyu `private static readonly` olarak tutun ve dışarıya açılması gerekirse `IReadOnlyDictionary` olarak verin.

### [Önemli] `int UserId` üzerindeki `[Required]` hiçbir şeyi doğrulamıyor
- **Yer:** `Dtos/DiscountApplyRequest.cs:7-8`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `[Required(ErrorMessage = "Kullanıcı ID boş bırakılamaz.")] public int UserId { get; set; }`
- **Neden sorun:** `int` bir değer tipi olduğu için `[Required]` her zaman geçer. İstek gövdesinde `userId` yoksa değer sessizce `0` olur. İstemci "boş bırakılamaz" hatasıyla 400 almaz. Onun yerine `ApplyAsync(0, code)` çalışır ve istemci yanıltıcı bir "Sepet boş." yanıtı (422) alır. Negatif ID'ler de doğrulamadan geçer.
- **Öneri:** Alanı `int?` yapıp `[Required]`'ı koruyun, ya da `[Range(1, int.MaxValue, ErrorMessage = "...")]` ekleyin.

### [Öneri] `[ApiController]` varken elle yazılan `ModelState.IsValid` kontrolü hiç çalışmaz
- **Yer:** `Controllers/DiscountsController.cs:32-33`
- **İlke:** `Defensive Programming › Being Defensive About Defensive Programming`
- **Gördüğüm:** Sınıf `[ApiController]` ile işaretli. Action'ın başında `if (!ModelState.IsValid) return BadRequest(ModelState);` var.
- **Neden sorun:** `[ApiController]`, model geçersizse action'a girmeden otomatik olarak 400 döner. Bu dal hiç çalışmaz. Kodu okuyan kişi doğrulama yanıtının burada üretildiğini sanır ve hata biçimini değiştirmek için bu satırları düzenler, ama hiçbir şey değişmez.
- **Öneri:** Bu iki satırı silin.

### [Öneri] `flag` adı neyin kontrol edildiğini söylemiyor
- **Yer:** `Services/Concrete/DiscountService.cs:53`
- **İlke:** `The Power of Variable Names › Naming Specific Types of Data`
- **Gördüğüm:** `bool flag = DateTime.UtcNow <= rule.ExpiresOnUtc && subtotal >= rule.MinSubtotal; if (!flag) ...`
- **Neden sorun:** `!flag` satırını okuyan kişi neyin sağlanmadığını anlamak için bir önceki satırı çözmek zorunda. Bu bool "kod bu sepet için şu an geçerli" anlamını taşıyor, ama ad bunu söylemiyor.
- **Öneri:** `bool isEligible` (ya da `isActiveForCart`) olarak adlandırın.

## İlkeye bağlanmayan doğruluk bulguları

### [Önemli] Her başarılı `Apply` çağrısı sipariş olmadan global kullanım hakkı tüketiyor
- **Yer:** `Services/Concrete/DiscountService.cs:69`, `Controllers/DiscountsController.cs:30-40`
- **Gördüğüm:** `Apply` endpoint'i yalnızca indirimi hesaplıyor; siparişe ya da sepete kalıcı bir şey yazmıyor. Yine de başarılı her çağrıda global `RedemptionCounts` sayacı artıyor. Sayaç `userId`'yi hiç dikkate almıyor.
- **Neden sorun:** Kullanıcı kodu sepette önizlediğinde, sayfayı yenilediğinde ya da isteği tekrar gönderdiğinde hak tüketilir. Tek bir istemci satın alma yapmadan 250 ya da 1000 hakkın hepsini bitirebilir. Bundan sonra diğer kullanıcılar kodu kullanamaz. Yani kullanım limiti amacına ulaşmıyor.
- **Öneri:** `Apply` yalnızca doğrulasın ve hesaplasın. Sayacı siparişin tamamlandığı adımda artırın. Kullanıcı başına bir kullanım kaydı tutun.

### [Soru] `UserId` istek gövdesinden alınıyor; kimlik doğrulama ve sahiplik kontrolü var mı?
- **Yer:** `Controllers/DiscountsController.cs:30-35`
- **Gördüğüm:** Controller'da `[Authorize]` yok. `request.UserId` oturumdaki kullanıcıyla karşılaştırılmadan doğrudan servise gidiyor.
- **Neden sorun:** Global bir yetkilendirme ve sahiplik kontrolü yoksa herhangi bir istemci başka bir kullanıcının ID'sini gönderebilir. Böylece o kullanıcının sepet toplamını (`Subtotal`) öğrenir ve onun adına kod hakkı tüketir. Böyle bir kontrol varsa sorun yok.
- **Öneri:** Kontrol yoksa `[Authorize]` ekleyin ve `UserId`'yi gövdeden değil oturumdaki kullanıcıdan (claim) alın.

### [Soru] `GET api/discounts/codes` tüm aktif kodları kimlik doğrulaması olmadan listeliyor; bu bilinçli mi?
- **Yer:** `Controllers/DiscountsController.cs:18-27`
- **Gördüğüm:** Bu endpoint'te yetkilendirme yok ve kural tablosundaki bütün aktif kodları döndürüyor.
- **Neden sorun:** Kodlar belirli bir kampanyaya ya da kullanıcı grubuna özelse bu liste onları herkese açar ve kampanyanın erişim kısıtı atlanır. Kodlar zaten herkese açık olacaksa sorun yok.
- **Öneri:** Herkese açık olmaları amaçlanmıyorsa endpoint'i kaldırın ya da yetkilendirme ekleyin.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 1 |
| High-Quality Routines | çalıştı | 0 |
| Defensive Programming | çalıştı | 2 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 1 |
| Fundamental Data Types | çalıştı | 0 |
| Unusual Data Types | çalıştı | 1 |
| Organizing Straight-Line Code | çalıştı | 1 |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | atlandı: diff'te döngü yok | - |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | çalıştı | 0 |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | atlandı: performans iddiası ya da cache yok | - |
| Code-Tuning Techniques | atlandı: sıcak yol ya da büyük veri işlemi yok | - |
| Layout and Style | çalıştı | 0 |
| Self-Documenting Code | atlandı: yorum eklenmemiş, karmaşık yorumsuz kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.