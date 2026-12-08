# 17 Unusual Control Structures

## 17.1 Multiple Returns from a Routine
**Neye bakılır**
- Erken return okunurluğu artırıyor mu? Başta geçersiz durumları eleyen guard clause'lar iyi bir kullanımdır; gövdenin ortasına dağılmış return'ler ise akışı takip etmeyi zorlaştırır.
- Her return yolunda gereken temizlik (kilit bırakma, dispose, durum geri alma, metrik/log) yapılıyor mu? Return eklenince atlanan bir adım var mı?
- Metodun tüm return yolları aynı türde, tutarlı bir anlam taşıyor mu (bir yerde `null`, bir yerde boş liste, bir yerde exception)?
**C# sinyalleri**
- Diff'e eklenen bir `return`, aşağıdaki `_semaphore.Release()`, `transaction.Commit()`, `stopwatch` ölçümü ya da durum güncellemesini atlıyor; `try/finally` ya da `using` yok
- Uzun metodun ortasında, iç içe bir bloğun derininde gizli `return`
- Aynı metotta `return null;`, `return new List<T>();` ve `return Array.Empty<T>();` karışık kullanımı
- `Task` döndüren ama `async` olmayan metotta bazı yollar `return Task.CompletedTask;` ile, bazıları gerçek bir Task ile dönüyor ve exception'ın fırlatıldığı an (çağrı anı ya da await anı) yollar arasında farklılaşıyor
**Bulgu sayılmaz**
- Metot başındaki düz guard clause dizisi (`if (x is null) return;`)
- Aramanın sonucu bulunduğunda döngüden doğrudan `return` (bulundu-dön kalıbı)
- `using`/`try-finally`/`lock` ile korunan bloktan return: temizlik yine çalışır
- Kısa metotta (bir ekranın çok altında) birkaç return
**Önem ipucu:** Return yüzünden atlanan temizlik ya da durum güncellemesi Kritik; gövde ortasına dağılmış return'ler Önemli; tutarsız dönüş değeri Önemli

## 17.2 Recursion
**Neye bakılır**
- Özyinelemenin her yolda bir bitiş koşuluna ulaştığı garanti mi? Döngüsel referans (graf, üst-alt ilişkisi, symlink) sonsuz özyinelemeye yol açabilir mi?
- Derinlik girdiye bağlı mı? Dışarıdan gelen veri (JSON, XML, dosya ağacı, SQL ifadesi) derinliği belirliyorsa stack taşması riski var mı, bir derinlik sınırı konmuş mu?
- Özyineleme gerçekten problemin yapısına uyuyor mu, yoksa basit bir döngü ya da açık bir yığın (`Stack<T>`) daha anlaşılır mı?
**C# sinyalleri**
- Ağaç ya da graf dolaşan özyinelemeli metotta ziyaret edilen düğümler için `HashSet` yok
- Kullanıcı girdisi üzerinde derinlik sınırı olmayan özyinelemeli parser ya da visitor
- `StackOverflowException` yakalanamaz; bu yüzden derin girdide süreç doğrudan çöker
- Fibonacci tarzı aynı alt problemi tekrar tekrar hesaplayan özyineleme
**Bulgu sayılmaz**
- Derinliği yapısal olarak küçük ve sınırlı veri (sabit seviyeli menü, birkaç seviyeli config) üzerinde özyineleme
- Roslyn ya da bir SQL parser gibi kütüphanelerin visitor altyapısını kullanan kod, kendi özyinelemesini eklemiyorsa
**Önem ipucu:** Dış girdiye bağlı sınırsız derinlik ya da döngüsel veriye karşı korumasızlık Kritik; döngüyle daha basit yazılabilecek özyineleme Öneri

## 17.3 goto
**Neye bakılır**
- Diff'te `goto` (ya da `goto case`) eklenmiş mi? Eklendiyse yapılandırılmış bir alternatifi (döngü, metot çıkarma, `switch` kolu) var mı?
**C# sinyalleri**
- Yeni `goto label;` ya da `goto case X;`
**Bulgu sayılmaz**
- Diff'te `goto` yoksa bu alt başlık için bulgu üretilmez
**Önem ipucu:** Öneri; akışı geriye atlayan ya da döngü kuran `goto` Önemli

## 17.4 Perspective on Unusual Control Structures
**Neye bakılır**
- Diff, akışı alışılmışın dışına çıkaran bir yapı ekliyor mu (exception ile akış kontrolü, `yield return` ile tembel değerlendirme, olay zinciri, iç içe callback)? Bu yapı, sağladığı kazancı haklı çıkarıyor mu?
- Alışılmadık yapı, kodu okuyan ekip üyesinin bileceği bir kalıp mı, yoksa tek seferlik bir hile mi?
**C# sinyalleri**
- `yield return` kullanan metotta argüman kontrolünün ilk `MoveNext`'e kadar ertelenmesi; doğrulama hemen yapılmıyor
- `yield return` metodunda `using`/kilit gibi kaynakların tüketici dolaşmayı bitirmezse açık kalması
- Akışı belirleyen `async void`, iç içe `ContinueWith` ya da event handler zinciri
**Komşu başlıklardan ayrım:** Exception'ın normal akışı yönetmek için kullanılması 8.4'tür. 17.4, `yield return`, olay zinciri, callback gibi alışılmadık akış yapılarının gerekçesine ve yan etkilerine bakar.
**Bulgu sayılmaz**
- Ekipte yerleşik kalıplar: `IAsyncEnumerable` ile akış, `yield return` ile basit üreteç, middleware pipeline
- Event handler olarak zorunlu olduğu için `async void` kullanımı, içinde exception yakalanıyorsa
**Önem ipucu:** Gecikmeli argüman kontrolü ve akışı gizleyen `async void`/callback zinciri Önemli; kaynak sızıntısına yol açan tembel değerlendirme Kritik
