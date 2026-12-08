# Code Complete review: C2.diff (GenreStats)

## Özet
- Bulgu sayısı: Kritik 0, Önemli 1, Öneri 1, Soru 1
- En önemli 3 bulgu:
  1. [Önemli] Her istekte `Games` koleksiyonunun tamamı belleğe çekiliyor. Tek tür sorgusunda da filtre C# tarafında yapılıyor.
  2. [Öneri] Tür adı iki uçta farklı yazımla dönüyor. Liste ucunda yazım Mongo'nun döndürdüğü sıraya bağlı.
  3. [Soru] `AverageRating > 0` filtresi 0 puanı "puansız" sayıyor. Puansız tür "ortalama 0" olarak görünüyor.

## Bulgular

### [Önemli] Koleksiyonun tamamı her istekte belleğe yükleniyor
- **Yer:** `Services/GenreStatsService.cs:52`. `LoadRowsAsync` (49–55) iki uçtan çağrılıyor: `Services/GenreStatsService.cs:22` ve `Services/GenreStatsService.cs:40`.
- **İlke:** `Code-Tuning Strategies › Kinds of Fat and Molasses`
- **Gördüğüm:**
  - `LoadRowsAsync`, `Find(_ => true)` ile `Games` koleksiyonundaki her belgeyi istek başına projekte edip listeye alıyor.
  - `GetGenreStatsAsync(genre)` tek bir türün sayısını isterken yine bütün koleksiyonu çekiyor ve eşleşmeyi `Where` ile bellekte yapıyor.
  - Sonuç önbelleğe alınmıyor.
- **Neden sorun:**
  - Ağ trafiği, bellek ve gecikme oyun sayısıyla doğrusal büyüyor.
  - `GET /api/genre-stats/rpg` gibi tek türlük bir istek bile katalogdaki tüm oyunları taşıyor.
  - Uç kimlik doğrulama istemediği için istekler eşzamanlı çoğaldığında bu maliyet katlanıyor.
- **Öneri:**
  - Gruplamayı ve tek tür filtresini MongoDB tarafına taşı. Aggregation `$group` kullanılabilir. Sayım, `AverageRating > 0` olanların ortalaması ve `TotalPlayTime` toplamı sunucuda hesaplanır.
  - Tek tür ucunda `Find` içine tür filtresi ver. Büyük/küçük harf duyarsızlığı için collation ya da normalize edilmiş ayrı bir alan kullanılabilir.
  - Trim ve boş türün "Unspecified" sayılması kuralı da sunucu tarafında korunmalı. Kısa vadede bir ara çözüm, sonucu kısa süreli önbelleğe almak.

## İlkeye bağlanmayan doğruluk bulguları

### [Öneri] Tür adının yazımı uca ve veri sırasına göre değişiyor
- **Yer:** `Services/GenreStatsService.cs:46` (`BuildStats(wanted, matching)`) ve `Services/GenreStatsService.cs:26` (`group.Key`)
- **Gördüğüm:**
  - Tek tür ucu DTO'nun `Genre` alanına istekteki yazımı (`wanted`) koyuyor.
  - Liste ucu `GroupBy(..., StringComparer.OrdinalIgnoreCase)` kullanıyor. Bu durumda `group.Key`, gruptaki ilk satırın yazımı oluyor.
  - `Find` sıralama belirtmiyor.
- **Neden sorun:**
  - `GET /api/genre-stats/rpg` yanıtı `Genre = "rpg"` döndürüyor. Aynı tür listede `"RPG"` olarak görünebiliyor. İstemci iki ucu tür adına göre eşleştirirse eşleşme tutmuyor.
  - Veride hem `RPG` hem `rpg` varsa listedeki ad Mongo'nun döndürdüğü sıraya bağlı. Bu yüzden aynı istek farklı çağrılarda farklı ad döndürebilir.
- **Öneri:** Görünen adı iki uçta da aynı, belirleyici bir kuralla seç. Örneğin gruptaki en sık yazım ya da ordinal sırada ilk yazım kullanılabilir. Tek tür ucunda da isteğin yazımı yerine eşleşen satırlardan bu kuralla seçilen adı döndür.

### [Soru] `AverageRating == 0` gerçekten "puansız" mı demek?
- **Yer:** `Services/GenreStatsService.cs:59`, `Services/GenreStatsService.cs:61-63`
- **Gördüğüm:**
  - `BuildStats` ortalamayı yalnızca `AverageRating > 0` olan oyunlardan alıyor. `GameCount` ise tüm oyunları sayıyor.
  - Türde hiç puanlı oyun yoksa `AverageRating` olarak `0` dönüyor.
- **Neden sorun:**
  - Puan ölçeğinde 0 geçerli bir puansa, 0 puanlı oyunlar ortalamadan sessizce düşüyor. Tür ortalaması olduğundan yüksek çıkıyor.
  - Hiç puanlanmamış bir tür de istemcide "ortalama 0", yani en kötü puan gibi görünüyor.
  - `Game` modeli diff'te olmadığı için 0'ın ne anlama geldiği diff'ten çıkarılamıyor.
- **Öneri:**
  - 0 "puansız" anlamına geliyorsa bunu modelde belgele, ya da alanı nullable yap. Puansız türde `AverageRating` için `null` döndür (`double?`).
  - 0 geçerli bir puansa filtreyi kaldır.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| Design in Construction | çalıştı | 0 |
| Working Classes | çalıştı | 0 |
| High-Quality Routines | çalıştı | 0 |
| Defensive Programming | çalıştı | 0 |
| General Issues in Using Variables | çalıştı | 0 |
| The Power of Variable Names | çalıştı | 0 |
| Fundamental Data Types | çalıştı | 0 |
| Unusual Data Types | atlandı: struct, unsafe ya da değiştirilebilir static/global durum yok | - |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | çalıştı | 0 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: uzun if/switch eşlemesi yok | - |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff test dosyası içermiyor | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | çalıştı: Code-Tuning Techniques geçişinin yönlendirmesiyle doğrulandı | 1 |
| Code-Tuning Techniques | çalıştı | 0 |
| Layout and Style | atlandı: biçim düzenlemesi yok | - |
| Self-Documenting Code | atlandı: yorum eklenmedi, yorum gerektiren karmaşık kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.