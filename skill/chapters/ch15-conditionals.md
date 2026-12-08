# 15 Using Conditionals

## 15.1 if Statements
**Neye bakılır**
- if ile else dallarının ikisinde de aynı satır (aynı çağrı, aynı atama, aynı log) var mı? Ortak kısım koşulun önüne ya da arkasına alınabiliyorsa dallar yalnızca farkı taşımalı.
- Normal (beklenen) yol okunurken kolayca takip edilebiliyor mu? Asıl iş önce gelmeli, hata ve kenar durumları guard clause ile başta elenmeli ya da else tarafında kalmalı.
- Boş if gövdesi ile yalnızca else'te iş yapan yapı var mı? Koşul ters çevrilerek tek dal yazılabilir.
- Uzun `if / else if` zincirinde her durum ele alınmış mı, en sondaki else beklenmeyen değeri yakalıyor mu, yoksa sessizce hiçbir şey yapmıyor mu?
- Eşitlik ve sınır karşılaştırmaları doğru mu (`<` yerine `<=`, `>` yerine `>=`)? Sınır değerinin hangi dala düştüğü açık mı?
**C# sinyalleri**
- İki dalda da aynı `_logger.LogX(...)`, `await SaveAsync()`, `return result;` ya da aynı alan ataması; yalnızca bir argüman farklı
- `if (x) { } else { DoWork(); }` ya da `if (cond) { /* yok */ }`
- `if (flag == true)`, `if (flag == false)`, `return cond ? true : false;`
- `if (a) return true; else return false;` yerine doğrudan `return a;` yazılabilir
- `else if` zinciri bir enum ya da string üzerinde dallanıyor ve son else yok
- Asıl iş en içteki else'in içinde, hata dalları dışta ve uzun
- Birden çok seçimi tek ifadede yapan iç içe ternary (`a ? x : b ? y : z`); if/else ya da switch expression daha açık
**Komşu başlıklardan ayrım:** Dallardaki ortak satırları dalın önüne ya da arkasına almak 15.1; ortak bloğu ayrı bir routine'e çıkarmak 7.1. Bool değerin gereksiz yere `true`/`false` ile karşılaştırılması 15.1'dir (12.5 değil). Bileşik koşulun ve ifade içindeki çift olumsuzluğun sadeleştirilmesi 19.1, olumsuz kurulmuş bool adı 11.2'dir. İç içe ternary'nin tek satıra sıkıştırılması (yerleşim) 31.5, seçim mantığının kendisi 15.1.
**Bulgu sayılmaz**
- Dallarda benzer görünen ama farklı nesne ya da farklı sırayla çalışan satırlar (öne almak davranışı değiştirir)
- Düz guard clause dizisi: `if (x is null) return;` ardından `if (!enabled) return;` gibi tek seviyeli erken çıkışlar
- Okunurluğu artıran kısa ternary (`var label = isOk ? "OK" : "FAIL";`)
- Tek satırlık ortak log, dallar başka açılardan zaten tamamen farklıysa ve öne alınması log sırasını bozacaksa
**Önem ipucu:** Yanlış sınır karşılaştırması ya da sessizce düşen son else Kritik; iki dalda tekrarlanan ifade ve tersine okunan koşul Önemli; `== true` ve benzeri biçim konuları Öneri

## 15.2 case Statements
**Neye bakılır**
- Bir enum, durum kodu ya da tip üzerinde dallanan switch, beklenmeyen değeri yakalayan bir default dalına sahip mi? Enum'a ileride yeni üye eklendiğinde ne olacağı belli mi?
- Durumların sırası anlamlı mı (sık olan önce, alfabetik ya da sayısal sıra)? Okuyan aradığı dalı kolay buluyor mu?
- Her case dalı kısa mı? Uzun dallar ayrı metoda alınmalı; switch bir dağıtım tablosu gibi okunmalı.
- Switch'in ifade ettiği şey bir eşlemeyse (değer → değer), switch expression yeterli mi? Uzun eşlemenin tabloya çevrilmesi 18.1'in konusudur.
- default dalı, tanınmayan bir girdiyi gerçekten hata olarak mı ele alıyor, yoksa bir "olağan" durumu temsil etmek için kötüye mi kullanılıyor?
**C# sinyalleri**
- Enum üzerinde `switch (state) { case A: ...; case B: ...; }` ve `default:` yok; değer gelmezse metot sessizce devam ediyor
- `default: break;` ya da `default: return null;` ile tanınmayan değerin yutulması; `throw new ArgumentOutOfRangeException(nameof(x), x, null)` ya da `UnreachableException` beklenir
- Switch expression'da `_ => default` ya da `_ => 0` gibi her şeyi yutan son kol
- Birden çok case dalında aynı kod tekrar ediyor; `case A: case B:` ya da `A or B =>` ile birleştirilebilir
- `when` koşulları birbiriyle örtüşüyor ve sıra yüzünden bir kol hiç çalışmıyor
- Tip üzerinde dallanma (`case FooEvent f:`, `if (x is SqlServerProvider)`) yeni tip eklendikçe büyüyecek; polimorfizm daha uygun olabilir
**Komşu başlıklardan ayrım:** Enum üzerindeki switch'in `default` dalı ve tanınmayan değerin yutulması 15.2'dir (12.6 ve 8.2 değil). Her kolu yalnızca bir değer döndüren uzun switch'in tabloya çevrilmesi 18.1, tipe göre handler seçen switch'in delegate/strateji tablosuna çevrilmesi 18.5'tir; polimorfizm önerisi 15.2'de kalır.
**Bulgu sayılmaz**
- Tüm enum üyelerini kapsayan switch expression: derleyici eksik kol için CS8509 uyarısı verir ve projede uyarılar hata sayılıyorsa ayrıca default istenmez
- `_ => throw new ArgumentOutOfRangeException(...)` ile biten switch expression
- `[Flags]` olmayan, iki üç sabit değerli ve kapalı (dışarıdan genişlemeyen) bir küme üzerinde basit dallanma, değerlerin hepsi ele alınmışsa
- Pattern matching ile yazılmış kısa, tek amaçlı switch (`x switch { null => ..., string s => ..., _ => ... }`)
**Önem ipucu:** Enum üzerinde default'u olmayan ya da tanınmayan değeri yutan switch Önemli, değer veri kaybına ya da yanlış duruma yol açıyorsa Kritik; uzun case dalları ve sıra Öneri
