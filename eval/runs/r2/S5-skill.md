# Code Complete review: S5.diff (GamesController arama ve listeleme endpoint'leri)

## Özet
- Bulgu sayısı: Kritik 1, Önemli 2, Öneri 4, Soru 1
- En önemli 3 bulgu:
  1. **Kritik:** `GetMostPlayedAsync` içindeki döngü `i <= limit` ile bir tur fazla dönüyor. Oyun sayısı `count` değerinden az ya da ona eşitse istek 500 döner. Fazlaysa `count + 1` kayıt döner.
  2. **Önemli:** Üç yeni metot da tüm `games` koleksiyonunu belleğe çekiyor. Ad filtresi, sıralama ve sayfalama C# tarafında yapılıyor.
  3. **Önemli:** Sıralama `sortByRating` ve `descending` diye iki bool ile ifade edilmiş. Ada göre sıralamada `descending` (varsayılanı `true`) sessizce yok sayılıyor.

## Bulgular

### [Kritik] `GetMostPlayedAsync` döngüsü bir eleman fazla dönüyor
- **Yer:** `Services/GameService.cs:280`
- **İlke:** `Controlling Loops › Correspondence Between Loops and Arrays`
- **Ayrıca:** `Controlling Loops › Creating Loops Easily: From the Inside Out`
- **Gördüğüm:** Önce `int limit = Math.Min(count, ordered.Count);` hesaplanıyor. Ardından `for (int i = 0; i <= limit; i++)` içinde `ordered[i]` okunuyor (`:282`).
- **Neden sorun:** Geçerli son indeks `limit - 1`, ama döngü `limit`'e kadar gidiyor. Üç durum var:
  - Oyun sayısı `count`'tan az ya da ona eşitse `ordered[limit]` `ArgumentOutOfRangeException` atar. Örneğin 5 oyun varken varsayılan `count=10` ile çağrılırsa endpoint 500 döner.
  - Koleksiyon boşsa `ordered[0]` aynı hatayı atar.
  - Oyun sayısı `count`'tan fazlaysa hata çıkmaz ama `count + 1` kayıt döner: 10 isteyen 11 alır.
- **Öneri:** Koşulu `i < limit` yap. Daha iyisi, döngünün yerine `ordered.Take(count).Select(ToSummary).ToList()` yaz. Bu hem sınırı hem boş koleksiyonu kendiliğinden doğru ele alır.

### [Önemli] Tüm koleksiyon belleğe çekilip filtreleme, sıralama ve sayfalama C#'ta yapılıyor
- **Yer:** `Services/GameService.cs:221`, `:251`, `:275` (bellekte yapılan işler `:223-246`)
- **İlke:** `Code-Tuning Strategies › Kinds of Fat and Molasses`
- **Gördüğüm:**
  - `SearchGamesAsync` Mongo'ya yalnız `genre`, `minRating` ve `onlyFeedbackEnabled` filtrelerini gönderiyor. `name` filtresi, sıralama ve `Skip/Take` ise `ToListAsync()` ile gelen listede uygulanıyor.
  - `GetTopRatedAsync` ve `GetMostPlayedAsync` `Find(_ => true).ToListAsync()` ile tüm koleksiyonu çekiyor.
- **Neden sorun:** Her istek eşleşen bütün belgeleri ağdan taşıyıp belleğe alıyor. En fazla 20 kayıt isteyen `top-rated?count=10` ya da `search?page=1&pageSize=20` da bunu yapıyor. Maliyet koleksiyon büyüdükçe doğrusal artıyor. Bu endpoint'ler herkese açık listeleme uçları, yani bu her istekte ödenen bir bedel.
- **Öneri:** Sıralamayı ve sayfalamayı sorguya taşı: `_games.Find(filter).Sort(...).Skip(...).Limit(pageSize)`. Ad filtresi için `Builders<Game>.Filter.Regex(g => g.Name, new BsonRegularExpression(Regex.Escape(name), "i"))` kullan. Top-rated ve most-played için `Find(_ => true).SortByDescending(...).Limit(count)` yeterli.

### [Önemli] Sıralama iki bool ile ifade edilmiş; `descending` ada göre sıralamada etkisiz
- **Yer:** `Controllers/GamesController.cs:64-65`, `Services/GameService.cs:199-200` (kullanım `:231-239`)
- **İlke:** `Fundamental Data Types › Boolean Variables`
- **Ayrıca:** `High-Quality Routines › How to Use Routine Parameters`
- **Gördüğüm:** Sıralama `sortByRating` ve `descending` diye iki bool ile seçiliyor. `sortByRating=false` iken `ordered = games.OrderBy(g => g.Name)` her zaman artan sıralıyor. `SearchGamesAsync` sekiz parametre alıyor ve bunların üçü yan yana bool: `onlyFeedbackEnabled, sortByRating, descending`.
- **Neden sorun:**
  - `descending` parametresinin varsayılanı `true`, ama parametresiz bir `/search` çağrısı adları artan sırada döndürüyor. `?descending=true` da `?descending=false` da aynı sonucu veriyor. İki bool'un dört kombinasyonundan ikisi aynı, ad için azalan sıra ise hiç istenemiyor.
  - Servis imzasında üç bool konumsal geçiliyor. Sıraları karışırsa derleyici bunu yakalamaz.
- **Öneri:** Tek bir enum kullan: `enum GameSort { NameAsc, NameDesc, RatingAsc, RatingDesc }`. Controller `[FromQuery] GameSort sort = GameSort.NameAsc` alsın. Filtreleri ve sayfalamayı bir `GameSearchQuery` record'unda topla ve servise `SearchGamesAsync(query)` olarak geçir.

### [Öneri] `top-rated` ve `most-played` aynı `count` doğrulamasını tekrarlıyor
- **Yer:** `Controllers/GamesController.cs:82-85` ve `Controllers/GamesController.cs:93-96`
- **İlke:** `High-Quality Routines › Valid Reasons to Create a Routine`
- **Gördüğüm:** İki action'da aynı `if (count < 1 || count > MaxListCount)` koşulu ve aynı `BadRequest` mesajı var.
- **Neden sorun:** Bu alt başlığa göre aynı kural tek bir routine'de yaşamalı. Şu haliyle aralık ya da mesaj bir endpoint'te değişip diğerinde değişmeyebilir.
- **Öneri:** Kontrolü bir yardımcı metoda çıkar, örneğin `private IActionResult? ValidateCount(int count)`. Ya da parametreye `[Range(1, MaxListCount)]` ekleyip `[ApiController]`'ın otomatik 400 yanıtına bırak.

### [Öneri] `(page - 1) * pageSize` `int` sınırını aşabiliyor
- **Yer:** `Services/GameService.cs:243` (doğrulama `Controllers/GamesController.cs:69`)
- **İlke:** `Fundamental Data Types › Integers`
- **Ayrıca:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `page` için yalnız alt sınır kontrol ediliyor. Ofset `Skip((page - 1) * pageSize)` ile, işaretli `int` aritmetiğinde ve taşma kontrolü olmadan hesaplanıyor.
- **Neden sorun:** `page=2147483647&pageSize=100` gibi bir istekte çarpım taşıyor ve sonuç negatif ya da alakasız bir ofset oluyor. `Skip` negatif değeri 0 sayıyor. Böylece boş sonuç dönmesi gereken istek 200 ile ilk sayfayı ya da rastgele bir sayfayı döndürüyor.
- **Öneri:** `page` için bir üst sınır koy (`MaxPage`) ve aşanı 400 ile reddet. Alternatif olarak ofseti `checked` içinde ya da `long` olarak hesaplayıp sınırla.

### [Öneri] `GetTopRatedAsync` LINQ yerine elle seçmeli sıralama yapıyor
- **Yer:** `Services/GameService.cs:253-268`
- **İlke:** `Controlling Loops › Selecting the Kind of Loop`
- **Ayrıca:** `Themes in Software Craftsmanship › Program into Your Language, Not in It`
- **Gördüğüm:** Koleksiyon `remaining` listesine kopyalanıyor. İç içe iki `for` her turda en yüksek `AverageRating`'i bulup `RemoveAt` ile listeden çıkarıyor. Aynı diff'teki `GetMostPlayedAsync` ve `SearchGamesAsync` ise aynı işi `OrderByDescending` ile yapıyor.
- **Neden sorun:** Yapılan iş "puana göre azalan sırala, ilk `count` kaydı al". Okuyan kişi, elle yazılmış bu 16 satırda özel bir sıralama kuralı olup olmadığını aramak zorunda kalıyor. `OrderByDescending` kararlı olduğu için eşit puanlarda da sonuç değişmez.
- **Öneri:** `return games.OrderByDescending(g => g.AverageRating).Take(count).Select(ToSummary).ToList();`. Sorgu tarafına taşımak için yukarıdaki Önemli bulguya bak.

## İlkeye bağlanmayan doğruluk bulguları

### [Öneri] Sayfalanan sıralamada eşitliği bozan bir anahtar yok
- **Yer:** `Services/GameService.cs:221`, `:230-240`
- **Gördüğüm:** Mongo sorgusu sıralamasız çalışıyor. Bellekte yalnız `AverageRating` ya da `Name` ile sıralanıp `Skip/Take` uygulanıyor. `OrderBy(g => g.Name)` kültüre duyarlı varsayılan karşılaştırıcıyı kullanıyor.
- **Neden sorun:** Puanı aynı olan oyunların (ör. hiç puan almamış, `0` puanlı oyunlar) birbirine göre sırası Mongo'nun belirsiz dönüş sırasına bağlı. Ayrı isteklerle alınan sayfa 1 ve sayfa 2 farklı sıralanmış listelerden kesilebilir. Bu durumda bir oyun iki sayfada birden görünür ya da hiçbirinde görünmez. Ada göre sıranın sunucu kültürüne bağlı olması da aynı sayfalama tutarlılığını etkiliyor.
- **Öneri:** Sıralamaya eşitlik bozucu bir anahtar ekle, ör. `.ThenBy(g => g.Id, StringComparer.Ordinal)`. Ada göre sıralamada `StringComparer.OrdinalIgnoreCase` kullan. Sıralama sorguya taşınırsa ikinci sıralama anahtarı olarak `_id` ver.

### [Soru] `Game.Name` null olabilir mi?
- **Yer:** `Services/GameService.cs:226`
- **Gördüğüm:** Kod `g.Name.Contains(name, StringComparison.OrdinalIgnoreCase)` ile doğrudan çağırıyor. Aynı diff'te `GameSummaryDto.Name` `string?` olarak tanımlanmış.
- **Neden sorun:** `Game.Name` nullable ise, `Name` alanı eksik olan tek bir belge `name` parametresi verilen her aramayı `NullReferenceException` ile 500'e düşürür. Alanın null olup olamayacağı diff'ten anlaşılmıyor.
- **Öneri:** Alan nullable ise `g.Name?.Contains(name, StringComparison.OrdinalIgnoreCase) == true` kullan. Nullable değilse bu madde düşer.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 1 |
| Defensive Programming | çalıştı | 0 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 2 |
| Unusual Data Types | atlandı: diff'te struct, static değiştirilebilir durum ya da global erişim yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | çalıştı | 2 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: uzun eşleme zinciri ya da tablo yok | - |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff'te test dosyası yok | - |
| Refactoring | atlandı: taşıma, ayıklama ya da refactoring iddiası yok | - |
| Code-Tuning Strategies | çalıştı (ayrı ajan açılmadı, performans ajanının "Başka bölüm" notu birleştirmede doğrulandı) | 1 |
| Code-Tuning Techniques | çalıştı | 0 |
| Layout and Style | atlandı: biçim ya da yerleşim değişikliği yok | - |
| Self-Documenting Code | çalıştı | 0 |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.