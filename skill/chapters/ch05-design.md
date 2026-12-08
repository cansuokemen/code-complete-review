# 5 Design in Construction

## 5.1 Design Challenges
Review dışı: tasarımın doğasını (belirsiz, deneme yanılmalı, ödünleşimli bir iş olduğunu) anlatır; diff'te ölçülecek bir ölçüt vermez. Bilinçli bir ödünleşimin gerekçesinin yazılmamış olması 32.5 altında değerlendirilir.

## 5.2 Key Design Concepts
**Neye bakılır**
- Değişiklik, sistemin bir parçasını anlamak için okunması gereken kod miktarını artırıyor mu? Yeni bağımlılık, okuyanın aynı anda akılda tutması gereken modül sayısını büyütüyor mu?
- Katmanlar arası bağımlılık yönü korunuyor mu? Alt katman (veri erişimi, domain, ortak kütüphane) üst katmanı (UI, API, host) tanımaya başlamış mı, ya da bir katman atlanarak doğrudan alttaki katmana inilmiş mi?
- Yeni ya da değişen bir sınıfın bağımlı olduğu tip sayısı (fan-out) belirgin şekilde artıyor mu? Bir sınıf yedi sekiz farklı servise, yardımcıya ve somut tipe birden dokunuyorsa bağ (coupling) yüksektir.
- Proje/assembly düzeyinde yeni bir referans döngü (A→B→A) ya da istenmeyen yön oluşturuyor mu?
- Değişiklik, aynı kavram için ikinci bir paralel yapı mı kuruyor (iki ayrı config okuyucu, iki ayrı log sarmalayıcı), yoksa var olana mı bağlanıyor?
**C# sinyalleri**
- Domain ya da Core projesine `using System.Web`, `System.Windows.Forms`, `Microsoft.AspNetCore.*` eklenmesi; ortak kütüphanenin host'a özgü tipe bağlanması
- Yeni `<ProjectReference>` ile bir alt projenin üst projeye referans vermesi ya da iki proje arasında karşılıklı referans
- Controller ya da UI formunun doğrudan `SqlConnection`/`DbContext` açması, servis katmanı varken onu atlaması
- Bir sınıfın constructor'ına ve gövdesine aynı anda çok sayıda somut tip (`new XClient()`, `new YRepository()`, static `Helper.Z`) girmesi
**Komşu başlıklardan ayrım:** 5.2, ölçülebilir yapısal özellikler içindir: bağımlılık yönü, katman ihlali, fan-out, döngü. Kod var olan bir soyutlamayı (interface, servis katmanı) atlayıp doğrudan somut tipe ya da alttaki katmana bağlanıyorsa kusurun kaynağı katman ayrımıdır ve 5.2 birincildir; bunun testi zorlaştırması 22.5, tipin yanlış projede durması 6.6 "Ayrıca" satırına yazılır. 22.5 yalnızca sorun test double kurgusu ya da öneri yalnızca test edilebilirlik için bir soyutlama eklemekse (saat, dosya sistemi), 6.6 yalnızca tipin hangi projede/namespace'te durduğu ve görünürlüğüyse birincildir. Sorun bir tasarım kararının (veri biçimi, dış servis, değişmesi muhtemel bir parça) yanlış yere sızması ya da sorumluluğun yanlış sınıfa verilmesiyse 5.3 birincildir. Sorun tek bir sınıfın interface'i ya da iç yapısıysa (dışarı açılan iç durum, yanlış kalıtım, Demeter zinciri) 6.x birincildir. Constructor'daki bağımlılık sayısı tek sınıfın büyüklüğü olarak ele alınıyorsa 6.3/6.4; katmanlar arası yön olarak ele alınıyorsa 5.2. Sorun tek bir routine'in içindeyse (birden çok iş, uzunluk, parametre) 7.x birincildir. Karmaşıklık hiçbir somut başlığa bağlanamıyor ve diff'in bütününden doğuyorsa 34.1; somut başlık varsa 34 kullanılmaz.
**Bulgu sayılmaz**
- Kod tabanının aynı yerde zaten yaptığı katman geçişi (ör. tüm formlar doğrudan aynı veri erişim sınıfını çağırıyorsa yeni form da çağırıyor); tutarlılık bulgu değildir, gerekirse "Kapsam dışı gözlem"
- Composition root'ta (Program.cs, Startup, DI kayıt metodu) çok sayıda tipe referans verilmesi; orası bağları kurmakla görevlidir
- Framework'ün gerektirdiği bağımlılık (controller'ın `Microsoft.AspNetCore.Mvc`'ye, servisin `ILogger<T>`'ye bağlı olması)
- Test projesinin üretim projelerine referans vermesi
**Önem ipucu:** Proje referans döngüsü ya da alt katmanın üst katmana bağlanması Önemli; fan-out artışı ya da paralel yapı Öneri

## 5.3 Design Building Blocks: Heuristics
**Neye bakılır**
- Değişmesi muhtemel bir karar (dosya/mesaj biçimi, dış servis adresi ve protokolü, veritabanı türü, platforma özgü kod, iş kuralı eşiği) tek bir yerde gizlenmiş mi, yoksa birden çok çağırana dağılmış mı?
- Yeni sorumluluk doğru sınıfa mı verilmiş? Bir işi yapmak için gereken veriye en yakın sınıf o işi mi yapıyor, yoksa başka bir sınıf veriyi çekip dışarıda mı işliyor?
- Bir kavram (bağlantı dizesi, retry politikası, durum geçişi, zaman aşımı) için tek bir kontrol noktası var mı? Aynı kararın kopyaları birbirinden habersiz değişebilir mi?
- Durum geçişleri olan bir yapı (iş akışı, bağlantı durumu, kuyruk tüketicisi) açık bir durum modeliyle mi yönetiliyor, yoksa birbirinden bağımsız bool alanların kombinasyonuyla mı?
**C# sinyalleri**
- Aynı mesaj ya da dosya biçimini ayrıştıran kodun (ör. `split('|')`, sabit index'le alan okuma, aynı JSON alan adları) birden çok sınıfta tekrar etmesi
- Dış servisle konuşma biçiminin (istek kurma, yanıt ayrıştırma, hata kodu yorumlama) birden çok sınıfta ayrı ayrı yazılması
- Platforma ya da sağlayıcıya özgü kodun (`OperatingSystem.IsWindows()`, belirli bir veritabanı lehçesi) tek bir noktada toplanmak yerine birçok sınıfa dağılması
- `_isConnected`, `_isStopping`, `_isRetrying` gibi birden çok bool alanın birlikte geçersiz kombinasyonlara izin vermesi
- Bir sınıfın başka bir nesnenin alanlarını tek tek okuyup hesaplama yapması (hesaplama verinin sahibi sınıfta olabilir)
**Komşu başlıklardan ayrım:** 5.3, kararın nerede durduğuyla ilgilidir: gizlenmesi gereken bir kararın birden çok yere yayılması, sorumluluğun yanlış sınıfa verilmesi, tek kontrol noktasının olmaması. Aynı kodun tekrar etmesi tek başına 7.1'dir; tekrar eden şey değişmesi muhtemel bir tasarım kararıysa (biçim, protokol, servis bilgisi) ve öneri onu tek bir sınıfa/modüle toplamaksa 5.3 birincildir. Somut bir üçüncü parti istemcinin (Elasticsearch, MSMQ, SMTP, WMI) çağrılarının dağılması ve öneri onun etrafında yeni bir adapter sınıfı kurmaksa 6.4'tür. Bir sınıfın kendi iç verisini dışarı açması 6.2'dir; sınıflar arası karar dağılımı 5.3'tür. Değişmeye açık bir bilgi (dış sistemin hata metni ya da kodu, protokol ayrıntısı, mesaj biçimi) gizlenmeyip çağıran koda gömülmüş ve kod ona göre karar veriyorsa (ör. exception mesajındaki metne bakarak dallanma) kusurun kaynağı bilgi gizlemedir ve 5.3 birincildir: o literali sabite çekmek (12.7) bilgiyi yine dışarıda bırakır, bunu hangi catch/hata dalında yaptığı (8.3, 8.4) etkinin göründüğü yerdir; bunlar "Ayrıca" satırına yazılır. Sihirli sayı/string'in yalnızca adsız olması ve aynı literalin tekrarı 12.7'dir; değerin config'e mi kod sabitine mi ait olduğu (bağlanma zamanı) 10.6'dır. Tip kontrolüyle davranış seçen `switch`/`if` zinciri 15.2, delegate/strateji tablosuyla çözülecekse 18.5'tir. Fan-out ve katman yönü 5.2'dir. Bir routine'in içindeki soyutlama düzeyi karışması 7.2'dir; tasarım kararının routine'ler değil sınıflar/modüller arasında dağılması 5.3'tür. Alan kavramının teknik ayrıntıda kaybolması, öneri kararı bir sınıfa ya da modüle taşımaksa 5.3; kusurun özü iş kuralının indeks, sayaç ya da uzunluk gibi dil mekaniğiyle yazılıp iş kavramının koda yansımamasıysa (tek bir yerde olsa da) 34.6. Routine kılığındaki gereksiz sınıf 6.4'tür, 5.3 değil.
**Bulgu sayılmaz**
- Bugün tek kullanımı olan bir değerin henüz soyutlanmamış olması; somut bir ikinci kullanım ya da değişim beklentisi yoksa "ileride lazım olur" gerekçesiyle soyutlama istenmez
- Kod tabanında aynı kararın zaten aynı biçimde yerleşik olduğu yere yeni kodun uyması
- Tek implementasyonu olan arayüz eksikliği; test ya da değişim ihtiyacı görünmüyorsa bulgu değildir
- Geçici, belgelenmiş bilinçli tercih (PR açıklamasında ya da yorumda gerekçesi yazılı)
**Önem ipucu:** Dış protokol/biçim kararının birden çok yere dağılması ya da durum modelinin geçersiz kombinasyonlara izin vermesi Önemli; tek yerde kalan küçük sorumluluk kayması Öneri

## 5.4 Design Practices
Review dışı: yineleme, yukarıdan aşağı/aşağıdan yukarı yaklaşım, prototip, ortak tasarım ve ne kadar tasarım yapılacağı gibi süreç pratiklerini anlatır; diff'ten okunmaz. Bu pratiklerin eksikliğinin koddaki sonucu 5.2 ya da 5.3 altında yazılır.

## 5.5 Comments on Popular Methodologies
Review dışı: metodolojiler hakkında görüş; diff'te karşılığı yoktur.
