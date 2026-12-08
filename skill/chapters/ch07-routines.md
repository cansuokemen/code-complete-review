# 7 High-Quality Routines

## 7.1 Valid Reasons to Create a Routine
**Neye bakılır**
- Diff'te aynı ya da neredeyse aynı kod bloğu iki veya daha fazla yerde tekrar ediyor mu? Özellikle if/else dallarında yalnızca bir iki değer farkıyla tekrarlanan blok, ortak bir routine'e ya da dalın dışına alınmalı.
- Karmaşık bir koşul, hesaplama ya da dönüşüm, adı olan küçük bir routine'e çıkarılsa okunması kolaylaşır mı? Routine, ayrıntıyı gizleyip okuyana "ne yapıldığını" söylemek için de vardır.
- Değişmesi muhtemel bir parça (dosya formatı, dış servis çağrısı, platforma özgü kod) tek bir routine'de toplanmış mı, yoksa çağıranların içine dağılmış mı?
- Yeni eklenen routine gerçekten bir iş yapıyor mu, yoksa yalnızca başka bir metodu aynı parametrelerle çağıran anlamsız bir ara katman mı?
**C# sinyalleri**
- `if (...) { query = query.Where(...); filters.Add(...); } else { query = query.Where(...); filters.Add(...); }` gibi dallarda aynı çok satırlı bloğun tekrarı, ortak bir routine'e çıkarılabilir
- Aynı `new SqlParameter(...)` / `filter.Add(...)` / `Log.Information(...)` dizisinin aynı metot ya da aynı PR içindeki başka bir metotta kopyalanması
- Diff'te birbirine çok benzeyen iki yeni metot (ör. `LoadActiveUsers` ve `LoadPassiveUsers`), aradaki fark tek bir parametre
- Uzun bir LINQ zinciri ya da bileşik bool ifade, birden çok yerde aynı biçimde yazılmış
**Komşu başlıklardan ayrım:** Öneri ortak kodu bir routine'e çıkarmaksa 7.1; if/else dallarındaki ortak satırları dalın önüne ya da arkasına almaksa 15.1. Aynı koşulun tekrarı 7.1, tek bir koşulun okunmazlığı 19.1'dir. Dağılan şey sınıflar/modüller arası bir tasarım kararıysa ve öneri onu bir sınıfa toplamaksa 5.3 (somut üçüncü parti istemci için adapter sınıfı 6.4). Aynı dış değerin her girişte ayrı ayrı temizlenmesi 8.5'tir.
**Bulgu sayılmaz**
- İki satırlık, bağlamı farklı ve birlikte değişmesi beklenmeyen benzer kod (ör. iki farklı DTO'ya alan kopyalama)
- Test kodunda okunurluk için bilerek tekrarlanan arrange blokları
- Kaynak üretici (source generator), designer dosyası (`*.Designer.cs`) ya da migration gibi üretilmiş kod
**Önem ipucu:** Aynı mantığın kopyası (bir yerde düzeltilip öbüründe unutulabilecek) Önemli; tek seferlik küçük tekrar Öneri

## 7.2 Design at the Routine Level
**Neye bakılır**
- Routine tek bir işi mi yapıyor? Adını "ve" kullanmadan söyleyebiliyor muyuz? Hem veri okuyup hem UI güncelleyip hem log yazan metot birden çok sorumluluk taşır.
- Routine'in içindeki adımlar aynı soyutlama düzeyinde mi? İş kuralı çağrılarının arasında ham string ayrıştırma ya da byte işlemi varsa düzey karışmıştır.
- Routine, başka routine'lerle yalnızca parametre ve dönüş değeri üzerinden mi konuşuyor, yoksa paylaşılan alanlar (field) ya da static durum üzerinden gizli bağ mı kuruyor? (Bu bağ çağrıların belirli bir sırayla yapılmasını gerektiriyorsa soru 14.1'indir.)
- Değişiklik, var olan bir routine'e alakasız yeni bir iş eklemiş mi?
**C# sinyalleri**
- Bir metodun hem `_context.SaveChanges()`, hem `MessageBox.Show(...)`/UI kontrolü güncelleme, hem de dosya yazma içermesi
- Metodun gövdesinde birden fazla `// 1. ...`, `// 2. ...` gibi bölüm yorumu; her bölüm ayrı bir routine adayı
- Routine'in sonucunu dönüş değeri yerine bir instance alanına yazması, çağıranın da hemen ardından o alanı okuması
- `bool` bayrak parametresiyle iki ayrı davranış seçen metot (`Save(bool alsoSendMail)`)
**Komşu başlıklardan ayrım:** Routine'ler arasında alan üzerinden kurulan bağ bir çağrı sırası gerektiriyorsa (biri alanı doldurmadan öteki doğru çalışmıyor ve imzalar bunu göstermiyor) birincil 14.1'dir; kusurun kaynağı gizli sıra bağımlılığıdır. 7.2, sıra önemli değilken sonucun dönüş değeri yerine alanla paylaşılması, routine'in birden çok iş yapması ya da soyutlama düzeyi karışması içindir. Tek metotta kullanılan değerin alan yapılması 10.4'tür. Routine içinde iş kuralının dizi indeksi, sayaç ya da uzunluk gibi dil mekaniğiyle yazılıp iş kavramının hiç görünmemesi 34.6'dır; aynı routine'de iş kuralı ile teknik ayrıntının karışması (düzey karışması) 7.2.
**Bulgu sayılmaz**
- Orkestrasyon yapan üst düzey metot (ör. `Run`, `ExecuteAsync`, controller action) birkaç adımı sırayla çağırıyorsa ve her adım zaten ayrı routine ise
- UI event handler'ının yalnızca bir iki servisi çağırıp sonucu ekrana bastığı kısa gövde
**Önem ipucu:** Birden çok sorumluluk taşıyan yeni routine Önemli; bayrak parametresi gibi küçük düzey karışıklığı Öneri

## 7.3 Good Routine Names
**Neye bakılır**
- Ad, routine'in yaptığı her şeyi anlatıyor mu? Ad ile gövde arasında fark varsa (adı "Get" diyor ama veri de yazıyor, adı "Validate" diyor ama düzeltme de yapıyor) bu bir bulgudur.
- Ad, "Handle", "Process", "Do", "Manage", "Helper" gibi bir şey söylemeyen fiillerle mi kurulmuş?
- Değer döndüren routine adı, döndürdüğü şeyi; işlem yapan routine adı ise güçlü bir fiil ve nesneyi anlatıyor mu?
- Benzer işler için aynı PR içinde tutarlı karşıt çiftler kullanılmış mı (Open/Close, Add/Remove, Start/Stop)?
- Gövdesi değişen bir metodun adı yeni davranışa hâlâ uyuyor mu?
**C# sinyalleri**
- `GetX()` adlı metodun içinde `Insert`, `Update`, `Save`, `Delete`, `Send` ya da dış durumu değiştiren çağrı
- `IsX`/`HasX`/`CanX` adlı metodun yan etkisi olması ya da `bool` dışında değer döndürmesi
- `HandleData`, `ProcessItems`, `DoWork`, `Method1`, `Helper`, `Temp`, `Check` gibi adlar
- Adında numara ya da sürüm olan yeni metot (`Calculate2`, `SaveNew`)
- `async` metotta `Async` son eki eksik ya da senkron metotta gereksiz yere var (repo kuralı buysa)
**Bulgu sayılmaz**
- Framework'ün dayattığı adlar: event handler (`btnNext_Click`), `Dispose`, `ToString`, `OnModelCreating`, interface implementasyonu (`Execute`, `Handle` gibi arayüz adları)
- Dosyada var olan adlandırma düzenine uyan, ama skill'in tercih etmeyeceği ad (tutarlılık önceliklidir)
**Önem ipucu:** Ad ile davranış çelişiyorsa Önemli; yalnızca belirsiz ad Öneri

## 7.4 How Long Can a Routine Be?
**Neye bakılır**
- Routine'in uzunluğu, tek bakışta anlaşılmasını engelliyor mu? Satır sayısından çok, içindeki ayrı adımların ve dalların sayısına bak.
- Diff, zaten uzun olan bir metodu daha da uzatıyor mu? Yeni eklenen blok ayrı bir routine olarak yazılabilir miydi?
- Uzunluk, iç içe geçmiş kontrol yapılarıyla mı birlikte geliyor? Uzunluk ve derinlik birlikte olduğunda hata riski artar.
**C# sinyalleri**
- Diff'te 100 satırı aşan yeni metot ya da var olan metoda 30+ satırlık yeni blok eklenmesi
- Bir metot içinde birden çok `#region`
- Aynı metotta birden fazla bağımsız `try` bloğu ya da birden fazla uzun `switch`
- Metot içinde, metodun geri kalanından bağımsız çalışan büyük local function ya da lambda gövdeleri
**Komşu başlıklardan ayrım:** 7.4 uzunluğun kendisi içindir. Metot uzun görünse de kusurun özü iş kuralının indeks, sayaç ya da uzunluk karşılaştırmasıyla yazılıp iş kavramının koda yansımamasıysa 34.6 birincildir. Karar noktası sayısı 19.6, derinlik 19.4, birden çok sorumluluk 7.2'dir.
**Bulgu sayılmaz**
- Uzun ama düz, tek düzey bir yapı: eşleme tabloları, `switch` expression ile basit eşleme, DTO alan atamaları, test verisi kurulumu
- Diff'in metoda yalnızca bir iki satır eklediği, uzunluğun PR'dan önce de var olduğu durum ("Kapsam dışı gözlem" olarak tek satır geçilebilir)
**Önem ipucu:** Yeni yazılan çok adımlı uzun metot Önemli; zaten uzun metodun küçük büyümesi Öneri

## 7.5 How to Use Routine Parameters
**Neye bakılır**
- Parametre sayısı yedi civarını geçiyor mu? Bu kadar parametre, routine'in çok iş yaptığını ya da birlikte gezen verinin bir tipe toplanmadığını gösterir.
- Parametre sırası benzer routine'lerle tutarlı mı? Aynı tipte yan yana parametreler (iki `string`, üç `int`) çağrı yerinde karıştırılabilir.
- Her parametre gövdede kullanılıyor mu? Kullanılmayan parametre ya da yalnızca başka bir metoda aktarılan "tünel" parametre var mı?
- Parametre, routine içinde başka bir amaçla yeniden atanıyor mu? `out`/`ref` gerçekten gerekli mi, yoksa dönüş değeri (tuple, record) daha açık mı?
- Routine bir nesnenin tamamını alıp yalnızca bir alanını mı kullanıyor, ya da tersine aynı nesnenin altı alanını ayrı ayrı mı alıyor?
**C# sinyalleri**
- İmzasında 7 ya da daha fazla parametre olan yeni ya da genişletilmiş metot/constructor (ör. `Search(string a, string b, DateTime from, DateTime to, int page, int size, bool asc, string sort)`)
- Çağrı yerinde art arda `null, null, false, 0` gibi anlamı okunmayan argümanlar
- Yan yana aynı tipte birden çok `bool` parametre
- Mevcut bir imzaya yeni parametre eklenip tüm çağıranlara aynı sabit değerin geçilmesi
- Gövdede hiç okunmayan parametre; parametreye yeniden atama (`path = path.Trim();` sonra asıl değerin gerekmesi)
**Komşu başlıklardan ayrım:** Unutulmuş, tünel ya da sırası tutarsız parametre 7.5'tir. Parametre bilerek, bugün kullanılmadığı halde "ileride lazım olur" gerekçesiyle eklenmişse (spekülatif genellik) ya da bir refactoring'in geride bıraktığı ya da hedeflediği koku olarak ele alınıyorsa 24.2 birincildir; aynı koku bir tip ya da sınıf düzeyindeyse de 24.2, sınıfın var olma gerekçesi spekülasyondan bağımsız olarak zayıfsa (yalnızca yönlendiren sarmalayıcı) 6.4. Parametrenin imzadan çıkarılması ya da yeniden adlandırılması gibi uygulanmış bir refactoring adımı yarım kalmışsa (çağıranlar güncellenmemiş) 24.3.
**Bulgu sayılmaz**
- Parametreler zaten bir parametre nesnesine, options/record tipine ya da `IOptions<T>`'ye toplanmışsa
- Framework'ün dayattığı imzalar: event handler `(object sender, EventArgs e)`, controller action, interface ya da override implementasyonu, DI ile constructor injection (bağımlılık sayısı 6. bölümün konusudur)
- `CancellationToken` parametresi ve named argument ile okunur hale getirilmiş çağrılar
**Önem ipucu:** 7+ parametreli yeni imza Önemli; kullanılmayan ya da sırası tutarsız parametre Öneri

## 7.6 Special Considerations in the Use of Functions
**Neye bakılır**
- Değer döndüren routine (C#'ta dönüş tipi `void` olmayan metot) aynı zamanda gizli yan etki yapıyor mu? Değer döndürmek ve durum değiştirmek birlikte yapılıyorsa ad ve belge bunu açıkça söylemeli.
- Routine'in tüm yolları anlamlı bir değer döndürüyor mu? Bazı dallarda varsayılan ya da sihirli değer (`-1`, `""`, `null`) dönüp çağıranın bunu ayırt etmesi mi bekleniyor?
- Dönüş değeri çağıran tarafından kullanılıyor mu? Görmezden gelinen dönüş değeri (özellikle başarı/hata bilgisi) bir hatayı gizleyebilir.
**C# sinyalleri**
- `bool TryX(...)` deseninin yarım uygulanması: `false` döndüğünde `out` değerinin yine de kullanılması
- `int`/`string` dönen metodun hata için `-1` ya da `null` dönmesi, çağıranda kontrol olmaması
- Dönüş değeri `Task<bool>` olan metodun çağrıda `await`'siz ya da sonucu atılarak kullanılması (`_ = SaveAsync();`, `service.Update(x);` ama `Update` bool döndürüyor)
- Property getter'ının cache doldurma dışında durum değiştirmesi
**Komşu başlıklardan ayrım:** Adı `Get...`/`Is...` olan metodun yan etki yapması ad ile davranış çeliştiği için 7.3'tür. Hata bildiriminin dönüş değeri mi exception mı olacağı ve bunun modülde tutarlılığı 8.3'tür; routine'in hatayı sayısal hata koduyla (`-1`, `-2`) bildirmesi de 8.3'tür. 7.6 tek routine'in hata dışındaki dönüş değerinin anlamına ve kullanılıp kullanılmadığına bakar. Aynı metodun farklı return yollarında farklı türde "boş" sonuç döndürmesi 17.1'dir.
**Bulgu sayılmaz**
- Fluent API'ler ve builder'lar (`return this;`)
- Bilerek görmezden gelinen ve bunu `_ =` ile açıkça belirten çağrılar, sonuç gerçekten önemsizse
- `Dictionary.TryGetValue` gibi BCL'nin kendi desenleri
- Doc comment'te gerekçesiyle belgelenmiş bilinçli nötr dönüş değeri (ör. geçersiz girdide boş string)
**Önem ipucu:** Görmezden gelinen hata dönüşü Kritik olabilir (hata yutulur); sihirli dönüş değeri Önemli

## 7.7 Macro Routines and Inline Routines
Review dışı: C#'ta makro yoktur; ölçümsüz eklenmiş `[MethodImpl(MethodImplOptions.AggressiveInlining)]` 25.4 (teknik 26.5 "Ayrıca"), `#if DEBUG` ile koşullu derlenen kod 8.6 altında incelenir.
