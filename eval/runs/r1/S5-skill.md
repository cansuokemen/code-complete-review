# Code Complete review: S5.diff (GamesController search/top-rated/most-played)

## Özet
- Bulgu sayısı: Kritik 1, Önemli 2, Öneri 5, Soru 1
- En önemli 3 bulgu:
  - `GetMostPlayedAsync` döngüsü `i <= limit` ile bir tur fazla dönüyor. Oyun sayısı `count`'tan azsa ya da eşitse endpoint 500 döner, değilse `count + 1` kayıt döner.
  - `(page - 1) * pageSize` `int` olarak taşabiliyor. Çok büyük `page` değeri boş sayfa yerine ilk sayfayı döndürür.
  - Üç yeni servis metodu koleksiyonun tamamını belleğe çekiyor. Filtre, sıralama ve sayfalama her istekte C# tarafında yapılıyor.

## Bulgular

### [Kritik] GetMostPlayedAsync döngüsü bir eleman fazla dönüyor
- **Yer:** `Services/GameService.cs:280`
- **İlke:** `Controlling Loops › Correspondence Between Loops and Arrays`
- **Gördüğüm:** Kod önce `int limit = Math.Min(count, ordered.Count);` hesaplıyor. Ardından `for (int i = 0; i <= limit; i++)` döngüsü içinde `ordered[i]` okunuyor.
- **Neden sorun:**
  - Oyun sayısı `count`'a eşit ya da ondan azsa son turda `ordered[ordered.Count]` okunur. Örnek: 5 oyun varken `count=10`, ya da boş koleksiyon. Bu durumda `ArgumentOutOfRangeException` fırlar ve `GET most-played` 500 döner.
  - Yeterli oyun varsa istenenden bir fazla kayıt döner (`count=10` için 11). Controller 1..50 aralığını doğruladığı için bu bir sözleşme ihlalidir.
- **Öneri:** Döngü koşulunu `i < limit` yap. Daha iyisi döngüyü tamamen kaldır: `return ordered.Take(count).Select(ToSummary).ToList();`

### [Önemli] Sayfa ofseti `int` çarpımında taşıyor
- **Yer:** `Services/GameService.cs:243` (doğrulama: `Controllers/GamesController.cs:69`)
- **İlke:** `Fundamental Data Types › Integers`
- **Ayrıca:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** Controller yalnızca `page < 1` durumunu reddediyor, `page` için üst sınır yok. Servis `.Skip((page - 1) * pageSize)` ifadesini `checked` olmadan `int` olarak hesaplıyor.
- **Neden sorun:** `page=2000000000&pageSize=100` isteğinde çarpım taşar ve negatif bir sayı çıkar. `Skip` negatif değeri 0 sayar. Sonuçta istemci boş sayfa yerine ilk sayfanın verisini alır. "Sonraki sayfa boşalana kadar" diye sayfalayan bir istemci bu durumda hiç durmaz.
- **Öneri:** Controller'da `page` için makul bir üst sınır koy. Ya da ofseti `long` ile hesapla: `Skip((int)Math.Min((long)(page - 1) * pageSize, int.MaxValue))`.

### [Önemli] Tüm koleksiyon belleğe çekilip C# tarafında filtreleniyor ve sayfalanıyor
- **Yer:** `Services/GameService.cs:221`, `:223-246`, `:251`, `:275`
- **İlke:** `Code-Tuning Strategies › Kinds of Fat and Molasses`
- **Gördüğüm:**
  - `SearchGamesAsync`, `Find(filter).ToListAsync()` ile eşleşen bütün oyunları çekiyor. Ardından `name` filtresi, sıralama, `Skip` ve `Take` bellekte çalışıyor.
  - `GetTopRatedAsync` ve `GetMostPlayedAsync`, `Find(_ => true).ToListAsync()` ile koleksiyonun tamamını çekiyor, ama en fazla 50 kayıt döndürüyor.
- **Neden sorun:** Bu üç endpoint istek başına çalışıyor ve oyun sayısı sınırsız. `pageSize=20` olan bir arama ya da `count=10` olan bir top-rated isteği bile her seferinde bütün dokümanları ağdan taşıyıp belleğe alıyor. Maliyet veriyle birlikte doğrusal büyüyor.
- **Öneri:** Sıralamayı ve limiti sorguya taşı:
  - `_games.Find(filter).SortByDescending(g => g.AverageRating).Limit(count)`
  - Aramada `.Sort(...).Skip(...).Limit(pageSize)`
  - `name` filtresi için `Builders<Game>.Filter.Regex` kullan; regex'i `Regex.Escape` ile ve büyük/küçük harf duyarsız seçenekle kur.

### [Öneri] GetTopRatedAsync'te elle yazılmış seçmeli sıralama döngüsü
- **Yer:** `Services/GameService.cs:253-268`
- **İlke:** `Controlling Loops › Selecting the Kind of Loop`
- **Ayrıca:** `Code-Tuning Techniques › Data Transformations`, `Themes in Software Craftsmanship › Program into Your Language, Not in It`
- **Gördüğüm:** Amaç puana göre ilk `count` oyunu almak. Kod bunu şöyle yapıyor: listeyi kopyalıyor, iç içe `for` ile her turda en yüksek puanlıyı arıyor (`bestIndex`) ve onu `RemoveAt` ile listeden çıkarıyor. Aynı diff'teki `GetMostPlayedAsync` ve `SearchGamesAsync` ise aynı işi `OrderByDescending` ile yapıyor.
- **Neden sorun:**
  - Kod, "sırala ve ilk N'i al" işini 16 satırlık bir yapının içine saklıyor. Eşit puanlarda hangi oyunun seçildiğini anlamak için okuyanın `>` karşılaştırmasını ve `RemoveAt` sırasını adım adım izlemesi gerekiyor.
  - Her istek yaklaşık `count × N` karşılaştırma ve N elemanlık bir liste kopyası üretiyor.
- **Öneri:** `return games.OrderByDescending(g => g.AverageRating).Take(count).Select(ToSummary).ToList();`. `OrderByDescending` kararlı bir sıralama olduğu için eşit puanlarda mevcut davranış korunur.

### [Öneri] Sıralama seçeneği iki bool ile ifade edilmiş, `descending` bazı durumlarda sessizce yok sayılıyor
- **Yer:** `Controllers/GamesController.cs:64-65`, `Services/GameService.cs:199-200`, kullanım `Services/GameService.cs:231-240`
- **İlke:** `Fundamental Data Types › Boolean Variables`
- **Gördüğüm:** Sıralama `bool sortByRating = false` ve `bool descending = true` ile alınıyor. `descending` yalnızca `sortByRating` açıkken okunuyor. Aksi halde sonuç her zaman `Name` artan sırada.
- **Neden sorun:**
  - `?descending=false` gönderen istemci bu değerin bir etkisi olmasını bekler, ama kod değeri hata vermeden yok sayar.
  - Ada göre azalan sıralama yapmanın bir yolu yok.
  - Dört kombinasyondan yalnızca üçü anlamlı.
- **Öneri:** İki bool yerine tek bir `enum GameSortOrder { NameAsc, RatingAsc, RatingDesc }` parametresi kullan (varsayılan `NameAsc`). Servis sıralamayı `switch` ile seçsin.

### [Öneri] SearchGamesAsync sekiz konumsal parametre alıyor, üç bool yan yana
- **Yer:** `Services/GameService.cs:194-202` (çağrı: `Controllers/GamesController.cs:74-75`)
- **İlke:** `High-Quality Routines › How to Use Routine Parameters`
- **Gördüğüm:** Metot `name, genre, minRating, onlyFeedbackEnabled, sortByRating, descending, page, pageSize` parametrelerini alıyor. Controller bunları konumla geçiriyor.
- **Neden sorun:** Yan yana duran üç `bool`un sırası karışırsa derleyici hata vermez. Örneğin `sortByRating` ile `descending` yer değiştirirse sıralama sessizce değişir. İmzada aslında üç ayrı veri grubu var: filtre, sıralama ve sayfalama.
- **Öneri:** Parametreleri bir `GameSearchQuery` record'unda topla (filtre alanları, sıralama, `Page` ve `PageSize`). Controller record'u `[FromQuery]` ile doğrudan bağlayabilir ya da kendi içinde kurabilir.

### [Öneri] `count` doğrulaması iki action'da kopyalanmış
- **Yer:** `Controllers/GamesController.cs:82-85`, `Controllers/GamesController.cs:93-96`
- **İlke:** `High-Quality Routines › Valid Reasons to Create a Routine`
- **Gördüğüm:** `GetTopRated` ve `GetMostPlayed` aynı `if (count < 1 || count > MaxListCount) return BadRequest(...)` bloğunu aynı mesajla tekrarlıyor.
- **Neden sorun:** Bölüm, aynı kontrolün tek bir routine'de durmasını ister. Bu yapıda sınır ya da mesaj yalnızca bir action'da güncellenirse iki endpoint farklı kurallar uygulamaya başlar.
- **Öneri:** Bloğu `private IActionResult? ValidateCount(int count)` gibi bir metoda çıkar. Action'lar `ValidateCount(count) ?? Ok(...)` biçiminde kullansın.

### [Soru] `Game.Name` null olabilir mi?
- **Yer:** `Services/GameService.cs:226`
- **İlke:** `Defensive Programming › Protecting Your Program from Invalid Inputs`
- **Gördüğüm:** `g.Name.Contains(name, StringComparison.OrdinalIgnoreCase)` null kontrolü yapılmadan çağrılıyor. Yeni `GameSummaryDto` ise `Name` alanını `string?` olarak tanımlıyor.
- **Neden sorun:** Veritabanında adı null olan tek bir oyun varsa, `name` parametresiyle yapılan her arama `NullReferenceException` ile 500 döner.
- **Öneri:** `Name` alanı nullable ise `g.Name?.Contains(name, StringComparison.OrdinalIgnoreCase) == true` kullan. Ya da yukarıdaki öneriye uyup filtreyi Mongo tarafına taşı.

## İlkeye bağlanmayan doğruluk bulguları

### [Öneri] Eşit puanlarda ikincil sıralama anahtarı yok, sayfalar arasında tutarsızlık olabilir
- **Yer:** `Services/GameService.cs:231-240`
- **Gördüğüm:** `sortByRating` açıkken yalnızca `AverageRating`'e göre sıralanıyor. Giriş verisi `Find(filter).ToListAsync()` ile sıralama belirtilmeden çekiliyor.
- **Neden sorun:** Puanı eşit oyunların sırası Mongo'nun döndürdüğü sıraya bağlı. Bu sıra istekten isteğe değişirse aynı oyun hem 1. hem 2. sayfada görünebilir ya da hiçbir sayfada görünmeyebilir. Ad sıralamasında da aynı ada sahip oyunlar için aynı durum geçerli.
- **Öneri:** Sıralamaya ikincil anahtar ekle: `.ThenBy(g => g.Name).ThenBy(g => g.Id)` (ad sıralamasında `.ThenBy(g => g.Id)`).

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 2 |
| Defensive Programming | çalıştı | 1 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 2 |
| Unusual Data Types | atlandı: struct, static değiştirilebilir durum ya da global erişim yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | çalıştı | 2 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: eşleme zinciri ya da tablosu yok | - |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | çalıştı | 1 |
| Code-Tuning Techniques | çalıştı | 0 |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | çalıştı | 0 |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.