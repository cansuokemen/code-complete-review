# Code Review: S6.diff (Games Import)

**Özet:** Diff, satır tabanlı toplu oyun içe aktarma uç noktası (`POST api/games/import`) ekliyor. En ciddi sorun, veritabanı yazma işleminin `await` edilmemesi. Bu yüzden istemci, yazma başarısız olsa bile başarılı yanıt alıyor. Ayrıca veritabanında zaten bulunan kayıtlar için mükerrer kontrolü yorum satırına alınmış, CSV ayrıştırması da veri kaybına yol açıyor.

Satır numaraları, diff hunk başlıklarından hesaplanan **yeni dosya** satırlarıdır.

---

## 🔴 Kritik

### 1. `InsertManyAsync` await edilmiyor (fire-and-forget)
**Dosya:** `Services/GameService.cs:245`

**Sorun:** `_games.InsertManyAsync(accepted);` çağrısının dönüş değeri `await` edilmiyor ve görmezden geliniyor.

**Neden sorun:**
- Metot, ekleme tamamlanmadan `GameImportResult(accepted.Count, errors)` döndürüyor. İstemci "N kayıt içe aktarıldı" yanıtını alıyor, ama yazma henüz bitmemiş ya da hiç gerçekleşmemiş olabilir.
- Mongo'dan gelen hatalar (bağlantı, duplicate key, doğrulama) gözlemlenmeyen bir Task içinde kayboluyor. Ne loglanıyor ne de istemciye iletiliyor.
- Ordered insert'te hata ortada çıkarsa kayıtların bir kısmı yazılıyor, `Imported` sayısı ise yanlış kalıyor.
- İstek bittikten sonra DI scope'u kapanırken işlem hâlâ sürüyor olabilir.
- Derleyici CS4014 uyarısı veriyor. Metotta başka `await` olmadığı için CS1998 uyarısı da çıkıyor ("async metot senkron çalışıyor").

**Öneri:**
```csharp
if (accepted.Count > 0)
{
    await _games.InsertManyAsync(accepted);
}
```
Kısmi başarıyı raporlamak gerekiyorsa `MongoBulkWriteException` yakalanmalı. `Imported` değeri, eklenmek istenen sayıdan değil, gerçekten eklenen sayıdan hesaplanmalı.

---

## 🟠 Önemli

### 2. Veritabanındaki mevcut oyunlara karşı mükerrer kontrolü devre dışı (yorumda kalmış kod)
**Dosya:** `Services/GameService.cs:240-241`

**Sorun:** Var olan oyunları eleyen kod yorum satırına alınmış. Mükerrer kontrolü yalnızca aynı istek içinde yapılıyor (`seenNames`).

**Neden sorun:**
- Aynı dosya iki kez içe aktarılırsa bütün oyunlar ikinci kez ekleniyor. Hata mesajı "missing or duplicate game name" olduğu için kullanıcı mükerrerlerin her durumda reddedildiğini düşünüyor.
- Yorumdaki kod eski hâliyle geri açılırsa da tutarsız çalışır. `seenNames` büyük/küçük harfe duyarsız (`OrdinalIgnoreCase`), ama `e.Name == g.Name` duyarlı. Ayrıca elenen kayıtlar `errors` listesine eklenmiyor, yani sessizce düşüyor.
- Yorumda kalmış ölü kod, bakım sırasında kafa karıştırıyor.

**Öneri:**
- Kontrolü gerçekten uygulayın: `Builders<Game>.Filter.In(g => g.Name, seenNames)` ile mevcut oyunları çekin. Karşılaştırmayı aynı comparer ile yapın ve elenen her satır için `errors` listesine bir mesaj ekleyin.
- Asıl güvenceyi veritabanı katmanında sağlayın: `Name` alanına case-insensitive collation ile unique index koyun. Bu, eşzamanlı importlarda oluşabilecek yarış durumunu da kapatır.
- Kontrol kasıtlı olarak kaldırıldıysa yorumdaki kodu silin.

### 3. Naif `Split(',')`: açıklamadaki virgüller sessizce veri kaybına yol açıyor
**Dosya:** `Services/GameService.cs:212`, `:236`

**Sorun:** Satır her virgülden bölünüyor ve `Description` olarak yalnızca `parts[3]` alınıyor.

**Neden sorun:** `"Hades,Roguelike,img.png,Fast, stylish, replayable"` gibi bir satırda açıklama `"Fast"` olarak kaydediliyor, geri kalanı hata verilmeden atılıyor. Ad ya da tür alanında tırnaklı bir virgül varsa alanlar kayıyor. Fazla sütunlar için de herhangi bir uyarı yok.

**Öneri:** En azından `line.Split(',', 4)` kullanın, böylece son alan virgülleri korur. Daha iyi çözüm, tırnak desteği olan bir CSV ayrıştırıcısı (ör. CsvHelper) kullanmak. Beklenenden fazla alan gelirse hata ya da uyarı üretin.

---

## 🟡 Orta / Okunabilirlik

### 4. Yanıltıcı girinti: `name = name.Trim();` `if` bloğunun içindeymiş gibi görünüyor
**Dosya:** `Services/GameService.cs:221-223`

**Sorun:**
```csharp
if (string.IsNullOrWhiteSpace(genre))
    genre = DefaultGenre;
    name = name.Trim();
```
Süslü parantez olmadığı için `name = name.Trim();` koşulsuz çalışıyor, ama girinti onu `if` gövdesinin parçası gibi gösteriyor.

**Neden sorun:** Şu anki davranış doğru, çünkü trim her durumda yapılıyor. Ancak kod okuyanı yanıltıyor (Apple'ın "goto fail" hatasındaki kalıp). Biri bunu "düzeltmek" için süslü parantez eklerse, trim yalnızca türü boş satırlarda çalışır. O durumda `" Doom"` ile `"Doom"` farklı isimler sayılır, mükerrer kontrolü bozulur ve boşluklu isimler veritabanına yazılır.

**Öneri:** Trim işlemlerini ayrıştırma anında yapın ve tek satırlık `if`'lerde de süslü parantez kullanın:
```csharp
string name = parts[0].Trim();
string genre = parts[1].Trim();
if (genre.Length == 0)
{
    genre = DefaultGenre;
}
```
Bu şekilde satır 234'teki `genre.Trim()` çağrısı da gereksiz hale gelir.

### 5. Hata mesajı iki farklı durumu birleştiriyor
**Dosya:** `Services/GameService.cs:225-229`

**Sorun:** Boş ad ve mükerrer ad için aynı mesaj üretiliyor: "missing or duplicate game name".

**Neden sorun:** Kullanıcı hangi satırda neyi düzelteceğini anlayamıyor. Mükerrer durumda ilk geçtiği satır da belirtilmiyor.

**Öneri:** İki koşulu ayırın, örneğin `"Line 7: duplicate game name 'Doom' (first seen on line 3)."`.

### 6. Opsiyonel alanlarda tutarsız varsayılan değerler
**Dosya:** `Services/GameService.cs:235-236`

**Sorun:** `Img` alanı yoksa `null` atanıyor, alan var ama boşsa `""` atanıyor. `Description` için ise her iki durumda `string.Empty` kullanılıyor.

**Neden sorun:** Aynı anlamdaki "değer yok" durumu veritabanında üç farklı biçimde (`null` ve `""` dahil) saklanıyor. Bu da sorgularda ve istemci tarafında beklenmedik davranışa yol açıyor.

**Öneri:** Boş ya da eksik değerleri tek bir temsile normalize edin, örneğin `string.IsNullOrWhiteSpace(x) ? null : x.Trim()`.

---

## 🟢 Küçük / Nit

### 7. Alan uzunluğu ve içerik doğrulaması yok
**Dosya:** `Services/GameService.cs:219-237`

Satır sayısı 500 ile sınırlanmış, ama tek bir satırın uzunluğu ya da ad, tür ve görsel URL'si için bir sınır yok. Böylece çok büyük stringler doğrudan veritabanına yazılabiliyor. `Img` için de URL biçimi doğrulanmıyor. Öneri: alan bazında maksimum uzunluk ve `Img` için `Uri.TryCreate` kontrolü ekleyin. `CreateGame` uç noktasında model doğrulaması varsa aynı kurallar burada da uygulanmalı.

### 8. Boş satırlar sessizce atlanıyor
**Dosya:** `Services/GameService.cs:207-210`

Bu kabul edilebilir bir davranış, ama sonuçta görünmüyor. İstemci gönderdiği satır sayısını `Imported + Errors.Count` ile karşılaştırınca fark çıkıyor. İsterseniz sonuca `Skipped` sayısı ekleyin.

### 9. Kısmi başarıda her zaman `200 OK` dönülüyor
**Dosya:** `Controllers/GamesController.cs:68-69`

Hiçbir satır kabul edilmese bile (`Imported == 0`, bütün satırlar hatalı) yanıt `200 OK`. Bu sözleşme istenen davranış olabilir, ama `Imported == 0 && Errors.Count > 0` durumunda `400` (ya da `422`) dönmek ya da davranışı API dokümantasyonunda açıkça belirtmek daha anlaşılır olur.

### 10. Satır limiti yalnızca controller katmanında
**Dosya:** `Controllers/GamesController.cs:12`, `:63-66`

`ImportGamesAsync` public bir servis metodu, ama 500 satır sınırını yalnızca controller uyguluyor. Servis başka bir yerden çağrılırsa sınır geçerli olmaz. Sınırı servise taşımayı ya da servis içinde de kontrol etmeyi düşünün. Ayrıca `[FromBody] List<string>`, limit kontrolünden önce bütün gövdeyi belleğe okuyor. Bunun için request body boyut sınırı (`[RequestSizeLimit]`) eklemek faydalı olur.

---

## Öncelik sırası
1. **#1** `await` eksikliği: hatalar kayboluyor ve istemciye yanlış başarı bildiriliyor. Mutlaka düzeltilmeli.
2. **#2** Veritabanında mükerrer kontrolünün olmaması ve yorumda kalmış kod.
3. **#3** CSV ayrıştırmasındaki sessiz veri kaybı.
4. **#4** Yanıltıcı girinti: davranış şu an doğru, ama ileride hataya yol açması çok olası.

Not: Yerel repo bağlamı olmadığı için `Game` modelinin alan tipleri, yetkilendirme (diğer uç noktalarda `[Authorize]` var mı) ve mevcut index'ler doğrulanamadı.