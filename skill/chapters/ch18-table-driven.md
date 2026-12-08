# 18 Table-Driven Methods

## 18.1 General Considerations in Using Table-Driven Methods
**Neye bakılır**
- Uzun bir `if/else if` ya da switch zinciri aslında bir değerden başka bir değere eşleme mi yapıyor? Öyleyse veri (tablo) ile ifade edilmesi kodu kısaltır ve yeni durumu eklemeyi kod değişikliği olmaktan çıkarır.
- Tablo kullanılıyorsa iki soru yanıtlanmış mı: tabloya nasıl erişiliyor (anahtarla doğrudan, ara indeksle, aralıkla) ve tabloda ne saklanıyor (değer mi, davranış/delegate mi)?
- Tabloda olmayan anahtar için davranış belli mi?
**C# sinyalleri**
- Beş ve üzeri kollu `if (code == "A") x = 1; else if (code == "B") x = 2; ...` zinciri
- Her kolu yalnızca bir sabit döndüren switch; `Dictionary`, statik dizi ya da switch expression yeterli
- Aynı eşlemenin iki ayrı metotta (ör. ileri ve geri çeviri) elle tekrarlanması
**Bulgu sayılmaz**
- Her kolu farklı ve kayda değer bir iş yapan switch (eşleme değil, dağıtım)
- Üç dört kollu kısa switch expression; tabloya çevirmek okunurluk kazandırmaz
**Önem ipucu:** Çoğaltılmış eşleme ve uzun sabit-döndüren zincir Önemli; kısa zincir için tablo önerisi Öneri

## 18.2 Direct Access Tables
**Neye bakılır**
- Anahtarın kendisi tabloya doğrudan erişim için kullanılabiliyorsa (enum değeri, küçük tam sayı aralığı, sabit string kümesi) tablo öyle mi kurulmuş?
- Tabloda bulunmayan anahtar sessizce varsayılan değere mi düşüyor, yoksa hata mı veriyor? Bu tercih bilinçli mi?
- Tablo bir kez oluşturulup paylaşılıyor mu, değiştirilemez mi?
**C# sinyalleri**
- Her çağrıda yeniden oluşturulan `new Dictionary<...> { ... }`; `static readonly` ya da `FrozenDictionary` olmalı
- Tabloda olmayan anahtarın `GetValueOrDefault` ile sessizce varsayılana düşürülüp hatanın gizlenmesi (anahtar dış girdiden geliyorsa ve `dict[key]` ile `KeyNotFoundException` riski varsa 8.1)
- Enum değerini dizi indeksi olarak kullanan tabloda enum'a yeni üye eklenince dizinin güncellenmemesi
**Komşu başlıklardan ayrım:** Tablonun kuruluşu, eksik anahtar davranışı ve değişmezliği 18.2'dir. Tablo `public static` ve değiştirilebilir olup eşzamanlı yazılıyorsa paylaşılan durum olarak 13.3'tür.
**Bulgu sayılmaz**
- Tabloda olmayan anahtar için açık ve belgelenmiş bir varsayılan (`TryGetValue` + anlamlı fallback)
- `StringComparer.OrdinalIgnoreCase` ile bilerek kurulmuş tablo
**Önem ipucu:** Hatayı gizleyen sessiz varsayılan Önemli (yanlış veri üretiyorsa Kritik); her çağrıda yeniden oluşturma Öneri (sıcak yoldaysa Önemli)

## 18.3 Indexed Access Tables
**Neye bakılır**
- Anahtar doğrudan kullanılamıyorsa (geniş ve seyrek aralık, uzun string) önce küçük bir indekse, sonra asıl veriye giden iki aşamalı yapı tutarlı mı? İki tablonun birbirinden kopma riski var mı?
- İndeks tablosu ile veri tablosu aynı yerde ve birlikte güncelleniyor mu?
**C# sinyalleri**
- Bir `Dictionary<string, int>` ile indeks bulunup ayrı bir listeden kayıt okunması, iki yapı ayrı yerlerde dolduruluyor
- İndeks tablosundaki değerin veri listesinin sınırları dışına düşebilmesi
**Bulgu sayılmaz**
- Tek bir `Dictionary<TKey, TRecord>` ile çözülmüş eşleme (indeks katmanına gerek yok)
**Önem ipucu:** Kopabilen iki tablo Önemli; tek sözlüğe indirgenebilecek yapı Öneri

## 18.4 Stair-Step Access Tables
**Neye bakılır**
- Değeri aralıklara göre sınıflayan kod (eşikler, seviye, kademe, boyut sınıfı) üst sınırları sıralı bir tabloyla mı ifade ediliyor, yoksa uzun bir karşılaştırma zinciri mi?
- Aralık sınırlarında değer hangi kademeye düşüyor; `<` ve `<=` tutarlı mı? En üst aralığın üzerindeki değer ne oluyor?
- Kademe sayısı büyükse arama ikili arama ile mi yapılıyor?
**C# sinyalleri**
- `if (x < 10) ... else if (x < 50) ... else if (x <= 100) ...` gibi sınır işaretleri karışık zincir
- Relational pattern ile switch expression (`< 10 => ..., >= 10 and < 50 => ...`) içinde aralık boşluğu ya da çakışması
**Komşu başlıklardan ayrım:** Eşiklerin koda mı config'e mi ait olduğu (bağlanma zamanı) 10.6'dır; 18.4 kademe yapısının doğruluğuna ve okunurluğuna bakar.
**Bulgu sayılmaz**
- Relational pattern ile yazılmış, boşluksuz ve çakışmasız kısa switch expression; zaten tablo kadar okunur
- İki üç eşikli, değişmesi beklenmeyen sınıflama
**Önem ipucu:** Sınırdaki değerin yanlış kademeye düşmesi ya da aralık boşluğu Kritik; zincir yerine tablo önerisi Öneri

## 18.5 Other Examples of Table Lookups
**Neye bakılır**
- Davranış seçen kod (mesaj tipine göre handler, komut adına göre işlem) bir delegate ya da strateji tablosuyla daha açık ifade edilebilir mi?
- Tablo, DI kaydı ya da reflection ile dolduruluyorsa eksik kayıt nasıl fark ediliyor (açılışta doğrulama mı, çalışma anında hata mı)?
**C# sinyalleri**
- Mesaj tipine göre büyüyen switch yerine `Dictionary<Type, Func<...>>` ya da `IEnumerable<IHandler>` ile seçim fırsatı
- Reflection ile taranıp doldurulan tabloda eksik eşlemenin ancak ilgili mesaj geldiğinde fark edilmesi
- Kodda hem tablo hem de aynı değerler için ayrı bir switch bulunması (iki doğruluk kaynağı)
**Bulgu sayılmaz**
- Az sayıda ve sabit tip için açık switch; tabloya çevirmek dolaylılık ekler
**Önem ipucu:** Çift doğruluk kaynağı Önemli; tabloya çevirme fırsatı Öneri
