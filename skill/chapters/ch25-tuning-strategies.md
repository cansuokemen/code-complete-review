# 25 Code-Tuning Strategies

## 25.1 Performance Overview
**Neye bakılır**
- Performans, bu kod için gerçekten bir gereksinim mi? Diff'te hız uğruna başka bir kalite (doğrulama, hata işleme, log, okunurluk, test edilebilirlik) feda edilmiş mi?
- Performans sorunu doğru düzeyde mi çözülüyor? Darboğaz tasarımda, algoritmada, veri yapısında ya da I/O deseninde iken satır düzeyinde ince ayar yapılmış mı?
- Değişiklik daha ucuz bir düzeyde çözülebilir miydi (sorgu/index, toplu işlem, config değeri, framework'ün hazır seçeneği) ve bu seçenek göz ardı edilmiş mi?
**C# sinyalleri**
- "Daha hızlı olsun" gerekçesiyle doğrulamanın, `try/catch`'in ya da yapılandırılmış log çağrısının kaldırılması
- Algoritmik sorun (her eleman için tüm listeyi tarama, O(n²) eşleştirme) dururken yalnızca döngü içi küçük ayarlar yapılması
- Veritabanı tarafında filtrelenebilecek veri için C# tarafında elle optimize edilmiş filtre kodu
**Komşu başlıklardan ayrım:** Sorun "yanlış düzeyde ayar" ya da "hız için başka kalitenin feda edilmesi" ise 25.1. Ayar soğuk yolda ya da anlamı değiştiriyorsa 25.2. Asıl eksik ölçüm kanıtıysa 25.4.
**Bulgu sayılmaz**
- Gereksinimi ya da ölçümü PR açıklamasında belirtilmiş, bilinçli yapılmış ödünleşim (ör. sıcak yolda log seviyesinin düşürülmesi, gerekçesi yazılı)
- Kod tabanının zaten kullandığı yerleşik performans deseni (havuzlanmış nesne, `ArrayPool`, batch yazma) ile tutarlı kullanım
**Önem ipucu:** Hız için doğrulama ya da hata işlemenin kaldırılması Kritik veya Önemli; yanlış düzeyde ince ayar Öneri

## 25.2 Introduction to Code Tuning
**Neye bakılır**
- İnce ayar yapılan kod sıcak yol (hot path) üzerinde mi? Sıcak yol: mesaj, satır, olay ya da istek başına çalışan kod, sınırsız veri üzerinde dönen döngünün gövdesi, parser/serializer çekirdeği. Soğuk yol: başlangıç, config yükleme, kurulum adımı, tek seferlik UI işlemi.
- Soğuk yolda yapılmış ince ayar okunurluğu düşürmüş mü? Kısa ve açık kod, belirsiz bir hız kazancı için karmaşık hale getirilmiş mi?
- İnce ayar davranışı değiştirmiş mi? Hızlandırma uğruna sıra, kültür, null ya da sınır durumu anlamı kaymış mı?
- "Daha az satır daha hızlıdır", "bu operatör daha hızlıdır" gibi doğrulanmamış varsayımlara dayalı değişiklik var mı? JIT ve derleyicinin zaten yaptığı işi elle yapmaya çalışan kod var mı?
**C# sinyalleri**
- Başlangıçta bir kez çalışan kodda okunur LINQ'in elle yazılmış indeksli döngüye çevrilmesi
- `string.Equals(a, b, StringComparison.Ordinal)` ile hızlandırma yaparken önceki kültür duyarlı karşılaştırmanın anlamının değişmesi
- `Dictionary` yerine elle yazılmış dizi ya da bit hilesi; `struct`'a çevrilip kopyalanma anlamı değişen tip
- Erken çıkış ya da önbellek için eklenen kısa yolun bir sınır durumunu atlaması
**Komşu başlıklardan ayrım:** Konum (soğuk yol) ya da anlam değişikliği sorunsa 25.2. Sıcak yolda ama kanıtsız karmaşıklaştırma ise 25.4. Belirli bir tekniğin kendisi değerlendiriliyorsa ilgili 26.x.
**Bulgu sayılmaz**
- Sıcak yolda, açıklaması ya da ölçümü olan ince ayar
- Okunurluğu düşürmeyen, kod tabanında zaten olağan olan seçim (`Any()` yerine `Count > 0` gibi eşdeğer kısa ifadeler)
- Reviewer'ın kendi ölçümsüz "şöyle daha hızlı olur" önerisi; bu bulgu değildir, yazılmaz
**Önem ipucu:** Hızlandırma uğruna anlamın değişmesi Kritik veya Önemli; soğuk yolda okunurluk kaybı Öneri

## 25.3 Kinds of Fat and Molasses
**Neye bakılır**
- Diff'te veriyle birlikte büyüyen dış kaynak maliyeti var mı: eleman başına veritabanı sorgusu, HTTP çağrısı, dosya açma, sistem çağrısı?
- Async kodda bloklayan çağrı (sync-over-async) ya da döngü içinde ardışık `await` ile tek tek yapılan uzak çağrı var mı?
- Gerekenden çok veri mi çekiliyor (tüm tabloyu belleğe alıp C# tarafında filtreleme, büyük dosyayı tümüyle okuma)?
**C# sinyalleri**
- `foreach (var x in items) { await _repo.GetByIdAsync(x.Id); }` ya da EF'te navigation property'ye döngü içinde erişim (N+1 sorgu)
- `.ToList()` ile tüm tabloyu çekip sonra `.Where(...)` uygulama; `IQueryable` yerine `IEnumerable` üzerinden filtre
- `.Result`, `.Wait()`, `GetAwaiter().GetResult()` ile async çağrının bloklanması
- Döngü içinde `File.ReadAllText`, `new HttpClient()`, `new SqlConnection(...)` açıp kapama
**Komşu başlıklardan ayrım:** 25.3, veri boyutuyla büyüyen dış kaynak maliyetidir (I/O, ağ, veritabanı, bellek); büyüklük mertebesi farkı yarattığı için ölçüm olmadan da bulgu sayılır. CPU ve allocation düzeyindeki teknik sorunlar 26.x'tir ve sıcak yol göstergesi ister; tek bir ifadenin içinde gereksiz ya da pahalı hesap (tekrarlanan alt ifade, sadeleştirilebilir cebir, gereksiz dönüşüm) dış kaynağa gitmiyorsa 26.4'tür, 25.3 değil. Exception'ın akış kontrolü olarak kullanılması her zaman 8.4'tür; eleman başına sıcak döngüdeyse 25.3 "Ayrıca" satırına yazılır. Sync-over-async (`.Result`, `.Wait()`) 25.3'tür (34.4 değil); deadlock kanıtlanabiliyorsa doğruluk bulgusu olur.
**Bulgu sayılmaz**
- Eleman sayısının küçük ve sınırlı olduğu diff'ten görülen durum (ör. sabit birkaç config girdisi)
- Bilerek sıralı yapılan ve gerekçesi yazılı çağrılar (sıra garantisi, karşı sistemin hız sınırı)
- Uygulamanın kenarında (Main, host başlangıcı) bir kez yapılan senkron bekleme, kod tabanında olağansa
**Önem ipucu:** Sınırsız veri üzerinde N+1 sorgu ya da eleman başına uzak çağrı Önemli; sync-over-async deadlock riski taşıyorsa Kritik; sınırlı veride Öneri

## 25.4 Measurement
**Neye bakılır**
- PR, commit mesajı ya da yorum performans kazancı iddia ediyor ya da karmaşıklığı performansla gerekçelendiriyor mu? İddianın kanıtı (benchmark, profiler çıktısı, önce/sonra sayıları) PR açıklamasında, diff'teki bir benchmark projesinde ya da yorumda var mı?
- Ölçüm varsa yöntemi güvenilir mi: Release derlemesi mi, JIT ısınması dışarıda mı, tek çalıştırma mı, I/O'yu da kapsayan bir `Stopwatch` mı?
- Ölçüm, değişikliğin dokunduğu kodu mu ölçüyor, yoksa ilgisiz bir senaryoyu mu?
**C# sinyalleri**
- `// performans için` yorumuyla eklenmiş `unsafe`, `Span<T>`, elle döngü, önbellek ya da karmaşık koşul; PR açıklamasında sayı yok
- Diff'te Debug derlemesinde ya da ilk çağrıyı da sayan `Stopwatch` ile yapılmış ölçüm kodu
- BenchmarkDotNet projesinde `[MemoryDiagnoser]` olmadan allocation iddiası
**Komşu başlıklardan ayrım:** Performans iddiası ya da gerekçesi var ama kanıtı yoksa birincil başlık 25.4'tür; kullanılan teknik ayrıca sorunluysa 26.x "Ayrıca" satırına yazılır. Ölçüm kodunun kendisi yanlışsa (sürenin duvar saatiyle, `DateTime.Now` farkıyla ölçülmesi, geçen sürenin `int` milisaniyeye kesilip çözünürlüğün kaybolması, ısınmanın sayılması) kusurun kaynağı ölçüm yöntemidir ve 25.4 birincildir; tam sayı daraltması 12.2, geride kalmış debug kodu 8.6, üretimdeki teşhis maliyeti 8.7 "Ayrıca" satırına yazılır. Bulgu kanıtın kendisi değil de sıcak yoldaki ifade düzeyinde gereksiz ya da pahalı hesapsa (performans iddiası olsa bile) 26.4; veriyle büyüyen I/O, ağ ya da veritabanı maliyetiyse 25.3. Kanıt eksikliği değil konum sorunuysa 25.2.
**Bulgu sayılmaz**
- Reviewer'ın kendi ölçümsüz hızlandırma önerisi; yazılmaz (16.x'ten gelen "döngü daha hızlı" önerileri dahil)
- Performans iddiası taşımayan ve okunurluğu da düşürmeyen değişiklik
- Kanıtın PR açıklamasında ya da bağlı bir ADR/dokümanda zaten verildiği durum
**Önem ipucu:** Kanıtsız karmaşıklaştırma Önemli; ölçüm yöntemi zayıf ama sonuç makul Soru; kanıtsız ama zararsız iddia Öneri

## 25.5 Iteration
Review dışı: ince ayarın ölç-değiştir-ölç döngüsü bir çalışma sürecidir; diff'te görünen sonucu 25.4 (kanıt) altında değerlendirilir.

## 25.6 Summary of the Approach to Code Tuning
Review dışı: önceki alt başlıkların özetidir; somut sorular 25.1–25.4'tedir.
