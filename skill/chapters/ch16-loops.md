# 16 Controlling Loops

## 16.1 Selecting the Kind of Loop
**Neye bakılır**
- Döngü türü işe uyuyor mu? Bir koleksiyonun her elemanı için `foreach`, sayaçla ilerlenen ve indeks gereken iş için `for`, kaç kez döneceği önceden bilinmeyen iş için `while`, en az bir kez çalışması gereken iş için `do-while`.
- Filtre, dönüşüm ya da toplama yapan döngü LINQ ile daha açık okunur mu? Tersine, yan etkili ya da çok adımlı bir iş LINQ zincirine zorla sıkıştırılmış mı?
- Sonsuz döngü (`while (true)`) bilinçli mi, çıkış koşulu ve iptal (CancellationToken) yolu açık mı?
**C# sinyalleri**
- `for (int i = 0; i < list.Count; i++)` içinde `i` yalnızca `list[i]` için kullanılıyor; `foreach` yeterli
- Sonuç listesine `Add` eden döngü yerine `Where/Select/ToList` daha kısa ve niyeti daha açık
- `.ForEach(x => ...)` ya da `Select` içinde yan etki (dış değişkene yazma, I/O); LINQ'ten beklenmeyen davranış
- `while (true)` içinde `CancellationToken` kontrolü yok, tek çıkış bir exception
- `IEnumerable` aynı metotta iki kez dolaşılıyor (çoklu enumeration), sorgu iki kez çalışıyor
**Komşu başlıklardan ayrım:** Seçilen döngü türü işe uymuyorsa ve öneri yapıyı değiştirmekse (`for` → `foreach`, elle döngü → LINQ ya da `string.Join`, `while` → `do-while`) 16.1 birincildir; kusurun kaynağı döngü türüdür, sınır durumunda görünmesi onu 16.3 yapmaz. 16.3 yalnızca tür doğruyken gövdenin ya da sınır işlemenin (boş, ilk, son eleman, yarım son sayfa) aynı yapı içinde düzeltilmesi gerektiğinde birincildir. Sayaç, çıkış koşulu ve break/continue kullanımı 16.2'dir.
**Bulgu sayılmaz**
- Zaten okunur olan kısa LINQ zinciri; yalnızca "döngü daha hızlı" gerekçesiyle değiştirme önerisi (ölçüm yoksa bölüm 25'in konusu)
- Okunur bir `foreach`'i LINQ'e çevirme önerisi; döngü türü işe uyuyorsa bu stil tercihidir
- Sıcak yolda (hot path) allocation'dan kaçınmak için bilerek yazılmış `for` döngüsü, açıklaması varsa
- Arka plan servisinde `while (!stoppingToken.IsCancellationRequested)` kalıbı
**Önem ipucu:** Çıkışı olmayan ya da iptal edilemeyen döngü Kritik; çoklu enumeration ve yan etkili LINQ Önemli; döngü türü tercihi Öneri

## 16.2 Controlling the Loop
**Neye bakılır**
- Döngüye giriş tek noktadan mı? Döngüyü yöneten sayaç ve çıkış bayrağı yalnızca döngünün akışını mı yönetiyor? (Döngüyle ilgili değişkenlerin nerede başlatılıp sıfırlandığı 10.3'ün sorusudur.)
- `for` döngüsünün sayacı gövdenin içinde değiştiriliyor mu? Sayaç yalnızca döngü başlığında ilerlemeli; gövdede değişmesi gerekiyorsa `while` daha dürüst olur.
- Döngü bittikten sonra sayacın değeri kullanılıyor mu? Böyle bir kullanım varsa ayrı ve açık adlı bir değişkene alınmalı.
- Çıkış koşulu açık mı? Çok sayıda `break` ve `continue` döngünün akışını takip edilemez hale getiriyor mu? Döngü bitmesini garanti eden bir şey var mı?
- Döngü gövdesi bir bakışta görülecek kadar kısa mı, tek bir iş mi yapıyor? Uzun gövde ayrı metoda alınmalı.
**C# sinyalleri**
- `for (int i = 0; i < n; i++) { ... i++; ... }` ya da gövdede `i += 2`, `i--`, `i = j`
- `for` başlığında koşulun içinde değişen bir koleksiyonun `Count`'u, gövdede `RemoveAt(i)` ile birlikte
- `foreach (var x in list) { list.Remove(x); }` ya da döngü içinde dolaşılan `Dictionary`'ye ekleme/silme: `InvalidOperationException` (Collection was modified)
- Bir döngüde üçten fazla `break`/`continue`, ya da iç içe döngüden çıkmak için bayrak değişkeni
- Döngüden sonra `if (i == list.Count)` ile "bulunamadı" kontrolü
- `await` içeren döngüde iptal belirteci (`CancellationToken`) iletilmiyor; uzun döngü durdurulamıyor
**Komşu başlıklardan ayrım:** Döngünün akışı (tek giriş, çıkış koşulu, sayacın gövdede değiştirilmesi, döngü sonrası sayaç kullanımı, break/continue) 16.2'dir. Sayaç, toplam, liste ya da biriktirici yanlış yerde başlatılıyor, yanlış yerde sıfırlanıyor ya da hiç sıfırlanmıyorsa kusurun kaynağı başlatmadır ve birincil 10.3'tür; etkinin döngü turlarında görünmesi 16.2'ye taşımaz. Döngü türünün yanlış seçilmesi 16.1'dir. İç döngüden çıkmak için kullanılan bayrak 16.2'dir, 19.5 değil. Gövdenin her turdaki maliyeti 26.2'dir.
**Bulgu sayılmaz**
- Sondan başa dolaşan silme döngüsü (`for (int i = list.Count - 1; i >= 0; i--) list.RemoveAt(i)`) ya da `list.RemoveAll(...)`
- `foreach (var x in list.ToList())` ile kopya üzerinde dolaşıp asıl listeyi değiştirme, liste küçükse
- Tek bir erken `break` (aranan bulundu) ya da baştaki tek `continue` (geçersiz kaydı atla); bunlar guard clause gibidir
- Parser/tokenizer gibi bilerek ileri bakan kodda sayacın gövdede ilerletilmesi, yorumla açıklanmışsa (yine de `while` önerisi Öneri olarak yazılabilir)
**Önem ipucu:** Dolaşılan koleksiyonun döngüde değiştirilmesi ve bitmeyen döngü Kritik; `for` sayacının gövdede değiştirilmesi Önemli; çok sayıda break/continue ve uzun gövde Önemli ya da Öneri

## 16.3 Creating Loops Easily: From the Inside Out
**Neye bakılır**
- Döngünün gövdesi önce tek bir eleman için doğru mu? Tek elemanlık işlem, döngüyü çıkarınca tek başına anlamlı bir adım olmalı.
- Sınır durumları denenmiş gibi duruyor mu: boş koleksiyon, tek eleman, son eleman? Döngü öncesi ve sonrası özel işleme ihtiyaç var mı, varsa unutulmamış mı?
- Döngüden önce ve sonra tekrar eden "ilk elemanı ayrıca işle" kodu, gövdenin yanlış kurulduğuna işaret ediyor mu?
**C# sinyalleri**
- Boş koleksiyonda `list[0]`, `First()`, `Max()` çağrısı (sıfıra bölme 12.1'dir)
- Ayraç birleştirme için elle yazılmış "son eleman değilse virgül ekle" mantığında son eleman ya da tek eleman hatası (öneri döngüyü `string.Join` ile değiştirmekse birincil 16.1)
- Döngüden önce ilk eleman için kopyalanmış aynı blok, ardından `for (int i = 1; ...)`
- Sayfalama (paging) döngüsünde son sayfanın yarım gelmesi ya da hiç gelmemesi durumunun ele alınmaması
**Komşu başlıklardan ayrım:** 16.3, döngünün kuruluş sürecidir: tür doğruyken gövdenin tek eleman için doğruluğu ve sınır durumlarının aynı yapı içinde ele alınması. Öneri döngü türünü değiştirmekse (elle ayraç mantığı yerine `string.Join`, indeksli `for` yerine `foreach`) birincil 16.1'dir. Döngüyle ilgili değişkenin yanlış başlatılması ya da sıfırlanmaması 10.3, döngü dışındaki boş koleksiyon indekslemesi 12.8'dir.
**Bulgu sayılmaz**
- Boş girdinin yukarıda guard clause ile zaten elendiği döngüler
- İlk eleman için farklı işlem iş kuralından geliyorsa ve açıkça adlandırılmışsa (başlık satırı, ilk paket)
**Önem ipucu:** Boş ya da tek elemanlı girdide exception ya da eksik işlem Kritik; kopyalanmış ilk eleman bloğu Önemli

## 16.4 Correspondence Between Loops and Arrays
**Neye bakılır**
- Döngünün yapısı dolaştığı veriye uyuyor mu? İki boyutlu veri iki döngüyle, paralel iki dizi aynı indeksle dolaşılıyorsa uzunluklarının eşit olduğu güvence altında mı?
- İndeks sınırları dizinin gerçek sınırlarıyla aynı mı (off-by-one)? Başlangıç 0 mı 1 mi, bitiş `<` mu `<=` mü?
- Bir dizi üzerinde toplu bir işlem dilin sunduğu bir yapıyla (LINQ, `Span`, `Array.Copy`, `Zip`) daha az hata riskiyle yapılabilir mi?
**C# sinyalleri**
- `for (int i = 0; i <= arr.Length; i++)` ya da `i < arr.Length - 1` ile son elemanın atlanması
- İki ayrı liste aynı `i` ile dolaşılıyor (`names[i]`, `values[i]`) ve uzunluk kontrolü yok; `Zip` daha güvenli (öneri iki listeyi tek kayıt tipine toplamaksa 12.8)
- İç içe döngülerde iç döngünün dış döngünün sayacını (`i` yerine `j`) yanlış kullanması
- `yield return` üreten bir metotta döngünün dış kaynağın değişmesine açık olması (tembel değerlendirme, kaynak sonra değişiyor)
**Bulgu sayılmaz**
- `foreach` ile dolaşma: indeks hatası olasılığı yok
- Bilerek ilk ya da son elemanı atlayan döngü, adı ya da yorumu bunu açıkça söylüyorsa
**Önem ipucu:** Off-by-one ve uzunluğu eşit olmayan paralel diziler Kritik; daha güvenli bir yapı önerisi Öneri
