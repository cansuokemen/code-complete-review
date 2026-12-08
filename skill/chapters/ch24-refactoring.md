# 24 Refactoring

Bu bölüm diff'in kendisi bir refactoring içerdiğinde (kod taşındı, ayıklandı, yeniden adlandırıldı, davranış değişmemesi amaçlandı) ya da PR "refactor" dediğinde birincildir. Yeni yazılan koddaki bir tasarım sorunu, refactoring önerisiyle çözülecek olsa bile kendi bölümüne (5, 6, 7, 10, 13, 15, 19...) yazılır. İstisna spekülatif genelliktir: bugün kullanılmayan parametre, tip, arayüz ya da genişleme noktasının "ileride lazım olur" gerekçesiyle eklenmesi yeni kodda da 24.2'dir.

## 24.1 Kinds of Software Evolution
Review dışı: yazılımın değişirken iyileşmesi ya da bozulması genel bir ilkedir; değişikliğin yapıyı bozan bir yama gibi eklenmesi diff'te 24.2 (kokular), 24.5 ya da 34. bölüm üzerinden incelenir.

## 24.2 Introduction to Refactoring
**Neye bakılır**
- Diff'in dokunduğu kodda, değişikliği zorlaştıran ve adı konmuş bir refactoring ile giderilebilecek bir koku (code smell) var mı? Değişiklik bu kokuyu büyütmüş mü?
- Koku tek bir routine'e ya da sınıfa indirgenemiyor, diff'in geneline mi yayılmış (ör. tek bir davranış değişikliği için diff'in birçok dosyada aynı biçimde paralel düzenleme yapmak zorunda kalması)?
- Diff'te uygulanmış bir refactoring varsa, giderdiği gerçek bir koku var mı? Yoksa kodu daha iyi hale getirmeyen, yalnızca biçim değiştiren bir yeniden düzenleme mi?
**C# sinyalleri**
- Tek bir yeni durum için diff'in birçok sınıfta aynı kalıpta ekleme yapması (her katmanda aynı alanın, aynı eşlemenin, aynı kontrolün ayrı ayrı eklenmesi)
- Bir sınıf hiyerarşisine alt sınıf eklemenin, paralel ikinci bir hiyerarşiye de alt sınıf eklemeyi zorunlu kılması
- PR "refactor" diyor ama değişen kod öncekinden daha okunur, daha az tekrarlı ya da daha az bağımlı değil
**Komşu başlıklardan ayrım:** Kokunun kendi başlığı varsa birincil başlık odur: tekrar eden kod 7.1, birden çok sorumluluk 7.2, uzun routine 7.4, uzun parametre listesi 7.5, birlikte gezen veri grubu 13.1, kavram için tip eksikliği 6.1, büyük ya da gereksiz sınıf 6.4, sınıf interface'i 6.2, değişmesi muhtemel kararın dağılması (paralel değişikliğin nedeni tek bir yere gizlenebilecek bir karar ise dahil) ve başka sınıfın verisiyle çalışan kod 5.3, katman yönü ve döngüsel bağımlılık 5.2, global veri 13.3, uzun koşul zinciri 15/18, iç içe yapı 19.4, kodu açıklamak zorunda kalan yorum 32.2. 24.2 yalnızca koku bunların hiçbirine tek başına bağlanamıyorsa, kokuyu diff'teki refactoring getirmişse ya da refactoring'in hedeflediği koku değerlendiriliyorsa ya da uygulanan refactoring'in gerekçesi sorgulanıyorsa birincildir. Spekülatif genellik (bugün kullanılmayan parametre, tip, arayüz ya da genişleme noktasının "ileride lazım olur" gerekçesiyle eklenmesi) 24.2'dir; unutulmuş tek bir kullanılmayan parametre 7.5, yalnızca yönlendiren gereksiz sınıf 6.4. Yeniden yazma ya da ayıklama sonrası geride kalan ve artık kullanılmayan kod (çağıranı kalmamış eski metot, kullanılmayan yerel değişken ya da hesap, ulaşılamayan dal) ölü koddur ve 24.2'dir; iki kopya da kullanılıyorsa tekrar eden koddur, 7.1. Uygulanan refactoring tekniğinin yarım ya da yanlış kalması 24.3; "davranış değişmiyor" denen değişiklikte davranışın değişmesi 24.4'tür.
**Bulgu sayılmaz**
- Diff'in dokunmadığı koddaki kokular ("Kapsam dışı gözlem" olarak tek satır geçilebilir)
- Yalnızca daha "şık" bulunan başka bir refactoring önerisi; mevcut biçim doğru ve kod tabanıyla tutarlıysa
- Kod tabanının yerleşik deseninin doğal sonucu olan paralel ekleme (ör. her modülde aynı kayıt satırı), desen belgelenmişse
**Önem ipucu:** Diff'in büyüttüğü ve sonraki değişiklikleri birçok yere dağıtacak yayılmış koku Önemli; gerekçesi zayıf refactoring ya da refactoring önerisi Öneri

## 24.3 Specific Refactorings
**Neye bakılır**
- Diff'te uygulanmış belirli bir refactoring (yeniden adlandırma, metot ayıklama, taşıma, parametre ekleme/çıkarma, sınıf bölme, koşulu polimorfizme çevirme) tamamlanmış mı? Yeniden adlandırmada eski adı kullanan çağıranlar, yorumlar, log mesajları, config anahtarları kalmış mı; ayıklanan kodun kopyası eski yerde de duruyor mu; taşınan alan/metot eski sınıfta da kullanılmaya devam ediyor mu?
- Taşınan ya da ayıklanan kod, eski yerindeki bağlamın sağladığı bir yapıyı (try/catch, transaction, lock, `using`) teknik olarak yanında götürmeyi unutmuş mu?
- Seçilen refactoring sorunu çözüyor mu, yoksa başka yere mi taşıyor (ör. uzun metodu parçalarken parçalar paylaşılan alanlarla konuşmaya başlamış, yeni ara katman yalnızca çağrıyı iletiyor)?
**C# sinyalleri**
- Yeni ad kullanılmaya başlanmış ama eski metot `[Obsolete]` olmadan ya da yalnızca yeniyi çağıran bir sarmalayıcı olarak gerekçesiz kalmış
- Metot ayıklanmış, aynı blok başka bir dalda ya da dosyada hâlâ kopya duruyor
- Metot ayıklanırken `catch`'in, `finally`'nin ya da `using` kapsamının yeni metoda taşınmaması
- Yeniden adlandırmada bazı çağıranların, yorumların, log mesajlarının ya da config/serileştirme adlarının eski adla kalması
**Komşu başlıklardan ayrım:** 24.3 yalnızca uygulanan belirli bir refactoring tekniğinin yarım ya da teknik olarak yanlış kalması içindir (eksik yeniden adlandırma, eski yerde hâlâ çalışan kopya, taşınırken unutulan `using`/`try`). Geride kalan şey artık kullanılmıyorsa (çağrılmayan eski metot, kullanılmayan değişken) ölü koddur, 24.2. Değişiklik "davranış değişmiyor" (refactor, sadeleştirme, temizlik) diye sunulduğu halde dışarıdan görünen davranış değişmişse (dönüş değeri, exception, sıra, null/boş sonuç, yürütme zamanı, serileştirilmiş ad) birincil 24.4'tür: kusurun kaynağı davranış korumasının sağlanmamasıdır, hangi teknikle yapıldığı değil. Kokunun kendisi, refactoring'in getirdiği ya da hedeflediği koku ve refactoring'in gerekçesi 24.2'dir. Refactoring sonucu ortaya çıkan yeni yapının kendi sorunu (yeni sınıfın sorumluluğu, yeni routine'in adı) kendi başlığına (6.x, 7.x) yazılır.
**Bulgu sayılmaz**
- Geriye uyumluluk için bilinçli bırakılmış, `[Obsolete]` ve açıklamayla işaretli eski API
- IDE'nin otomatik yeniden adlandırma aracıyla yapıldığı açık ve derleyicinin doğruladığı mekanik değişiklik (reflection/serileştirme/config adları hariç)
**Önem ipucu:** Yarım kalan yeniden adlandırma/taşımanın çalışma zamanı hatası üretmesi (reflection, config, serileştirme) Kritik; kopya kalan kod ya da gerekçesiz bırakılmış eski çağrı yolu Önemli

## 24.4 Refactoring Safely
**Neye bakılır**
- "Davranış değişmiyor" diye sunulan değişiklik (refactor, sadeleştirme, temizlik, taşıma) dışarıdan görünen davranışı gerçekten koruyor mu? Dönüş değeri, fırlatılan ya da yutulan exception, sıralama, tekrar, null/boş sonuç davranışı, yürütme zamanı, public imza ya da serileştirilmiş alan adı değişmiş mi?
- Refactoring ile davranış değişikliği aynı commit'te, hatta aynı hunk'ta mı? Karışıklık, review'da davranış değişikliğinin gözden kaçmasına ve sorun çıktığında geri almanın zorlaşmasına yol açar.
- Refactoring yapılan kod test ile korunuyor mu? Değişiklikten önce o davranışı sınayan bir test yoksa, refactoring'in davranışı koruduğu neye dayanarak söyleniyor? (Diff hiç test dosyası içermiyorsa bu soru sorulmaz: mevcut testler diff'te görünmez.)
- Refactoring küçük, tek tek doğrulanabilir adımlarla mı yapılmış, yoksa refactoring adı altında tek seferde yeniden yazma mı? Eski kodun nerede bittiği ve yeninin onun hangi davranışını devraldığı izlenebiliyor mu; eski koddaki özel durumlar (kenar durumu dalları, geriye uyumluluk kontrolleri, eski sürüm agent'lar için yollar) yeni kodda da karşılanmış mı?
- Büyük çaplı yeniden adlandırma/taşıma (çok dosyalı diff) ile anlamlı değişiklik birbirinden ayrılabiliyor mu?
**C# sinyalleri**
- Tek commit'te bir sınıfın taşınması/yeniden adlandırılması ile içindeki bir koşulun değişmesi; diff'te dosya "silindi + eklendi" görünüyor ve gerçek değişiklik satırları ayırt edilemiyor
- Dosyanın büyük kısmı silinip yeniden yazılmış, PR açıklaması "refactor" diyor; eski dallardan bazılarının karşılığı yeni kodda yok
- Diff test dosyası içeriyor ama refactoring yapılan routine'in davranışını sınayan test yok; PR'da da başka doğrulama yolu (lab, manuel senaryo) anlatılmamış
- Refactoring commit'iyle birlikte var olan testlerin beklenen değerlerinin de değiştirilmesi (davranış korunuyorsa test değişmemeliydi)
- `foreach`'in LINQ'e çevrilmesiyle yürütme zamanının değişmesi (ertelenmiş sorgu iki kez çalışıyor, ya da veritabanı sorgusu belleğe alınıyor)
- `First()` ↔ `FirstOrDefault()`, `==` ↔ `Equals` ↔ `string.Equals(..., OrdinalIgnoreCase)`, `List` ↔ `HashSet` (sıra ve tekrar davranışı) dönüşümlerinin "sadeleştirme" diye yapılması
- Ayıklanan metodun içine giren yeni `try` ile önceden yukarı fırlayan exception'ın artık yutulması
- Sınıf ya da property adı değişmiş; JSON/XML serileştirme, config anahtarı, metrik adı ya da reflection ile eşlenen ad da istemeden değişmiş
**Komşu başlıklardan ayrım:** "Davranış değişmiyor" denen değişiklikte davranışın değişmesi, refactoring ile özelliğin (davranış değişikliğinin) aynı commit/hunk'a karışması, refactoring'in testsiz yapılması ve refactoring adı altında yeniden yazma 24.4'tür; hangi refactoring tekniğiyle yapıldığından bağımsız olarak kusurun kaynağı davranış korumasıdır. 24.3 yalnızca tekniğin kendisinin yarım ya da yanlış uygulanması (eksik yeniden adlandırma, eski yerde hâlâ çalışan kopya) içindir; geride kalan kullanılmayan kod 24.2'dir. Refactoring'in getirdiği ya da hedeflediği koku (ör. spekülatif genellik) 24.2'dir. Davranışı korumayı amaçlayan bir değişikliğin testsiz yapılması 24.4; yeni ya da değişen davranışın testsiz olması 22.2. Yalnızca biçimlendirme ya da `using` düzenlemesinin asıl değişikliği gizlemesi 31.1'dir. Commit yapısını değerlendirmek için commit listesi görülemiyorsa (yalnızca birleşik diff varsa) karışmayı hunk düzeyinde değerlendir ya da Soru yaz.
**Bulgu sayılmaz**
- Davranış değişikliğinin küçük ve doğrudan gerektirdiği, birkaç satırlık hazırlık refactoring'i (ör. değişikliği yapabilmek için bir metodu ayıklamak), aynı commit'te olsa da diff'te okunabiliyorsa
- IDE'nin otomatik yeniden adlandırma/taşıma araçlarıyla yapıldığı açık, mekanik ve derleyicinin doğruladığı değişiklikler (yalnızca reflection/serileştirme/config adlarına dikkat)
- Ayrı commit'lere bölünmüş ve commit mesajı hangisinin refactoring olduğunu söyleyen PR
- Yeniden yazmanın açıkça kararlaştırıldığı ve PR'da öyle adlandırıldığı durum; eski davranışın karşılanması yine sorulur ama "refactoring değil" diye ayrıca bulgu yazılmaz
- PR açıklamasında bilinçli olarak belirtilmiş ve testle desteklenmiş davranış değişikliği
- Davranışı gerçekten değiştirmeyen sadeleştirmeler (ör. sonucu aynı olan `?.`/pattern matching dönüşümü), kod tabanının sözleşmesiyle tutarlıysa
**Önem ipucu:** "Davranış değişmiyor" denen değişiklikte kaybolan davranış (hata yutulması, veri/uyumluluk kaybı, serileştirilmiş adın değişmesi) Kritik; testsiz ve davranış değişikliğiyle karışmış refactoring ya da izlenemeyen yeniden yazmada kaybolan eski dal Önemli; yalnızca commit ayrımı önerisi Öneri

## 24.5 Refactoring Strategies
**Neye bakılır**
- Refactoring, PR'ın asıl değiştirdiği kodla mı sınırlı, yoksa ilgisiz dosyalara da mı yayılmış? İlgisiz alandaki refactoring hem review'u zorlaştırır hem de PR'ın riskini gerekçesiz artırır.
- Diff, değişikliğin dokunduğu karmaşık kodu bıraktığından daha iyi mi bırakıyor, yoksa yeni özel durumu var olan karışıklığın üstüne mi ekliyor?
- Temiz yeni kod ile eski, dağınık kod arasında bir sınır (adapter, sarmalayıcı, tek giriş noktası) kurulmuş mu, yoksa yeni kod eski karışıklığın içine dağılmış mı?
**C# sinyalleri**
- Hata düzeltme PR'ında, düzeltmeyle ilgisiz birkaç sınıfta yeniden adlandırma ve kod taşıma
- Eski, uzun bir metoda yeni bir `if (special case)` dalı eklenmiş; aynı metodun bu özel durum için zaten benzer dalları var
- Yeni modülün eski (legacy) koda doğrudan, birçok noktadan bağlanması; arada tek bir arayüz yok
**Komşu başlıklardan ayrım:** Refactoring'in kapsamı ve hedef seçimi 24.5; seçilen refactoring'in güvenle yapılıp yapılmadığı 24.4. Özel durum dalının kendisinin karmaşıklığı (iç içe koşul, uzun zincir) 15/19. bölümün konusudur; 24.5 yalnızca öneri "bu değişiklik vesilesiyle o bölgeyi düzenle ya da sınır kur" ise birincildir.
**Bulgu sayılmaz**
- Takımın açıkça istediği ya da PR açıklamasında gerekçesi yazılmış kapsamlı temizlik
- Değişikliğin yapılabilmesi için zorunlu olan komşu düzenlemeler
- Legacy koda bilinçli olarak dokunulmaması (eski sürümle eşdeğerlik, kritik sunucu kısıtı gibi belgelenmiş nedenlerle)
**Önem ipucu:** Öneri; ilgisiz refactoring hata düzeltmesinin riskini büyütüyorsa Soru
