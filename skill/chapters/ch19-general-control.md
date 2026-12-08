# 19 General Control Issues

## 19.1 Boolean Expressions
**Neye bakılır**
- Bileşik bir koşul ilk okumada anlaşılıyor mu? Olumsuzlanmış bileşik ifade (`!(a && !b)`) De Morgan ile açılarak ya da olumlu adlı bir değişkene/metoda alınarak sadeleştirilmeli.
- Karmaşık koşul, ne sorduğunu söyleyen bir ada sahip mi (`isExpired`, `CanRetry()`)? Üç ve üzeri terimli koşul genellikle bir ara değişken ister.
- İfade içinde çift olumsuzluk var mı (`!(x != null)`, olumsuz adlı değişkenin `!` ile kullanılması)? İfade olumlu biçime çevrilebilir mi?
- İşlem önceliği açık mı? `&&` ve `||` karışıyorsa parantez kullanılmış mı? Kısa devre (short-circuit) sırası null kontrolünü doğru koruyor mu?
- Sayısal karşılaştırmalar sayı doğrusundaki sırayla mı yazılmış (`min <= x && x <= max`)?
**C# sinyalleri**
- `!(a && !b) || !(n > 0)` gibi dıştan olumsuzlanmış bileşik ifade; açılmış hali `(!a || b) || n <= 0`
- `if (!(x != null))`, `!isNotEmpty`, `!disabled`
- Parantezsiz `a || b && c`; okuyan önceliği tahmin etmek zorunda
- Null-conditional zinciri bool'a karşılaştırılıyor: `if (order?.Customer?.IsActive == true)` doğru, ama `!= false` ya da `?? true` gibi varsayılanlar null'ı yanlış tarafa düşürebilir; null durumunun hangi dala gittiği bilinçli mi?
- `x?.Items.Count > 0` (null `false` olur) ile `!(x?.Items.Count > 0)` (null `true` olur) farkı gözden kaçmış
- `&` ve `|` yerine `&&`, `||` beklenirken kısa devresiz operatör, sağ tarafın yan etkisi ya da null riski var
**Komşu başlıklardan ayrım:** Koşulun sadeleştirilmesi, adlandırılmış değişkene ya da metoda alınması ve ifade içindeki olumsuzluk 19.1'dir. Bool değişkenin ya da metodun adının olumsuz kurulması (öneri adı değiştirmekse) 11.2; aynı koşulun birden çok yerde tekrarı 7.1; `== true` gibi gereksiz karşılaştırma 15.1; bool mu enum mu seçimi 12.5'tir. Aritmetik, bit işlemi ve `??` önceliği 31.2'dir. Koşul bir iş kuralını dizi indeksi, sayaç ya da uzunluk karşılaştırmasıyla ifade ediyor ve iş kavramı koşulda hiç görünmüyorsa kusurun özü 34.6'dır; 19.1 koşul iş terimleriyle yazılmışken yalnızca karmaşık ya da yanlış kurulmuşsa birincildir.
**Bulgu sayılmaz**
- `is not null`, `is { Count: > 0 }` gibi pattern matching ile yazılmış ve okunur koşullar
- İki terimli, olumlu ve kısa koşul (`if (isEnabled && items.Count > 0)`)
- Guard clause'larda tek `!` (`if (!IsValid(x)) return;`)
**Önem ipucu:** Null'ı yanlış dala düşüren ya da önceliği yanlış kurulmuş ifade Kritik; olumsuzlanmış bileşik ve adsız uzun koşul Önemli; tek çift olumsuzluk Öneri

## 19.2 Compound Statements (Blocks)
**Neye bakılır**
- if, else, for, foreach, while gövdeleri süslü parantezle mi yazılmış? Parantezsiz tek satırlık gövde, sonradan eklenen ikinci satırın koşulun dışında kalmasına yol açar.
- Süslü parantezler çift olarak ve aynı anda yazılmış gibi duruyor mu; blok sınırları girintiyle uyumlu mu?
**C# sinyalleri**
- Parantezsiz `if (x)` altında iki girintili satır: yalnızca ilki koşula bağlı
- Parantezsiz iç içe if ile tek else (dangling else): else hangi if'e ait belirsiz
- Parantezsiz `foreach` gövdesine diff'te yeni satır eklenmesi
**Komşu başlıklardan ayrım:** Süslü parantezsiz gövde ve dangling else her zaman 19.2'dir, 31. bölüm çalışıyor olsa bile. Parantezli yapıda girintinin blok sınırını yanlış göstermesi 31.4'tür.
**Bulgu sayılmaz**
- Aynı satırda tek ifade içeren guard clause (`if (x is null) return;`), projede yaygın stilse
- `.editorconfig` / analyzer kuralının zaten zorladığı ve diff'te ihlal olmayan stil
**Önem ipucu:** Girintiyle yanıltan parantezsiz blok Kritik; parantezsiz tek satır Öneri

## 19.3 Null Statements
**Neye bakılır**
- `while (...) ;` ya da `if (...) ;` gibi yanlışlıkla konmuş noktalı virgül var mı (derleyici CS0642 uyarısı verir)?
- Kasıtlı boş gövde, `{ }` ve açıklayıcı yorumla mı yazılmış?
**C# sinyalleri**
- Koşul ya da döngü başlığının hemen ardından `;`, altındaki blok koşulsuz çalışıyor
**Bulgu sayılmaz**
- Açıklayıcı yorumla yazılmış kasıtlı boş gövde
**Önem ipucu:** Yanlışlıkla konmuş noktalı virgül Kritik; yorumsuz kasıtlı boş gövde Öneri

## 19.4 Taming Dangerously Deep Nesting
**Neye bakılır**
- Bir metotta kontrol yapıları kaç seviye iç içe? Üç seviyeyi aşan iç içelik (if, döngü, try, using, lock, lambda birlikte sayılır) okuyanın aklında tutmasını zorlaştırır; dört ve üzeri bulgudur.
- İç içelik guard clause ile erken çıkışa, `continue` ile döngü başına, iç bloğun ayrı bir metoda çıkarılmasına ya da koşulların birleştirilmesine uygun mu?
- Derin iç içe if zinciri aslında bir durum tablosu ya da switch mi (bölüm 18)?
**C# sinyalleri**
- `foreach { if { if { try { if { ... } } } } }` gibi 4+ seviye
- `if (a != null) { if (a.B != null) { if (a.B.IsValid) { ... } } }`; ters koşullu guard clause ya da pattern matching (`if (a is not { B.IsValid: true }) return;`) ile düzleşir
- Döngü içinde `if (ok) { ...uzun blok... }`; `if (!ok) continue;` ile tek seviye azalır
- `using` ve `lock` blokları; `using var` bildirimiyle bir seviye kazanılabilir
- Lambda içinde lambda içinde döngü
**Bulgu sayılmaz**
- Düz guard clause dizisi (her biri tek seviye, birbirinin içinde değil)
- Namespace/sınıf/metot seviyeleri (iç içelik metot gövdesinden sayılır)
- Üç seviyeye kadar, kısa ve okunur iç içelik
- Pattern matching ya da switch expression kollarının girintisi
**Önem ipucu:** 4 ve üzeri seviye Önemli; içindeki mantık hatayı gizliyorsa Kritik; 3 seviyede düzleştirme önerisi Öneri

## 19.5 A Programming Foundation: Structured Programming
**Neye bakılır**
- Her blok tek girişli, okunur bir akışa sahip mi: sıra, seçim, tekrar? Akış bu üç yapının dışına (bayraklarla atlama, exception ile dallanma) çıkıyorsa gerekçesi var mı?
- Kontrol akışını taşıyan bayrak değişkenler (`bool done`, `bool skip`) kodun yapısının yerine mi geçiyor?
**C# sinyalleri**
- Birden çok yerde set edilip uzakta okunan `bool shouldStop`, `bool handled` gibi akış bayrakları
**Komşu başlıklardan ayrım:** 19.5 döngü dışındaki akışı taşıyan bayraklar içindir; döngü çıkış bayrağı 16.2, exception ile akış kontrolü 8.4, `goto` 17.3'tür.
**Bulgu sayılmaz**
- Döngü çıkışını yöneten bayraklar (16.2'nin konusu)
- Erken return ve guard clause (bkz. 17.1)
**Önem ipucu:** Akışı gizleyen bayraklar Önemli; diğerleri Öneri

## 19.6 Control Structures and Complexity
**Neye bakılır**
- Diff'teki metodun karar noktası sayısı (if, else if, case, döngü, `&&`, `||`, `?:`, `??`, `catch`) kabaca kaç? Onu aşan metot bölünmeye adaydır.
- Diff, zaten karmaşık bir metoda yeni bir dal ekleyerek onu daha da büyütüyor mu? Yeni koşul ayrı bir metotta ya da strateji/tablo ile ele alınabilir mi?
- Metot, okuyanın aynı anda aklında tutması gereken durum sayısını artırıyor mu (çok sayıda bayrak, değişken ve dal birlikte)?
**C# sinyalleri**
- 10'dan fazla karar noktası olan metot; diff'te buna ek bir `else if` ya da yeni bir case
- Aynı metotta iç içe switch'ler, döngüler ve try/catch'lerin birlikte bulunması
- Bir metodun hem doğrulama, hem dönüşüm, hem I/O, hem log için dallanması
**Komşu başlıklardan ayrım:** Sorun satır sayısıysa 7.4; sorun karar noktası ve dal sayısıysa 19.6 (metot uzun olsa da). Sorun derinlikse 19.4. Öneri karar noktalarını azaltmak (tablo, strateji, dalları ayrı metoda alma) ise birincil başlık 19.6'dır.
**Bulgu sayılmaz**
- Karar noktası sayısı yüksek ama düz bir switch expression ya da eşleme tablosu (her kol bağımsız ve tek satır)
- Diff'in dokunmadığı karmaşık eski metot (Kapsam dışı gözlem olarak tek satır geçilebilir)
- Üretilmiş kod (source generator, EF migration)
**Önem ipucu:** Karmaşık metoda yeni dal eklemek Önemli; ölçüye yakın ama okunur metot Öneri
