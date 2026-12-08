# Rapor biçimi

## Özet
- Bulgu sayısı: Kritik N, Önemli N, Öneri N, Soru N
- En önemli 3 bulgu (tek satır)

## Bulgular
Önem sırasına göre. Her bulgu:

### [Önem] Kısa başlık
- **Yer:** `dosya:satır`
- **İlke:** `<Bölüm adı> › <Alt başlık adı>`, kitaptaki adlarla, numarasız (ör. `Defensive Programming › Assertions`). Tek bir birincil alt başlık.
- **Ayrıca:** (isteğe bağlı) bulguya değen başka alt başlıklar, aynı biçimde, en fazla iki
- **Gördüğüm:** diff'teki somut durum
- **Neden sorun:** bu kodda neye yol açar
- **Öneri:** somut değişiklik (gerekirse kısa kod)

Önem seviyeleri:
- **Kritik:** yanlış davranış, veri kaybı, güvenlik, yutulan hata
- **Önemli:** bakımı ya da okunmayı belirgin zorlaştırıyor, yakın gelecekte hata üretir
- **Öneri:** iyileştirme; kalsa da çalışır
- **Soru:** emin değilim, yazarın niyetini soruyorum

## İlkeye bağlanmayan doğruluk bulguları
Code Complete alt başlığına bağlanmayan ama kodun yanlış çalışmasına yol açan bulgular. Her biri `### [Önem] Kısa başlık` ile başlar, sonra Yer, Gördüğüm, Neden sorun, Öneri. Bu bölümdeki bulgular Özet'teki sayılara dahildir. Yoksa "Yok" yaz.

## Kapsam
| Bölüm | Durum | Bulgu |
|---|---|---|
| High-Quality Routines | çalıştı | 3 |
| Controlling Loops | atlandı: diff'te döngü yok | - |

Bölüm ve alt başlıklar raporda numarayla değil kitaptaki adlarıyla yazılır; okuyan geliştirici numarayı kitapta aramak zorunda kalmamalı. Bu, tablonun altındaki "Review dışı" notu için de geçerlidir.

Bulgu sütununda yalnız sayı ya da `-` olur: sayı, gövdede birincil İlke'si o bölümün alt başlığı olan bulguların sayısıdır ("Ayrıca" satırları sayılmaz, hücreye not eklenmez). "atlandı" satırında her zaman `-` yazılır.

Review dışı: süreç ve kişisel konuları anlatan bölümler (ör. Debugging, Collaborative Construction, Personal Character).
