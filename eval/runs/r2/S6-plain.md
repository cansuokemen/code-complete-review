# Code Review: S6.diff (oyun içe aktarma uç noktası)

**Özet:** Diff, CSV benzeri satırlardan toplu oyun içe aktarma ekliyor. Bunlar için bir uç nokta (`POST api/games/import`), bir sonuç modeli (`GameImportResult`) ve bir servis metodu (`ImportGamesAsync`) geliyor. En kritik sorun, veritabanı yazma işleminin `await` edilmemesi. Bu yüzden uç nokta, kayıtlar gerçekten yazılmadan ve hatalar görünmeden "başarılı" dönüyor. Bunun yanında mevcut kayıtlarla tekrar kontrolü yorum satırına alınmış, girinti yanıltıcı ve CSV ayrıştırması kırılgan.

---

## 🔴 Kritik

### 1. `InsertManyAsync` await edilmiyor (fire-and-forget)
**Dosya:** `Services/GameService.cs:173`
```csharp
_games.InsertManyAsync(accepted);
```
- **Sorun:** Dönen `Task` beklenmiyor. Metot kayıtlar yazılmadan `GameImportResult` döndürüyor.
- **Neden sorun:**
  - Ekleme başarısız olursa (bağlantı hatası, unique index ihlali, doğrulama hatası) istisna gözlemlenmeyen bir Task'ta kalır. İstemci yine `200 OK` ve `Imported = N` alır, yani yanıt gerçeği yansıtmaz.
  - İstek bittikten sonra da çalışmaya devam eden bir işlem oluşur. Bu da yaşam döngüsü ve DI scope sorunlarına açık.
  - Metotta başka `await` olmadığı için derleyici CS1998 ve CS4014 uyarıları verir. Uyarılar sorunun kendisini gösteriyor.
- **Öneri:**
  ```csharp
  if (accepted.Count > 0)
  {
      await _games.InsertManyAsync(accepted);
  }
  ```
  Kısmi başarı isteniyorsa `new InsertManyOptions { IsOrdered = false }` kullanılmalı. Ayrıca `MongoBulkWriteException` yakalanıp başarısız kayıtlar `errors` listesine eklenmeli ve `Imported` gerçek eklenen sayıya göre hesaplanmalı.

---

## 🟠 Önemli

### 2. Veritabanında zaten var olan oyunlar için tekrar kontrolü devre dışı (yorum satırına alınmış kod)
**Dosya:** `Services/GameService.cs:168-169`
```csharp
//var existing = await _games.Find(g => seenNames.Contains(g.Name!)).ToListAsync();
//accepted.RemoveAll(g => existing.Any(e => e.Name == g.Name));
```
- **Sorun:** Tekrar kontrolü yalnızca aynı istek içinde yapılıyor (`seenNames`). Veritabanında zaten bulunan isimler yeniden ekleniyor. Aynı dosya iki kez içe aktarılırsa bütün oyunlar kopyalanır.
- **Neden sorun:**
  - Metot satır içi tekrarı hata sayıyor. Bu, isim tekilliğinin istendiğini gösteriyor, ama davranış tutarsız.
  - Yorum satırına alınmış kod, merge edilen koda ait değil. Niyetin belirsiz kalmasına yol açıyor.
  - Yorumdaki kod etkinleştirilse bile karşılaştırma büyük/küçük harfe duyarlı (`e.Name == g.Name`). `seenNames` ise `OrdinalIgnoreCase` kullanıyor, yani bu da tutarsız olurdu.
  - Ayrıca reddedilen kayıtlar sessizce düşerdi; `errors` listesine eklenmezdi.
- **Öneri:** Gereksinim netleştirilmeli.
  - Tekillik isteniyorsa kontrol etkinleştirilmeli: `Builders<Game>.Filter.In(g => g.Name, names)` ile mevcutlar çekilmeli, aynı karşılaştırıcıyla elenmeli ve her biri için `errors` listesine bir mesaj yazılmalı.
  - Yarış durumlarına (race condition) karşı en sağlam çözüm `Name` üzerinde (gerekirse case-insensitive collation ile) unique index tanımlamak.
  - Tekillik istenmiyorsa yorum satırları silinmeli.

### 3. Yanıltıcı girinti: süslü parantezsiz `if`
**Dosya:** `Services/GameService.cs:149-151`
```csharp
if (string.IsNullOrWhiteSpace(genre))
    genre = DefaultGenre;
    name = name.Trim();
```
- **Sorun:** `name = name.Trim();` `if` bloğunun içindeymiş gibi girintilenmiş, ama aslında her durumda çalışıyor.
- **Neden sorun:** Şu anki davranış tesadüfen doğru, çünkü isim her zaman trim ediliyor. Ama okuyan biri trim'in yalnızca genre boşken yapıldığını sanabilir. İleride biri parantez eklerse ("goto fail" tarzı) ve trim'i bloğun içine alırsa, boşluklu isimler tekrar kontrolünü (`" Doom"` ile `"Doom"`) atlatır ve `name.Length == 0` kontrolü `"   "` gibi girdileri kaçırır.
- **Öneri:** Her zaman süslü parantez kullanılmalı ve ayrıştırma bir arada yapılmalı:
  ```csharp
  string name = parts[0].Trim();
  string genre = parts[1].Trim();
  if (genre.Length == 0)
  {
      genre = DefaultGenre;
  }
  ```

### 4. Basit `Split(',')` ile CSV ayrıştırma veri kaybına yol açıyor
**Dosya:** `Services/GameService.cs:140, 163-164`
- **Sorun:** Satır yalnızca virgülden bölünüyor. Tırnaklı alanlar ve kaçış karakterleri desteklenmiyor. Dördüncü alandan (`parts[3]`) sonraki parçalar sessizce atılıyor.
- **Neden sorun:** Açıklamalar doğal olarak virgül içerir. `"Doom,FPS,doom.png,Fast, brutal shooter"` satırında açıklama `"Fast"` olarak kaydedilir ve geri kalanı hatasız kaybolur.
- **Öneri:**
  - En az yol: `line.Split(',', 4)` kullanılmalı. Böylece son alan (açıklama) virgülleri korur.
  - Daha iyisi: gerçek bir CSV ayrıştırıcı (CsvHelper veya `Microsoft.VisualBasic.FileIO.TextFieldParser`) kullanılmalı.
  - En iyisi: API sözleşmesi `List<string>` yerine yapılandırılmış bir DTO listesi (`List<GameImportDto>`) almalı. Ham satır göndermek JSON API'de gereksiz bir ayrıştırma katmanı ekliyor.

---

## 🟡 Küçük / Kod kalitesi

### 5. Belirsiz hata mesajı
**Dosya:** `Services/GameService.cs:153-156`
- **Sorun:** "Eksik isim" ve "tekrar eden isim" aynı mesajla bildiriliyor.
- **Neden sorun:** Kullanıcı hangi satırı nasıl düzelteceğini bilemiyor.
- **Öneri:** İki durum ayrılmalı, tekrar durumunda ismin kendisi de mesaja eklenmeli: `$"Line {lineNumber}: duplicate game name '{name}'."`

### 6. Varsayılan değerler tutarsız (`null` ile `string.Empty`)
**Dosya:** `Services/GameService.cs:163-164`
- **Sorun:** Eksik `Img` için `null`, eksik `Description` için `string.Empty` atanıyor.
- **Neden sorun:** Aynı türden eksik veri farklı temsil ediliyor. Bu, sorguları ve istemci tarafını zorlaştırıyor. `Game.Img` nullable değilse NRT uyarısı da çıkar.
- **Öneri:** Mevcut `CreateGame` akışındaki varsayılanlarla uyumlu tek bir kural seçilmeli. Boş string'den sonra trim yapılınca `""` kalıyorsa bu durum da ele alınmalı.

### 7. İstek boyutu yalnızca satır sayısıyla sınırlanıyor
**Dosya:** `Controllers/GamesController.cs:51-54`
- **Sorun:** `MaxImportLines` kontrolü model binding'den sonra yapılıyor ve satır uzunluğunu sınırlamıyor.
- **Neden sorun:** 500 satır sınırı var, ama her satır çok uzun olabilir. Ayrıca gövdenin tamamı belleğe zaten okunmuş durumda.
- **Öneri:** Uç noktaya `[RequestSizeLimit(...)]` eklenmeli. İsteğe bağlı olarak satır ve alan başına uzunluk doğrulaması yapılmalı (ör. isim en fazla N karakter).

### 8. Yetkilendirme yok (bağlamdan doğrulanamadı)
**Dosya:** `Controllers/GamesController.cs:43-44`
- **Sorun:** Toplu yazma yapan uç noktada `[Authorize]` veya rol kontrolü görünmüyor.
- **Neden sorun:** Diğer uç noktalarda da yoksa bu proje genelindeki bir eksik. Yine de toplu içe aktarma, tekil create işleminden daha yüksek riskli bir yetki.
- **Öneri:** Proje politikası doğrulanmalı. Gerekiyorsa yalnızca yönetici rolüne açılmalı.

### 9. Test eksik
- **Sorun:** Diff'te `ImportGamesAsync` için test yok.
- **Öneri:** Şu durumlar için birim testleri eklenmeli:
  - boş veya boşluklu satırların atlanması,
  - satır numaralarının doğruluğu,
  - büyük/küçük harf farkı olan tekrarlar,
  - eksik genre'da `DefaultGenre` kullanılması,
  - virgül içeren açıklama,
  - Mongo yazma hatasının yanıta yansıması.

  Madde 1 bu testlerle yakalanırdı.

---

## Olumlu noktalar
- Hem controller'da hem serviste null ve boş liste kontrolü var (`ArgumentNullException.ThrowIfNull`).
- Satır numaraları boş satırlar atlansa bile doğru veriliyor (1 tabanlı, orijinal indeks).
- Sabitler (`MaxImportLines`, `DefaultGenre`) magic number veya string yerine adlandırılmış.
- `GameImportResult`, `IReadOnlyList` kullanan değişmez bir `record`. Bu iyi bir sözleşme.

## Öncelik sırası
1. **#1** `await` eklenmeli ve hata yönetimi yapılmalı (merge'i engelleyen sorun).
2. **#2** Mevcut kayıtlarla tekillik kararı verilmeli; yorum satırları kaldırılmalı.
3. **#3, #4** Girinti düzeltilmeli, ayrıştırma sağlamlaştırılmalı.
4. Diğerleri: iyileştirme.