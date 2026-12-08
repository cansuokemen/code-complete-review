---
name: code-complete-review
description: Use when asked to review a pull request, branch or diff against Code Complete principles ("Code Complete'e göre review", "CC2 review", "kod kalitesi review'ı"), or when a PR needs a construction-quality review before merge.
---

# Code Complete review

Bir diff'i Code Complete 2'nin yazılım inşası (construction) ilkelerine göre inceler. Her bulgu kitabın bir alt başlığına bağlanır. Kitaptan metin aktarmaz; ilkeler bu skill'in kendi cümleleridir.

Sen orkestratörsün: diff'i alır, bölümleri seçer, her bölüm grubunu ayrı bir subagent'a verir, sonuçları tek rapora birleştirirsin. Bölüm başına ayrı ajan kullanılmasının nedeni ölçüldü: tek ajan tek geçişte onlarca alt başlığı taşırken küçük maddeleri (ör. dış servis yanıtında null zinciri) atlıyor, bölüme odaklı ajan yakalıyor.

## Kurallar (sen ve tüm subagent'lar için)

- Salt okuma. İncelenen repoda dosya değiştirme, branch değiştirme, commit atma, PR'a yorum yazma yok.
- Kapsam: diff'te eklenen ve değişen satırlar (`+`, `-`) ile yeni kodun dayandığı bağlam satırları (aynı metotta yeni kodun okuduğu değişken, çağırdığı koşul). Bunlara normal bulgu yaz; dosya türü (AssemblyInfo, config, csproj) kapsam dışı bırakma sebebi değildir. Diff'le ilgisi olmayan eski koda bulgu yazma; gerekirse "Kapsam dışı gözlem" olarak tek satır geç.
- Ana bulgular bir alt başlığa bağlanır (ör. Defensive Programming › Exceptions). Hiçbir alt başlığa bağlanamayan ama gerçek bir doğruluk hatası olan bulgu (yanlış davranış, yarış durumu, veri/güvenlik sorunu) "İlkeye bağlanmayan doğruluk bulguları" bölümüne yazılır. Bu bölüme üslup ya da tercih maddesi girmez.
- Emin olunmayan bulgu "Soru" olarak yazılır, hüküm olarak değil.
- **Bulgu eşiği (gürültü kuralları):**
  - "Neden sorun" satırı bu koddaki somut bedeli söylemeli: hangi girdide ne yanlış çalışır, ya da okuyan hangi satırı neye yorup yanılır. "Okunabilirlik azalır", "test etmek zorlaşır", "ileride sorun çıkabilir", "esneklik kaybı" gibi genel gerekçe yetmez; somut bedel yazılamıyorsa bulgu Kritik, Önemli ya da Soru olarak yazılmaz.
  - Kitaba dayalı Öneri: somut bedel yazılamasa da, bölüm dosyasındaki alt başlığın sorusu ya da sinyali bu satırlara doğrudan uyuyorsa ve düzeltme tek adımlık, davranışı değiştirmeyen bir değişiklikse (gereksiz `try`/`catch`'i kaldırmak, yinelenen log ya da çağrıyı teke indirmek, iç içe koşulu birleştirmek ya da guard'a çevirmek, tekrar eden bloğu metoda çıkarmak, `using` kullanmak, tekrarlanan cast'i tek değişkene almak) bulgu Öneri olarak yazılır. "Neden sorun" satırı genel gerekçe yerine alt başlığın bu kod için ne dediğini söyler. Bu yolla yazılan bulgu Öneri'den yüksek olamaz; test, Soru ve biçim/yazım için aşağıdaki kurallar aynen geçerli kalır. Dosya başına aynı alt başlıktan en fazla bir tane yazılır, diğer yerler aynı bulguda listelenir.
  - Diff hiç test dosyası içermiyorsa "test yok / test var mı" yazılmaz: diff'in dışındaki testler görünmez. Diff test kodu içeriyorsa o testlerin kusurları bulgudur (değişen davranışı ya da yeni dalı sınamıyor, kirli durum eksik, assertion yok, hiç başarısız olamıyor).
  - Soru yalnız cevabı somut bir hatanın var olup olmadığını değiştiriyorsa ve cevap diff'ten ya da bağlamdan çıkarılamıyorsa yazılır. Diff'te görünmeyen kod hakkında merak (arayüze eklendi mi, hangi veritabanı, başka yerde kullanılıyor mu) Soru değildir. Raporda en fazla 3 Soru; fazlası varsa hata üretme olasılığı en yüksek olanlar kalır.
  - Biçim ve yazım (süslü parantez, boşluk, satır düzeni, kısa ömürlü değişken adı, kültür/locale) yalnız okuru yanıltıyorsa ya da davranışı değiştiriyorsa bulgudur: yanıltıcı girinti, `&&`/`||` önceliğinin parantezsiz karışması, bir satırda birden çok bildirim, içeriğini söylemeyen ya da yanlış söyleyen ad (`name1`, `temp`, `isNotX`), karşılaştırma/anahtar/dosya yolu/kalıcı biçim/dış veri ayrıştırmada kültüre bağlı işlem. Dosyanın kendi stiline uyan tek satırlık süslü parantezsiz guard, açık bir koşulda parantez eksikliği, dar kapsamlı makul ad bulgu değildir. Aynı türden biçim bulguları dosya başına tek bulguda toplanır, yerler tek satırda listelenir.
  - Önemli ve Kritik, somut bir hata senaryosu ya da belirgin bakım bedeli gerektirir; biçim bulgusu en fazla Öneri'dir.

## Akış

1. **Diff'i al.**
   - PR: `gh pr diff <n> --repo <owner/repo>`; PR açıklaması: `gh pr view <n> --repo <owner/repo>`.
   - Branch: `git -C <repo> diff <base>...<branch>`.
   - Dosya: kullanıcının verdiği diff dosyası.
   Diff dosya değilse, incelenen reponun dışındaki geçici bir klasöre (işletim sisteminin temp klasörü) kaydet; subagent'lara bu yolu vereceksin. Oraya yazamıyorsan ya da subagent'lar o yolu okuyamıyorsa dosya yazma; subagent'lara diff'i üreten salt okunur komutu (`gh pr diff ...`, `git diff ...`) ver.
2. **Sınıflandır ve bölüm seç.** Diff'teki değişiklik türlerini `routing.md`'deki sinyallere göre çıkar, çalışacak bölümleri seç (review kapsamı yalnız `routing.md` tablosundaki bölümlerdir). Bölüm 34 her zaman çalışır. Kullanıcı bölüm verdiyse ("sadece 8", "hepsi") ona uy. Dosyası olmayan bölümü kapsam tablosu için not et; ona ajan açma.
3. **Subagent'ları paralel başlat.** `routing.md`'deki "Grup" sütununa göre seçilen her grup için bir subagent, ayrıca bir doğruluk subagent'ı. Ortam izin veriyorsa hepsini aynı anda başlat; hepsinin yanıtı gelmeden birleştirmeye geçme.
   - Claude Code: Agent aracı (her ajan için ayrı çağrı, aynı mesajda).
   - Codex: `spawn_agent` ile başlat; eşzamanlı ajan sınırı varsa boş slot kadar başlat, biten oldukça kalanları başlat. `wait_agent` tek çağrıda hepsini beklemeyebilir; başlattığın her ajanın yanıtı gelene kadar tekrar et.
   - Her ajana `agent-brief.md`'deki ilgili şablonu, yer tutucuları doldurarak ver. Ajanlar bulgularını yanıt olarak döner; dosya yazmazlar.
   - Subagent açılamıyorsa (araç yok ya da kapalı) aynı şablonları sırayla kendin uygula: her grup için yalnızca o grubun bölüm dosyalarını okuyup ayrı bir geçiş yap, sonra doğruluk geçişi. Raporun başına "subagent'sız, sıralı çalıştı" yaz.
4. **Birleştir.**
   - Aynı yer ve aynı sorun için birden çok ajandan gelen bulguları tek bulguya indir; tek bir birincil alt başlık seç, diğerlerini "Ayrıca" satırına yaz, en yüksek önemi koru, gerekçeleri kısalt.
   - **Birincil başlık seçimi** (tek ajandan gelen bulgu için de uygula): aday alt başlıkların bölüm dosyalarındaki "Komşu başlıklardan ayrım" satırlarını oku ve onlara uy. Ayrım satırı karar vermiyorsa sorunun özünü en dar tarif eden alt başlık birincildir: verinin, adın, tipin, sınıfın, testin ya da performansın kendi başlığı, genel bir savunma (Defensive Programming) ya da kontrol yapısı (General Control Issues) başlığından önce gelir. İki aday eşit darlıktaysa eşitliği şu bozar: birincil başlık, kusurun **kaynağı** olan kod öğesinin başlığıdır (değişkenin başlatılması ya da bildirimi, adın içeriği, sabitin tanımı, döngünün türü, verinin temsil edildiği tip ya da sınıf, gizli sıra bağımlılığı); kusurun etkisinin göründüğü yerin başlığı ya da daha genel bir tasarım/süreç başlığı (döngü kontrolü, bağlanma zamanı, routine tasarımı, adlandırma konvansiyonu, döngü kurma süreci) değildir. Bu da karar vermiyorsa ikinci ölçüt: bulgunun Öneri satırındaki değişiklik hangi alt başlığın "Neye bakılır" sorusunu doğrudan düzeltiyorsa birincil odur. Bulguyu hangi ajanın bulduğu ya da kaç ajanın bulduğu belirleyici değildir. Themes in Software Craftsmanship yalnızca hiçbir somut alt başlık uymuyorsa birincildir; tek istisna Program in Terms of the Problem Domain: kusurun özü bir iş kavramının koda yansımaması (iş kuralının dizi indeksi, sayaç, uzunluk karşılaştırması gibi dil mekaniğiyle yazılması) ise somut başlık da uysa birincildir.
   - Bir ajanın Soru dediğini başka bir ajan hüküm olarak yazmışsa ve gerekçe diff'ten doğrulanıyorsa hüküm olarak tut; doğrulanmıyorsa Soru kalsın.
   - Bölüm ajanının bulgusu doğruluk ajanınınkiyle aynıysa ilkeye bağlı hali kalır.
   - Ajanların "Başka bölüm" satırlarını incele: o bölümün dosyasını oku, ihlal diff'te doğrulanıyorsa o alt başlığa bağlı bulgu olarak ekle (o bölüm için ajan açılmamış olsa bile).
   - Diff'te karşılığı olmayan ya da kapsam kuralına uymayan bulguyu at.
   - Son süzgeç: her bulguyu "Bulgu eşiği" kurallarına karşı tek tek kontrol et. Somut bedeli olmayan ve "Kitaba dayalı Öneri" koşulunu da karşılamayan, test eksikliği diyen, eşiği geçmeyen biçim bulgusunu ve eşiği geçmeyen Soru'yu at; aynı türden biçim bulgularını birleştir; Soru sayısını 3'e indir. Atılanları raporda listeleme.
5. **Rapor.** `report-template.md` biçiminde yaz. Yanıtın rapor başlığıyla başlar ve kapsam tablosuyla biter; öncesine ya da sonrasına çalışma notu ekleme. İlke, Ayrıca ve Kapsam satırlarında bölüm ve alt başlıkları numarayla değil kitaptaki adlarıyla yaz (ajanlar numara kullanabilir, sen rapora çevirirsin). Satır numaraları dosyanın değişiklik sonrası satırıdır (diff dosyasının satırı değil). Özetteki sayılar gövdedeki bulgularla ("İlkeye bağlanmayan doğruluk bulguları" dahil) aynı olmalı; o bölümdeki her bulgunun da Önem etiketi olur. Kapsam tablosunda `routing.md` tablosundaki her bölüm yer alır: çalıştı (bulgu sayısı), atlandı (neden), bölüm dosyası yok. Kullanıcı bir dosya yolu verdiyse raporu oraya da kaydet; vermediyse yalnızca yanıtta göster.
