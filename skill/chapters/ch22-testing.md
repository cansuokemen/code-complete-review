# 22 Developer Testing

Test framework'ü (xUnit, NUnit, MSTest) ne olursa olsun aynı ölçütler geçerlidir; attribute ve assert adları yalnızca örnektir.

## 22.1 Role of Developer Testing in Software Quality
Review dışı: geliştirici testinin kalite stratejisindeki yeri bir süreç konusudur; diff'te test eksikliği 22.2'de, test kapsamının niteliği 22.3'te incelenir.

## 22.2 Recommended Approach to Developer Testing
**Neye bakılır**
- Diff test kodu içeriyorsa: yeni ya da değişen davranışın (her yeni dal, yeni iş kuralı, değişen hesaplama) o testlerde karşılığı var mı?
- Testler yalnızca "her şey yolunda" senaryosunu mu sınıyor? Hatalı girdi, bulunamayan kayıt, dış servis hatası gibi kirli senaryolar da var mı? Hata yollarının sayısı çoğu zaman mutlu yoldan fazladır; test seti bunu yansıtmalı.
- Değişen davranış, var olan bir testin beklentisini de değiştirmesi gerekirken o test olduğu gibi mi kalmış? (Test değişmeden geçiyorsa ya o davranışı sınamıyordur ya da değişiklik sanıldığı yerde değildir.)
- Test, gereksinimi (PR'ın/task'ın söylediği davranışı) mı sınıyor, yoksa yalnızca yazılan kodun o anki çıktısını mı kopyalıyor?
**C# sinyalleri**
- `src/` altında yeni `if`/`switch` dalı ya da yeni public metot; diff'teki test dosyalarında karşılığı yok
- Değişen bir parse/eşleme/hesaplama routine'i (ör. bir servis yanıtını çözen, Elasticsearch sorgusunu ya da SQL fingerprint'ini üreten kod) için diff aynı alanın başka testlerini değiştirirken bu routine'in testine dokunmamış
- Test sınıfında yalnızca `Returns_Result_When_Valid` türü olumlu testler; aynı metot için `Throws...`/`Returns...When...Missing` testi yok
- Beklenen değer, üretim kodu çalıştırılıp çıktısı kopyalanarak yazılmış izlenimi veren uzun sabit string/JSON
**Komşu başlıklardan ayrım:** Diff'teki testler değişen davranışı hiç sınamıyorsa ya da yalnızca temiz senaryoyu sınıyorsa 22.2. Test var ama hangi girdileri seçtiği zayıfsa (sınır değer, eşdeğerlik sınıfı, hata yolu eksik) 22.3. Bir hata düzeltmesinde hatayı yeniden üreten testin olmaması 22.6. Davranış değiştirmeyen bir refactoring'in testsiz yapılması 24.4'tür; 22.2 yeni ya da değişen davranış içindir.
**Bulgu sayılmaz**
- Diff hiç test dosyası içermiyorsa test eksikliği bulgu değildir, Soru da değildir: diff yalnızca değişen dosyaları gösterir, mevcut testler görünmez. Bu bölümün bulguları diff'teki test kodundan çıkar (diff test içeriyor ama değişen davranışı ya da yeni dalı sınamıyor, kirli durum eksik, test kendisi hatalı).
- Yalnızca config, csproj, AssemblyInfo, setup/pipeline YAML, üretilmiş kod (`*.Designer.cs`, migration) ya da log mesajı metni değişmişse
- Kod tabanının birim testi değil entegrasyon/E2E testiyle ilerlediği bilinen alanlar (ör. UI event bağlama, installer, Windows service host kurulumu); bu sözleşmeyle tutarlı değişiklik
- PR açıklamasında testin neden yazılmadığı ve nasıl doğrulandığı (lab, manuel senaryo) belirtilmişse; gerekirse Soru
**Önem ipucu:** Kritik iş kuralı ya da veri dönüşümü değişip diff'teki testler onu hiç sınamıyorsa Önemli; yalnızca kirli senaryo eksikliği Öneri

## 22.3 Bag of Testing Tricks
**Neye bakılır**
- Testler sınır değerleri sınıyor mu: tam sınırın kendisi, bir altı ve bir üstü (0, 1, boş koleksiyon, tek eleman, en büyük değer, limitin tam eşiği)?
- Girdiler eşdeğerlik sınıflarına göre mi seçilmiş, yoksa aynı sınıftan birkaç değer mi denenmiş? Her farklı davranış sınıfından (geçerli, geçersiz, boş, null, çok büyük) bir temsilci var mı?
- Kodun her dalı ve her bileşik koşulun her parçası en az bir testte farklı sonuç üretiyor mu? Yeni eklenen `else`, `catch`, erken `return` yolu sınanmış mı?
- Hata yolları sınanıyor mu: beklenen exception tipi ve mesajı, dış bağımlılığın hata döndürmesi, iptal (`CancellationToken`), zaman aşımı?
- Test verisi, beklenen sonucun elle kolayca doğrulanabileceği değerlerden mi seçilmiş? Rastgele görünen büyük sayılar ve uzun metinler beklenen değerin doğruluğunu denetlemeyi zorlaştırır.
**C# sinyalleri**
- Sayfalama, batch boyutu, timeout, retry sayısı gibi limit içeren yeni kod; testler yalnızca limitin çok altındaki bir değerle çalışıyor
- `[Theory]`/`[TestCase]`/`[DataRow]` satırlarının hepsi aynı eşdeğerlik sınıfından (ör. hepsi geçerli, kısa, ASCII string)
- Diff'e yeni `catch` ya da `if (x == null) return ...;` dalı eklenmiş, testlerde o dalı tetikleyen girdi yok
- Tarih/saat işleyen kodda ay sonu, yıl dönümü, saat dilimi ya da `DateTime.MinValue` gibi sınırların hiç denenmemesi
- String işleyen kodda boş, yalnız boşluk, Türkçe karakter (`İ/ı`), çok uzun girdi denenmemesi
**Komşu başlıklardan ayrım:** Test var ama seçtiği girdiler değişikliğin riskli noktalarını kapsamıyorsa 22.3. Test kodu doğru girdiyi seçmiş ama kendisi hatalıysa (assert yok, yanlış beklenti, hiç başarısız olamaz) 22.4.
**Bulgu sayılmaz**
- Sınır değerin tip ya da framework tarafından zaten imkânsız kılındığı durum (ör. `uint` için negatif, `[Range]` ile doğrulanan ve doğrulaması ayrıca test edilen alan)
- Her olası kombinasyonun test edilmemesi; değişikliğin dokunduğu sınırlar sınanmışsa yeterlidir
- Test verisi seçiminde yalnızca tarz farkı (sabit mi, builder mı, `[Theory]` mi)
**Önem ipucu:** Değişikliğin kendi sınırı ya da yeni hata yolu hiç sınanmamışsa Önemli; ek eşdeğerlik sınıfı önerisi Öneri

## 22.4 Typical Errors
**Neye bakılır**
- Test kodunun kendisi doğru mu? Test assert içermiyor mu, ya da assert ettiği şey hiçbir zaman yanlış olamayacak bir ifade mi?
- Beklenen değer ile gerçek değer yer değiştirmiş mi, beklenen değer üretim koduyla aynı formülle mi hesaplanıyor (aynı hata iki tarafta da varsa test geçer)?
- Test, hata olsa bile geçecek biçimde mi yazılmış: exception yakalanıp yutulmuş, `async` sonuç beklenmemiş, koleksiyon boşken her eleman üzerinde döngüyle assert edilmiş?
- Testler birbirine bağımlı mı (static/paylaşılan durum, çalışma sırası, ortak dosya ya da veritabanı), saat ya da ortama göre mi sonuç değiştiriyor?
- Değişiklik, kod tabanında hatanın sık çıktığı bilinen bir bölgeye mi dokunuyor (ör. bu PR'ın düzelttiği alanda daha önce de düzeltme yapılmış)? Bu bölgelere test yoğunluğu da orantılı olmalı.
**C# sinyalleri**
- Test metodunda hiç `Assert`/`Should`/`Verify` çağrısı yok; yalnızca "exception fırlatmadıysa geçti" varsayımı ve bu da belirtilmemiş
- `Assert.True(true)`, `Assert.NotNull(result)` tek başına (result tipi zaten null olamıyor), `Assert.Equal(x, x)`
- `try { ...; } catch { }` ya da `catch (Exception) { Assert.Pass(); }` içeren test; beklenen exception tipi sınanmıyor
- `async void` test metodu ya da `await` edilmeyen `Task` dönen çağrı; test, iş bitmeden geçer
- `foreach (var item in result) Assert...` ve `result`'ın boş olup olmadığının sınanmaması
- Test attribute'u eksik (`[Fact]`/`[Test]`/`[TestMethod]` yok) ya da `Skip`/`[Ignore]` ile gerekçesiz kapatılmış test
- `DateTime.Now`, `Random`, `Thread.Sleep`, sabit port/dosya yolu kullanan test; static alan ile testler arası durum taşıma
**Komşu başlıklardan ayrım:** Test kodunun kendi hataları (sınayamayan, yanlış sınayan, kararsız test; test kodundaki static/paylaşılan durum dahil) 22.4. Üretim kodundaki global durumun testleri birbirine bağlaması 13.3'tür. Assert olan ama zayıf girdi seçen test 22.3. Test double'ın yanlış kurgulanması sonucu testin yalnızca mock'u sınaması 22.5.
**Bulgu sayılmaz**
- Yalnızca "exception fırlatmaz" sözleşmesini sınadığını adıyla ya da `Record.Exception`/`Assert.DoesNotThrow` benzeri açık bir çağrıyla belirten test
- Kod tabanının kullandığı assert kütüphanesi ve tarzıyla tutarlı yazılmış assert'ler
- Entegrasyon testi kategorisinde ayrılmış (trait/category ile) ve bilinçli olarak dış kaynağa bağlı test
- Gerekçesi ve takip notu yazılmış `Skip`
**Önem ipucu:** Hiç başarısız olamayan test (yanlış güven verir) Önemli; kararsız (flaky) test Önemli; tek başına zayıf assert Öneri

## 22.5 Test-Support Tools
**Neye bakılır**
- Test double (stub, fake, mock) gerçekten dış ya da yavaş bağımlılığı mı yalıtıyor, yoksa sınanan sınıfın kendi mantığını mı taklit ediyor?
- Assert edilen değer, stub'ın döndürdüğü değerin kendisi mi? Bu durumda test yalnızca mock kurulumunu sınar, üretim kodunu değil.
- Test, sonucu (dönüş değeri, kaydedilen veri) mı doğruluyor, yoksa iç çağrı sırasına ve sayısına mı bağlanmış? Aşırı `Verify` testleri, davranış değişmeden yapılan her refactoring'de kırılır.
- Test için eklenen yardımcı kod (scaffolding) üretim koduna sızmış mı: yalnızca test için açılmış public üye, test bayrağı, `InternalsVisibleTo` yerine gevşetilmiş erişim?
- Zaman, dosya sistemi, ağ gibi sınanması zor bağımlılıklar soyutlanmış mı, yoksa test bunlara doğrudan mı bağlı?
**C# sinyalleri**
- `mock.Setup(x => x.Get()).Returns(5); ... Assert.Equal(5, sut.Get());` biçiminde, aradaki üretim kodunun hiçbir iş yapmadığı test
- Sınanan sınıfın kendisinin ya da basit değer nesnelerinin (DTO, record) mock'lanması
- Her bağımlılık için `Verify(..., Times.Once)` zinciri; sonuç değeri hiç assert edilmiyor
- Üretim sınıfında `public bool IsTestMode`, `#if TEST`, yalnızca testin çağırdığı `SetXForTest(...)` metodu
- `DateTime.Now`/`File.ReadAllText` doğrudan kullanan yeni üretim kodu; testte saat ya da dosya taklit edilemiyor (`TimeProvider`, `IFileSystem` benzeri soyutlama yok)
- Gerçek Elasticsearch/SQL/dış servis bağlantısı gerektiren ama birim testi olarak işaretlenmiş test
**Komşu başlıklardan ayrım:** Sorun test double kurgusundan ya da test yardımcı altyapısından kaynaklanıyorsa 22.5. Test double doğru ama assert eksik ya da yanlışsa 22.4. Üretim kodunda yalnızca test için açılmış üye ya da eklenmiş test bayrağı 22.5'tir (6.2 ve 10.4 değil). Saat, dosya sistemi gibi bağımlılıkların soyutlanmaması, öneri yalnızca test edilebilirlik içinse 22.5. Üretim kodu var olan bir soyutlamayı ya da katmanı atlayıp somut tipe bağlanıyorsa, testi zorlaştırsa da kusurun kaynağı katman ayrımıdır ve 5.2 birincildir; bağımlılık sayısı 6.3. Fiil adlı, tek metotlu, routine kılığında bir sınıf test için arayüz arkasına konmuş olsa da 6.4'tür. Tipin yanlış projede durması 6.6'dır.
**Bulgu sayılmaz**
- Kod tabanında yerleşik mock kütüphanesi ve desenine uygun kullanım
- Bir etkileşimin kendisinin sözleşme olduğu durumda `Verify` (ör. "mesaj kuyruğa bir kez gönderilmeli", "dış servise çağrı yapılmamalı")
- Test projesinde tanımlı fake/in-memory implementasyonlar, test builder'ları
- `InternalsVisibleTo` ile test projesine açılan internal üyeler
**Önem ipucu:** Yalnızca mock'u sınayan test ve üretime sızan test kodu Önemli; aşırı `Verify` Öneri

## 22.6 Improving Your Testing
**Neye bakılır**
- PR bir hatayı düzeltiyorsa ve diff test kodu içeriyorsa, hatayı düzeltmeden önce başarısız olacak, düzeltmeden sonra geçecek bir regresyon testi eklenmiş mi?
- Düzeltilen hatanın aynı türden kardeşleri (aynı desenin başka yerde kullanımı) için test düşünülmüş mü?
- Yeni test, otomatik çalışan test setinin parçası mı; yoksa yalnızca elle çalıştırılan bir konsol uygulaması, `[Explicit]` ya da yorum satırındaki senaryo mu?
**C# sinyalleri**
- PR başlığı/açıklaması "fix", "hata", "düzeltme" diyor; diff test dosyası içeriyor ama düzeltilen hatayı yeniden üreten test yok
- Hata senaryosu yalnızca PR açıklamasında ya da Jira yorumunda tarif edilmiş, test olarak kodlanmamış
- Yeni test `[Explicit]`, `[Ignore]`, `Skip = "manual"` ile işaretli ya da CI'da çalışmayan bir kategoriye konmuş
**Komşu başlıklardan ayrım:** Bir hata düzeltmesinde regresyon testi eksikliği 22.6; yeni özellikte test eksikliği 22.2.
**Bulgu sayılmaz**
- Hatanın birim testle yeniden üretilemeyeceği açık olan durumlar (installer, servis kurulumu, ortam/sertifika sorunu) ve PR'da manuel doğrulama adımının yazılmış olması
- Regresyon testi var olan bir `[Theory]` setine yeni satır olarak eklenmişse
**Önem ipucu:** Tekrarlama riski yüksek hata için regresyon testi yokluğu Önemli; birim testle üretilmesi zor hatada Soru

## 22.7 Keeping Test Records
Review dışı: hata ve test kayıtlarının tutulması süreç konusudur; diff'ten okunamaz.
