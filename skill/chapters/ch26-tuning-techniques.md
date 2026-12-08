# 26 Code-Tuning Techniques

Bu bölümün tüm alt başlıkları için ortak koşul: teknik bulgu yalnızca sıcak yolda (hot path) yazılır. Sıcak yol, mesaj, satır, olay ya da istek başına çalışan kod, sınırsız veri üzerinde dönen döngünün gövdesi ve parser/serializer çekirdeğidir; başlangıç, config yükleme, kurulum adımı ve tek seferlik UI işlemi soğuk yoldur. Kodun sıcak yolda olduğu diff'ten okunamıyorsa ölçümsüz mikro öneri gürültüdür ve yazılmaz. Performans iddiasının kanıtı 25.4'tür.

## 26.1 Logic
**Neye bakılır**
- Sıcak yolda, sonuç belli olduktan sonra da çalışmaya devam eden mantık var mı (aranan bulunduktan sonra tüm koleksiyonun taranması, tüm elemanların sayılıp yalnızca varlığın sorulması)?
- Bileşik koşulda pahalı terim (sorgu, regex, serileştirme) ucuz ve çoğu zaman sonucu belirleyen terimden önce mi değerlendiriliyor?
- Her çağrıda hesaplanıp çoğu yolda kullanılmayan değer var mı? Gerektiğinde hesaplanabilir (lazy) mi?
**C# sinyalleri**
- `.Count() > 0` ya da `.Where(...).Count() != 0` ile varlık sorgusu; `Any()` yeterli (özellikle `IQueryable` üzerinde gereksiz `COUNT`)
- Döngüde aranan eleman bulunduktan sonra `break` yok; `FirstOrDefault`/`Any` yerine tam tarama
- `if (Regex.IsMatch(line, pattern) && isEnabled)` gibi pahalı terimin önde olması
- Metodun başında hesaplanıp yalnızca bir dalda kullanılan pahalı değer; `Lazy<T>` ya da dal içine taşıma ile çözülür
**Komşu başlıklardan ayrım:** Koşulun doğruluğu, okunurluğu, kısa devrenin null'ı koruması 19.1'dir. 26.1 yalnızca sıcak yolda değerlendirme sırasının ve gereksiz değerlendirmenin maliyetine bakar. `IQueryable` üzerinde gereksiz veri çekme 25.3'tür.
**Bulgu sayılmaz**
- Sıcak yol koşulu sağlanmıyorsa (bölüm başındaki tanım)
- Küçük, bellekte, sınırlı koleksiyonda `Count()`/`Any()` farkı
- Okunurluk için bilerek sıralanmış koşul, maliyet farkı önemsizse
**Önem ipucu:** Sıcak yolda veritabanına giden gereksiz sayım Önemli; diğerleri Öneri

## 26.2 Loops
**Neye bakılır**
- Sıcak döngünün gövdesinde her turda aynı sonucu veren iş (döngüden bağımsız hesap, nesne oluşturma, derleme) var mı? Döngü dışına alınabilir mi?
- Döngü her turda yeni allocation üretiyor mu: LINQ zinciri, closure, `ToList()`/`ToArray()` kopyası, string birleştirme?
- Döngü içinde, döngü boyunca değişmeyen bir koşula göre dallanma var mı?
**C# sinyalleri**
- Döngü içinde `new Regex(...)`, `JsonSerializerOptions` oluşturma, `CultureInfo.GetCultureInfo(...)`; tek örnek (static readonly) yeterli
- Sıcak döngüde `s += x;` ile string büyütme; `StringBuilder` ya da `string.Join`
- Döngü içinde `items.Where(...).ToList()` ya da her turda `.ToList()` ile kopyalama, ardından yalnızca sayma/okuma
**Komşu başlıklardan ayrım:** Döngünün türü, çıkış koşulu, `break/continue` kullanımı 16.x'tir; 26.2 yalnızca döngü gövdesinin her turdaki maliyetine bakar. Döngü içinde aramanın listede yapılması (iç içe doğrusal tarama) veri yapısı seçimi olduğu için 26.3'tür. Her çağrıda yeniden kurulan eşleme tablosu (Dictionary/switch tablosu) 18.x'tir. Döngüde eleman başına dış kaynak çağrısı (DB, HTTP, dosya) 25.3'tür.
**Bulgu sayılmaz**
- Sıcak yol koşulu sağlanmıyorsa (bölüm başındaki tanım)
- Okunur LINQ zincirinin yalnızca "döngü daha hızlı" diye `for`'a çevrilmesi önerisi
- Derleyicinin ya da JIT'in zaten kaldırdığı küçük değişmez ifadeler (`list.Count` özelliği, `array.Length`)
**Önem ipucu:** Sıcak döngüde her turda tekrarlanan pahalı iş (regex derleme, nesne kurma) Önemli; gereksiz allocation Öneri, ölçüm sorun gösteriyorsa Önemli

## 26.3 Data Transformations
**Neye bakılır**
- Sıcak yolda arama için uygun olmayan veri yapısı (anahtarla aramaya karşı liste) kullanılıyor mu? Döngü içinde listede arama iki katmanlı tarama oluşturuyor mu?
- Değer tipleri gereksiz yere `object`'e ya da interface'e çevrilip boxing oluyor mu?
- Aynı veri tekrar tekrar farklı biçime çevriliyor mu (her kullanımda parse, her çağrıda serileştirme)? Bir kez çevrilip saklanması ya da yardımcı bir index kurulması işi azaltır mı?
**C# sinyalleri**
- Non-generic koleksiyon (`ArrayList`, `Hashtable`), `object` parametreli log/format çağrılarına sıcak yolda `int`/`struct` geçirilmesi, `struct`'ın interface üzerinden kullanılması
- `foreach (var e in events) { if (blockedIds.Contains(e.Id)) ... }` ve `blockedIds` bir `List<T>`; `HashSet<T>` beklenir
- Aynı JSON'un ya da aynı config değerinin her olayda yeniden parse edilmesi
**Komşu başlıklardan ayrım:** 26.3, veri yapısı seçiminin ve veri dönüşümünün sıcak yoldaki maliyeti içindir. Cache eklemenin performans gerekçesi kanıtsızsa 25.4. Eklenen cache'in doğruluğu (boyut sınırı, invalidation, eşzamanlı erişim) paylaşılan durum olduğu için 13.3'tür. Koleksiyon tipinin doğruluk açısından seçimi (paralel diziler, iç dizinin dışarı açılması) 12.8/6.2'dir.
**Bulgu sayılmaz**
- Sıcak yol koşulu sağlanmıyorsa (bölüm başındaki tanım)
- Küçük ve sabit boyutlu koleksiyonda `List<T>` ile arama
- Framework'ün yönettiği cache (`IMemoryCache` ile boyut/expiration ayarlı, EF query cache)
**Önem ipucu:** Sınırsız veri üzerinde iç içe doğrusal arama Önemli; tekrarlanan dönüşüm Öneri, ölçüm sorun gösteriyorsa Önemli; boxing Öneri

## 26.4 Expressions
**Neye bakılır**
- Sıcak yolda aynı pahalı alt ifade (metot çağrısı, property zinciri, dönüşüm) bir ifade içinde ya da ardışık satırlarda birden çok kez mi hesaplanıyor?
- Derleme zamanında ya da bir kez hesaplanabilecek değer her çağrıda mı hesaplanıyor?
- Pahalı sistem routine'i (regex, reflection, kültür duyarlı formatlama, `DateTime.Now`) daha ucuz bir karşılığı varken sıcak yolda mı kullanılıyor?
- Gereksiz tip dönüşümü (sayı-string-sayı, `double`-`decimal` gidiş dönüşü) var mı?
**C# sinyalleri**
- Sıcak yolda `typeof(T).GetProperties()`, `Enum.GetValues`, `Activator.CreateInstance` sonucunun her çağrıda yeniden alınması
- Aynı satırda `item.Parse().Value` ifadesinin iki kez çağrılması
- Sıcak yolda geçen süreyi `DateTime.Now` farkıyla ölçmek; süre ölçümü için `Stopwatch`. `DateTime.Now` yerine `DateTime.UtcNow` önerisi zaman dilimi anlamını değiştirir, yalnız performans gerekçesiyle önerilmez
**Komşu başlıklardan ayrım:** Döngü içinde, her turda değişmeyen ifade 26.2'dir; tek bir ifadenin kendi içindeki tekrar, pahalı çağrı, gereksiz hesap ve cebirsel olarak sadeleştirilebilecek işlem 26.4'tür. Sıcak yolda ifade düzeyindeki bu tür israf, PR bir performans iddiası taşısa da 26.4 birincildir; kusurun kaynağı ifadedir. 25.4 yalnızca bulgunun özü kanıtın yokluğu ya da ölçüm kodunun yanlışlığıysa birincildir; maliyet I/O, ağ ya da veritabanı çağrısıysa 25.3. Sıcak yolda pahalı log mesajı ya da teşhis kodu (log seviyesi kapalıyken de kurulan mesaj, eleman başına serileştirme) 8.7'dir. İfadenin okunurluğu ya da öncelik sorunu 19.1 ve 31.2'dir.
**Bulgu sayılmaz**
- Sıcak yol koşulu sağlanmıyorsa (bölüm başındaki tanım)
- `const` yerine `static readonly` gibi farkı ihmal edilebilir seçimler
- JIT'in zaten sadeleştirdiği aritmetik (çarpma yerine kaydırma vb.) önerileri
**Önem ipucu:** Olay başına reflection Önemli; tekrar eden küçük alt ifade Öneri

## 26.5 Routines
**Neye bakılır**
- Performans gerekçesiyle routine ayrıştırması geri alınmış, yani küçük ve anlamlı metotlar büyük bir metoda elle gömülmüş mü?
- `[MethodImpl(MethodImplOptions.AggressiveInlining)]` ya da benzeri JIT ipucu eklenmiş mi, ve bunun ölçümü var mı?
- Sıcak yolda çağrı başına gereksiz maliyet var mı: her çağrıda delegate/closure oluşturma, gereksiz `async` state machine, virtual/interface çağrısının zincirlenmesi?
**C# sinyalleri**
- `AggressiveInlining`/`NoInlining` attribute'unun ölçüm ya da açıklama olmadan eklenmesi
- Sıcak yolda yalnızca `return await x;` yapan ince `async` sarmalayıcılar; ya da tersine, `ValueTask`'in ölçümsüz yaygınlaştırılması
- Her çağrıda yakalanan değişkenle yeni lambda oluşturan metot (closure allocation), metot başına milyonlarca çağrı varken
**Komşu başlıklardan ayrım:** Routine'in tasarımı ve uzunluğu 7.x'tir. Elle gömme (inlining) performans gerekçeli ve kanıtsızsa birincil başlık 25.4, teknik ayrıca 26.5 "Ayrıca" satırında. Gerekçesi performans değilse 7.2/7.4.
**Bulgu sayılmaz**
- Sıcak yol koşulu sağlanmıyorsa (bölüm başındaki tanım)
- Kod tabanında yerleşik ve ölçülmüş performans yardımcılarındaki attribute'lar
- Okunurluk için ayrılmış küçük metotlar; çağrı maliyeti gerekçesiyle birleştirme önerisi yazılmaz
**Önem ipucu:** Ölçümsüz JIT ipucu ya da elle gömme Öneri; sıcak yolda çağrı başına allocation ölçümle sorun gösteriyorsa Önemli

## 26.6 Recoding in a Low-Level Language
**Neye bakılır**
- Diff, yönetilen kodu daha alt düzey yapılarla (`unsafe`, pointer, `stackalloc`, `Span<T>` hileleri, `Unsafe` sınıfı, P/Invoke, SIMD) yeniden yazıyor mu? Bunun ölçülmüş bir gerekçesi var mı?
- Alt düzey yol için yönetilen bir referans uygulama ya da testle karşılaştırma var mı?
**C# sinyalleri**
- `MemoryMarshal.Cast`, `Unsafe.As` ile tip güvenliği atlanarak yazılmış hızlı yol, yanında yönetilen sürümle sonucu karşılaştıran test yok
- Platforma özgü P/Invoke çağrısının cross-platform host'larda çalışmayacak biçimde eklenmesi
**Komşu başlıklardan ayrım:** `unsafe`, pointer, `stackalloc` ve `Span` kullanımının bellek güvenliği (sınır kontrolü, kapsam dışına taşma, dış girdiyle boyutlanan `stackalloc`) 13.2'dir. Alt düzeye inmenin performans gerekçesi kanıtsızsa birincil başlık 25.4'tür, teknik 26.6 "Ayrıca" satırına yazılır. 26.6 yalnızca gerekçesi olan alt düzey yeniden yazımın doğrulanması (referans uygulama, karşılaştırmalı test) ve taşınabilirliği için birincildir.
**Bulgu sayılmaz**
- BCL'nin `Span<T>` tabanlı hazır API'lerinin olağan kullanımı (`AsSpan()`, `TryFormat`) kod tabanında yerleşikse
- Sabit ve küçük boyutlu `stackalloc` (ör. 256 bayt altı, sabitle sınırlı)
**Önem ipucu:** Yönetilen sürümle karşılaştırılmadan devreye alınan alt düzey yol ya da cross-platform host'u kıran P/Invoke Önemli; diğerleri Öneri

## 26.7 The More Things Change, the More They Stay the Same
Review dışı: ince ayar sonuçlarının ortam ve sürümle değiştiğine dair bir bakış açısıdır; eski bir runtime varsayımına dayanan optimizasyon 25.4 (yeniden ölçüm) altında değerlendirilir.
