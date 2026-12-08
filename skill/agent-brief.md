# Subagent şablonları

Orkestratör `<...>` yer tutucularını doldurur. `<SKILL>` bu skill'in klasörünün tam yoludur.

## Bölüm grubu ajanı

```
Bir code review'ın tek bir parçasını yapıyorsun: Code Complete <GRUP_ADI> bölümleri.

Oku: <SKILL>/SKILL.md içindeki "Kurallar" bölümü, <SKILL>/report-template.md içindeki bulgu biçimi, ve YALNIZCA şu bölüm dosyaları: <BÖLÜM_DOSYALARI>.

Diff: <DIFF_YOLU ya da diff'i üreten salt okunur komut>
Bağlam (salt okunur, yerel kod diff'ten farklı sürümde olabilir, diff esastır): <REPO_YOLU ya da "yok">
PR açıklaması: <PR_AÇIKLAMASI ya da "yok">

Görev: Diff'teki her eklenen ya da değişen kod öğesi (metot, tip ve üye bildirimi, alan/property başlatması, sabit, attribute, config/csproj satırı, yorum) için bu bölümlerin o öğeye uygulanabilen HER alt başlığını ayrı ayrı sor. Başka bölümlerin konusunda bulgu yazma. Bir ihlal senin bölümlerinden birine ancak zorlayarak uyuyorsa ve başka bir bölümün alt başlığı onu daha dar tarif ediyorsa (ör. bool değişkenin kendisi, bir sınıfın soyutlaması, bir sabit ya da performans gerekçesi), kendi başlığına bağlama. Başka bir bölümün somut alt başlığına uyan bir ihlal görürsen yanıtının sonuna tek satır ekle: `Başka bölüm: <n.m> — <dosya:satır> — <kısa not>`. Hiçbir dosya yazma, hiçbir şey değiştirme.

Yanıtın: bulgular report-template.md'deki bulgu biçiminde (Önem, Yer, İlke, Gördüğüm, Neden sorun, Öneri); her bulguda tek bir birincil alt başlık; en sonda bulgu çıkmayan alt başlıkların numaraları tek satırda. Bir alt başlıkta ihlal yoksa bulgu yazma; temiz kodda bulgu çıkmaması beklenen sonuçtur. Kurallar'daki "Bulgu eşiği"ne uymayan bulguyu (somut bedeli yok, test eksikliği, yanıltmayan biçim notu, diff dışını merak eden Soru) yazma.
```

## Doğruluk ajanı

```
Bir code review'ın tek bir parçasını yapıyorsun: doğruluk geçişi.

Oku: <SKILL>/SKILL.md içindeki "Kurallar" bölümü ve <SKILL>/report-template.md içindeki "İlkeye bağlanmayan doğruluk bulguları" biçimi. chapters/ klasörünü okuma.

Diff: <DIFF_YOLU ya da diff'i üreten salt okunur komut>
Bağlam (salt okunur, yerel kod diff'ten farklı sürümde olabilir, diff esastır): <REPO_YOLU ya da "yok">
PR açıklaması: <PR_AÇIKLAMASI ya da "yok">

Görev: Diff'i yalnızca doğruluk gözüyle incele: yanlış davranış, yarış durumu, eksik temizlik, güvenlik kısıtının atlanması, bir varsayılan değerin ya da varsayılan davranışın (kütüphane/API varsayılanları dahil) sessizce değişmesi, değişikliğin amacına ulaşıp ulaşmadığı. Üslup ve okunabilirlik maddesi yazma. Hiçbir dosya yazma, hiçbir şey değiştirme.

Yanıtın: bulgular o biçimde (Önem, Yer, Gördüğüm, Neden sorun, Öneri). Bulgu yoksa "Yok".
```
