# 13 Unusual Data Types

## 13.1 Structures
**Neye bakılır**
- Birlikte anlam taşıyan ve birlikte gezdirilen veriler (veri kümesi, data clump) tek bir tipte (record, class, struct) toplanmış mı, yoksa birden çok imzada ayrı değişkenler ya da parametreler olarak mı dolaşıyor?
- `struct` seçimi değer semantiğine uygun mu? Küçük, değişmez (immutable) ve kimliksiz veri için struct; büyük ya da değiştirilen veri için class daha güvenlidir.
- Değiştirilebilir (mutable) struct, kopyalandığı yerde (koleksiyondan okuma, property dönüşü, `foreach` değişkeni) yapılan değişikliğin asıl nesneye yansıyacağı sanılarak mı kullanılıyor?
**C# sinyalleri**
- `list[i].Count++` ya da `dict[key].Value = x` gibi struct kopyası üzerinde değişiklik (derleyici bir kısmını yakalar, `var item = list[i]; item.X = 1;` yakalanmaz)
- Çok sayıda alanı olan (16 byte'ı epey aşan) struct'ın değerle sık sık kopyalanması
- `readonly struct` ya da `record struct` yerine alanları public set edilebilir struct
- Struct'ın `object`/interface'e atanarak boxing'e uğraması ve kutulanmış kopyanın değiştirilmesi
- Aynı metot imzalarında tekrar eden `string host, int port, string user` gibi parametre grubu; bir record'a toplanabilir
**Komşu başlıklardan ayrım:** Aynı değer grubunun birden çok imzada ya da yerde birlikte gezmesi ve öneri onu bir record/struct'a toplamaksa 13.1 birincildir. Tek bir imzanın 7+ parametresi ya da parametre sırası sorunu 7.5'tir (grup önerisi "Ayrıca: 13.1" olabilir). Tek bir ilkel değerin karıştırılmaması için ayrı tip (kimlik, birim) 12.9'dur. Veriyle birlikte üzerindeki işlemlerin ve kuralların da bir tipe toplanması 6.1'dir. Eşitlik ve hash sözleşmesi (`Equals`/`GetHashCode`) 6.5'tir. Yeni sınıfın sorumluluk ve arayüz tasarımı 6.x'tir.
**Bulgu sayılmaz**
- `DateTime`, `TimeSpan`, `Guid`, `KeyValuePair` gibi BCL struct'larının olağan kullanımı
- Ölçülmüş performans gerekçesiyle seçilmiş ve bunu belirten struct (bkz. 25/26)
- Serileştirme/interop için düzeni sabit tutulan struct (`[StructLayout]`)
**Önem ipucu:** Kopya üzerinde yapılan değişikliğin kaybolması Kritik ya da Önemli; değişmezlik ya da gruplama önerisi Öneri

## 13.2 Pointers
**Neye bakılır**
- `unsafe` kod gerçekten gerekli mi? Gerekliyse sınırlı bir yere izole edilmiş, sınırlar ve uzunluklar kontrol ediliyor mu?
- Yönetilmeyen (unmanaged) kaynak (`IntPtr` handle, `Marshal.AllocHGlobal`, native bellek) her yolda serbest bırakılıyor mu? `SafeHandle` ya da `try/finally` ile mi korunuyor?
- `Span<T>`, `stackalloc`, `ref` dönüşü ya da `fixed` ile alınan bellek, geçerli olduğu kapsamın dışına taşınıyor mu (async metoda, alana, lambda'ya)? `stackalloc` boyutu sınırlı mı?
- Referans tipi bir nesne (liste, dizi, sözlük, DTO) birden çok yerle paylaşılıyor ve biri onu değiştirince diğerleri beklenmedik biçimde etkileniyor mu (aliasing)? Kopya mı referans mı verildiği bilinçli mi?
- `ref`/`out`/`in` kullanımı gerçekten gerekli mi, yoksa dönüş değeri daha açık mı?
**C# sinyalleri**
- `unsafe { byte* p = ...; p[i] ... }` sınır kontrolsüz; `fixed` dışına taşınan işaretçi
- Dış girdiden gelen uzunlukla `stackalloc byte[length]` (stack overflow riski); sınır ya da `ArrayPool` geri dönüşü yok
- `Marshal.AllocHGlobal`/`StringToHGlobalUni` sonrası `try/finally` içinde `FreeHGlobal` yok; P/Invoke handle'ının `IntPtr` olarak tutulup `CloseHandle` çağrısının bir yolda atlanması
- P/Invoke'ta `SetLastError = true` olmadan `Marshal.GetLastWin32Error()` okunması; `CharSet`/marshalling belirtilmemesi
- `ArrayPool<T>.Shared.Rent` ile alınan dizinin `Return` edilmemesi ya da return sonrası kullanılması; kiralanan dizinin istenen uzunluktan büyük olabileceğinin unutulması
- Constructor parametresi olarak alınan `List<T>`'nin kopyalanmadan alana atanması; çağıran listeyi sonradan değiştirince nesnenin durumu da değişiyor
- Aynı nesne örneğinin cache'ten alınıp çağıran tarafından değiştirilmesi (cache'teki değer de değişir)
- `Memory<T>`/`Span<T>` dilimi alınan buffer'ın yeniden kullanılması ya da havuza iade edilmesinden sonra dilimin okunması
**Komşu başlıklardan ayrım:** 13.2, işaretçinin C# karşılıklarını kapsar: `unsafe`/`fixed`, `IntPtr`/`nint`, `SafeHandle`, P/Invoke, `ref`/`out`/`in`, `ref struct`/`Span<T>`/`Memory<T>` ve referans tiplerinin paylaşılan referans semantiği. Paylaşılan nesne static/singleton/ortak cache üzerinden tüm uygulamaya açıksa 13.3 birincildir; iki nesne ya da çağıran–çağrılan arasında referans paylaşımından doğan beklenmedik değişiklik 13.2. Sınıfın iç koleksiyonunu public üyeyle dışarı açması 6.2'dir. Kaynağın `using` ile dispose edilmemesi yönetilen kaynaksa 10.5, yönetilmeyen bellek/handle ise 13.2. `out` parametre yerine dönüş değeri önerisi routine tasarımı odaklıysa 7.5. Alt düzeye inmenin performans gerekçesi 25.4/26.6'dır; bellek güvenliği her durumda 13.2.
**Bulgu sayılmaz**
- Ölçülmüş performans gerekçesiyle, sınırları kontrol edilerek yazılmış ve sınırlı bir yerde tutulan `Span`/`stackalloc` kullanımı
- BCL'nin `TryParse(..., out var x)` deseni gibi yerleşik `out` kullanımları
- Değiştirilmediği açık olan ve `IReadOnlyList`/`IReadOnlyCollection` olarak paylaşılan referanslar
- `SafeHandle` türevleri ile zaten yönetilen handle'lar
**Önem ipucu:** Bellek bozulması, serbest bırakılmış belleğe erişim ya da sızan native handle Kritik; paylaşılan referansın beklenmedik değişikliği Önemli; gereksiz `ref`/`out` Öneri

## 13.3 Global Data
**Neye bakılır**
- Diff yeni bir static değiştirilebilir alan ya da singleton içinde değiştirilebilir durum ekliyor mu? Bu durum parametre, constructor injection ya da scoped bir servis ile taşınabilir miydi?
- Paylaşılan durum birden çok thread'den (istek, timer, arka plan işi, mesaj tüketicisi) okunup yazılıyorsa erişim eşzamanlılığa karşı korunuyor mu?
- Ortak cache ya da sözlük sınırsız mı büyüyor? Ne zaman temizlendiği, geçersiz kılındığı (invalidation) belli mi?
- Global duruma erişim tek bir erişim noktasından (sınıf/servis) mı geçiyor, yoksa kodun her yerinden doğrudan mı okunup yazılıyor?
- Global durum, testlerin birbirini etkilemesine ya da çalışma sırasına bağımlı olmasına yol açıyor mu?
**C# sinyalleri**
- `public static List<T>`, `static Dictionary<,>`, `static int counter`, `public static string CurrentUser` gibi değiştirilebilir static üyeler
- Singleton olarak kaydedilmiş servisin içinde `Dictionary<,>`/`List<>` alanının kilitsiz yazılması; `ConcurrentDictionary` ya da `lock` yok
- `counter++` ya da `_total += x` gibi bileşik işlemin paylaşılan alanda `Interlocked` ya da kilit olmadan yapılması
- `ConcurrentDictionary.GetOrAdd` içindeki fabrika fonksiyonunun yan etkili olması (birden çok kez çalışabilir)
- Static ya da singleton `MemoryCache`/sözlükte boyut sınırı ya da süre (expiration) olmadan veri biriktirilmesi
- Kodun herhangi bir yerinden `SomeStaticClass.Settings.X = ...` ile ayar değiştirilmesi
- `[ThreadStatic]`/`AsyncLocal` ile taşınan, kaynağı ve ömrü belirsiz bağlam verisi
**Komşu başlıklardan ayrım:** 13.3'te global veri; static değiştirilebilir alanlar ve property'ler, singleton nesnelerin değiştirilebilir durumu, static ya da singleton olarak paylaşılan cache/sözlükler ve `AppDomain`/`Environment` üzerinden taşınan süreç geneli durumdur. Değişkenin kapsamının gereksiz genişletilmesi (local → field) 10.4; instance → static'e taşınma ya da singleton/ortak cache üzerinden süreç geneli paylaşım 13.3 birincildir. Tek nesnenin ömrü (bayat değer, dispose) ve istek başına değişen verinin singleton'da tutulması (yanlış ömür) 10.5; paylaşılan durumun eşzamanlı erişimi ve büyümesi 13.3. Cache'in performans gerekçesi ve ölçümü 25.4, arama yapısı seçimi 26.3'tür; cache'in paylaşılan durum olarak doğruluğu (yarış, sınırsız büyüme, invalidation) her zaman 13.3. Değişmez olması gereken eşleme tablosunun (lookup) kuruluşu 18.2'dir; tablo değiştirilebilir ve paylaşılıyorsa 13.3. Test kodunun kendi paylaşılan durumu yüzünden testlerin birbirini etkilemesi 22.4; üretim kodundaki global durumun testleri birbirine bağlaması 13.3.
**Bulgu sayılmaz**
- `static readonly` ile tutulan değişmez değerler, `const`'lar, değişmez lookup tabloları (`FrozenDictionary`, `ImmutableDictionary`)
- Thread-safe olduğu bilinen paylaşımlı nesneler (`HttpClient`, `JsonSerializerOptions` kurulduktan sonra, `ILogger`, `ObjectPool`)
- DI container'ın ömrünü yönettiği, durumsuz (stateless) singleton servisler
- Repo'nun belgelenmiş ve kilitle korunan bilinçli global durumu; eski sürümde aynı biçimde uzun süre çalışmış paylaşılan durum (Soru olarak yazılabilir)
**Önem ipucu:** Kilitsiz paylaşılan yazma (yarış durumu, veri bozulması) ya da kullanıcılar/tenant'lar arası veri sızması Kritik; sınırsız büyüyen cache Önemli; korunmuş ama gereksiz global durum Öneri
