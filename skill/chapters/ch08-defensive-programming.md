# 8 Defensive Programming

## 8.1 Protecting Your Program from Invalid Inputs
**Neye bakılır**
- Dış kaynaktan gelen veri (HTTP isteği, dosya, config, veritabanı, mesaj kuyruğu, agent, kullanıcı girişi) kullanılmadan önce beklenen biçim, aralık ve uzunluk açısından kontrol ediliyor mu?
- Bulunamama ihtimali olan bir arama sonucu (sorgu, sözlük, liste) kullanılmadan önce boşluk ve null durumu ele alınıyor mu?
- Public routine'e gelen parametreler, routine'in varsaydığı koşulları sağlıyor mu? Geçersiz değer sessizce kabul edilip ileride anlaşılmaz bir hataya mı dönüşüyor?
- Geçersiz girdi, SQL, dosya yolu, komut satırı ya da log gibi yorumlanan bir hedefe ulaşmadan engelleniyor mu?
**C# sinyalleri**
- `.Where(...).FirstOrDefault()`, `.FirstOrDefault(...)`, `.SingleOrDefault(...)`, `Find(...)` sonucunun null kontrolsüz kullanılması: hemen ardından `.ToList()`, `.Name`, `.Items.Count` gibi üye erişimi ya da başka bir metoda argüman olarak geçirilmesi
- Dış bir servisin (Elasticsearch, HTTP API, DB okuyucu, deserialize edilmiş JSON/XML) döndürdüğü nesnede iç içe üye zinciri null kontrolsüz: `index.Key.Name`, `response.Indices[x].Aliases`, `x.Key.Name`, `dr["Col"]` değerinin doğrudan cast'i. Aynı satırda başka bir üyeye `?.` uygulanmışken komşu zincirde uygulanmaması tutarsızlık işaretidir
- `dict[key]` ile doğrudan erişim (anahtar yoksa `KeyNotFoundException`); `TryGetValue` kullanılmamış
- `int.Parse`, `DateTime.Parse`, `Enum.Parse`, `Convert.ToInt32` dış girdiyle; `TryParse` yok
- Null-forgiving operatörü `!` ile uyarının susturulması (`user!.Name`), ya da `as` cast sonucunun null kontrolsüz kullanılması
- `config["Key"]`, `Environment.GetEnvironmentVariable`, `Request.Query[...]` değerinin boş/null olabileceği düşünülmeden kullanılması
- String birleştirme ile SQL ya da dosya yolu kurulması (`"... WHERE Name = '" + name + "'"`, `Path.Combine(root, userInput)` sınır kontrolsüz)
**Komşu başlıklardan ayrım:** 8.1, tek bir girişte doğrulamanın eksik olması içindir; doğrulama var ama dağınık ya da yanlış katmandaysa 8.5. Bir kavramın verisi ham `string` ya da dizi olarak dolaşıyor ve temsili bir sınıfın arkasına gizlenmemişse kusurun kaynağı temsildir ve 6.1 birincildir; doğrulama eksikliği "Ayrıca" satırına yazılır. Kusurun kaynağı sınıf/katman sorumluluğu ya da bilgi gizleme ise (5.x/6.x) o başlık birincildir; 8.x, hatalı veriyle ya da hatayla karşılaşıldığında ne yapıldığıdır.
**Bulgu sayılmaz**
- Değer bir satır önce zaten kontrol edilmiş, ya da nullable referans tipleri açık ve tip null olamayan bir tip ise
- Sonucun bulunması iş kuralı gereği garanti olan ve `First()`/`Single()` ile bunu açıkça ifade eden kod (bulunamazsa exception istenen davranıştır)
- Girdinin barikat (8.5) içinde, daha önce doğrulanmış bir katmandan geldiği açıkça görülüyorsa
**Önem ipucu:** Null ya da geçersiz girdi çalışma zamanında çökme veya güvenlik açığı üretiyorsa Kritik; yalnızca daha iyi hata mesajı gerekiyorsa Önemli

## 8.2 Assertions
**Neye bakılır**
- Asla olmaması gereken, programcı hatasını gösteren koşullar (iç tutarlılık, ön/son koşul) için bir kontrol var mı?
- Assertion, olabilecek bir dış durumu (eksik dosya, kötü kullanıcı girdisi) kontrol etmek için mi kullanılmış? Dış durumlar hata işleme gerektirir, assertion değil.
- Assertion ifadesi yan etki içeriyor mu? Release derlemesinde ifade çalışmayacağı için davranış değişir.
**C# sinyalleri**
- `Debug.Assert(File.Exists(path))`, `Debug.Assert(input != null)` gibi dış girdi kontrolü; release'te kontrol kaybolur
- `Debug.Assert(list.Remove(x))`, `Debug.Assert(TryInit())` gibi yan etkili ifade
- Kodun "buraya asla gelmez" dediği bir iç tutarlılık noktasında (ör. iki koleksiyonun eşit uzunlukta olması gereken yerde) hiçbir kontrol olmaması; `Debug.Assert` ya da `InvalidOperationException`/`UnreachableException` daha açık olur
**Komşu başlıklardan ayrım:** `switch`'in `default` dalının eksikliği ya da tanınmayan değeri yutması 15.2, `if/else if` zincirinin son `else`'i 15.1'dir; 8.2 assertion mekanizmasının kendisine ve switch/if zinciri dışındaki iç tutarlılık kontrollerine bakar.
**Bulgu sayılmaz**
- Projede assertion kullanımı hiç yoksa ve diff de eklemiyorsa (yokluk tek başına bulgu değildir)
- Test kodundaki `Assert.*` çağrıları (22. bölümün konusu)
**Önem ipucu:** Yan etkili assertion Kritik; dış girdi için assertion Önemli; eksik "olmaz" kontrolü Öneri

## 8.3 Error-Handling Techniques
**Neye bakılır**
- Beklenen bir hata (bulunamayan kayıt, boş sonuç, zaman aşımı, geçersiz değer) oluştuğunda routine ne yapıyor? Seçilen tepki (varsayılan değer, bir sonraki geçerli veri, hata kodu döndürme, loglayıp devam, işlemi durdurma) bu bağlam için doğru mu?
- Hata durumunda dönen değer çağıran tarafından ayırt edilebiliyor ve gerçekten kontrol ediliyor mu?
- Aynı türden hatalar modül içinde tutarlı biçimde mi ele alınıyor, yoksa bir yerde exception, bir yerde `null`, bir yerde `false` mı dönüyor?
- Doğruluk mu yoksa sürekliliğin mi öncelikli olduğu bu kod için düşünülmüş mü? Ör. finansal ya da güvenlik verisinde sessizce varsayılan değer kullanmak yanlış sonuç üretir.
**C# sinyalleri**
- Arama sonucu null geldiğinde bile zincirin devam etmesi: `repo.Where(...).FirstOrDefault().Items.ToList()`; `?.` ile kısmen korunup sonunda yine null'ın kullanılması (`x?.Items.ToList()` sonucunun `.Count` ile okunması)
- Hata durumunda boş liste/`0`/`""` döndürülüp log da yazılmaması; çağıranın "veri yok" ile "hata oldu"yu ayıramaması
- Aynı servis içinde bazı metotların `null`, bazılarının exception, bazılarının `Result<T>` dönmesi
- `?? default` / `?? 0` ile bir hatanın sessizce sıradan bir değere çevrilmesi
**Komşu başlıklardan ayrım:** Hataya verilen tepkinin seçimi ve modül genelinde tutarlılığı (dönüş değeri mi exception mı) 8.3'tür. Routine'in hatayı sayısal hata koduyla (`-1`, `-2`) bildirmesi, dilin kendi yolu (exception, `Try...` + `out`, sonuç tipi) dururken seçilmiş bir hata bildirim tekniğidir ve 8.3'tür. Hata dışındaki sihirli dönüş değeri (bulunamadı için `null`, `""`, `-1` indeks) ya da görmezden gelinen dönüş değeri 7.6'dır. Bir catch bloğunun kendisi 8.4'tür. Kusurun kaynağı sınıf/katman sorumluluğu ya da bilgi gizleme ise (ör. dış sistemin hata metni ya da protokol ayrıntısı gizlenmeyip çağıran koda gömülmüş ve hata dalı ona göre karar veriyor) 5.x/6.x birincildir; 8.x yalnızca hatayla karşılaşıldığında ne yapıldığıdır (tepkinin seçimi, tutarlılığı).
**Bulgu sayılmaz**
- Boş sonucun iş kuralı gereği geçerli olduğu, belgelendiği ve çağıranın bunu bilerek kullandığı durum
- UI'da "kayıt bulunamadı" gibi kullanıcıya gösterilen ve akışı doğru biçimde sonlandıran tepki
**Önem ipucu:** Hatanın yanlış veriye dönüşmesi Kritik; tutarsız hata bildirimi Önemli

## 8.4 Exceptions
**Neye bakılır**
- Exception, gerçekten olağan dışı durumlar için mi kullanılıyor, yoksa normal akışı yönetmek için mi?
- Yakalanan exception ya ele alınıyor (düzeltme, yeniden deneme, anlamlı bir varsayılan) ya da bağlam eklenerek yeniden fırlatılıyor mu? Sessizce yutulmamalı.
- Her try-catch'in bir gerekçesi var mı: try bloğundaki hangi çağrının hangi exception'ı fırlatması bekleniyor ve catch onunla ne yapıyor? Gerekçesi okunamayan catch bir bulgudur.
- Fırlatılan exception, çağıranın soyutlama düzeyine uygun mu? Alt katmanın teknik exception'ı üst katmana olduğu gibi sızmamalı.
- Mesaj, sorunu sonradan anlamaya yetecek bağlamı taşıyor mu (hangi kayıt, hangi değer)?
**C# sinyalleri**
- `catch { }`, `catch (Exception) { }`, yalnızca `return null;` ya da `return false;` yapan catch
- `throw ex;` (stack trace kaybı); `throw;` ya da `throw new X("...", ex)` olmalı
- `catch (Exception)` ile gelen `OperationCanceledException`'ın da yutulması
- try bloğu tüm metodu sarmış, hangi satırın hata verdiği belirsiz
- UI gezinme, buton ya da sayfa geçişi kodunun (`Next()`, `Back()`, `NavigateTo(...)`, `wizard.SelectedIndex++`) gerekçesiz try-catch ile sarılması; catch yalnızca loglayıp ya da hiçbir şey yapmadan dönüyorsa, hangi hatanın beklendiğini ve kullanıcının ne gördüğünü sor
- Akış kontrolü için exception: `try { int.Parse(s) } catch { ... }` yerine `TryParse`, `try { dict[k] } catch (KeyNotFoundException)` yerine `TryGetValue`
**Komşu başlıklardan ayrım:** Exception'ın normal akışı yönetmek için kullanılması her zaman 8.4'tür (17.4 ve 19.5 değil); eleman başına sıcak döngüde çalışıyorsa maliyeti "Ayrıca: 25.3" olarak eklenir. Boş ya da gerekçesiz catch'in gerekçe yorumu eksikliği de 8.4'tür, 32.5 değil. Kusurun kaynağı sınıf/katman sorumluluğu ya da bilgi gizleme ise 5.x/6.x birincildir; 8.4 yalnızca exception ile karşılaşıldığında ne yapıldığıdır (yakalama, yutma, yeniden fırlatma, bağlam). Catch bloğunun dış sistemin hata metnine ya da protokol ayrıntısına bakarak karar vermesi bilgi gizleme sorunudur, 5.3; bu metnin adsız literal olması 12.7 ve catch'in kendisi 8.4 "Ayrıca" satırına yazılır. Alt katmanın teknik exception'ının üst katmana olduğu gibi sızması 8.4'tür.
**Bulgu sayılmaz**
- En dış sınırda (Main, host, middleware, mesaj tüketicisi döngüsü, UI'nın global hata yakalayıcısı) loglayıp devam eden catch, logluyorsa
- Belirli bir exception tipini yakalayıp gerçek bir telafi yapan catch (yeniden deneme, kaynak temizleme, kullanıcıya anlamlı mesaj)
- Sınıfın aynı tür sözleşme ihlali için zaten kullandığı exception tipiyle tutarlı fırlatma (ör. sınıf genelinde `InvalidOperationException`)
- Eski sürümde aynı yerde aynı davranış varsa ve PR bunu bilerek koruyorsa → Soru olarak yaz
**Önem ipucu:** Yutulan hata Kritik, bağlam eksikliği Önemli, gerekçesi okunamayan ama loglayan catch Soru

## 8.5 Barricade Your Program to Contain the Damage Caused by Errors
**Neye bakılır**
- Dış veri sisteme girdiği noktada (controller, mesaj tüketicisi, dosya okuyucu, config yükleyici) bir kez doğrulanıp iç katmanlara temiz tiplerle mi aktarılıyor?
- Doğrulama sınırı belli mi? Aynı kontrol her katmanda tekrar mı ediliyor, ya da hiçbir katmanda mı yapılmıyor?
- İç katmanlara ham `string`, `JObject`, `dynamic`, `Dictionary<string, object>` gibi doğrulanmamış veri mi taşınıyor?
**C# sinyalleri**
- Controller ya da tüketici, gelen DTO'yu doğrulamadan (`ModelState`, FluentValidation, manuel kontrol yok) doğrudan servis/repository'ye geçiriyor
- Servis katmanının derinlerinde `JsonConvert.DeserializeObject`, `Request` erişimi ya da config okuma
- Aynı null/aralık kontrolünün controller, servis ve repository'de ayrı ayrı yazılması (biri eksik kalınca tutarsızlık doğar)
- Aynı dış değerin (ad, yol, kanal, kimlik) birden çok metotta ayrı ayrı ve farklı biçimde temizlenmesi/normalize edilmesi
**Komşu başlıklardan ayrım:** Tek bir girişte doğrulama eksikse 8.1. Doğrulama ya da temizlik var ama dağınık, tekrar eden ya da yanlış katmandaysa 8.5; öneri "girişte tek yerde temizle, içeride temiz tipi kullan" ise birincil başlık 8.5'tir, 7.1 (tekrarı metoda çıkarma) değil. Verinin iç katmanlarda ham `string`, dizi ya da sözlük olarak dolaşması iki soruya ayrılır: nerede doğrulandığı 8.5, kavramın bir tipe sahip olmaması ve temsilin bir sınıfın arkasına gizlenmemesi 6.1'dir; kusurun kaynağı temsilse (öneri "kavram için tip/sınıf kur") 6.1 birincil, 8.5 "Ayrıca" satırındadır. Kusurun kaynağı sınıf/katman sorumluluğu ya da bilgi gizleme ise 5.x/6.x birincildir; 8.x hatalı veriyle karşılaşıldığında ne yapıldığıdır.
**Bulgu sayılmaz**
- Framework'ün doğrulamayı zaten yaptığı durum (`[ApiController]` ile otomatik model validation, `[Required]` attribute'ları, `IValidateOptions<T>`)
- Güvenlik açısından kritik değerlerin iç katmanda da bilerek tekrar kontrol edilmesi (derinlemesine savunma)
**Önem ipucu:** Doğrulanmamış dış verinin iç katmana sızması Önemli; güvenlik etkisi varsa Kritik

## 8.6 Debugging Aids
**Neye bakılır**
- Diff'e geliştirme sırasında eklenmiş geçici kod (ekrana yazma, sabit test değeri, devre dışı bırakılmış kontrol) üretime kalmış mı?
- Hata ayıklama için eklenen log ya da teşhis kodu, kalıcı olacaksa uygun log seviyesiyle ve hassas veri içermeden mi yazılmış?
- Koşullu derlenen debug kodu (`#if DEBUG`) release davranışını değiştiriyor mu?
**C# sinyalleri**
- `Console.WriteLine`, `Debug.WriteLine`, `MessageBox.Show("test")`, `Thread.Sleep` ile beklemeler
- `// TODO remove`, `// geçici` notları
- Sabit kodlanmış bağlantı dizesi, kullanıcı adı, dosya yolu (`C:\\Users\\...`), test e-postası
- `#if DEBUG` bloğu içinde doğrulamanın atlanması ya da sertifika kontrolünün kapatılması (`ServerCertificateCustomValidationCallback = (_, _, _, _) => true`)
- Log mesajına parola, token, bağlantı dizesi yazılması
**Komşu başlıklardan ayrım:** `// TODO remove`, `// geçici` notları ve geliştirme sırasında kapatılıp öyle bırakılmış kontrol 8.6'dır (34.7 değil). Değiştirilen satırın eskisinin silinmek yerine yorum satırına alınması 32.4'tür: o yorum okura bilgi vermez, eski hali source control tutar. Gerekçesiz uyarı bastırma 32.5'tir. Sıcak yolda kalan pahalı teşhis kodu 8.7'dir. Geride kalmış geçici ölçüm kodu (unutulmuş `Stopwatch` ile süre yazdırma) 8.6'dır; ancak bir performans iddiasını destekleyen ölçüm yoksa ya da ölçüm kodu yanlış ölçüyorsa (duvar saati, çözünürlük kaybı, ısınma dahil) birincil 25.4'tür.
**Bulgu sayılmaz**
- Repo genelinde kullanılan yapılandırılmış log çağrıları (`_logger.LogDebug(...)`) uygun seviyedeyse
- Test projelerindeki yardımcı çıktılar
**Önem ipucu:** Kapatılmış güvenlik kontrolü ya da loga yazılan sır Kritik; unutulmuş debug çıktısı Önemli; yorumdaki ölü kod Öneri

## 8.7 Determining How Much Defensive Programming to Leave in Production Code
**Neye bakılır**
- Üretimde kalan kontroller hatayı kullanıcıya ya da operasyon ekibine anlaşılır biçimde ulaştırıyor mu, yoksa ham stack trace mi gösteriyor?
- Bir hata durumunda program kontrollü biçimde mi duruyor ya da devam ediyor? Veri kaybına yol açacak ani çıkış (`Environment.Exit`, `Application.Exit`) var mı?
- Pahalı teşhis kodu (her çağrıda büyük nesne serileştirme, ayrıntılı trace) sıcak yolda kalmış mı?
**C# sinyalleri**
- `ex.ToString()` ya da `ex.StackTrace`'in kullanıcıya gösterilmesi (UI mesajı, HTTP yanıt gövdesi)
- Hata durumunda `Environment.Exit(...)` ile dosya/işlem yarıda bırakılması
- Döngü içinde `JsonSerializer.Serialize(obj)` ile her eleman için log, seviye kontrolü olmadan
- Olay başına `string.Format`/interpolation ile kurulan ve log seviyesi kapalıyken de hesaplanan mesaj; structured logging (`_logger.LogDebug("{Id}", id)`) ya da `IsEnabled` kontrolü
**Komşu başlıklardan ayrım:** 8.7, üretimde kalan savunma ve teşhis kodunun maliyeti ve kullanıcıya etkisi içindir. Performans iddiasının ölçümü yoksa ya da ölçüm kodunun kendisi yanlışsa (duvar saatiyle süre ölçme, geçen sürenin çözünürlük kaybıyla tam sayıya kesilmesi) 25.4 birincildir. Teşhis amaçlı olmayan ifade düzeyindeki gereksiz hesap 26.4'tür. Unutulmuş geçici debug çıktısı 8.6'dır.
**Bulgu sayılmaz**
- Servis host'unun, yeniden başlatma politikasına güvenerek bilerek çıkış kodu ile sonlanması (cross-platform host tasarımının parçasıysa)
- Development ortamına özgü ayrıntılı hata sayfası (`UseDeveloperExceptionPage` ortam koşuluyla)
**Önem ipucu:** Kullanıcıya teknik ayrıntı sızması ya da veri kaybı Kritik; sıcak yolda pahalı teşhis Önemli

## 8.8 Being Defensive About Defensive Programming
**Neye bakılır**
- Savunma kodu asıl mantığı boğuyor mu? Aynı değerin ardışık satırlarda tekrar tekrar null kontrolü, okunurluğu düşürür.
- Olamayacağı tipten belli bir durum için kontrol eklenmiş mi (null olamayan tip için null kontrolü, constructor'da set edilmiş readonly alan için kontrol)?
- Savunma kodu hatayı gizliyor mu? Her yere eklenmiş `?.` ve `?? default`, gerçek bir hatanın yerini bulmayı zorlaştırır.
**C# sinyalleri**
- Aynı nesne için metot boyunca tekrarlanan `if (x != null)` kontrolleri; başta tek bir guard clause yeterli
- Zincirin her halkasında `?.` kullanımı (`a?.b?.c?.d ?? ""`), hangi halkanın neden null olabileceği belirsiz
- `required` ya da constructor ile garanti edilen üyeye ek null kontrolü
**Bulgu sayılmaz**
- Public API sınırında yapılan ve iç koddan bağımsız olarak gerekli olan parametre kontrolleri (`ArgumentNullException.ThrowIfNull`)
- Nullable referans tipleri kapalı bir projede yapılan makul null kontrolleri
**Önem ipucu:** Hatayı gizleyen aşırı savunma Önemli; yalnızca gürültü yaratan tekrar Öneri
