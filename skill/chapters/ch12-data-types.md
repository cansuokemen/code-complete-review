# 12 Fundamental Data Types

## 12.1 Numbers in General
**Neye bakılır**
- Bölme işleminde payda sıfır olabilir mi?
- Farklı sayısal tiplerin karıştığı işlemlerde örtük dönüşüm sonucu değiştiriyor mu (tam sayı bölmesi, `int` ile `double` karışımı)?
- Karşılaştırmada iki taraf aynı tipte mi? Farklı tiplerin karşılaştırılması derleyicinin seçtiği dönüşüme bırakılmış mı?
**C# sinyalleri**
- `int a / int b` sonucunun `double`/`decimal` değişkene atanması (kesir önce kaybolur): `double ratio = done / total;`
- `x / count` ya da `% n` ifadesinde `count`/`n` için sıfır kontrolü yok, değer dış veriden ya da boş koleksiyondan gelebiliyor
- `long` ile `int`, `uint` ile `int` karşılaştırması ya da `TimeSpan.TotalMilliseconds` (double) ile `int` eşik karşılaştırması
**Komşu başlıklardan ayrım:** Sihirli sayının bir adlandırılmış sabite çevrilmesi önerisi 12.7 birincildir; 12.1 yalnızca sayısal işlemin doğruluğu (bölme, tip karışımı, sıfıra bölme; boş koleksiyon üzerinden ortalama dahil) için birincildir. Ortama göre değişmesi gereken değer koda gömülmüşse 10.6.
**Bulgu sayılmaz**
- `0`, `1`, `-1` gibi döngü ve indekslemede açık anlamlı değerler; `* 100` ile yüzde, `/ 2` ile yarı gibi bağlamdan anlaşılan sayılar
- Testlerde arrange verisi olarak kullanılan sayılar
**Önem ipucu:** Tam sayı bölmesi ya da sıfıra bölme ile yanlış sonuç/çökme Kritik ya da Önemli; yalnızca teorik tip karışımı Öneri

## 12.2 Integers
**Neye bakılır**
- Tam sayı işlemi taşabilir mi (çarpım, toplam, sayaç, zaman damgası, byte sayısı)? Ara sonuç tipin sınırını aşabiliyor mu?
- Taşma sessizce mi geçiyor yoksa yakalanıyor mu? Taşmanın önemli olduğu yerde `checked` ya da daha geniş tip kullanılmış mı?
- `long`'dan `int`'e daraltıcı cast, değerin sığdığı kontrol edilmeden mi yapılıyor?
**C# sinyalleri**
- `int total = a * b;` ya da `int bytes = count * size;` büyük değerlerde taşabiliyor; `long` ya da `checked(...)`
- `(int)someLong`, `(int)stream.Length`, `(int)timeSpan.TotalMilliseconds` gibi daraltıcı cast, sınır kontrolsüz
- `int` sayaç ya da kimlik alanının uzun çalışan serviste (olay sayısı, sıra numarası) taşma ihtimali
- `Math.Abs(int.MinValue)` gibi sınır değer davranışları; `-x` ile işaret çevirme
- `unchecked` bloğunun hash hesabı dışında, gerekçesiz kullanılması
**Komşu başlıklardan ayrım:** İş değerlerinde (boyut, toplam, sayaç, kimlik) taşma ya da daraltıcı cast 12.2'dir. Daraltma ya da çözünürlük kaybı bir performans ölçümünün içindeyse (geçen sürenin `int` milisaniyeye kesilmesi, ölçümün duvar saatiyle yapılması) kusurun kaynağı ölçüm yöntemidir ve birincil 25.4'tür; 12.2 "Ayrıca" satırına yazılır.
**Bulgu sayılmaz**
- `GetHashCode` içinde bilerek `unchecked` taşmaya izin verilmesi
- Değer aralığı iş kuralı gereği küçük olan sayaçlar (ör. gün içindeki saat, sayfa boyutu üst sınırı uygulanmış)
- Projede `<CheckForOverflowUnderflow>` açıksa
**Önem ipucu:** Taşmanın sessizce yanlış sayı (ör. negatif boyut, yanlış toplam) üretmesi Kritik ya da Önemli; teorik taşma Soru

## 12.3 Floating-Point Numbers
**Neye bakılır**
- Para, miktar ya da kesin ondalık gerektiren değerler `double`/`float` ile mi tutuluyor? Bu tür değerlerde `decimal` gerekir.
- Kayan noktalı sayılar `==` ile mi karşılaştırılıyor?
- Çok büyük ile çok küçük sayıların toplanması ya da çok sayıda küçük değerin biriktirilmesi hassasiyet kaybına yol açıyor mu?
- `double` sonuç `int`'e çevrilirken yuvarlama mı kesme mi yapılıyor ve bu bilinçli mi? `Math.Round` varsayılan olarak bankacı yuvarlaması (to even) yapar; beklenen bu mu?
**C# sinyalleri**
- `double price`, `float amount`, `double balance` gibi parasal alanlar; veritabanında `decimal`/`money` kolonunun `double`'a eşlenmesi
- `if (a == b)` ya da `if (x == 0.0)` ile `double` karşılaştırması; tolerans (`Math.Abs(a - b) < epsilon`) yok
- `(int)(value * 100)` ile yüzde/kuruş hesabı (kesme hatası)
- `Math.Round(x)` çağrısının `MidpointRounding` belirtilmeden parasal hesapta kullanılması
- `double.NaN` ya da `Infinity` ihtimalinin (0'a bölme, boş ortalama) kontrol edilmemesi
**Komşu başlıklardan ayrım:** Kültüre bağlı sayı ayrıştırma ve biçimlendirme sorunu sayısal hassasiyetten değil metin dönüşümünden kaynaklandığı için 12.4 birincildir; tip seçimi ve karşılaştırma 12.3.
**Bulgu sayılmaz**
- Ölçüm, istatistik, oran, yüzde gösterimi gibi kesinlik gerektirmeyen değerlerde `double`
- Bilimsel/ölçüm hesaplarında toleranslı karşılaştırma zaten yapılıyorsa
**Önem ipucu:** Parasal değerde `double` ya da `==` karşılaştırmasından doğan yanlış sonuç Kritik ya da Önemli; ölçüm verisinde küçük hassasiyet Öneri

## 12.4 Characters and Strings
**Neye bakılır**
- String karşılaştırması, büyük/küçük harf ve kültür açısından niyete uygun mu? Makine için (anahtar, dosya yolu, protokol değeri, enum adı) ordinal; kullanıcıya gösterilen metin sıralaması için kültüre duyarlı karşılaştırma gerekir.
- Büyük/küçük harf dönüşümü kültüre bağlı mı yapılıyor? Türkçe kültürde `i`/`I` dönüşümü (`"file".ToUpper()` → `"FİLE"`) eşleşmeyi bozar.
- Sayı, tarih ve ondalık değerler string'e çevrilirken ya da ayrıştırılırken kültür belirtilmiş mi? Makineler arası veri (config, log, dosya, protokol) için `InvariantCulture` gerekir.
- Boş ve null string ayrımı tutarlı mı ele alınıyor? Encoding (UTF-8/ANSI) açıkça belirtilmiş mi?
**C# sinyalleri**
- `a.ToLower() == b.ToLower()` ya da `a.ToUpper() == "ADMIN"`; `string.Equals(a, b, StringComparison.OrdinalIgnoreCase)` olmalı
- `str.StartsWith("x")`, `EndsWith`, `IndexOf(string)`, `string.Compare(a, b)` StringComparison belirtilmeden (bu overload'lar mevcut kültürü kullanır)
- `Dictionary<string, T>`/`HashSet<string>` için anahtar karşılaştırıcısının (`StringComparer.OrdinalIgnoreCase`) gerektiği halde verilmemesi
- `double.Parse(s)`, `decimal.ToString()`, `DateTime.Parse(s)`, `string.Format("{0}", x)` IFormatProvider/`CultureInfo.InvariantCulture` olmadan, makine verisi için
- `File.ReadAllText(path)` / `new StreamReader(...)` encoding belirtilmeden, dosyanın ANSI ya da BOM'suz olabildiği yerde
- `str == ""` ile `str == null` karışık; `string.IsNullOrEmpty`/`IsNullOrWhiteSpace` ihtiyacı
- `Substring(start, length)` ile uzunluk kontrolsüz kesme
**Komşu başlıklardan ayrım:** Kültüre bağlı sayı/tarih ayrıştırma ve biçimlendirme 12.4'tür (12.3 değil). Dış girdinin `Parse` yerine `TryParse` ile alınmaması 8.1'dir. Döngüde string birleştirmenin maliyeti 26.2'dir.
**Bulgu sayılmaz**
- `==` ile string eşitliği (C#'ta ordinal ve büyük/küçük harf duyarlı, niyet buysa doğru)
- Kullanıcıya gösterilen metinde bilerek `CurrentCulture` kullanımı
- Repo'da `InvariantGlobalization` açıksa kültür kaynaklı uyarılar
**Önem ipucu:** Türkçe kültürde eşleşmeyi bozan karşılaştırma ya da yanlış ondalık ayrıştırma Kritik ya da Önemli (veri kaybı/yanlış eşleşme); boş/null ayrımı Öneri

## 12.5 Boolean Variables
**Neye bakılır**
- `bool` ile ifade edilen kavram aslında ikiden fazla durum mu taşıyor (ör. `null` anlamlı `bool?`, ya da sonradan üçüncü durum eklenecek seçim)?
- `bool?` kullanılıyorsa `null` değerinin ne anlama geldiği açık ve her kullanımda aynı mı?
- Bir DTO, options ya da parametre tipinde yeni bir seçenek, var olan bool'un yanına ikinci bir bool olarak mı eklenmiş; iki bool'un bazı kombinasyonları anlamsız mı?
**C# sinyalleri**
- `bool? isApproved` ile üç durum (onaylı, reddedildi, beklemede) ifade edilmesi; enum daha açık
- `bool?` değerinde `null`'ın bir yerde "henüz yüklenmedi", başka yerde "bilinmiyor" anlamında kullanılması
- Bir DTO ya da options sınıfına `IsAsync` yanına `IsBatch` eklenmesi; dört kombinasyondan biri geçersiz, tek bir enum (`Mode`) daha açık
**Komşu başlıklardan ayrım:** 12.5 yalnızca bool'un tip olarak doğru seçilip seçilmediği (bool mu `bool?` mu enum mu) içindir. Bileşik bool ifadenin sadeleştirilmesi, De Morgan, karmaşık koşulun adlandırılmış değişkene ya da metoda alınması 19.1'dir. `== true`, `? true : false`, `if (c) return true; else return false;` gibi gereksiz karşılaştırmalar 15.1'dir. Aynı koşulun birden çok yerde tekrarı 7.1'dir. Bool değişkenin adı 11.2'dir. Bool bayrak parametresinin routine'e iki ayrı iş yaptırması 7.2'dir. Bir sınıfın durumunu taşıyan bool alanların birlikte geçersiz kombinasyonlara izin vermesi (durum modeli eksikliği) 5.3'tür.
**Bulgu sayılmaz**
- `bool?` değerinin `null`'ı tek ve belgelenmiş bir anlamda kullanılıyorsa
- Gerçekten iki durumlu ve genişlemesi beklenmeyen kavram için `bool`
**Önem ipucu:** Üç durumun bool ile karıştırılması yanlış dallanmaya yol açıyorsa Önemli; enum önerisi Öneri

## 12.6 Enumerated Types
**Neye bakılır**
- Sınırlı bir seçenek kümesi için `int` ya da `string` sabitleri yerine enum kullanılmış mı?
- `int`'ten enum'a cast, değerin tanımlı olup olmadığı kontrol edilmeden mi yapılıyor? C#'ta herhangi bir int enum'a cast edilebilir.
- Enum değerleri dışarıya (veritabanı, dosya, API, agent protokolü) sayı olarak yazılıyorsa, mevcut üyelerin sayısal değeri değiştirilmiş ya da araya yeni üye eklenip kaydırılmış mı?
- `[Flags]` enum'da değerler ikinin kuvveti mi, `None = 0` var mı?
**C# sinyalleri**
- `(Status)intValue`, `(MyEnum)reader.GetInt32(...)`, `(MyEnum)Convert.ToInt32(x)` sonrasında `Enum.IsDefined` kontrolü yok
- Mevcut enum'un ortasına üye eklenmesi ya da açık değer verilmemiş enum'un serileştirilip saklanması
- `if (type == 3)`, `if (mode == "Active")` gibi enum olması gereken sihirli değerler
- `[Flags]` enum'da `1, 2, 3` gibi çakışan değerler
**Komşu başlıklardan ayrım:** Dış girdiden gelen değerin genel doğrulaması (`Enum.Parse` yerine `TryParse` dahil) 8.1; enum'a özgü cast/`IsDefined` ve saklanan değerlerin sabitliği 12.6. Enum üzerinde dallanan `switch`'te `default` dalının eksikliği ya da tanınmayan değeri yutması 15.2'dir. Durum kodu üzerindeki kuralların bir tipe toplanması 6.1'dir.
**Bulgu sayılmaz**
- Enum değerinin yalnızca uygulama içinde kullanıldığı, dışarıya yazılmadığı durumda üye sıralamasının değişmesi
**Önem ipucu:** Saklanan/protokol enum değerinin kayması Kritik; tanımsız cast değeri Önemli; enum yerine int/string Öneri

## 12.7 Named Constants
**Neye bakılır**
- Tekrar eden ya da anlamı açık olmayan literal değerler (sayı, string, anahtar adı, header, config anahtarı) adlandırılmış sabite çekilmiş mi?
- Aynı değer birden çok yerde literal olarak mı yazılmış? Biri değişince ötekisinin unutulma riski var mı?
- Sabit gerçekten değişmez mi? "Sabit" diye tanımlanmış ama değiştirilebilir bir alan mı?
**C# sinyalleri**
- Aynı string'in (`"DefaultConnection"`, `"application/json"`, kuyruk adı, cache anahtarı, kolon adı) dosyada ya da PR'da birden çok kez geçmesi
- `Take(500)`, `TimeSpan.FromMinutes(5)`, `buffer = new byte[8192]` gibi anlamı olan ama adsız değerler
- Sabit sınıfının içinde `public static string` (readonly değil) alanlar; değiştirilebilir "sabit"
**Komşu başlıklardan ayrım:** Değer adlandırılmamışsa ya da aynı literal birden çok yerde tekrar ediyorsa 12.7; kusurun kaynağı sabitin tanımlanmamış olmasıdır ve değerin ileride config'e taşınabileceği ihtimali birincili 10.6'ya kaydırmaz. 10.6 yalnızca bulgunun özü değerin koda mı config'e mi bağlanacağıysa (ortamdan ortama değiştiği için config'e taşınmalı, ya da `const`/`static readonly` seçimi başka assembly'ye gömülmeyi etkiliyor) birincildir. Adlandırılmış ama adı kötüyse 11.2. Tekrar eden şey bir biçim/protokol kararıysa ve öneri onu tek bir sınıfa toplamaksa 5.3; dış sistemin hata metni ya da protokol ayrıntısı koda literal olarak gömülüp ona göre karar veriliyorsa sorun adlandırma değil bilgi gizlemedir, 5.3. Sayının kendisi yanlış hesap üretiyorsa 12.1. İş kuralı bir indeks, sayaç ya da uzunluk literaliyle yazılmış ve kusurun özü iş kavramının koda yansımamasıysa 34.6 birincildir; literali sabite çekmek kavramı adlandırmaya yetmiyorsa 12.7 "Ayrıca" satırında kalır.
**Bulgu sayılmaz**
- Tek yerde kullanılan ve bağlamdan anlamı açık literal (`string.Join(", ", ...)`, `Substring(0, 1)`)
- Log mesajı metinleri, kullanıcıya gösterilen ve kaynak dosyası (resx) kullanmayan projede tek yerde geçen metin
- Test verisi
**Önem ipucu:** Aynı değerin birden çok yerde tekrarı (birlikte değişmesi gereken) Önemli; tek adsız sayı Öneri

## 12.8 Arrays
**Neye bakılır**
- Dizi/liste indeksleri sınırlar içinde mi? Son eleman, boş koleksiyon ve tek elemanlı koleksiyon durumları düşünülmüş mü?
- Çok boyutlu dizilerde ya da birden çok paralel dizide indeksler karıştırılabilir mi?
- Birbirine paralel dizi/liste (aynı indeksteki elemanlar ilişkili) yerine tek bir tip (record/class) koleksiyonu daha güvenli olur mu?
- Sabit boyutlu dizi, değişken uzunlukta veri için mi kullanılmış?
**C# sinyalleri**
- `arr[arr.Length]`, `list[list.Count]` gibi bir fazla (off-by-one) doğrudan erişim
- `split[1]`, `parts[2]` gibi `string.Split` sonucunun uzunluk kontrolsüz indekslenmesi
- `names` ile `values`'un ayrı listelerde tutulup aynı indeksle ilişkilendirilmesi (veri yapısı olarak)
- `new byte[1024]` ile okunan verinin tamamının sığdığının varsayılması; `Read` dönüş değerinin kullanılmaması
**Komşu başlıklardan ayrım:** Döngü sınırı ve sayaç doğruluğu (`i <= Length`, paralel dizilerin döngüde aynı indeksle dolaşılması) 16.4 birincildir; 12.8 döngü dışındaki indeks erişimi ve dizi/koleksiyon tipi seçimi içindir; paralel diziler yerine tek kayıt tipi önerisi 12.8'dir. Sınıfın iç dizisini dışarı açması 6.2'dir. Dış girdiden gelen verinin (ör. dosya satırı) bölünüp indekslenmesinde doğrulama eksikliği 8.1 ile birlikte; öneri "uzunluğu kontrol et" ise birincil 12.8.
**Bulgu sayılmaz**
- `foreach`, LINQ ya da `Span` dilimleme ile indeks hatası riskinin olmadığı kullanım
- Format garanti edilmiş ve öncesinde doğrulanmış verinin indekslenmesi
**Önem ipucu:** Sınır dışı erişimle çökme ya da yanlış veri Kritik veya Önemli; paralel dizi Öneri

## 12.9 Creating Your Own Types (Type Aliasing)
**Neye bakılır**
- Birbiriyle karıştırılabilecek aynı ilkel tipte değerler (kullanıcı kimliği ile collector kimliği, saniye ile milisaniye) ayrı tiplerle korunabilir mi?
- `using` alias ya da yeni tip, gerçekten anlam katıyor mu, yoksa yalnızca bir dolaylılık mı ekliyor?
**C# sinyalleri**
- `Guid customerId, Guid orderId` gibi yan yana aynı tipli kimlikler, karıştırılmış argüman riskiyle
- Süre için `int`/`long` (`TimeSpan` yerine), dosya boyutu için çıplak `long` + birim yorumu
- Anlam katmayan `using Str = System.String;` gibi alias
**Komşu başlıklardan ayrım:** 12.9, tek bir ilkel değerin (kimlik, süre, boyut) aynı tipteki başka bir değerle karıştırılmasını önleyen ayrı tip içindir. Birlikte gezen değer grubunun bir record'a toplanması 13.1; parametre sayısı ya da sırası sorunu 7.5; kavramın üzerindeki kuralların da tipe toplanması 6.1. Birim belirsizliğinin ad ile çözülmesi 11.1, yorumla çözülmesi 32.5'tir. Yeni tipin sınıf tasarımı (sorumluluk, arayüz) 6.x'tir.
**Bulgu sayılmaz**
- Tek yerde kullanılan, karışma riski olmayan ilkel değer
- Repo'nun bilinçli olarak ilkel tiplerle çalıştığı DTO/serileştirme katmanı
**Önem ipucu:** Karıştırılabilir aynı tipli değerler gerçek bir çağrıda yer değiştirmişse Kritik; risk olarak Öneri
