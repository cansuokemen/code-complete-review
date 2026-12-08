# 6 Working Classes

## 6.1 Class Foundations: Abstract Data Types (ADTs)
**Neye bakılır**
- Yeni sınıf ya da tip, bir kavramı ve onun üzerindeki işlemleri birlikte mi temsil ediyor, yoksa yalnızca veri taşıyıp mantığı çağıranlara mı bırakıyor? Aynı veri üzerinde aynı işlem birden çok çağıranda tekrarlanıyorsa kavram bir tip olarak eksiktir.
- Çağıranlar tipin iç gösterimine (liste, dizi, ham string, sayı kodu) mi bağlı, yoksa tipin sunduğu işlemlere mi?
- Bir kavram ilkel tiplerle (`string`, `int`, `Dictionary<string, object>`) mi taşınıyor? Aynı `string` bir yerde dosya yolu, bir yerde kimlik, bir yerde biçimli mesaj olarak gezip doğrulaması her yerde tekrarlanıyor mu?
- Interface, gerçek dünyadaki kavramın işlemleriyle mi (Start, Enqueue, Renew) yoksa uygulama ayrıntılarıyla mı (SetListItem, UpdateArrayIndex) adlandırılmış?
**C# sinyalleri**
- `Dictionary<string, object>` ya da `Tuple<string, int, string>` ile alanların taşınması ve her kullanımda anahtar/Item1 ile okunması
- Bir DTO'nun alanları üzerinde aynı hesaplama/doğrulamanın birden çok servis ya da controller'da yazılması
- Bir durum kodunun geçiş ve doğrulama kurallarının (hangi durumdan hangisine geçilebilir) tip yerine çağıranlara dağılması
**Komşu başlıklardan ayrım:** 6.1, eksik ya da zayıf bir kavram tipi içindir: mantığın verisinden ayrı yaşaması, kavramın ilkel tiplerle taşınması. Var olan bir sınıfın interface'inin tutarsız ya da sızdıran olması 6.2'dir. Mantığın hangi modüle ait olduğu, modüller arası bir karar olarak ele alınıyorsa 5.3'tür. Sihirli değerin enum'a dönüşmesi tek başına 12.6'dır; enum'un üzerindeki kuralların da bir tipe toplanması öneriliyorsa 6.1. Birlikte gezen ama üzerinde kural olmayan değer grubu 13.1, tek ilkel değerin karışmasını önleyen tip 12.9'dur. Mantık bir routine'e çıkarılarak çözülüyorsa 7.1; bir tipe (veri + işlemler) toplanarak çözülüyorsa 6.1. Bir kavramın verisi ham `string`, dizi ya da sözlük olarak katmanlar arasında dolaşıyor ve temsil bir sınıfın arkasına gizlenmemişse kusurun kaynağı temsildir ve birincil 6.1'dir; bu ham verinin doğrulanmaması 8.1, doğrulamanın dağınık ya da yanlış katmanda olması 8.5 "Ayrıca" satırına yazılır. 8.1/8.5 yalnızca temsil uygun (ya da bilinçli olarak ilkel) iken sorun doğrulamanın yeri ve varlığıysa birincildir. İş kuralının indeks, sayaç ya da uzunluk karşılaştırmasıyla yazılıp iş kavramının hiç görünmemesi 34.6'dır (tek bir yerde olsa da); öneri kavramı veri ve işlemleriyle bir tipe toplamaksa 6.1.
**Bulgu sayılmaz**
- DTO, request/response modeli, `record`, EF entity, options sınıfı gibi bilinçli olarak yalnızca veri taşıyan tipler; mantık çağıranlara dağılmadıkça bulgu değildir
- Serileştirme sınırında (JSON, mesaj kuyruğu, DB satırı) ilkel tip kullanımı
- Tek yerde kullanılan ve kuralı olmayan basit değer
**Önem ipucu:** Aynı kavram kuralının birden çok çağıranda tekrar edip ayrışabilmesi Önemli; ilkel tip tercihi Öneri

## 6.2 Good Class Interfaces
**Neye bakılır**
- Sınıfın public üyeleri tek ve tutarlı bir soyutlama mı sunuyor, yoksa farklı kavramlara ait işlemler aynı interface'te mi toplanmış?
- Yeni eklenen public üye gerçekten dışarıdan gerekli mi? İç durum, yardımcı metot ya da ara hesap gereksiz yere `public` yapılmış mı?
- Sınıf, iç verisini çağıranın değiştirebileceği biçimde dışarı açıyor mu (public alan, değiştirilebilir koleksiyon, public setter)?
- Çağıranın üyeleri belirli bir sırayla çağırması gerekiyor mu (önce `Init`, sonra `Load`, sonra `Run`) ve bu sıra tip tarafından korunuyor mu, yoksa yalnızca bilgi olarak mı var?
- Çağıran, sınıfın döndürdüğü nesnenin içine zincirle iniyor mu (`a.B.C.D.Do()`)? Bu, çağıranı sınıfın iç yapısına bağlar.
- Karşıt işlemler tamamlanmış mı (Open varsa Close, Add varsa Remove, Subscribe varsa Unsubscribe)?
**C# sinyalleri**
- Yeni `public` alan (`public int Count;`) ya da `public List<T> Items { get; set; }`
- Yalnızca sınıf içinde kullanılan metodun ya da alanın `public`/`internal` yapılması (yalnızca test için açıldıysa 22.5)
- İç diziyi ya da listeyi doğrudan döndüren property; `IReadOnlyList<T>` daha güvenli
- Kullanım sırasına bağlı API: `Open()` çağrılmadan `Read()` çağrılınca `NullReferenceException`, sıra tipte korunmuyor
- `order.Customer.Address.City.Name` gibi zincirlerin yeni kodda birden çok yerde geçmesi
- Event'e `+=` ile abone olup `-=` ile hiç çıkmayan, `Start` olup `Stop` olmayan yeni sınıf
**Komşu başlıklardan ayrım:** 6.2, sınıfın dışarıdan görünen yüzü içindir: ne açıldığı, nasıl çağrıldığı. İç koleksiyonun ya da iç durumun dışarı açılması her zaman 6.2'dir (13.2, 12.8 değil). Sınıfın içindeki uygulama kararları (kalıtım, constructor, üye sayısı) 6.3'tür. Çağrı sırasını sınıfın API'si zorlamıyorsa ve öneri API'yi değiştirmekse 6.2; diff'teki çağıran kodun sırayı yanlış kurması 14.1. Bir dış kaynaktan gelen nesnede null zinciri 8.1'dir; zincir sorununun kaynağı null değil bağımlılıksa 6.2. Karşıt işlem (Close, Unsubscribe) interface'te yoksa 6.2; var ama diff'teki kod onu çağırmıyorsa 10.5 ya da doğruluk bulgusu. Üyenin yalnızca test için açılması 22.5'tir.
**Bulgu sayılmaz**
- Framework'ün public setter istediği tipler (model binding, EF entity, XAML/WinForms binding, `IOptions<T>` sınıfları)
- Fluent API ya da LINQ zinciri (`query.Where(...).Select(...)`); Demeter kuralı veri dönüşüm zincirlerini kapsamaz
- `record` ve DTO'larda public property'ler
- Kod tabanının yerleşik erişim düzeyi sözleşmesine uyan üyeler
**Önem ipucu:** Sınıfın kuralını koruyamamasına yol açan sızıntı (değiştirilebilir iç koleksiyon, korunmayan çağrı sırası) Önemli; gereksiz public üye ya da tutarsız interface Öneri

## 6.3 Design and Implementation Issues
**Neye bakılır**
- Kalıtım gerçekten "bir türüdür" ilişkisi mi kuruyor, yoksa yalnızca kod paylaşmak için mi kullanılmış? Alt sınıf, üst sınıfın davranışını bozuyor ya da bazı üyelerini anlamsız bırakıyor mu (override edip `NotSupportedException` atmak)?
- Kalıtım hiyerarşisi derinleşiyor mu? Yeni bir seviye gerçekten bir kavramı mı temsil ediyor?
- Constructor nesneyi kullanılabilir ve geçerli bir durumda bırakıyor mu? Zorunlu bağımlılıklar constructor'dan mı alınıyor, yoksa sonradan set edilmesi mi bekleniyor?
- Sınıfın alan ve bağımlılık sayısı makul mü? Constructor'a çok sayıda servis enjekte ediliyorsa sınıf çok iş yapıyor olabilir.
- Override edilebilir (virtual) üyeler constructor'dan çağrılıyor mu?
- Containment yerine kalıtım, ya da tersi seçilmiş ve bu seçim tipin anlamıyla çelişiyor mu?
**C# sinyalleri**
- `class CustomerList : List<Customer>` gibi koleksiyondan kalıtım alıp yalnızca birkaç metot ekleme
- Override eden metodun `throw new NotSupportedException()` ya da boş gövde olması
- 8 ve üzeri bağımlılık alan constructor (DI ile)
- Constructor sonrası `Init()` çağrılmazsa yarım kalan nesne; `public IService Service { get; set; }` ile zorunlu bağımlılık
- Constructor içinden `virtual` metot çağrısı
- `protected` alanların alt sınıflarca doğrudan değiştirilmesi
**Komşu başlıklardan ayrım:** 6.3, tek bir sınıfın içi ve kalıtım ilişkisi içindir. Constructor'ların üyeleri tutarlı başlatmaması (bir constructor bir alanı set ederken diğerinin set etmemesi, constructor zinciri kurulmadan başlatmanın kopyalanması, nesnenin bir constructor yolundan geçersiz çıkması) 6.3 birincildir; sınıf üyesinin başlatılması constructor sözleşmesinin parçasıdır, 10.3 yalnızca metot içindeki local ya da tek alan başlatması içindir. Sorun sınıfın bölünmesi ya da var olma gerekçesi değil başlatma olduğu sürece 6.4 de değildir. Sınıfın dış yüzü 6.2'dir; constructor'ın nesneyi geçersiz bırakıp ayrı bir `Init()` çağrısı gerektirmesi 6.3, constructor sonrasındaki üyeler arasında korunmayan çağrı sırası 6.2'dir. Sınıfın varlık sebebi (gereksiz sınıf, her şeyi yapan sınıf) 6.4'tür; bağımlılık sayısı sınıfın çok iş yaptığını gösteriyorsa ve öneri sınıfı bölmekse 6.4, öneri bağımlılıkları bir tipe toplamak ya da constructor'ı düzeltmekse 6.3 birincildir. Bağımlılığın katmanlar arası yönü 5.2'dir. Metot parametre sayısı 7.5'tir. Somut sınıf başlığı (6.x) uyduğu sürece 34.1 kullanılmaz.
**Bulgu sayılmaz**
- Framework taban sınıflarından kalıtım (`BackgroundService`, `Controller`, `DbContext`, `Form`, `UserControl`, `Exception`, `Attribute`)
- Kod tabanında tüm servislerde aynı sayıda bağımlılık olan yerleşik desen; yeni sınıf o desene uyuyorsa
- Interface implementasyonunda bilinçli olarak desteklenmeyen üye, interface'in dayattığı ve belgelenmiş bir durumsa (ör. salt okunur stream'de `Write`)
- Abstract taban sınıf ile şablon metot deseni, alt sınıflar davranışı bozmuyorsa
**Önem ipucu:** Alt sınıfın taban sözleşmesini bozması ya da constructor'ın nesneyi geçersiz bırakması Önemli (çalışma zamanı hatası üretiyorsa Kritik); derin hiyerarşi ya da kalıtım/containment tercihi Öneri

## 6.4 Reasons to Create a Class
**Neye bakılır**
- Yeni sınıfın gerçek bir sorumluluğu var mı? Yalnızca başka bir sınıfa aynı imzayla yönlendiren ya da tek bir metot taşıyan, durumsuz bir sarmalayıcı mı?
- Var olan bir sınıf değişiklikle birbirinden bağımsız sorumluluklar biriktiriyor mu (her şeyi yapan sınıf)? Alanlarının alt kümeleri metotların ayrı alt kümelerince mi kullanılıyor?
- Karmaşıklık, değişmesi muhtemel bir parça ya da dış bir bağımlılık (donanım, OS, üçüncü parti API) kendi sınıfında izole edilmiş mi?
- Sınıfın adı bir eylem mi (fiil) yoksa bir kavram mı? Eylem adlı sınıf çoğu zaman bir routine olmalıdır.
**C# sinyalleri**
- Tek public metodu olan ve yalnızca başka bir servise geçiş yapan yeni `XWrapper`, `XProxy` sınıfı
- 1000 satırı aşan ya da diff'le birbirinden bağımsız yeni sorumluluk eklenen `Manager`, `Helper`, `Utils`, `Service` sınıfı
- Somut bir üçüncü parti istemcinin (Elasticsearch client, MSMQ, SMTP, WMI) doğrudan birçok sınıfta kullanılması, etrafında tek bir adapter sınıfının olmaması
- `CalculateTotal`, `SendMail` gibi fiil adlı ve tek metotlu sınıf
**Komşu başlıklardan ayrım:** 6.4, sınıfın var olma ya da bölünme gerekçesi içindir. Fiil adlı, tek metotlu, durumsuz ve aslında bir routine olan sınıf (routine kılığında sınıf) 6.4 birincildir; sınıfın test edilebilirlik için eklenmiş bir arayüzün arkasında durması onu 22.5 yapmaz, bilgi gizleme gerekçesi taşıması da 5.3 yapmaz: kusurun kaynağı sınıfın kendisidir. 22.5 yalnızca sorun test double kurgusu ya da üretim koduna sızan test yardımcısıysa, 5.3 yalnızca öneri değişmesi muhtemel bir kararı var olan bir sınıfa toplamaksa birincildir. Sınıfın içindeki kalıtım ve constructor 6.3'tür; constructor'ların üyeleri tutarsız başlatması 6.3'tür, 6.4 değil. Bugün kullanılmayan bir tip, arayüz ya da sarmalayıcı "ileride lazım olur" gerekçesiyle eklenmiş ya da bırakılmışsa kusurun kaynağı spekülatif genellik kokusudur, 24.2; böyle bir gelecek gerekçesinden bağımsız olarak yalnızca yönlendiren, gerçek sorumluluğu olmayan sınıf 6.4'tür. Somut bir üçüncü parti istemcinin birden çok yere dağılması ve öneri onu yeni bir adapter sınıfına sarmaksa 6.4; dağılan şey bir biçim/protokol/eşik kararıysa ve öneri onu var olan bir sınıfa ya da modüle toplamaksa 5.3 birincildir. Sınıf adının kendisi 11.x'tir; ad (fiil olması) sınıfın gereksiz olduğunu ve bir routine olması gerektiğini gösteriyorsa 6.4. Sınıf içindeki tek bir metodun çok iş yapması 7.2, sınıfın kendisinin birden çok sorumluluk taşıması 6.4'tür. Diff genelindeki orantısız soyutlama (birçok yeni küçük sınıfın birlikte gereksiz yük oluşturması) tek bir sınıfa indirgenemiyorsa 34.1.
**Bulgu sayılmaz**
- Test edilebilirlik ya da DI için bilinçli olarak eklenmiş ince adapter (ör. `IClock`, `IFileSystem` sarmalayıcısı)
- `Service`, `Manager`, `Helper`, `Provider` adları, dosyanın namespace'inde baskın desen buysa
- Durumsuz static yardımcı sınıfında saf fonksiyonlar
- Sınıfın PR'dan önce de büyük olduğu ve diff'in yalnızca küçük ekleme yaptığı durum ("Kapsam dışı gözlem")
**Önem ipucu:** Yeni sorumluluk biriktiren büyük sınıf ya da dağılmış dış bağımlılık Önemli; gereksiz sarmalayıcı Öneri

## 6.5 Language-Specific Issues
**Neye bakılır**
- C#'a özgü sınıf semantiği doğru kullanılmış mı: `Equals`/`GetHashCode` birlikte override edilmiş mi, `==` operatörü `Equals` ile tutarlı mı?
- `IDisposable` uygulayan sınıf, yönettiği kaynakları (stream, bağlantı, timer, event aboneliği) doğru desenle bırakıyor mu? Disposable alanı olan sınıf kendisi disposable mi?
- `new` ile gizlenen (hiding) üye, override niyetiyle mi yazılmış? Base çağrısı (`base.OnX()`) gereken override'da unutulmuş mu?
- `record` ile `class` seçimi değer eşitliği ihtiyacıyla uyumlu mu?
- Kalıtıma açık olmaması gereken sınıf `sealed` mı; kalıtıma açık sınıfta virtual üyeler bilinçli mi?
**C# sinyalleri**
- `Equals` override edilip `GetHashCode` edilmemesi; değiştirilebilir alanlardan hash üretilip nesnenin `Dictionary`/`HashSet` anahtarı olması
- `IDisposable` alan (`Timer`, `HttpClient` dışı stream, `SqlConnection`) tutan sınıfın `IDisposable` olmaması
- `public new void Save()` ile base üyenin gizlenmesi
- `protected override void OnStart(...)` içinde gereken `base.OnStart(...)` çağrısının olmaması
- Finalizer (`~ClassName`) eklenmesi, yönetilmeyen kaynak yokken
**Komşu başlıklardan ayrım:** 6.5, dilin sınıf mekanizmalarının (eşitlik ve hash, dispose sözleşmesi, gizleme, sealed, record) yanlış kullanımı içindir; `Equals`/`GetHashCode` tutarlılığı struct'larda da 6.5'tir. Kalıtımın kavramsal olarak doğru olup olmadığı 6.3'tür. `struct` seçimi ve kopyalama semantiği 13.1, paylaşılan değiştirilebilir durum 13.3'tür. Bir kaynağın kullanıldığı yerde dispose edilmemesi 10.5 (yönetilmeyen kaynak 13.2), bir return yolunda temizliğin atlanması 17.1'dir; sınıfın dispose sözleşmesini hiç sunmaması 6.5'tir.
**Bulgu sayılmaz**
- `sealed` eksikliği tek başına; repo sealed kullanmıyorsa bulgu değildir
- `record` yerine `class` seçimi, değer eşitliği kullanılmıyorsa
- DI konteynerinin yönettiği yaşam süresine bırakılmış disposable bağımlılıklar
**Önem ipucu:** Tutarsız eşitlik ya da bırakılmayan kaynak Önemli (sızıntı/yanlış anahtar eşleşmesi gözleniyorsa Kritik); sealed/record tercihi Öneri

## 6.6 Beyond Classes: Packages
**Neye bakılır**
- Yeni tip doğru projede ve namespace'te mi? Proje sınırı, tipin hangi katmana ait olduğuyla uyumlu mu?
- Proje dışına açılması gerekmeyen yeni tip `internal` yerine `public` mi yapılmış?
- Namespace yapısı, klasör yapısı ve proje sınırı birbiriyle tutarlı mı?
**C# sinyalleri**
- Ortak (Common/Shared) kütüphaneye yalnızca tek bir uygulamanın kullandığı tipin eklenmesi
- Yeni `public class` yalnızca aynı assembly içinden kullanılıyor
- Dosyanın klasörüyle uyuşmayan namespace (`Folder/Sub/X.cs` içinde `namespace Other`)
**Komşu başlıklardan ayrım:** 6.6, tipin yerleştirildiği paket (proje, assembly, namespace) ve görünürlüğü içindir. Projeler arası referansın yönü ya da döngüsü, bir katmanın atlanması ya da kodun soyutlama yerine somut tipe bağlanması 5.2'dir; tip doğru pakette olsa bile kusurun kaynağı bağımlılığın yönüyse 5.2 birincildir. Tek sınıfın üyelerinin erişim düzeyi 6.2'dir; yalnızca test için genişletilmiş görünürlük 22.5.
**Bulgu sayılmaz**
- Kod tabanının erişim düzeyi sözleşmesi tüm tipleri `public` yapmaksa
- NuGet paketi olarak yayınlanan kütüphanede bilinçli public API
- Kod tabanında yerleşik olan, klasörden farklı namespace düzeni
**Önem ipucu:** Ortak kütüphaneye uygulamaya özgü tip girmesi Önemli; gereksiz public tip ya da namespace uyumsuzluğu Öneri
