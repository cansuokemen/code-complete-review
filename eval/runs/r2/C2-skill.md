# Code Complete review: GenreStats endpoint'leri (C2.diff)

## Özet
- Bulgu sayısı: Kritik 0, Önemli 1, Öneri 1, Soru 0
- En önemli bulgular:
  1. [Önemli] İki endpoint de her istekte `Games` koleksiyonunun tamamını belleğe çekiyor. Tek tür sorgusunun filtresi de bellekte uygulanıyor (`Services/GenreStatsService.cs:52`).
  2. [Öneri] Liste ucu ile tekil uçta tür adı farklı yazımla dönebiliyor (`Services/GenreStatsService.cs:26`, `:46`).

## Bulgular

### [Önemli] Her istekte tüm `Games` koleksiyonu belleğe çekilip orada filtreleniyor
- **Yer:** `Services/GenreStatsService.cs:52` (`LoadRowsAsync`). Çağıranlar: `Services/GenreStatsService.cs:22` ve `:40`. Filtre: `Services/GenreStatsService.cs:42-44`.
- **İlke:** `Code-Tuning Strategies › Kinds of Fat and Molasses`
- **Gördüğüm:** `LoadRowsAsync`, `Find(_ => true)` ile filtresiz bir sorgu yapıyor ve projeksiyonla bütün oyunları `List` olarak çekiyor. `GET /api/genre-stats` ve `GET /api/genre-stats/{genre}` uçlarının ikisi de bu metodu her istekte çağırıyor. Tek tür sorgusu, `Where(... NormalizeGenre(row.Genre) == wanted ...)` ile tüm satırları C# tarafında süzüyor. Gruplama ve toplamlar da bellekte yapılıyor.
- **Neden sorun:** Tek türü soran bir istek bile koleksiyondaki her dokümanı ağ üzerinden okuyup belleğe alıyor. Bu maliyet oyun sayısıyla doğrusal büyür. Her çağrı ayrıca `GameCount` kadar nesne allocation'ı demek. Koleksiyon büyüdükçe iki endpoint'in yanıt süresi ve bellek tüketimi istek başına artar. Eşzamanlı isteklerde bu maliyet katlanır.
- **Öneri:** Toplamayı veritabanında yap. `GetAll` için `Aggregate().Group(...)` ile `$group` kullanılabilir (count, `$avg` ile koşullu rating, `$sum` playTime). Tek tür için de önce sunucu tarafında filtrele. Örneğin büyük/küçük harf duyarsız bir collation ile `Genre` eşitliği ya da trim'li `$match` kullanılabilir; null ve boş değerler için `Unspecified` dalı ayrı yazılır. Normalizasyon kuralı DB'ye taşınamıyorsa, en azından tek tür sorgusu tüm oyunları değil yalnız `Genre` adaylarını çekmeli.

## İlkeye bağlanmayan doğruluk bulguları

### [Öneri] Aynı tür, liste ucunda ve tekil uçta farklı yazımla dönebilir
- **Yer:** `Services/GenreStatsService.cs:25-26` (`GroupBy(..., OrdinalIgnoreCase)` → `group.Key`), `Services/GenreStatsService.cs:46` (`BuildStats(wanted, matching)`)
- **Gördüğüm:** Liste ucu, "rpg" ve "RPG" satırlarını tek grupta topluyor. Gösterilen ad (`group.Key`) ise o grupta MongoDB'nin döndürdüğü ilk satırın yazımı. Tekil uçta `Genre` alanına veritabanındaki yazım değil, istemcinin URL'de verdiği yazım (`wanted`) konuyor.
- **Neden sorun:** Sıralama belirtilmeyen `Find` sonucunun sırası sabit değil. Bu yüzden aynı tür `GET /api/genre-stats` yanıtında bir istekte "RPG", sonrakinde "rpg" olarak dönebilir. `GET /api/genre-stats/Rpg` ise `Genre = "Rpg"` döndürür. Türü anahtar olarak kullanan bir istemci iki ucun sonuçlarını eşleştiremez.
- **Öneri:** Gösterilen adı belirleyici bir kuralla seç, örneğin `group.Select(r => NormalizeGenre(r.Genre)).Min(StringComparer.Ordinal)`. Tekil uçta da `wanted` yerine aynı kuralla `matching` satırlarından türetilen adı döndür.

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
| Unusual Data Types | çalıştı | 0 |
| Organizing Straight-Line Code | atlandı: sırası önemli ardışık çağrı yok | - |
| Using Conditionals | çalıştı | 0 |
| Controlling Loops | çalıştı | 0 |
| Unusual Control Structures | çalıştı | 0 |
| Table-Driven Methods | atlandı: eşleme zinciri ya da tablo yok | - |
| General Control Issues | çalıştı | 0 |
| Developer Testing | atlandı: diff'te test dosyası yok | - |
| Refactoring | atlandı: taşıma, ayıklama ya da yeniden adlandırma yok | - |
| Code-Tuning Strategies | çalıştı (Code-Tuning Techniques ajanının yönlendirmesiyle doğrulandı) | 1 |
| Code-Tuning Techniques | çalıştı | 0 |
| Layout and Style | atlandı: biçim değişikliği yok | - |
| Self-Documenting Code | atlandı: yorum eklenmemiş, karmaşık yorumsuz kod yok | - |
| Themes in Software Craftsmanship | çalıştı | 0 |

Review dışı: Welcome to Software Construction, Metaphors for a Richer Understanding of Software Development, Measure Twice, Cut Once: Upstream Prerequisites, Key Construction Decisions, The Pseudocode Programming Process, The Software-Quality Landscape, Collaborative Construction, Debugging, How Program Size Affects Construction, Managing Construction, Integration, Programming Tools, Personal Character, Where to Find More Information.