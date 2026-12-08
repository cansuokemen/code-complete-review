# 11 The Power of Variable Names

Bu bölüm değişken, alan, property, parametre, sabit ve tip adlarını kapsar. Metot (routine) adları 7.3'ün konusudur: bir metodun adı davranışıyla çelişiyorsa, bir şey söylemiyorsa ya da `Async` soneki eksik/fazlaysa birincil başlık 7.3'tür; metot adlarının büyük/küçük harf düzeni ise diğer adlarla birlikte 11.4'tür. Bir parametre ya da alan adı sorunluysa 11.x birincildir. Sınıf adının fiil olması sınıfın aslında bir routine olması gerektiğini gösteriyorsa 6.4'tür.

## 11.1 Considerations in Choosing Good Names
**Neye bakılır**
- Ad, değişkenin neyi temsil ettiğini (ne olduğunu) mı anlatıyor, yoksa nasıl hesaplandığını ya da tipini mi?
- Ad, okuyanın bağlamına göre yeterince belirli mi? `data`, `info`, `item`, `obj`, `temp` gibi bir şey söylemeyen ad, uzun yaşayan bir değişkene mi verilmiş?
- Ad, değişkenin kapsamıyla orantılı mı? Geniş kapsamlı alan ya da property kısa ve şifreli, iki satırlık local ise gereksiz uzun mu?
- Sayısal değerlerde birim ya da anlam ad ile belli mi (saniye mi milisaniye mi, byte mı KB mi, sayı mı indeks mi)?
- Hesaplanan değerlerin adlarında niteleyici (Total, Max, Count, Avg) tutarlı bir konumda mı?
**C# sinyalleri**
- `var data = ...; var list = ...; var res = ...;` metodun büyük kısmında kullanılıyor
- `timeout`, `interval`, `delay`, `size`, `limit` gibi birimi belirsiz alan/parametre; özellikle `int` tipindeyse (`timeoutMs`, `maxSizeBytes` daha açık)
- Aynı sınıfta `totalCount` ile `countTotal`, `maxRetry` ile `retryMax` gibi niteleyicinin farklı konumda olduğu adlar
- Bir değişkenin adı ile içeriğinin çelişmesi (`userIds` adlı değişkende kullanıcı nesneleri, `isEnabled` adlı değişkende sayı)
**Komşu başlıklardan ayrım:** Birim belirsizliğinin önerilen çözümü yeniden adlandırmaysa 11.1; tipi değiştirmekse (`TimeSpan`) 12.9; yorum eklemekse 32.5. Adın anlattığı şey yanlış, eksik ya da içerikle çelişiyorsa (adın içeriği kusurun kaynağıdır) 11.1 birincildir; ad aynı zamanda repo düzeninden de sapsa 11.3/11.4 "Ayrıca" satırına yazılır. 11.3 ve 11.4 yalnızca ad doğru şeyi anlattığı halde biçimi ya da konvansiyona uyumu sorunluysa birincildir.
**Bulgu sayılmaz**
- Kısa kapsamlı lambda parametreleri (`x => x.Id`), döngü değişkenleri, LINQ sorgu değişkenleri
- Alan bilgisinde yerleşik kısa adlar (`id`, `url`, `sql`, `dto`) ve repo'nun kendi kısaltma sözlüğüyle tutarlı adlar
- Dosyadaki mevcut adlandırma düzenine uyan, ama skill'in tercih etmeyeceği ad
**Önem ipucu:** Ad ile içerik çelişiyorsa ya da birim belirsizliği yanlış kullanıma açıksa Önemli; yalnızca genel/belirsiz ad Öneri

## 11.2 Naming Specific Types of Data
**Neye bakılır**
- Döngü indeksleri, iç içe döngülerde ya da döngü dışında kullanıldığında anlamlı bir ad taşıyor mu (`i`, `j` yerine `rowIndex`, `colIndex`)?
- Durum (status) değişkenleri, `flag` gibi anlamsız adlar yerine durumu anlatan adlar ve enum ile mi ifade ediliyor?
- Geçici değişkenler, "geçici" olmanın ötesinde ne tuttuklarını söylüyor mu?
- Bool değişkenler doğru/yanlış olarak okunabilen adlar mı (`isReady`, `hasErrors`, `found`, `done`)? Olumsuz ad (`notFound`, `isNotValid`) çift olumsuzluk yaratıyor mu?
- Enum üyeleri ve sabitler, sayının kendisini değil temsil ettiği şeyi mi adlandırıyor?
**C# sinyalleri**
- İç içe döngülerde `i`/`j`/`k` karıştırılma riski ya da döngü sonrasında `i` değerinin kullanılması
- `bool flag`, `bool status`, `bool check`, `int state = 3`
- `!isNotEnabled`, `if (!noErrors)` gibi çift olumsuz okunan kontroller
- `const int Five = 5;`, `const string Comma = ",";` gibi değeri adlandıran sabitler (`MaxRetryCount`, `FieldSeparator` olmalı)
- Enum üyelerinde tutarsız önek ya da tip adının tekrarı (`Status.StatusActive`)
**Komşu başlıklardan ayrım:** Sabitin varlığı ya da eksikliği (sihirli sayı) 12.7; sabitin adının değeri tekrarlaması 11.2. Bool ifadenin kendi karmaşıklığı ve ifade içindeki çift olumsuzluk (`!(x != null)`) 19.1 birincildir; sorun bool değişkenin ya da metodun adının olumsuz kurulmasıysa (`notFound`, `isNotValid`) ve öneri adı değiştirmekse 11.2.
**Bulgu sayılmaz**
- Tek düzeyli, kısa döngülerde `i`
- Framework ya da dış sözleşmenin dayattığı adlar (JSON alan adları, veritabanı kolon eşlemesi, protokol alanları)
**Önem ipucu:** Çift olumsuz bool ya da karıştırılabilir indeks Önemli; anlamsız `flag`/`temp` adları Öneri

## 11.3 The Power of Naming Conventions
**Neye bakılır**
- Diff, repo'da ya da dosyada zaten yerleşmiş bir adlandırma düzenini bozuyor mu?
- Aynı kavram aynı PR içinde farklı adlarla mı geçiyor (`customer`/`client`/`account` aynı şey için)?
**C# sinyalleri**
- Dosyada `_camelCase` alanlar varken yeni alanın `m_` ya da `camelCase` olması
- Aynı kavram için bir sınıfta `Collector`, diğerinde `Agent`, üçüncüsünde `Client` denmesi (alan dili tutarsızlığı)
**Komşu başlıklardan ayrım:** Düzenin var olup olmaması ve tutarlılık 11.3; düzenin C# içindeki somut kuralları (büyük/küçük harf, alt çizgi) 11.4. Aynı alan kavramına farklı adlar verilmesi 11.3'tür, 34.6 değil. Tek bir adın anlattığı şey yanlışsa (içerikle çelişen, birimi ya da anlamı yanlış söyleyen ad) kusurun kaynağı adın içeriğidir ve birincil 11.1'dir; 11.3 biçim ya da konvansiyon ihlalidir ve adın anlamı doğruyken kullanılır.
**Bulgu sayılmaz**
- Repo'da adlandırma düzeni zaten karışıksa ve diff dosyanın kendi düzenine uyuyorsa
**Önem ipucu:** Aynı kavrama farklı adlar (yanlış anlamaya açık) Önemli; düzenden küçük sapma Öneri

## 11.4 Informal Naming Conventions
**Neye bakılır**
- Adlar C#/.NET adlandırma kurallarına ve repo'nun `.editorconfig`'ine uyuyor mu (PascalCase tip/üye, camelCase local/parametre, `_camelCase` private alan, `I` önekli interface)?
- Değişken, sabit, tip ve enum adları birbirinden ayırt edilebiliyor mu?
- Kısaltmalar ve akronimler (`Id`, `Xml`, `Http`) tutarlı biçimde yazılmış mı?
**C# sinyalleri**
- Public property'nin camelCase, local'in PascalCase yazılması
- `I` öneki olmayan interface, `I` önekli sınıf
- Aynı dosyada `XMLParser` ile `XmlReader`, `UserID` ile `UserId` karışıklığı
- Generic tip parametresinin `T`/`TKey` düzeni dışında adlandırılması
**Bulgu sayılmaz**
- Dış sistemle eşleşmesi gereken adlar (P/Invoke imzaları, serileştirme için kolon/alan adları, `[JsonPropertyName]` olmadan birebir eşlenen DTO'lar)
- Üretilmiş kod
- Repo'nun belgelenmiş farklı bir kuralı varsa ona uyan adlar
**Önem ipucu:** Genelde Öneri; public API'de kalıcı hale gelecek tutarsızlık Önemli

## 11.5 Standardized Prefixes
**Neye bakılır**
- Değişken adlarına tip bilgisi taşıyan önekler (Macar notasyonu) eklenmiş mi? C#'ta tip sistemi ve IDE bu bilgiyi zaten verir.
- Önek kullanılıyorsa repo genelinde standart ve anlamlı mı (ör. WinForms kontrol önekleri)?
**C# sinyalleri**
- `strName`, `iCount`, `bIsValid`, `lstUsers`, `dtStart`, `objCustomer` gibi tip önekleri yeni kodda
- Aynı formda bazı kontrollerin `btnSave`, bazılarının `saveButton` biçiminde adlandırılması
**Bulgu sayılmaz**
- WinForms/WPF projelerinde repo genelinde yerleşik kontrol önekleri (`btn`, `txt`, `lbl`, `cmb`) ile tutarlı adlar
- Private alanlar için `_` öneki
**Önem ipucu:** Öneri

## 11.6 Creating Short Names That Are Readable
**Neye bakılır**
- Kısaltılmış ad, okuyan ekip üyesi tarafından tahmin edilebiliyor mu? Ünlüleri atılmış, kelimesi yarım bırakılmış adlar var mı?
- Aynı kelime farklı yerlerde farklı biçimde mi kısaltılmış?
- Kısaltma birden çok anlama gelebiliyor mu (`res` = result mı response mu resource mu)?
**C# sinyalleri**
- `cnt`, `cfg`, `mgr`, `svc`, `tmpLst`, `usrNm`, `calcTtl` gibi adlar yeni kodda
- Aynı sınıfta hem `config` hem `cfg` hem `conf`
- `res`, `ret`, `val`, `arg` adlı değişkenin uzun bir metot boyunca taşınması
**Bulgu sayılmaz**
- Yaygın ve tek anlamlı kısaltmalar (`id`, `url`, `db`, `ctx` repo'da yerleşikse, `ct` ile `CancellationToken`)
- Çok kısa kapsamlı değişkenler
**Önem ipucu:** Öneri; birden çok anlama gelip yanlış okumaya yol açan kısaltma Önemli

## 11.7 Kinds of Names to Avoid
**Neye bakılır**
- Birbirine çok benzeyen, tek harf ya da tek sözcükle ayrılan adlar aynı kapsamda mı (`userList`/`usersList`, `item`/`items`, `data1`/`data2`)?
- Ad, gerçek anlamından farklı bir şey çağrıştırıyor mu, ya da BCL/framework'teki bir tip veya üyeyle çakışıyor mu?
- Adlarda sayı ile ayrım yapılmış mı (`file1`, `file2`), anlamlı ayrım yerine?
- Yazımı yanlış, karışık dilli (Türkçe-İngilizce karışık), ya da `l`/`1`, `O`/`0` gibi karışabilen karakterler içeren ad var mı?
**C# sinyalleri**
- Aynı metotta `result` ve `results`, `user` ve `users` birlikte, farklı tiplerle
- Yerel değişkenin `Task`, `Action`, `Type`, `File`, `Path`, `Timer` gibi yaygın tip adlarıyla aynı adı alması (gölgeleme ve okuma karışıklığı)
- `oldValue`/`newValue` yerine `value1`/`value2`; `list2`, `tempNew`, `finalFinal`
- Alan ile local'in aynı adı taşıyıp yalnızca `this.` ile ayrılması
- `kullaniciList`, `getirUser` gibi karışık dilli adlar (repo genelinde tek dil kullanılıyorsa)
**Bulgu sayılmaz**
- Constructor parametresi ile aynı adlı property ataması (`Name = name;`), C# düzeninde yaygın
- Repo'nun alan dilinin bilerek Türkçe olduğu ve tutarlı kullanıldığı durum
**Önem ipucu:** Karıştırılabilir adların yanlış değişkenin kullanılmasına yol açabildiği yer Önemli; diğerleri Öneri
