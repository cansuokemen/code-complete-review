# 10 General Issues in Using Variables

## 10.1 Data Literacy
Review dışı: geliştiricinin veri yapıları bilgisini ölçen bir öz değerlendirme; diff'teki yanlış tip ya da yapı seçimi 12.x ve 13.x altında, koleksiyon seçiminin performans etkisi 26.3 altında incelenir.

## 10.2 Making Variable Declarations Easy
**Neye bakılır**
- Değişken, kullanıldığı yere yakın ve gerçek tipi okunabilir biçimde mi tanımlanmış? `var` kullanımı, sağ taraftan tipin anlaşılamadığı yerde okuyanı tahmine mi zorluyor?
- Derleyicinin örtük davranışına güvenilen yer var mı (ör. `dynamic`, `object` ile tip kaybı), açık bir tip daha güvenli olurdu mu?
**C# sinyalleri**
- `var result = Process(x);` gibi, dönüş tipi ne adından ne bağlamdan anlaşılan satır; özellikle sayısal tiplerde (`var total = GetAmount();` `decimal` mı `double` mı belirsiz)
- `dynamic` ya da `object` ile taşınan değerin birkaç satır sonra cast edilmesi
**Komşu başlıklardan ayrım:** Değişkenin türünün bildirimde gizlenmesi (`var`, `dynamic`, `object` ile okuyanın ya da derleyicinin gerçek tipi görememesi) 10.2'dir; kusurun kaynağı bildirimdir. `dynamic` ile tipin çalışma anına bırakılması da 10.2'dir, 10.6 değil: 10.6 değerin (yol, eşik, adres) koda mı config'e mi bağlanacağına bakar, tipin nasıl bildirildiğine değil. Aynı değişkenin metot içinde farklı anlamlar taşıması ya da özel değerlere gizli anlam yüklenmesi 10.8'dir; tip açık bildirilmiş olsa bile çok amaçlı kullanım 10.8, amaç tek ama tip görünmüyorsa 10.2.
**Bulgu sayılmaz**
- Sağ tarafı `new Foo()`, açık cast, ya da tipi adından belli olan factory çağrısı olan `var` kullanımı
- Repo'nun `.editorconfig` ya da mevcut dosyadaki `var` / açık tip tercihiyle tutarlı kullanım (stil tercihi)
- LINQ anonim tipleri ve `foreach (var x in ...)`
**Önem ipucu:** Tip belirsizliğinin yanlış sayısal tip ya da yanlış overload seçimine yol açması Önemli; okunurluk Öneri

## 10.3 Guidelines for Initializing Variables
**Neye bakılır**
- Her değişken ilk okunmadan önce anlamlı bir değerle başlatılıyor mu? Bir dalda atanıp diğer dalda varsayılan değerinde kalan değişken var mı?
- Değişken, kullanıldığı yere yakın başlatılmış mı, yoksa metodun başında başlatılıp çok aşağıda mı kullanılıyor?
- Döngü ya da tekrar eden işlemde kullanılan sayaç, toplam, liste gibi değişkenler her turda doğru yerde sıfırlanıyor mu?
**C# sinyalleri**
- Döngü dışında tanımlanmış `var sb = new StringBuilder();` / `count = 0;` / `list` değişkeninin iç döngü için her turda temizlenmemesi
- `string name = null;` ile başlatılıp bir `if` dalında atanması, else yolunda null kalıp kullanılması
- `default` ile başlatılıp sonradan atanması beklenen `DateTime`, `Guid` alanı (`DateTime.MinValue` ya da `Guid.Empty` gerçek değer gibi kullanılıyor)
- Nullable reference types açıkken `= null!` ile susturulan alan başlatma
**Komşu başlıklardan ayrım:** Değer var ama dış kaynaktan gelip doğrulanmamışsa 8.1 birincildir. Değişkenin bir yolda başlatılmamış ya da yanlış yerde sıfırlanmış olması 10.3'tür. Döngüyle ilgili sayaç, toplam, liste ya da `StringBuilder` yanlış yerde başlatılıyor, yanlış yerde sıfırlanıyor ya da hiç sıfırlanmıyorsa kusurun kaynağı başlatmadır ve 10.3 birincildir; hatanın döngünün sonraki turlarında görünmesi onu 16.2 yapmaz. 16.2 yalnızca döngünün akışının kendisi (giriş, çıkış koşulu, sayacın gövdede değiştirilmesi, break/continue) yanlışsa birincildir. Constructor'ın bazı üyeleri başlatmadan ya da yollar arasında tutarsız başlatarak nesneyi geçersiz bırakması, ya da ayrı bir `Init()` çağrısına muhtaç olması 6.3'tür; 10.3 local değişkenler ve tek bir alanın metot içindeki başlatılması içindir.
**Bulgu sayılmaz**
- C#'ın definite assignment kuralının zaten garanti ettiği durumlar (derleyici atanmamış local okumasına izin vermez)
- `required` üyeler, primary constructor, object initializer ya da DI ile doldurulan alanlar
- Bilinçli ve belgelenmiş lazy initialization (`Lazy<T>`, `??=` ile ilk erişimde doldurma)
**Önem ipucu:** Bir yolda başlatılmamış/yanlış sıfırlanmış değerin yanlış sonuç üretmesi Kritik ya da Önemli; uzak başlatma Öneri

## 10.4 Scope
**Neye bakılır**
- Değişkenin kapsamı ihtiyaçtan geniş mi? Yalnızca bir metotta kullanılan değer alan (field) olarak, yalnızca bir blokta kullanılan değer metodun başında mı tanımlanmış?
- Bir değişkene yapılan atamalar ve okumalar birbirine yakın mı? Değişkenin "canlı" olduğu satır aralığı uzadıkça araya giren kodun onu bozma ihtimali artar.
- Diff bir değişkenin kapsamını genişletmiş mi (local → field, blok → metot)? Gerekçesi var mı?
**C# sinyalleri**
- Yalnızca bir metot içinde ara sonuç taşımak için eklenmiş `private` instance alanı (`_tempList`, `_currentItem`)
- Metodun başında toplu tanımlanan ve 40-50 satır sonra ilk kez kullanılan local'lar
- Local değişkenin gerekçesiz olarak alana taşınması (static'e taşınma 13.3)
- Lambda'nın dış değişkeni yakalaması (closure) ve o değişkenin lambda çalışmadan önce değişmesi
**Komşu başlıklardan ayrım:** Üyenin erişim düzeyinin (`private` → `public`/`internal`) genişletilmesi sınıfın arayüzünü değiştirdiği için 6.2'dir; yalnızca test için açıldıysa 22.5. Tek değişkenin kapsamı ve yaşam aralığı 10.4'tür. Metotlar arasında bir alan üzerinden kurulan bağ, bir metodun o alanı doldurmasının ötekinden önce çağrılmasını gerektiriyorsa (gizli çağrı sırası bağımlılığı) 14.1'dir; sıra önemli değil de sonuç dönüş değeri yerine alanla paylaşılıyorsa 7.2'dir. 10.4 yalnızca tek metotta kullanılan değerin gereksiz yere alan yapılmasına bakar. Değişken static ve değiştirilebilir hale geldiyse 13.3 birincildir. İlgili satırların araya başka kod girerek dağılması 14.2'dir.
**Bulgu sayılmaz**
- Framework'ün gerektirdiği alanlar (ör. WinForms designer alanları, DI ile enjekte edilen `readonly` bağımlılıklar)
- `using`/`await using` için bloğun başında tanımlanan kaynak değişkeni
- Okunurluk için bilerek ayrılmış, birkaç satırlık kısa yaşam aralığı
**Önem ipucu:** Instance alanına taşınan ara durumun eşzamanlı çağrıda karışması Önemli (gerekirse Kritik); yalnızca geniş tanım Öneri

## 10.5 Persistence
**Neye bakılır**
- Bir değerin ömrü varsayıldığından kısa ya da uzun mu? Ör. bir istekte geçerli olması gereken veri, servisin ömrü boyunca mı tutuluyor?
- Değer bir sonraki çağrıda hâlâ geçerli olduğu varsayılarak mı okunuyor? Bayatlamış (stale) veri kullanılıyor mu?
- Disposable bir nesne dispose edildikten sonra kullanılıyor ya da hiç dispose edilmiyor mu?
**C# sinyalleri**
- Singleton olarak kaydedilmiş servisin, istek başına değişen veriyi (kullanıcı, tenant, `DbContext`) alan olarak tutması
- `using` bloğundan dönen `IQueryable`/`IEnumerable` ile ertelenmiş çalıştırma: bağlam dispose olduktan sonra sorgunun çalışması
- `HttpClient`, `SqlConnection`, `Stream` gibi kaynakların `using` olmadan oluşturulması
- Bir kez yüklenip sonra hiç yenilenmeyen config/ayar değeri, ayarın çalışma sırasında değişebildiği bir yerde
**Komşu başlıklardan ayrım:** Tek nesnenin ya da tek değişkenin ömrü/geçerliliği sorunuysa 10.5; istek başına değişen verinin singleton'da tutulması (yanlış ömür) da 10.5'tir. Paylaşılan static ya da singleton durumun birden çok thread'den kilitsiz yazılması ya da sınırsız büyümesi 13.3'tür. Yönetilen kaynağın dispose edilmemesi 10.5; yönetilmeyen bellek/handle 13.2; sınıfın dispose sözleşmesini hiç sunmaması 6.5.
**Bulgu sayılmaz**
- `IHttpClientFactory` ile alınan `HttpClient` ya da bilerek uzun ömürlü paylaşılan `HttpClient`
- `IOptionsMonitor` gibi değişikliği zaten izleyen mekanizmalar
- DI container'ın ömrünü yönettiği nesnelerin manuel dispose edilmemesi
**Önem ipucu:** Bayat ya da yanlış ömürlü veri yüzünden yanlış kullanıcıya/tenant'a veri dönmesi Kritik; dispose eksikliği Önemli

## 10.6 Binding Time
**Neye bakılır**
- Değişmesi muhtemel bir değer (yol, URL, eşik, zaman aşımı, port) kodun içine mi gömülmüş, yoksa yapılandırmadan mı okunuyor?
- Tersine, hiç değişmeyecek bir değer gereksiz yere yapılandırmaya taşınıp karmaşıklık mı yaratılmış?
- Değerin bağlandığı an (derleme, kurulum, başlangıç, her çağrı) ihtiyaçla uyumlu mu? Her çağrıda yeniden okunan pahalı ayar ya da başlangıçta bir kez okunup değişikliği kaçıran ayar var mı?
**C# sinyalleri**
- Kod içinde `"C:\\ProgramData\\..."`, `"http://localhost:9200"`, `TimeSpan.FromSeconds(30)` gibi ortamdan ortama değişebilecek sabit değerler
- `ConfigurationManager.AppSettings[...]` / `IConfiguration[...]` okumasının sıcak döngü içinde yapılması
- `const` ile tanımlanıp başka assembly'den kullanılan ve değişmesi muhtemel değer (`const` derleme anında çağıranın içine gömülür; `static readonly` daha geç bağlanır)
**Komşu başlıklardan ayrım:** Anlamı belirsiz bir sayının ya da string'in koda gömülmesi (sihirli sayı) ve aynı literalin birden çok yerde tekrarı 12.7 birincildir: kusurun kaynağı literalin adlandırılmamış olmasıdır ve öneri "adlandırılmış sabite çek" ise 10.6'ya kaymaz. 10.6 yalnızca sorun değerin nereye bağlanacağıysa birincildir: değer ortamdan ortama ya da kurulumdan kuruluma değişmesi gerektiği halde koda bağlanmışsa (adlandırılmış olsa bile) ve öneri onu config'e taşımaksa, ya da tersine değişmeyecek değer gereksiz yere config'e taşınmışsa. Değişkenin tipinin `dynamic`/`var` ile gizlenmesi bağlanma zamanı değil bildirim sorunudur, 10.2. Bağlanma zamanı seçimi (kod, config, çalışma anı) her durumda 10.6'dır, 5.3 değil. İş kuralı eşiklerinin kademe tablosunda koda gömülmesi de 10.6'dır.
**Bulgu sayılmaz**
- Gerçekten değişmeyen protokol ya da format sabitleri (HTTP durum kodları, sabit header adları, dosya imzaları)
- Repo'nun bu tür değerleri bilerek kodda tuttuğu ve eski sürümde de aynı biçimde olduğu durum
**Önem ipucu:** Ortama bağlı değerin koda gömülmesi (kurulumda değiştirilemez) Önemli; erken/geç bağlama tercihi Öneri

## 10.7 Relationship Between Data Types and Control Structures
**Neye bakılır**
- Verinin yapısı ile onu işleyen kontrol yapısı uyumlu mu? Sıralı veri sıralı kodla, koleksiyon döngüyle, seçenek kümesi `switch`/eşleme ile mi işleniyor?
- Tek bir değer için yazılmış kod, aslında birden çok değerin gelebileceği bir veriye mi uygulanmış (ilk eleman alınıp gerisi atlanıyor mu)?
- İsteğe bağlı (optional) veri, kontrol yapısında açıkça ele alınıyor mu?
**C# sinyalleri**
- Liste dönen bir çağrının sonucundan `.First()`/`[0]` alınıp diğer elemanların sessizce yok sayılması
- Aynı işlemin `item1`, `item2`, `item3` için kopyalanarak yazılması, koleksiyon + döngü yerine
**Komşu başlıklardan ayrım:** Döngünün kendisinin doğruluğu 16, `if`/`switch` düzeni ve enum üzerindeki `switch`'in eksik dalı 15.2, eşleme tablosuna dönüştürme 18 birincildir. 10.7 yalnızca veri biçimi ile kontrol yapısı arasındaki uyumsuzluk (yanlış yapı seçimi) için kullanılır.
**Bulgu sayılmaz**
- İş kuralı gereği gerçekten tek eleman beklenen ve bunu `Single()` ya da açık yorumla belirten kod
**Önem ipucu:** Verinin bir kısmının sessizce işlenmemesi Önemli; yapı uyumsuzluğundan doğan tekrar Öneri

## 10.8 Using Each Variable for Exactly One Purpose
**Neye bakılır**
- Aynı değişken, metodun farklı bölümlerinde farklı anlamlarla yeniden mi kullanılıyor (önce sayaç, sonra sonuç; önce ham değer, sonra temizlenmiş değer)?
- Değişkenin bazı değerleri özel anlam taşıyor mu (gizli anlam: `-1` "bulunamadı", `0` "sınırsız", boş string "varsayılan")?
- Tanımlanıp hiç kullanılmayan, yalnızca atanan, ya da başka bir değişkenin kopyası olarak duran değişken var mı?
**C# sinyalleri**
- `temp`, `result`, `value`, `s` gibi genel bir değişkenin metotta iki ayrı iş için yeniden atanması
- `int count` alanının `-1` değerinin "henüz yüklenmedi" anlamında kullanılması; `int?` ya da ayrı bir bayrak daha açık olur
- `string status` değişkeninde hem durum adı hem hata mesajının taşınması
- Diff'te tanımlanıp hiç okunmayan local değişken ya da alan (CS0168/CS0219/IDE0059 uyarıları)
**Komşu başlıklardan ayrım:** Değişkenin değil, routine parametresinin yeniden atanması 7.5 birincildir. 10.8 değişkenin amacına bakar: aynı değişkenin iki iş için kullanılması ya da değerine gizli anlam yüklenmesi. Tek amaçlı bir değişkenin tipinin `var`/`dynamic`/`object` ile gizlenmesi 10.8 değil 10.2'dir. Dönüş değerinde sihirli değer (`-1`, `null`) kullanılması 7.6 birincildir; aynı gizli anlam bir local ya da alanda tutuluyorsa 10.8.
**Bulgu sayılmaz**
- Döngü sayaçları (`i`, `j`) ve kısa, tek amaçlı `foreach` değişkenleri
- BCL'nin kendi sözleşmesindeki özel değerler (`IndexOf` → `-1`) çağrıldığı yerde hemen kontrol ediliyorsa
**Önem ipucu:** Gizli anlamlı değerin yanlış yorumlanabildiği durum Önemli; çok amaçlı geçici değişken Öneri
