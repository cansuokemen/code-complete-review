# 34 Themes in Software Craftsmanship

Bu bölüm her diff'te çalışır ve çapraz kesen temaları içerir. Önce yönlendirici olarak kullanılır: bir bulgu 5–32 arasındaki herhangi bir bölümün somut bir alt başlığına uyuyorsa (o bölüm bu çalıştırmada seçilmemiş olsa bile) birincil başlık oradır, 34 değil. 34 altına yalnızca hiçbir somut alt başlığa uymayan, tema düzeyindeki bulgular yazılır. Tek istisna 34.6'dır: kusurun özü bir iş kavramının koda yansımamasıysa (iş kuralı dizi indeksi, sayaç ya da uzunluk karşılaştırması gibi dil mekaniğiyle yazılmış) somut bir başlık da uysa 34.6 birincildir. Temiz kodda bu bölümden bulgu çıkmaması olağan sonuçtur.

## 34.1 Conquer Complexity
**Neye bakılır**
- Değişiklik, tek bir yerde gösterilemeyen ama diff'in bütününe yayılmış bir karmaşıklık ekliyor mu (ör. aynı akışı anlamak için birçok dosya, bayrak ve yan yolun birlikte izlenmesi gerekmesi)?
- Değişiklik, çözdüğü sorunla orantısız bir mekanizma kuruyor mu (küçük bir düzeltme için yeni soyutlama katmanları, genel çerçeveler, yapılandırma seçenekleri)?
**C# sinyalleri**
- Tek bir davranış değişikliği için birden çok yeni interface, factory ve options sınıfının birlikte eklenmesi; hiçbiri tek başına yanlış değil ama toplam yük amaçla orantısız
- Aynı özelliği açıp kapatan birden çok bağımsız bayrak/config anahtarının farklı katmanlara dağılması
**Komşu başlıklardan ayrım:** Karmaşıklık bir modülün bağımlılıklarında ya da katman yönündeyse 5.2; kararın dağılmasındaysa 5.3; tek bir routine'in birden çok işinde 7.2, uzunluğunda 7.4; karar noktası ve iç içe yapıda 19.4/19.6; bileşik koşulda 19.1. 34.1 yalnızca karmaşıklık diff'in bütününden doğuyor ve bunların hiçbirine tek başına bağlanamıyorsa birincildir.
**Bulgu sayılmaz**
- Sorunun kendisinin karmaşık olduğu ve çözümün bu karmaşıklığı makul ölçüde yansıttığı durum
- PR açıklamasında gerekçesi verilmiş ve kapsamı belli genişletilebilirlik
- Kod tabanının yerleşik mimarisine (ör. her servis için interface + implementasyon) uyan yapı
**Önem ipucu:** Öneri; amaçla belirgin orantısızlık bakımı zorlaştırıyorsa Önemli

## 34.2 Pick Your Process
Review dışı: proje süreci ve kalite süreci seçimi; diff'ten okunmaz.

## 34.3 Write Programs for People First, Computers Second
**Neye bakılır**
- Diff'in bütünü, ilk kez okuyan bir ekip üyesinin değişikliğin amacını koddan çıkarabileceği biçimde mi yazılmış, yoksa yalnızca derleyiciyi tatmin eden hileli/sıkıştırılmış yapılar mı kullanılmış?
- Okunabilirlik, ölçülmüş bir gereksinim olmadan kısalık ya da sözde performans uğruna feda edilmiş mi?
**C# sinyalleri**
- Diff'in birçok yerinde, tek tek başka bir başlığa bağlanamayacak kadar küçük ama birlikte okunmayı zorlaştıran sıkıştırılmış ifadeler (tek harfli lambda zincirleri, anlamı yalnızca yazarın bildiği kısaltmalar ve dolaylı yollar)
**Komşu başlıklardan ayrım:** Belirsiz ad 11.x; biçim/girinti 31.x; yorum eksikliği ya da kendini açıklamayan kod 32.x; karmaşık bool ifade 19.1; iç içe ternary 15.1 (tek satıra sıkıştırılması 31.5); ölçümsüz optimizasyon 25.4. 34.3 yalnızca okunabilirlik sorunu bu başlıkların hiçbirine düşmüyorsa birincildir; pratikte nadirdir.
**Bulgu sayılmaz**
- Ekibin yerleşik deyimi (pattern matching, switch expression, LINQ) yeni okuyana yabancı gelse bile
- Ölçülmüş ve belgelenmiş performans gerekçesi olan sıkı kod
- Stil tercihi farkı
**Önem ipucu:** Öneri

## 34.4 Program into Your Language, Not in It
**Neye bakılır**
- Kod, dilin ya da kod tabanının zaten kullandığı bir özelliği yok sayıp onu elle yeniden mi kuruyor? Örneğin projenin başka yerlerinde kullanılan `using`, `?.`/`??`, LINQ, `async`/`await`, `CancellationToken` yerine elle eşdeğeri yazılmış mı?
- Dilde doğrudan karşılığı olmayan bir disiplin (ör. durum modeli, değişmezlik, katman kuralı) gerektiğinde kod bunu bir sözleşmeyle ya da tiple mi sağlıyor, yoksa dilin sınırlarını bahane edip hiç mi sağlamıyor?
**C# sinyalleri**
- `try { ... } finally { x.Dispose(); }` elle yazılmış, aynı projede `using` yaygınken
- Async kod tabanında `Task.Delay` yerine `Thread.Sleep` ile bekleme
- Elle yazılmış ekleme/çıkarma döngüleriyle koleksiyon işlemleri, projenin diğer yerlerinde aynı iş LINQ ile yapılırken
**Komşu başlıklardan ayrım:** Döngünün kendisinin kontrolü 16.x; kaynağın bırakılmaması 10.5 (yönetilmeyen kaynak 13.2, return yolunda atlanan temizlik 17.1); eşitlik/dispose sözleşmesi 6.5; sınıf/tip eksikliği 6.1. `.Result`/`.Wait()` ile sync-over-async 25.3'tür; deadlock kanıtlanabiliyorsa doğruluk bulgusudur. 34.4 yalnızca sorun "proje bu özelliği kullanırken yeni kod onu elle yeniden kuruyor" ise ve daha somut bir başlık yoksa birincildir.
**Bulgu sayılmaz**
- Projenin hedef çatısında (ör. .NET Framework 4.x, eski C# sürümü) özelliğin bulunmaması
- Projede hiç kullanılmayan bir dil özelliğini önermek; bu bir stil tercihidir
- Ölçülmüş performans gerekçesiyle LINQ yerine döngü
**Önem ipucu:** Öneri; elle yeniden kurulan yapı hataya açık yol üretiyorsa Önemli

## 34.5 Focus Your Attention with the Help of Conventions
**Neye bakılır**
- Yeni kod, repo'nun belgelenmiş ya da yerleşik sözleşmesinden (adlandırma, hata işleme, log biçimi, katman düzeni, dosya yerleşimi) sapıyor mu ve bu sapma bir gerekçeye dayanmıyor mu?
- Aynı PR içinde aynı iş için iki farklı sözleşme mi kullanılmış?
**C# sinyalleri**
- Repo'nun `AGENTS.md`, `CLAUDE.md`, `.editorconfig` ya da docs/ altındaki kurallarına aykırı kullanım
- Aynı diff'te bir yerde `ILogger<T>`, bir yerde static logger; log mesajlarında iki farklı biçim
**Komşu başlıklardan ayrım:** Ad sözleşmesi 11.x; biçim ve yerleşim 31.x; hata işleme sözleşmesinin ve dönüş değeri/exception seçiminin tutarsızlığı 8.3; catch kullanımı 8.4. 34.5, sözleşme bu başlıkların hiçbirine düşmüyorsa (ör. dosya yerleşimi, log biçimi, repo'ya özgü yapılandırma kuralı) birincildir. Kural repo belgesinde yazılıysa bulguda belgeye atıf yap.
**Bulgu sayılmaz**
- Skill'in tercih ettiği ama repo'nun benimsemediği sözleşme
- Repo'nun kendi içinde zaten tutarsız olduğu ve yeni kodun bunlardan birine uyduğu durum
**Önem ipucu:** Belgelenmiş repo kuralının ihlali Önemli; yerleşik ama yazılı olmayan düzenden sapma Öneri

## 34.6 Program in Terms of the Problem Domain
**Neye bakılır**
- Üst düzey kod (servis, iş akışı, controller) problem alanının kavramlarıyla mı konuşuyor, yoksa iş kuralları ham teknik ayrıntıların (string bölme, index, byte, SQL parçası) arasında mı kaybolmuş?
- Alan kavramı için kod tabanında yerleşik bir ad varken diff yeni ya da teknik bir ad mı uyduruyor?
**C# sinyalleri**
- Diff'teki birden çok servis ya da iş akışı metodunda iş kuralının string bölme, byte işlemi ve SQL parçalarıyla iç içe yazılması; hiçbir yerde alan kavramına karşılık gelen bir tip ya da metot yok
**Komşu başlıklardan ayrım:** Bu başlık bölümün "yalnızca somut başlık yoksa" kuralının istisnasıdır. Bir iş kuralı dil mekaniğiyle (dizi indeksi, sayaç, uzunluk ya da eleman sayısı karşılaştırması, ham string parçası) yazılmış ve iş kavramı koda hiç yansımıyorsa, bu tek bir yerde olsa da kusurun özü budur ve 34.6 birincildir; literalin adsız olması 12.7, koşulun karmaşıklığı 19.1, metodun uzunluğu 7.4 "Ayrıca" satırına yazılır. Bu başlıklar yalnızca iş kavramı kodda görünürken sorun o öğenin kendisindeyse birincildir: kavram kodda adıyla görünüyor ama literal adsız ya da tekrar ediyor (12.7), kavram adlandırılmış ama koşul okunmuyor (19.1), metot yalnızca uzun (7.4). Kavram için veri ve işlemleriyle bir tip önerisi 6.1; routine içinde iş kuralı ile teknik ayrıntının karışması 7.2; ad ve aynı kavrama farklı adlar 11.x (11.3); kararın yanlış modülde olması 5.3.
**Bulgu sayılmaz**
- Altyapı, protokol ya da ayrıştırıcı kodu; orada teknik ayrıntı zaten problem alanıdır
- Kod tabanında yerleşik olan teknik terim
**Önem ipucu:** Öneri

## 34.7 Watch for Falling Rocks
**Neye bakılır**
- Diff'te sorunlu kodun tipik uyarı işaretleri birlikte görünüyor mu: derleyici uyarısının bastırılması, "geçici", "hack", "neden çalışıyor bilmiyorum" türü yorumlar, test edilmesi zor yapı, sürekli büyüyen bir dosyaya bir yama daha?
- Bu işaretler belirli bir alt başlığa bağlanamıyor ama birlikte bir risk mi gösteriyor?
**C# sinyalleri**
- Aynı dosyada birlikte görülen birkaç işaret: `<NoWarn>` listesine yeni uyarı kodu, `// HACK`/`// FIXME` yorumu, test edilemeyen yapı ve büyüyen bir metoda eklenen yeni özel durum
**Komşu başlıklardan ayrım:** Boş catch ve yutulan hata 8.4; geride kalmış geçici kod ve `// TODO remove`, `// geçici` notları 8.6; gerekçesiz uyarı bastırma 32.5; test eksikliği 22.x; refactoring ihtiyacı 24.2; yorumun kalitesi 32.4; uzun metot 7.4. Tek bir işaretin kendi başlığı varsa birincil başlık oradır. 34.7 yalnızca birden çok işaret birlikte bir risk gösteriyor ve hiçbiri tek başına bir başlığa bağlanamıyorsa birincildir.
**Bulgu sayılmaz**
- Tek başına görülen, kendi başlığı olan işaret (o başlığa yazılır)
- Üretilmiş koddaki işaretler
**Önem ipucu:** Öneri; bastırılan uyarı gerçek bir hatayı gizliyorsa Önemli

## 34.8 Iterate, Repeatedly, Again and Again
Review dışı: geliştirme sürecinde yinelemenin önemi; diff'ten okunmaz.

## 34.9 Thou Shalt Rend Software and Religion Asunder
Review dışı: tek bir yönteme ya da kurala körü körüne bağlanmama ilkesidir; diff'e değil review'ın kendisine uygulanır. Somut bir maliyeti gösterilemeyen kural ihlali bulgu yazılmaz.
