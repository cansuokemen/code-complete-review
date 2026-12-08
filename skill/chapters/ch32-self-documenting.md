# 32 Self-Documenting Code

## 32.1 External Documentation
**Neye bakılır**
- Diff, repo içindeki bir dokümanın (README, `docs/`, ADR, config örneği) anlattığı davranışı değiştiriyor mu: yeni ya da yeniden adlandırılmış config anahtarı, varsayılan değer, komut satırı seçeneği, port, dosya yolu, endpoint? Doküman da güncellenmiş mi?
- Diff dokümanı güncellediyse, yazılan bilgi koddaki yeni davranışla uyuşuyor mu?
**C# sinyalleri**
- `appsettings.json`'a yeni anahtar ya da `IOptions<T>` sınıfına yeni property eklenmiş, `docs/` altındaki yapılandırma tablosu değişmemiş
- Varsayılan değer koddaki sabitte değişmiş, README'deki değer eski
- CLI argümanı ya da public endpoint adı değişmiş, örnek komutlar eski adı kullanıyor
**Bulgu sayılmaz**
- Repo içinde o davranışı anlatan doküman yoksa (dokümanın yokluğu tek başına bulgu değildir)
- Repo dışındaki dokümanlar (wiki, Confluence, Jira); diff'ten görülemez
**Önem ipucu:** Yanlış bilgi veren güncel olmayan doküman Önemli; doğrulanamıyorsa Soru

## 32.2 Programming Style as Documentation
**Neye bakılır**
- Kod, ne yaptığını yoruma ihtiyaç duymadan söylüyor mu? Bir yorum, anlaşılmaz bir ifadeyi açıklamak için koltuk değneği olarak mı kullanılmış; oysa açıklayıcı bir değişken, adlandırılmış sabit ya da adı olan küçük bir routine yorumu gereksiz kılardı?
- Karmaşık bir ifadenin ara sonuçlarına ad verilmiş mi, yoksa tek satırda iç içe çağrılarla mı yazılmış?
- Kodun yapısı (sıra, gruplama, erken dönüş) okuyana amacı gösteriyor mu?
**C# sinyalleri**
- `// gün sayısını saniyeye çevir` yorumu altında `x * 86400`; `TimeSpan.FromDays(x).TotalSeconds` ya da adlandırılmış sabit yorumu gereksiz kılar
- `// aktif ve süresi dolmamış kullanıcılar` yorumu altında uzun bir `Where` koşulu; `IsActiveAndValid(u)` ya da açıklayıcı değişken
- `if (status == 3 && (flags & 4) != 0)` gibi sihirli değerlerle yazılmış, anlamı ancak yorumla öğrenilen koşul
**Komşu başlıklardan ayrım:** 32.2, var olan bir yorumun koda yüklenmesi gereken işi yaptığı durumdur; çözüm yorum değil koddur. Ortada böyle bir yorum yoksa: karmaşık bool koşul 19.1, hesaplamanın routine'e çıkarılması 7.1. Sorun tek bir kötü adsa 11.x, tek bir sihirli sayıysa 12.7, tekrar eden mantığın routine'e çıkarılmasıysa 7.1. Yorumun kendisi kötüyse 32.4; yorum gerekli ama yoksa 32.5.
**Bulgu sayılmaz**
- Kodun zaten okunur olduğu ve yorumun ek bağlam (neden) verdiği durum
- Algoritmanın doğası gereği yorumla açıklanması gereken kısım (kriptografi, bit düzeyi protokol ayrıştırma), yorum varsa
**Önem ipucu:** Anlamı yalnızca yorumdan öğrenilebilen karmaşık mantık Önemli; küçük açıklayıcı değişken eksikliği Öneri

## 32.3 To Comment or Not to Comment
Review dışı: yorum yazmanın gerekliliği üzerine genel bir tartışmadır; diff'teki somut sorular 32.4 (var olan yorumun niteliği) ve 32.5 (eksik yorum) altındadır.

## 32.4 Keys to Effective Comments
**Neye bakılır**
- Yorum, altındaki kodla çelişiyor mu? Kod değişmiş, yorum eski davranışı mı anlatıyor (sayı, birim, koşul, varsayılan değer, sıra)?
- Yorum yalnızca kodun ne yaptığını satır satır tekrar mı ediyor, hiçbir bilgi (amaç, neden, kısıt) eklemiyor mu?
- Yorum, kodun amacını (niyetini) ve kodda ifade edilemeyen bilgiyi (dış sistemin davranışı, iş kuralı kaynağı, bilinen sınırlama) mı taşıyor?
- Diff bir metodun davranışını değiştirdiyse, o metodun XML doc'u ve satır içi yorumları da güncellenmiş mi?
- Eski kod silinmek yerine yorum satırına alınıp bırakılmış mı?
**C# sinyalleri**
- `// 3 kez dener` yorumu altında `maxRetries = 5`; `/// <returns>null if not found</returns>` olan metodun artık exception fırlatması
- `i++; // i'yi bir artır`, `return result; // sonucu döndür`
- `/// <summary>Gets the user.</summary>` gibi yalnızca metot adını tekrar eden XML doc, metot adı `GetUser` iken
- `<param>` etiketi olup imzadan kaldırılmış ya da adı değişmiş parametre
- Yeni satırın hemen üstünde ya da altında yorum satırına alınmış eski hali
**Komşu başlıklardan ayrım:** Var olan yorumun içeriği (çelişki, eskime, tekrar) 32.4'tür. Yorumun yanlış satıra kayması 31.6'dır. Routine adı ile gövdenin çelişmesi 7.3'tür. Değiştirilen satırın eskisinin yorum satırına alınıp bırakılması 32.4'tür (okura bilgi vermeyen yorum; öneri silmek); `// TODO remove` gibi geçici notlar 8.6'dır.
**Bulgu sayılmaz**
- Kod tabanında olağan ve bilerek kısa tutulan XML doc, public API'de araç (IntelliSense, doc üretimi) için gerekliyse; adı tekrar etse de
- Bölüm başlığı niteliğinde kısa özet yorumlar (`// Doğrulama`), metot içinde gerçekten ayrı adımları işaret ediyorsa
- Kod tabanının dili (Türkçe/İngilizce yorum) ile tutarlı yorum dili
**Önem ipucu:** Kodla çelişen yorum ya da XML doc Önemli (okuyanı yanlış yönlendirir); kodu tekrar eden yorum Öneri

## 32.5 Commenting Techniques
**Neye bakılır**
- Şaşırtıcı, bilinçli olarak alışılmadık ya da bir sorunu dolanan (workaround) kodun yanında nedenini açıklayan yorum var mı? Okuyan bunu "düzeltmeye" kalkıp hatayı geri getirebilir mi?
- Birimi belirsiz sayısal tanımlar (süre, boyut, oran) için birim adda ya da yorumda belirtilmiş mi?
- Kod tabanı public API'lerde XML doc kullanıyorsa, diff'te eklenen public tip ve üyelerde de var mı?
- Bir kuralın bilerek çiğnendiği yerde (derleyici ya da analyzer uyarısının bastırılması) gerekçe yazılmış mı?
**C# sinyalleri**
- `await Task.Delay(500);` gibi nedeni koddan çıkarılamayan bekleme, açıklamasız
- `#pragma warning disable`, `[SuppressMessage]`, `// ReSharper disable` gerekçesiz
- `int timeout = 30;` (saniye mi, milisaniye mi?); `TimeSpan` ya da `timeoutSeconds` adı yoksa yorum
- Komşu public üyelerin hepsinde `/// <summary>` varken diff'te eklenen public metotta yok
- Eski sürümle uyumluluk ya da dış sistemin bilinen bir davranışı nedeniyle yazılmış dal, kaynağı belirtilmemiş
**Komşu başlıklardan ayrım:** 32.5, belirli bir yerde gerekli olan yorumun eksikliğidir. Çözüm yorum değil daha açık kodsa 32.2. Var olan yorumun hatası 32.4. Boş ya da gerekçesiz catch (gerekçe yorumu eksikliği dahil) 8.4'tür. Gizli sıra bağımlılığının yorumla belirtilmemesi 14.1'dir. Gerekçesiz uyarı bastırma 32.5'tir (34.7 değil). Birim belirsizliğinin önerilen çözümü yeniden adlandırmaysa 11.1, tip değişikliğiyse (`TimeSpan`) 12.9 birincildir.
**Bulgu sayılmaz**
- Kod tabanında XML doc alışkanlığı yoksa ya da yalnızca bazı katmanlarda varsa ve diff o katmanda değilse; internal/private üyelerde XML doc eksikliği
- Kendini açıklayan kod için yorum eksikliği (yorum her yerde beklenmez)
- Gerekçesi PR açıklamasında yazılı ve kodu okuyan için kritik olmayan küçük seçimler
**Önem ipucu:** Açıklamasız workaround ya da uyarı bastırma Önemli; birimi belirsiz sayı Önemli; kod tabanının alışkanlığına göre eksik public XML doc Öneri

## 32.6 IEEE Standards
Review dışı: dokümantasyon standartları süreç konusudur; diff'ten okunamaz.
