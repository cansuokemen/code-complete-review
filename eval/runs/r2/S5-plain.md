# Code review: S5.diff (GamesController, GameService arama ve listeleme uçları)

**Kapsam:** `Controllers/GamesController.cs`, `Models/GameSummaryDto.cs` (yeni), `Services/GameService.cs`
**Not:** Repo bağlamı olmadığı için yalnızca diff'e baktım. `Game` modelinin alan tipleri (`Name`'in nullable olup olmadığı, `TotalPlayTime`'ın tipi gibi) diff'te görünmüyor. Bunlara dayanan bulguları koşullu yazdım.

---

## 🔴 Kritik: doğruluk hataları

### 1. `GetMostPlayedAsync` içinde off-by-one: fazla kayıt dönüyor ya da istisna fırlatıyor
**Dosya:** `Services/GameService.cs:222` (diff satırı; `for (int i = 0; i <= limit; i++)`)

**Sorun:** Döngü koşulu `<` olmalıyken `<=` yazılmış.

**Neden sorun:**
- `count < oyun sayısı` ise `count + 1` kayıt döner. Örneğin `count=10` istendiğinde 11 oyun gelir ve controller'daki `MaxListCount` sınırı fiilen aşılır.
- `count >= oyun sayısı` ise `limit = ordered.Count` olur ve `ordered[ordered.Count]` erişimi `ArgumentOutOfRangeException` fırlatır. İstemci 500 alır.
- Koleksiyon boşsa (`limit = 0`) `ordered[0]` yine istisna fırlatır. Yani boş veritabanında uç her istekte çöker.

**Öneri:** Koşulu `i < limit` yapın. Daha iyisi döngüyü tamamen kaldırıp sıralamayı ve limiti veritabanına bırakın:
```csharp
var games = await _games.Find(FilterDefinition<Game>.Empty)
    .SortByDescending(g => g.TotalPlayTime)
    .Limit(count)
    .ToListAsync();
return games.Select(ToSummary).ToList();
```

---

## 🟠 Önemli: performans ve ölçeklenebilirlik

### 2. `SearchGamesAsync` filtrelenmiş koleksiyonun tamamını belleğe çekip sayfalamayı bellekte yapıyor
**Dosya:** `Services/GameService.cs:163-188`

**Sorun:** `_games.Find(filter).ToListAsync()` eşleşen tüm dokümanları çekiyor. İsim filtresi, sıralama ve `Skip/Take` ondan sonra bellekte uygulanıyor.

**Neden sorun:** Sayfalamanın amacı veritabanından az veri çekmek. Şu haliyle `pageSize=20` istense bile her istekte (örneğin filtresiz aramada) koleksiyonun tamamı ağ üzerinden okunup deserialize ediliyor. Veri büyüdükçe gecikme ve bellek kullanımı doğrusal artar, Mongo'daki indeksler de kullanılamaz.

**Öneri:**
- İsim filtresini sunucu tarafına taşıyın. Kullanıcı girdisini mutlaka escape edin, yoksa regex injection ve ReDoS riski doğar:
  ```csharp
  filter &= Builders<Game>.Filter.Regex(g => g.Name,
      new BsonRegularExpression(Regex.Escape(name), "i"));
  ```
- Sıralama ve sayfalamayı sorguya ekleyin: `.Sort(...)`, `.Skip((page - 1) * pageSize)`, `.Limit(pageSize)`.
- `Genre`, `AverageRating` ve `TotalPlayTime` alanları için indeks olup olmadığını kontrol edin.

### 3. `GetTopRatedAsync` elle yazılmış O(n·count) seçme sıralaması kullanıyor ve tüm koleksiyonu çekiyor
**Dosya:** `Services/GameService.cs:191-213`

**Sorun:** Tüm oyunlar belleğe alınıyor. Ardından her turda listeyi baştan tarayıp `RemoveAt` ile eleman silen bir seçme sıralaması çalışıyor. `RemoveAt` de O(n).

**Neden sorun:** Gereksiz karmaşık ve okunması zor. Hatalara açık; aynı diff'teki komşu metotta zaten bir sınır hatası var. Tüm veriyi çektiği için de 2. maddedeki sorunu taşıyor. Ayrıca `GetMostPlayedAsync` `OrderByDescending` kullanırken burada farklı bir yaklaşım seçilmiş. İki kardeş metot arasında tutarlılık yok.

**Öneri:** Tek satırlık bir veritabanı sorgusu yeterli:
```csharp
var games = await _games.Find(FilterDefinition<Game>.Empty)
    .SortByDescending(g => g.AverageRating)
    .Limit(count)
    .ToListAsync();
```

---

## 🟡 Orta: doğruluk ve API sözleşmesi

### 4. Sıralamada ikincil anahtar olmadığı için sayfalama deterministik değil
**Dosya:** `Services/GameService.cs:175-181`

**Sorun:** Puana göre sıralamada eşit puanlı oyunların sırası `Find` sonucunun dönüş sırasına bağlı. Mongo'nun doğal sırası garanti değil. İsme göre sıralamada da aynı isimli kayıtlar için aynı durum geçerli.

**Neden sorun:** Ardışık sayfa isteklerinde aynı oyun iki sayfada birden görünebilir ya da hiç görünmeyebilir. Sorgu veritabanına taşındığında bu daha da belirginleşir.

**Öneri:** Benzersiz bir ikincil anahtar ekleyin, örneğin `.ThenBy(g => g.Id)` ya da Mongo'da `Sort(Builders<Game>.Sort.Descending(...).Ascending(g => g.Id))`.

### 5. `descending` parametresi isme göre sıralamada yok sayılıyor
**Dosya:** `Services/GameService.cs:181`, `Controllers/GamesController.cs:53`

**Sorun:** `descending` varsayılan olarak `true`. Ama `sortByRating=false` (varsayılan) olduğunda sıralama her zaman artan isim sırasıyla yapılıyor.

**Neden sorun:** API sözleşmesi yanıltıcı. Varsayılan parametrelerle "azalan" yazıyor ama sonuç artan geliyor. `?descending=false` vermek de hiçbir şeyi değiştirmiyor.

**Öneri:** `descending`'i isim sıralamasına da uygulayın. Daha temiz bir tasarım: `sortBy` (enum: `Name`, `Rating`, `PlayTime`) ve `sortDirection` (`Asc` / `Desc`) parametreleri.

### 6. `g.Name` null ise `NullReferenceException` oluşur
**Dosya:** `Services/GameService.cs:168`

**Sorun:** `g.Name.Contains(...)` null kontrolü yapmıyor. `GameSummaryDto.Name`'in `string?` olması, modelde de `Name`'in null olabileceğine işaret ediyor.

**Neden sorun:** Veritabanında `Name` alanı boş tek bir doküman bile `name` parametreli tüm aramaları 500 ile düşürür.

**Öneri:** `g.Name != null && g.Name.Contains(...)` yazın. Filtre 2. maddedeki gibi Mongo regex'ine taşınırsa sorun kendiliğinden ortadan kalkar.

### 7. `(page - 1) * pageSize` taşabilir
**Dosya:** `Services/GameService.cs:185`, doğrulama `Controllers/GamesController.cs:57`

**Sorun:** `page` için üst sınır yok. Çok büyük bir `page` değeri (örneğin 30.000.000 × 100) `int` taşmasına yol açar ve sonuç negatif olur. LINQ `Skip` negatif değeri 0 kabul ettiği için ilk sayfa döner. Mongo `Skip` ise negatif değerde hata fırlatır.

**Neden sorun:** Geçersiz istek 400 yerine sessizce yanlış veri döndürür. Sorgu DB'ye taşınırsa 500 alınır.

**Öneri:** `page` için makul bir üst sınır koyun ya da hesabı `checked` / `long` ile yapıp taşmada 400 dönün.

### 8. Tür ve isim filtrelerinin büyük/küçük harf davranışı tutarsız
**Dosya:** `Services/GameService.cs:150` ve `168`

**Sorun:** `name` filtresi büyük/küçük harfe duyarsız (`OrdinalIgnoreCase`), `genre` ise birebir eşleşme (`Eq`) ve duyarlı.

**Neden sorun:** `?genre=rpg` ile `?genre=RPG` farklı sonuç verir. Kullanıcı açısından sürpriz bir davranış.

**Öneri:** Tutarlı bir davranış seçin. Örneğin tür için case-insensitive collation kullanın ya da türü normalize edilmiş biçimde (enum veya küçük harf) saklayın.

---

## 🟢 Küçük ve iyileştirme önerileri

### 9. `minRating` doğrulanmıyor
**Dosya:** `Controllers/GamesController.cs:50-57`

Negatif değerler, puan ölçeğinin üstündeki değerler ya da `NaN` kabul ediliyor. `NaN` ile `Gte` hiçbir kaydı eşleştirmez. Geçerli aralık dışındaki değerler için `BadRequest` dönün.

### 10. `count` doğrulaması tekrar ediyor
**Dosya:** `Controllers/GamesController.cs:70-73` ve `81-84`

Aynı kontrol iki yerde birebir yazılmış. Ortak bir yardımcı metoda, `[Range(1, MaxListCount)]` attribute'una ya da bir request modeline taşınabilir.

### 11. Sayfalı yanıtta toplam kayıt bilgisi yok
**Dosya:** `Controllers/GamesController.cs:64`

`SearchGames` yalnızca bir liste dönüyor. İstemci toplam sayfa sayısını ya da "sonraki sayfa var mı" bilgisini öğrenemiyor. `items`, `page`, `pageSize` ve `totalCount` içeren bir `PagedResult<T>` zarfı önerilir. `totalCount` için `CountDocumentsAsync(filter)` kullanılabilir.

### 12. Tüm kayıtları çekmek için `_ => true` kullanılıyor
**Dosya:** `Services/GameService.cs:193`, `217`

Çalışıyor, ama `FilterDefinition<Game>.Empty` niyeti daha açık anlatır. `SearchGamesAsync` içinde zaten `Builders<Game>.Filter.Empty` kullanılmış.

### 13. Test eklenmemiş
Diff'te yeni metotlar için test yok. 1. maddedeki sınır hatası, boş koleksiyon / `count >= oyun sayısı` / `count < oyun sayısı` senaryolarını kapsayan basit birim testleriyle hemen yakalanırdı. Bu üç senaryo ile sayfa sınırlarını, eşit puanlı kayıtları ve null `Name` durumunu kapsayan testler eklenmeli.

---

## Özet

| # | Önem | Konum | Kısa açıklama |
|---|---|---|---|
| 1 | 🔴 Kritik | GameService.cs:222 | `<=` yüzünden fazla kayıt dönüyor, boş koleksiyonda veya `count >= toplam` durumunda istisna |
| 2 | 🟠 Önemli | GameService.cs:163-188 | Tüm veri belleğe çekiliyor, sayfalama bellekte yapılıyor |
| 3 | 🟠 Önemli | GameService.cs:191-213 | Elle O(n·count) seçme sıralaması, tüm koleksiyon okunuyor |
| 4 | 🟡 Orta | GameService.cs:175-181 | İkincil sıralama anahtarı yok, sayfalama deterministik değil |
| 5 | 🟡 Orta | GameService.cs:181 | `descending` isim sıralamasında yok sayılıyor |
| 6 | 🟡 Orta | GameService.cs:168 | `Name` null ise NRE oluşur |
| 7 | 🟡 Orta | GameService.cs:185 | `page` için üst sınır yok, int taşması |
| 8 | 🟡 Orta | GameService.cs:150/168 | Büyük/küçük harf duyarlılığı tutarsız |
| 9–13 | 🟢 Küçük | çeşitli | Doğrulama, tekrar eden kod, sayfalama zarfı, okunabilirlik, testler |

**Değerlendirme:** Değişiklik bu haliyle birleştirilmemeli. 1. madde `most-played` ucunu her istekte ya yanlış sayıda kayıt döndürür ya da 500 hatasıyla düşürür. 2. ve 3. maddelerin de birleştirmeden önce düzeltilmesini öneririm: sıralama, filtreleme ve limit veritabanına taşınmalı. Bu düzeltme 4. ve 6. maddeleri de büyük ölçüde çözer.