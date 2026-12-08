# 14 Organizing Straight-Line Code

## 14.1 Statements That Must Be in a Specific Order
**Neye bakılır**
- Ardışık satırlar arasında sıra bağımlılığı var mı (biri diğerinin hazırladığı durumu kullanıyor mu)? Varsa bu bağımlılık kodda görünür mü: routine adı, parametre ve dönüş değeri sırayı zorluyor mu, yoksa ancak gövdeler okunarak mı anlaşılıyor?
- Diff, sıralı bir dizinin içine yeni bir satır eklemiş ya da satırların yerini değiştirmiş mi? Yeni yer, öncesindeki ve sonrasındaki satırların varsaydığı durumla uyumlu mu?
- Bir nesne "önce şunu çağır, sonra bunu" sözleşmesi taşıyorsa (Initialize/Open/Connect → kullan → Close/Dispose), yanlış sırada çağrıldığında anlaşılır bir hata mı veriyor, yoksa sessizce yanlış mı çalışıyor?
- Gizli kalan bir sıra bağımlılığı (ör. bir çağrının yan etki olarak bir alanı doldurması) en azından yorumla belirtilmiş mi?
**C# sinyalleri**
- Instance alanını dolduran bir metodun (`LoadSettings()`), aynı alanı okuyan metottan (`BuildClient()`) önce çağrılması gerektiği, ama imzaların bunu göstermemesi; ikisi yer değiştirse derleme yine geçer
- `Connect()`/`Open()`'dan önce ayarlanması gereken property'nin sonradan set edilmesi (ör. timeout, encoding, kuyruk adı)
- ASP.NET Core pipeline'ında `UseAuthentication`/`UseAuthorization`/`UseRouting`/özel middleware sırasının değişmesi; `services.Add...` kayıtlarında son kayıt kazandığı için sıranın davranışı değiştirmesi
- Kaynakların kazanıldıkları sıranın tersinde bırakılmaması (bağlantı kapatılıp sonra üzerindeki reader/transaction'ın kullanılması), `Flush` yapılmadan dosya ya da log kapatılması
- `SaveChanges()`'tan önce üretilen kimliğin (identity) okunması; `await` edilmeden başlatılan görevin sonucuna sonraki satırda dayanılması
- Event'e abone olmadan önce kaynağı başlatmak (`watcher.EnableRaisingEvents = true` satırının handler eklemeden önce gelmesi), ilk olayların kaçırılması
**Komşu başlıklardan ayrım:** Diff'teki çağıran kodda sıra yanlışsa ya da sıra bağımlılığı görünmezse (gerekçe yorumunun eksikliği dahil) 14.1. Sınıfın API'si doğru sırayı zorlamıyorsa ve öneri API'yi değiştirmekse (ör. `Init` adımını constructor'a almak) 6.2/6.3. Bir metodun bir alanı doldurup başka bir metodun o alanı okuması yüzünden çağrı sırası önemliyse ve bu sıra imzalardan görünmüyorsa, kusurun kaynağı gizli sıra bağımlılığıdır ve birincil 14.1'dir; öneri "sonucu dönüş değeri/parametre olarak geçir" olsa bile, bu öneri sırayı görünür kılmak içindir. 7.2 yalnızca sıra sorun değilken routine'in sonucunu dönüş değeri yerine alanla paylaşması tasarım sorunu olarak öne çıkıyorsa birincildir; 10.4 tek metotta kullanılan değerin gereksiz yere alan yapılmasıdır; yanlış sıradaki çağrıyı yakalayan bir ön koşul kontrolü eksikse ve öneri "guard ekle" ise 8.1/8.2. Eşzamanlı iş parçacıkları arasındaki sıra (lock, yarış durumu) bu başlığın değil "İlkeye bağlanmayan doğruluk bulguları"nın konusudur.
**Bulgu sayılmaz**
- Sıranın tipler ya da API tarafından zaten zorlandığı durum (builder'ın `Build()` dönüşü, `using` bildirimi, önceki adımın dönüşünü parametre olarak alan zincir)
- Framework'ün belgelenmiş, kod tabanında aynı biçimde kullanılan kurulum sırası
- Satırların yerini değiştiren ama aralarında veri ya da yan etki bağı olmayan düzenleme
**Önem ipucu:** Yanlış sıra çalışma zamanında hata, veri kaybı ya da güvenlik kontrolünün atlanması üretiyorsa Kritik; doğru ama görünmez sıra bağımlılığı Önemli; yalnızca yorum eksikliği Öneri

## 14.2 Statements Whose Order Doesn't Matter
**Neye bakılır**
- Sırası serbest olan satırlar, kod yukarıdan aşağı okunduğunda anlam bütünlüğü kuracak biçimde dizilmiş mi? İlgili satırlar bir arada mı, yoksa başka işlerin satırları araya mı girmiş?
- Diff, var olan bir grubun ortasına alakasız bir iş eklemiş mi? Aynı nesneyle ilgili işlemler metot boyunca dağılmış mı?
- Bir arada duran satır grupları birbirinden ayrık mı? Gruplar iç içe geçiyorsa (A'nın hazırlığı, B'nin hazırlığı, A'nın kullanımı, B'nin kullanımı) okuyan her grubu ayrı ayrı takip etmek zorunda kalır.
**C# sinyalleri**
- İki farklı DTO'nun alan atamalarının satır satır birbirine karışması
- Metodun başında birkaç bağımsız sorgu/parametre hazırlığı yapılıp kullanımlarının çok aşağıda, karışık sırayla gelmesi
- Aynı `SqlCommand`/`HttpRequestMessage`/sorgu nesnesine yapılan ayarların arasına log, sayaç ya da başka bir nesnenin işlemlerinin girmesi
- Diff'in bir grup `Add`/`Register` satırının ortasına alakasız bir satır eklemesi
**Komşu başlıklardan ayrım:** Satır gruplarının dizilişi ve birbirine karışması 14.2. Tek bir değişkenin tanımıyla ilk kullanımı arasındaki mesafe (değişkenin yaşam süresi, kapsamı) 10.4'tür. Ayrık bir grup kendi başına bir iş yapıyor ve öneri onu ayrı metoda çıkarmaksa 7.2; boş satır ve girinti gibi görsel ayrım 31.2.
**Bulgu sayılmaz**
- Alfabetik ya da kod tabanında yerleşik bir düzene göre dizilmiş kayıt/atama listeleri
- Kısa (birkaç satırlık) ve tek işe odaklı metotlarda sıra tercihi
- Yalnızca yazarın tercihini yansıtan, okunurluğu belirgin biçimde değiştirmeyen sıralamalar
**Önem ipucu:** Öneri; karışık sıra bir sıra bağımlılığını gizliyorsa 14.1'e taşı
