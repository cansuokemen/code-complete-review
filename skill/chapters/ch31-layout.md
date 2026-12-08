# 31 Layout and Style

## 31.1 Layout Fundamentals
**Neye bakılır**
- Diff, değişikliğin amacıyla ilgisiz biçim değişiklikleri içeriyor mu (yalnızca boşluk değişen hunk'lar, dokunulmamış kodun yeniden girintilenmesi, `using` ya da üye sırasının toplu değişmesi, satır sonu/encoding değişimi)? Bu gürültü asıl değişikliği gizler ve review'ı zorlaştırır.
- Yeni kod, dosyanın ve kod tabanının mevcut biçimiyle tutarlı mı? Aynı dosyada iki farklı biçim düzeni oluşmuş mu?
- Biçim, kodun ileride değiştirilmesini zorlaştırıyor mu (tek satırda tutulmuş ve her değişiklikte tümüyle yeniden yazılması gereken yapılar)?
**C# sinyalleri**
- Bir iki satırlık davranış değişikliği içeren dosyada yüzlerce satırlık girinti/boşluk değişimi
- Tüm dosyada CRLF/LF dönüşümü ya da BOM eklenmesi/kaldırılması (diff'te her satır değişmiş görünür)
- IDE'nin "dosyayı biçimlendir" komutunun PR'ın dokunmadığı metotlara da uygulanması
- Dosyanın geri kalanında tab kullanılırken yeni satırlarda boşluk (ya da tersi)
**Komşu başlıklardan ayrım:** Diff gürültüsü (biçimlendirme, `using` düzenlemesi, satır sonu değişimi asıl değişikliği gizliyorsa) ve dosya içi biçim tutarsızlığı 31.1'dir; refactoring ile davranış değişikliğinin karışması 24.4. Girintinin kontrol yapısının blok sınırını yanlış göstermesi 31.4'tür (parantezsiz gövdede 19.2). Tek bir satırın uzunluğu ya da yoğunluğu 31.5'tir.
**Bulgu sayılmaz**
- `.editorconfig`, `dotnet format` ya da CI formatter'ının zaten düzelteceği ya da zorunlu kıldığı biçim farkları
- Yalnızca PR'ın değiştirdiği satırların formatter tarafından biçimlendirilmesi
- Biçim değişikliğinin ayrı bir commit'te yapıldığı ve PR açıklamasında belirtildiği durum
- Kod tabanının stiline uyan ama reviewer'ın tercih etmeyeceği biçim
**Önem ipucu:** Asıl değişikliği gizleyecek kadar büyük ilgisiz biçim değişikliği Önemli (öneri: ayrı commit/PR); küçük tutarsızlık Öneri

## 31.2 Layout Techniques
**Neye bakılır**
- Mantıksal olarak ayrı adımlar boş satırla gruplanmış mı, yoksa uzun bir metot tek bir yoğun blok halinde mi?
- Karışık operatörlü aritmetik, bit işlemi ya da `??` içeren ifadelerde öncelik parantezle açık hale getirilmiş mi?
- Hizalama (sütun hizası) bakımı zorlaştıracak biçimde mi kullanılmış; bir ad değişince tüm bloğun yeniden hizalanması gerekiyor mu?
**C# sinyalleri**
- `a ?? b + c` (`??` en düşük önceliklidir; `a ?? (b + c)` olarak çalışır, niyet `(a ?? b) + c` olabilir)
- `offset + size >> 1` (önce toplama yapılır), `a << 2 + 1` (`a << 3` olur), `x | y ^ z` gibi okuyanın önceliği tahmin etmek zorunda kaldığı ifadeler
- 30+ satır boyunca hiç boş satır olmayan, birden çok adımı birleştiren yeni blok
**Komşu başlıklardan ayrım:** `&&`/`||` karışımındaki parantez ve bool ifade önceliği 19.1'dir; aritmetik, bit işlemi ve `??` önceliği 31.2'dir. Blokların ayrı routine'e çıkarılması gerekiyorsa 7.2/7.4.
**Bulgu sayılmaz**
- Formatter'ın yönettiği boşluk ve hizalama
- Öncelik herkesçe bilinen basit ifadeler (`a * b + c`)
- Kod tabanında yerleşik hizalama alışkanlığı (ör. eşleme tablolarında sütun hizası)
**Önem ipucu:** Önceliği yanlış kurulmuş ve davranışı değiştiren ifade Kritik veya Önemli; yalnızca okunurluk için eksik parantez ya da boş satır Öneri

## 31.3 Layout Styles
Review dışı: brace ve blok stili `.editorconfig`/formatter'ın konusudur; diff'in dosyanın mevcut stilinden sapması 31.1 altında değerlendirilir.

## 31.4 Laying Out Control Structures
**Neye bakılır**
- Süslü parantezler olduğu halde girinti ya da parantez yerleşimi blok sınırını yanlış gösteriyor mu? Bloktan sonra gelen satır hâlâ bloğun içindeymiş gibi girintili mi?
- Birden çok satıra bölünmüş koşulda koşulun bittiği ve gövdenin başladığı yer ayırt ediliyor mu?
- `switch` içinde `case` etiketleri, gövdeleri ve `break`/`return` satırları akışı doğru gösterecek biçimde mi yerleşmiş?
**C# sinyalleri**
- `}` sonrasındaki satırın bloğun içindeki satırlarla aynı girintide kalması (kopyala-yapıştır ya da çakışma çözümü sonrası)
- Kapanış parantezinin bir deyimle aynı satıra gömülmesi (`DoX(); }`), blok sonunun gözden kaçması
- Koşulun devam satırı ile gövdenin ilk satırı aynı girintide: `if (a &&` / `b)` / `{` / `Run();` ayrımı okunmuyor
- `case` gövdesinde `break` sonrasına girintili yazılmış ve hiç çalışmayan satır
**Komşu başlıklardan ayrım:** Süslü parantezsiz gövdeye eklenen satır ve dangling else her zaman 19.2'dir; 19. bölüm bu çalıştırmada seçilmemiş olsa bile bulgu 19.2 başlığıyla yazılır. 31.4 yalnızca parantezli yapılarda girinti ya da yerleşimin blok sınırını yanlış göstermesine bakar. Derinlik sorunu 19.4'tür.
**Bulgu sayılmaz**
- Formatter'ın düzelteceği ve akışı yanlış göstermeyen girinti farkı
- Kod tabanında olağan brace stili (Allman, K&R) ve `case` girintisi tercihi
**Önem ipucu:** Girintinin blok sınırını yanlış gösterdiği satır Önemli; çalışmayan satır içeriyorsa Kritik; bölünmüş koşulun belirsiz yerleşimi Öneri

## 31.5 Laying Out Individual Statements
**Neye bakılır**
- Satır, yatay kaydırmadan ya da birkaç kez okumadan anlaşılıyor mu? Uzun satır/zincir tek bakışta takip edilemiyor mu?
- Uzun ifade bölündüyse devam satırları bölünmenin nerede olduğunu açık gösteriyor mu (operatör ya da nokta satır başında, mantıksal sınırda)?
- Bir satırda birden çok deyim, birden çok değişken tanımı ya da ifadenin ortasında yan etki (`i++`, atama) var mı?
**C# sinyalleri**
- 150+ karakterlik tek satır LINQ/fluent zinciri (`.Where(...).Select(...).GroupBy(...).OrderBy(...).ToList()`)
- İç içe ternary'nin tek satırda yazılması
- `var a = 1; var b = 2;` aynı satırda; `int x, y = 0;` (yalnızca `y` başlatılır)
- `arr[i++] = arr[i]` ya da argüman listesinde atama gibi, okuyanın değerlendirme sırasını düşünmesini gerektiren gömülü yan etki
**Komşu başlıklardan ayrım:** Çözüm satırı bölmek ya da deyimleri ayırmaksa 31.5. Çözüm ara değere ya da parçaya ad vermekse: bool koşul için 19.1, yorumun yerine geçecek açıklayıcı değişken için 32.2, hesaplamanın routine'e çıkarılması için 7.1. İç içe ternary'nin mantıksal karmaşıklığı 15.1'dir.
**Bulgu sayılmaz**
- Formatter ya da `.editorconfig` satır uzunluğu kuralının zaten yönettiği durum
- Uzun string literal, URL, attribute argümanı ya da log mesajı şablonu gibi bölünmesi okunurluğu artırmayan satırlar
- Kod tabanında yerleşik, her adımı ayrı satırda olan uzun ama okunur fluent zincir (EF configuration, DI kaydı)
**Önem ipucu:** İfadeye gömülü yan etki Önemli; okunmayan uzun satır ya da zincir Öneri

## 31.6 Laying Out Comments
**Neye bakılır**
- Yorum, açıkladığı kodun hemen üstünde ve onunla aynı girintide mi? Kod taşındıktan sonra yorum yanlış satırın üstünde kalmış mı?
- Satır sonu (endline) yorumu, satır değiştikten sonra artık başka bir şeyi mi anlatıyor?
**C# sinyalleri**
- Diff'te araya yeni satır eklendiği için yorumun ilgili olmayan bir satırın üstünde kalması
- XML doc bloğunun ait olduğu üyeden ayrılıp başka üyenin üstüne kayması
**Komşu başlıklardan ayrım:** Yorumun yeri yanlışsa 31.6; yorumun içeriği kodla çelişiyor ya da eskimişse 32.4.
**Bulgu sayılmaz**
- Yorum girintisi ve yorumdan önceki boş satır gibi formatter'ın yönettiği farklar
**Önem ipucu:** Yanlış koda bağlanmış yorum Önemli; diğerleri Öneri

## 31.7 Laying Out Routines
Review dışı: routine arası boşluk ve imza yerleşimi formatter'ın konusudur; parametre sayısı 7.5, uzun imza satırı 31.5 altında değerlendirilir.

## 31.8 Laying Out Classes
**Neye bakılır**
- Yeni üye, dosyanın mevcut üye sırasına (alanlar, constructor, property, public metotlar, private yardımcılar) uygun yere mi eklenmiş?
- Dosya başına bir ana tip kuralına uyuluyor mu? Dosya adı içindeki ana tiple uyuşuyor mu?
- Yeni bir tip, ilgisiz bir dosyanın sonuna mı eklenmiş?
**C# sinyalleri**
- `UserService.cs` içine eklenmiş bağımsız `public class ReportExporter`
- Sınıfın ortasına, metotların arasına eklenmiş `private readonly` alan
- Dosya adı `Helper.cs` iken içindeki tipin `CertificateLoader` olması; tip yeniden adlandırılıp dosya adının güncellenmemesi
**Komşu başlıklardan ayrım:** Sınıfın sorumluluğu ve cohesion 6.x'tir. Tipin hangi proje, klasör ve namespace'te durduğu 6.6'dır. 31.8 yalnızca dosya içi yerleşim ve dosya adı/tip eşleşmesine bakar.
**Bulgu sayılmaz**
- Küçük, yalnızca ana tip tarafından kullanılan iç içe (nested) ya da yakın ilişkili tip (ör. aynı dosyada `record` DTO, `EventArgs`), kod tabanında olağansa
- Kod tabanının kendi üye sırası düzeni skill'in tercihinden farklıysa
- Üretilmiş kod (`*.Designer.cs`, source generator çıktısı)
**Önem ipucu:** Dosya adı ile tipin uyuşmaması ya da ilgisiz dosyaya eklenmiş public tip Öneri
