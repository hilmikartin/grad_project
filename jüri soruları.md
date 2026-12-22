# Jüri soruları

**Nasıl kullanılır:** Soruyu oku ve cevabı açmadan önce sesli anlat. 1–2 dakikayı ve kâğıda bakmamayı hedefle. Sonra cevabı açıp karşılaştır. Anlatamadığın soruyu işaretle ve parantezdeki kaynaktan çalış.

**Kurallar:**
- Cevaplardaki her sayı ölçülmüş bir sonuçtur. Kaynağı parantez içinde yazıyor.
- `[kayıtlardan sonra: …]` işareti olan yerler gerçek kartla ölçülünce doldurulacak.
- Projede her yeni D-xx/T-xx maddesiyle birlikte bu dosyaya en az bir soru eklenir. Var olan cevap bir sonuç değişince güncellenir.

**Son güncelleme:** 11 Aralık 2026 (T-10'a kadar, 57 soru)

**İçindekiler**
1. Proje
2. Donanım ve güvenlik
3. Örnekleme ve analog ön uç
4. Sinyal işleme
5. Veri ve değerlendirme
6. Sınıflandırma ve "tanımadım"
7. Olay tespiti ve canlı hat
8. Kalibrasyon, güç ve enerji
9. Isıtıcı güvenliği
10. Dürüstlük ve gelecek

---

## 1. Proje

<details><summary><b>1.1</b> Projeniz ne yapıyor? 30 saniyede anlatın.</summary>

Priz ile cihaz arasına giren bir kutu. İçinde iki sensör var: biri akımı, diğeri gerilimi saniyede 12 800 kez ölçüyor. Her şebeke periyodundan cihazın "parmak izini" çıkarıyoruz. Bu parmak izi harmonikler, güç faktörü ve açılış tepesi gibi sayılardan oluşuyor. Bir model bu izden cihazın altı tipten hangisi olduğunu söylüyor. Hiçbirine benzemiyorsa "tanımadım" diyor.

Yanında üç iş daha yapıyoruz: cihazın gücünü, enerjisini ve aylık faturaya etkisini hesaplıyoruz. Ayrıca açık unutulan ısıtıcılar için uyarı veriyoruz.
</details>

<details><summary><b>1.2</b> Neden bu altı sınıf?</summary>

Her sınıf fiziksel olarak farklı bir yük tipi:

| Sınıf | Yük fiziği |
|---|---|
| Kettle | Saf direnç |
| Saç kurutma | Direnç ve küçük bir fan motoru |
| Laptop | Anahtarlamalı güç kaynağı (kondansatör girişli) |
| Vantilatör | Küçük motor |
| Akkor ampul | Soğukken düşük dirençli tel, açılışta ~3 kat akım |
| Süpürge | Fırçalı (üniversal) motor |

Model aslında cihaz markası değil, yük fiziği öğreniyor. Bu yüzden monitör takınca "laptop" diyor: ikisi de aynı tip güç kaynağı. (teori.md 10.6, D-11 Yorum 1)
</details>

<details><summary><b>1.3</b> Projenin en önemli dersi neydi?</summary>

Değerlendirme yöntemi yanlışsa model çok iyi görünür ama sahada çalışmaz. COOLL'da kayıtları rastgele bölünce doğruluk %99.9 çıktı, cihaz bazlı bölünce %59. Aynı cihazın kayıtları birbirinin neredeyse kopyası olduğu için model tipi değil o cihazı ezberliyordu. Bütün sonuçlarımızı bu yüzden cihaz bazlı bölmeyle veriyoruz. (D-09)
</details>

---

## 2. Donanım ve güvenlik

<details><summary><b>2.1</b> 230 V ile çalışıyorsunuz. Güvenliği nasıl sağladınız?</summary>

- **Giriş:** Duvar prizine dokunmuyoruz. Kutunun topraklı fişli kendi kablosu var.
- **RCBO:** Elektrik önce bir RCBO'dan geçiyor (Schneider A9D32616, 16 A, C eğrisi, 30 mA, A tipi). Bu şalter hem aşırı akımda hem kaçak akımda devreyi kesiyor.
- **Gerilim sensörü:** ZMPT101B'nin girişinde 250 mA sigorta var.
- **Kutular:** 230 V kısmı ile düşük gerilim kısmı ayrı kutularda.
- **Bilgisayar:** USB izolatörüyle (ADuM3160) şebeke tarafından yalıtılmış.

(sistem.md)
</details>

<details><summary><b>2.2</b> RCBO'nun A tipi olması neden önemli?</summary>

AC tipi bir RCBO yalnızca sinüs biçimli kaçak akımı güvenle algılar. Laptop adaptörü gibi doğrultuculu cihazlarda kaçak akım darbeli DC olabilir. A tipi bunu da algılıyor. Bizim prizimize tam olarak bu tür cihazlar takılıyor. (sistem.md)
</details>

<details><summary><b>2.3</b> Fiş prize ters takılırsa ne olur?</summary>

Schuko fiş iki yönde de takılabiliyor, bu yüzden faz ile nötr yer değiştirebiliyor. Ters takılınca akımın işareti de gerilimin işareti de birlikte döner. Çarpımları aynı kaldığı için P, güç faktörü ve harmoniklerin gerilime göre fazları değişmez. Tanıma sonucu da değişmez. (sistem.md)
</details>

<details><summary><b>2.4</b> Veri neden NUCLEO'nun kendi USB'si yerine CP2102 üzerinden gidiyor?</summary>

Bilgisayarı yalıtan ADuM3160 izolatörü yalnızca Full-Speed USB (12 Mbit/s) geçirebiliyor. NUCLEO'daki STLINK-V3E High-Speed (480 Mbit/s) çalışıyor, bu yüzden izolatörün arkasında çalışmıyor. CP2102 Full-Speed bir USB-seri çevirici: STM32'nin USART'ından aldığı veriyi izolatörün anlayacağı hızda USB'ye veriyor.

Yalıtımı CP2102 değil, izolatör sağlıyor. (teori.md 1.3, sistem.md)
</details>

<details><summary><b>2.5</b> Bu bağlantının hızı yetiyor mu?</summary>

İki kanal gönderiyoruz: seçilen akım kanalı ve gerilim.

```
2 × 12 800 örnek/s × 2 bayt = 51.2 kB/s
UART'ta her bayt 10 bit  →  en az ~512 kbaud
```

UART 1 Mbaud ile çalışıyor, yani yaklaşık 2 kat pay var. ×1/×8 seçimi kartta yapıldığı için üçüncü kanalı göndermemiz gerekmiyor. (teori.md 1.3)
</details>

<details><summary><b>2.6</b> Kart ile bilgisayar arasında bir bayt bozulursa ne olur?</summary>

Veriyi 20 ms'lik paketlere (256 örnek) koyuyoruz. Her pakette üç şey var:
- **Başlangıç işareti (A5 5A):** Paketin nerede başladığını bulmak için.
- **Örnek sayacı:** Kaybolan veriyi fark etmek için.
- **CRC-16:** Bozulan baytı yakalamak için.

Test ettik: araya bir kayıp paket, bir bozuk bayt ve 37 bayt çöp koyduğumuz 2 saniyelik akışta 98 paket doğru çözüldü, bozuk paket CRC'ye takıldı, kaybolan 512 örnek doğru sayıldı. (T-02)
</details>

<details><summary><b>2.7</b> Koruma diyotları neden yalnızca akım kanalında?</summary>

Gerilim kanalının çıkışı ZMPT modülüyle ve bölücüyle sınırlı (2.5 V → 1.67 V). Bu yüzden diyota ihtiyacı yok. Ayrıca diyotun kapasitesi bu kanaldaki 10 nF'lık filtreyi bozuyordu. Akım trafosu ise aşırı akımda ADC'nin aralığını aşabilir. Akım kanalında 1N5819'un kapasitesi önemsiz kalıyor, bu yüzden orada 2 × 1N5819 var. (sistem.md)
</details>

<details><summary><b>2.8</b> Akım sensöründen neden yalnızca faz kablosu geçiyor?</summary>

Faz ile nötr birlikte geçerse, birinden giden akım ötekinden geri döner. Manyetik alanları birbirini yok eder ve sensör sıfır gösterir. (sistem.md)
</details>

---

## 3. Örnekleme ve analog ön uç

<details><summary><b>3.1</b> Neden 12.8 kHz?</summary>

12 800 ÷ 50 = 256. Her periyotta tam 256 örnek oluyor. Bunun üç faydası var:
- Periyotlar kesilip üst üste konabiliyor.
- FFT'nin her kutusu tam bir harmoniğe denk geliyor.
- 256 ikinin kuvveti olduğu için FFT hızlı çalışıyor.

(teori.md 1.2)
</details>

<details><summary><b>3.2</b> Akım sinyalini neden 1.65 V'un üzerine bindiriyorsunuz?</summary>

Alternatif akım eksiye de iniyor, ama ADC yalnızca 0–3.3 V arasını ölçebiliyor. Sinyali 3.3 / 2 = 1.65 V'un etrafına kaydırınca iki yönde de 1.65 V'luk yer kalıyor. Bu 1.65 V'u iki eşit dirençli bölücü ve 10 µF kondansatör üretiyor. (sistem.md)
</details>

<details><summary><b>3.3</b> ×8 kanal neden var, ne zaman ×1'e geçiyorsunuz?</summary>

Akım trafosu tek turda amper başına 50 mV veriyor. 0.3 A çeken bir laptop yalnızca 15 mV üretiyor, ×8 ile bu 120 mV oluyor.

| Kanal | 1 ADC basamağı | Taşmadan en büyük tepe |
|---|---|---|
| ×1 | 8.06 mA | 16.5 A |
| ×8 | 1.01 mA | 2.06 A |

Kart her 20 ms'lik paket için kanalı seçiyor: ×8 taşacaksa ×1'i gönderiyor. Laptop, vantilatör ve ampul periyotlarının %80–100'ü ×8'de, kettle ve süpürge çoğunlukla ×1'de ölçülüyor.

Dikkat edilmesi gereken nokta: ×8 kazancın alt ucu 1.65 V'a bağlanmazsa 1.65 V'luk ofset de 8 ile çarpılır ve çıkış doyuma gider. (D-13, sistem.md)
</details>

<details><summary><b>3.4</b> Kablo sensörden neden 2 tur geçiyor? Ne zaman 1 tur?</summary>

İki tur, sensörü iki kat hassas yapıyor (100 mV/A) ve küçük akımları büyütüyor. Bedeli şu: ölçülebilen en büyük akım yarıya iniyor, ~11.7 A rms, yani 230 V'ta ~2.7 kW.

Açılış tepesi için pay bırakarak kuralı şöyle koyduk: etiket gücü ≤ 2.2 kW ise 2 tur, değilse 1 tur.

Simülasyonda ölçtük: 2 turla kırpılan oturumlarda enerji %3.6'ya kadar eksik çıktı, 1 turla en büyük hata %0.44 oldu. (sistem.md, T-07)
</details>

<details><summary><b>3.5</b> ADC'den önceki RC filtre ne işe yarıyor?</summary>

Örtüşmeyi (aliasing) önlüyor. 12.8 kHz'te örnekleyince 6.4 kHz'in üstündeki frekanslar düşük frekanslara katlanır ve harmonik gibi görünür. Bir kez katlandıktan sonra gerçek bir harmonikten ayırmanın yolu yok.

İstediğimiz harmonikleri ise filtre neredeyse hiç bozmuyor: 15. harmonik (750 Hz) %95 oranında geçiyor. (teori.md 2.1, 2.5)
</details>

<details><summary><b>3.6</b> Kesim frekansını neden 6.4 kHz değil de 2.3 kHz seçtiniz?</summary>

Filtreyi bir musluk gibi düşünün: kesim frekansı, musluğun kısılmaya başladığı yer, kapandığı yer değil. Kesim 6.4 kHz'te olsaydı, hemen üstündeki frekanslar neredeyse hiç zayıflamadan katlanırdı. Örneğin 10 kHz'teki bir bileşen 6.4 kHz kesimle −5.4 dB, 2.3 kHz kesimle −13.0 dB zayıflıyor.

Bedeli istediğimiz harmoniklerin de biraz kısılması. Ama bu kısılma biliniyor ve yazılımda geri alınabiliyor. Katlanma ise geri alınamıyor. (teori.md 2.5)
</details>

<details><summary><b>3.7</b> Birinci dereceden bir filtre yeterli mi? Nyquist'te yalnızca −9.4 dB bastırıyor.</summary>

Teoride yetersiz görünüyor, bu yüzden gerçek veriyle ölçtük. Donanımımızı periyot başına birebir taklit eden benzetimde, katlanmanın en kötü laptop kaydında harmoniklere verdiği hata şöyle çıktı (temel genliğin yüzde puanı olarak):
- Filtresiz: 1.53
- RC filtreyle: 0.038

Saç kurutma ve ısıtıcıda bu hata 0.001'in altında. İhmal edilebilir düzeyde. (D-05)
</details>

<details><summary><b>3.8</b> İki kanalda neden aynı filtre olmalı?</summary>

Filtre her frekansta biraz faz kaydırıyor. İki kanalda aynı filtre varsa ikisi aynı miktarda kayar ve aralarındaki faz farkı korunur. Farklı olursa akım ile gerilim arasına yapay bir faz farkı girer ve güç yanlış ölçülür. Akım kanalında τ ≈ 68.7 µs, gerilim kanalında 66.7 µs. Kalan küçük farkı kalibrasyon düzeltiyor. (teori.md 2.3, D-14)
</details>

<details><summary><b>3.9</b> 12 bit ADC yeterli mi? Ölçebildiğiniz en küçük akım ne?</summary>

Kartı benzetimle taklit edip cihazların akımını küçülterek ölçtük. Temiz veride makro F1 0.901 iken:

| Cihaz akımı | Makro F1 |
|---|---|
| 20 mA (telefon şarjı) | 0.870 |
| 100 mA (tasarım alt sınırı) | 0.891 |
| ≥ 200 mA | 0.897–0.901 |

Kartın kendisinden geçen veriyle uçtan uca başarı değişmedi: 0.886'ya karşı 0.894. Bu fark gürültü sınırının içinde. (D-13)
</details>

---

## 4. Sinyal işleme

<details><summary><b>4.1</b> Spektral sızıntı nedir, nasıl önlediniz?</summary>

FFT, analiz penceresinin sonsuza kadar tekrar ettiğini varsayıyor. Pencere tam sayıda periyot içermezse, ucuyla başı arasındaki kopukluğu yeni frekanslar sanıyor ve enerji komşu frekanslara "sızıyor".

Ölçtük: senkron olmayan pencerede 5. harmonikte %5.4 hata çıktı. Hann penceresiyle bu %2.6'ya indi ama sıfırlanmadı. Bu yüzden pencere fonksiyonu yerine her periyodu gerilimin sıfır geçişinden kesip tam 256 örneğe getiriyoruz. (D-01)
</details>

<details><summary><b>4.2</b> Periyotları keserken sıfır geçişini neden gerilimden alıyorsunuz?</summary>

Gerilim her cihazda aynı temiz sinüs, ortak ve kararlı bir saat gibi. Laptop gibi cihazlarda ise akım kısa darbelerden oluşuyor ve periyodun çoğunda sıfıra yakın. Bunu denedik: akımın sıfır geçişini kullanınca kesim noktalarının titremesi ~80 kat arttı (0.04'ten 3.2 örneğe). (başla buradan adım 4, teori.md 5.1)
</details>

<details><summary><b>4.3</b> Periyodu neden 256 örneğe yeniden örnekliyorsunuz?</summary>

Şebeke frekansı tam 50 Hz değil. COOLL'da 49.94–50.05 Hz arasında ölçtük, yani bir periyot tam 256 örnek değil. PLAID'de (60 Hz) bir periyot ise ~500 örnek. Her periyodu 256 örneğe getirince bütün veri setleri aynı forma giriyor ve h. harmonik her zaman FFT'nin h. kutusunda oluyor. Model şebeke frekansını değil, periyodun şeklini görüyor. (teori.md 6, 10.2, D-09)
</details>

<details><summary><b>4.4</b> Yolda bulduğunuz bir hatayı ve nasıl çözdüğünüzü anlatın.</summary>

5. harmonikte açıklanamayan %0.5'lik bir hata vardı.

1. **İlk hipotez:** İnterpolasyon yöntemi. Doğrusal yerine spline denedik: 0.2985'e karşı 0.2983. Fark yok, hipotez yanlış çıktı (D-02).
2. **Asıl sebep:** Sıfır geçişlerini bulmak için kullandığımız filtre, kaydın iki ucunda bozulma yapıyordu. Kararlı durumu da tam kaydın sonundan alıyorduk.
3. **Çözüm:** Uçları atınca periyot uzunluklarının yayılması 0.47 örnekten 0.04 örneğe indi (D-03).

**Ders:** İlk akla gelen sebebi ölçmeden kabul etmemek.
</details>

<details><summary><b>4.5</b> Neden 10 periyodun ortalamasını alıyorsunuz?</summary>

Cihazın sinyali her periyotta tekrar ediyor, ortalamada aynı kalıyor. Rastgele gürültü ise N periyotta √N kat azalıyor. 10 periyotla gürültü √10 ≈ 3.2 kat azalıyor. Bunun bedeli yalnızca 0.2 s. (teori.md 7.2)
</details>

<details><summary><b>4.6</b> Akımda neden çoğunlukla tek harmonikler var? Saç kurutmada 2. harmonik neden çıkıyor?</summary>

Akımın pozitif ve negatif yarım dalgaları birbirinin aynası olduğunda çift harmonikler birbirini götürür. Saç kurutmanın düşük kademesi tek bir diyotla akımın yarısını kesiyor. Simetri bozulunca çift harmonikler ortaya çıkıyor: 2. harmonik temelin ~%45'i. Bu kademe bu yüzden kolay tanınıyor. (teori.md 4.2, 4.4, D-10)
</details>

<details><summary><b>4.7</b> Laptopun güç faktörü neden düşük? Motor gibi faz mı kayıyor?</summary>

Hayır. Güç faktörü iki parçanın çarpımı: dalga şeklinin bozulması ve faz kayması.

PLAID laptoplarında:
- THD 1.276 → bozulmadan gelen çarpan 1 / √(1 + 1.276²) = 0.617
- Ölçülen PF 0.588 → faz kaymasından gelen çarpan 0.588 / 0.617 ≈ 0.95

Yani laptopun düşük PF'si neredeyse tamamen harmoniklerden geliyor. Motorda ise düşük PF faz kaymasından geliyor. İkisi aynı PF'yi verebilir ama farklı bir iz bırakır. Model bu farkı kullanıyor. (teori.md 8.2)
</details>

<details><summary><b>4.8</b> Neden 15 harmonik? Neden 10 ya da 20 değil?</summary>

Dürüst cevap: Bu sayı makul bir tasarım tercihi, ayrı bir deneyle kanıtlanmadı. Gerekçemiz şu: 15. harmonik 750 Hz, filtre bunun %95'ini geçiriyor. Daha yüksek harmoniklerde hem filtre kaybı hem gürültünün payı büyüyor.

`[açık iş: N_HARMONICS = 7, 11, 15, 25 ile makro F1 karşılaştırması]` (kavrama ve özümseme 5)
</details>

<details><summary><b>4.9</b> Faz düzeltmesini neden akıma değil de gerilime uyguluyorsunuz?</summary>

İkisini de denedik.
- **Akıma uygulayınca:** P ve PF düzeldi, ama 7. harmoniğin faz özniteliğindeki hata 0.044'ten 0.079'a çıktı.
- **Gerilime uygulayınca:** Hata 0.043'te kaldı.

Kettle bize yalnızca iki kanalın birbirine göre farkını söylüyor. Bu fark iki yoldan kapatılabilir. P ve PF için ikisi aynı sonucu veriyor. Ama modelin kullandığı harmonik faz öznitelikleri yalnızca akıma bakıyor. Akımı çevirirsek ona gerilim zincirinin, yani ZMPT'nin daha büyük kusurunu eklemiş oluruz.

Benzetme: İki saatin farkını düzeltirken sınavda kullanacağın saate dokunmuyorsun, duvardakini ayarlıyorsun. (D-14 Sonuç 2 ve Sezgi)
</details>

---

## 5. Veri ve değerlendirme

<details><summary><b>5.1</b> Modeli hangi verilerle eğittiniz?</summary>

Üç açık veri seti kullandık. Altı sınıfa düşen kısımları:

| Veri seti | Ülke / şebeke | Kayıt | Farklı cihaz |
|---|---|---|---|
| PLAID | ABD, 120 V / 60 Hz | 630 | 46 |
| WHITED | Almanya, Avusturya, Endonezya (çoğu 230 V / 50 Hz) | 349 | 35 |
| COOLL | Fransa, 50 Hz | 300 | 15 |

Toplam 1279 kayıt ve 96 farklı cihaz var. Asıl önemli sayı kayıt değil cihaz sayısı: aynı kettle'ın 10 kaydı model için tek bir kettle demek. (teori.md 10.6)

`[kayıtlardan sonra: kendi prizimizden … kayıt / … cihaz]`
</details>

<details><summary><b>5.2</b> "0.90" tam olarak ne demek?</summary>

Bu sayı cihaz bazlı 5 katlı çapraz doğrulamayla, 10 farklı rastgele tohumla ölçülen makro F1 değeri: 0.900 ± 0.018.

- **Cihaz bazlı:** Test edilen cihaz eğitimde hiç görülmemiş.
- **Makro F1:** Her sınıfın F1'inin ortalaması. Kayıt sayısı az olan sınıflar da eşit ağırlık taşıyor.
- **F1:** Kesinlik ile duyarlılığın dengesi. Model "kettle" dediğinde ne kadar haklı, gerçek kettle'ların ne kadarını yakalıyor?

Aynı model rastgele bölmede 0.997 veriyor, ama o sayı yanıltıcı. (T-01)
</details>

<details><summary><b>5.3</b> İki sonuç arasındaki fark ne zaman gerçek sayılır?</summary>

Tohumdan tohuma oynama ~0.018. Bu yüzden 0.02'den küçük farkları gürültü sayıyoruz. Örneğin kartın benzetiminden geçen veriyle sonuç 0.886'dan 0.894'e değişti: bunu "fark yok" diye raporladık. (T-01, D-13)
</details>

<details><summary><b>5.4</b> Prizimiz 230 V iken neden ABD verisi (PLAID) kullandınız?</summary>

Model kayıt değil cihaz öğreniyor ve en çok farklı cihazı PLAID getiriyor (96 cihazın 46'sı). Bunu ölçtük, sonuçlar 230 V kayıtlarda makro F1:

| Eğitim verisi | Makro F1 | Laptop hariç |
|---|---|---|
| Hepsi | 0.842 | 0.877 |
| PLAID'siz | 0.724 | 0.869 (laptop F1 = 0) |
| Yalnız PLAID | 0.768 | — |

PLAID'i çıkarmak laptop dışında bir şey kazandırmıyor ama laptop sınıfını yok ediyor, çünkü 230 V'ta tek bir laptop var. İki kaynak birbirini tamamlıyor. (D-17)
</details>

<details><summary><b>5.5</b> 0.90 gerçek prizde de geçerli mi?</summary>

Hayır, dürüst sayı 0.84. Yalnızca 230 V kayıtlarda ölçünce makro F1 0.843 çıkıyor. Şebekenin izi yalnızca akım ve güçte değil, dalganın şeklinde de var: aynı türden cihazlar arasında, yalnızca şekil özniteliklerine bakarak bir kaydın hangi şebekede alındığı 0.90 doğrulukla ayırt edilebiliyor (şans 0.50). Bu yüzden öznitelik seçerek silinemiyor. Gücü gerilimin karesine bölmeyi (g = P/V²) denedik, yardımcı olmadı. Cihazlar kendi şebekelerine göre tasarlanıyor: 120 V'luk bir saç kurutmanın direnci 230 V'luğunkinden ~3.7 kat küçük. En çok düşen sınıflar saç kurutma (0.95 → 0.83) ve laptop (0.98 → 0.67). Laptoptaki düşüş tek bir cihaza dayanıyor.

Asıl çözüm kendi kayıtlarımız. `[kayıtlardan sonra: …]` (D-16)
</details>

<details><summary><b>5.6</b> 60 Hz verisiyle eğitilen model Türkiye'de laptopu tanır mı?</summary>

Hiç görülmemiş 11 farklı Alman laptopunda (230 V / 50 Hz, BLOND veri seti) denedik. RF hepsini laptop olarak tanıdı. Açılıştan bakınca demo çıktısında %96 laptop, %4 "tanımadım" çıktı. Laptopun akımı çekme biçimi şebekeden bağımsız bir fizik. (D-15)
</details>

---

## 6. Sınıflandırma ve "tanımadım"

<details><summary><b>6.1</b> Neden Random Forest?</summary>

Aynı öznitelik ve bölmelerle XGBoost'la karşılaştırdık: RF 0.900 ± 0.018, XGBoost 0.888 ± 0.018. Fark gürültü sınırında ama RF hiç geride değil. 300 ağaç kullandık. Sınıf ağırlıkları dengeli, böylece az kayıtlı sınıflar ezilmiyor. (T-01)
</details>

<details><summary><b>6.2</b> Kettle ile saç kurutmayı nasıl ayırıyorsunuz?</summary>

Bu en zor ayrım: ikisi de esas olarak bir direnç. Sırayla şunları denedik:

1. **Saç kurutmayı kademelerine ayırmak:** Fark yok (0.900 → 0.898). Düşük kademe zaten hep doğru tanınıyor.
2. **Motorun izini aramak (rezistif artık):** Akımın gerilimle açıklanamayan kısmı. Bu sırada PLAID ve WHITED'ın ölçümlerinde ~4°'lik faz hatası bulduk. Düzelttikten sonra bile motor izi kettle'ların %1'lik tabanının altında kaldı. İkili ayrım 0.737'den 0.782'ye, açılış öznitelikleriyle birlikte 0.839'a çıktı. Yine de tam değil.
3. **Şimdiki çözüm:** Model emin değilse "rezistif ısıtıcı (muhtemelen …)" diyor. Böylece emin ama yanlış isim verme oranı %14.6'dan %5'e iniyor.

(D-10, D-11 Sonuç 3)
</details>

<details><summary><b>6.3</b> Açılış öznitelikleri ne kazandırdı, riski ne?</summary>

**Kazanç:** Makro F1 0.819'dan 0.896'ya çıktı. En büyük tek iyileşme bu. (T-01)

**Risk:** Kırılgan olabiliyorlar. COOLL'daki bir saç kurutmanın açılış tepesi 1.015 çıktı. Bu, tam kettle aralığında. Açılış öznitelikleri eklenince bu makinenin 20 kaydının hepsi kettle sanıldı.

Ayrıca akkor lambanın anlık açılış tepesi, anahtarın gerilimin hangi anında kapandığına göre 4.5 ile 12.9 arasında değişiyor. Kullandığımız ortalama açılış tepesi ise yalnızca 2.7–3.3 arasında oynuyor. (D-09)
</details>

<details><summary><b>6.4</b> Prize tanımadığı bir cihaz takılırsa ne olur?</summary>

Modeli eğitimde hiç olmayan 60 cihaz tipiyle denedik:
- Yabancı cihazların %34.6'sına "tanımadım" diyor.
- Bilinen cihazların %85.9'una doğru isim veriyor.
- Bilinen cihazların %5.2'sine gereksiz yere "tanımadım" diyor.

Eşiği yalnızca eğitim cihazlarıyla seçtik, test cihazlarını hiç kullanmadık. Sahadaki durum da böyle olacak.

En kolay yakaladıkları altı yük fiziğinin hiçbirine benzemeyenler: buzdolabı, klima, mikrodalga. Monitör gibi elektriksel olarak laptopla aynı cihazları yakalayamıyor. (D-11 Sonuç 4)
</details>

<details><summary><b>6.5</b> AUROC'u en yüksek yöntemi neden seçmediniz?</summary>

Mahalanobis yönteminin AUROC'u en yüksekti (0.804). Ama bu üstünlük eğrinin bizi ilgilendirmeyen bölgesinde: orada yabancıların yarısından fazlasını yakalamak için bilinen cihazlardan çok fazla kaybediyoruz.

Bizim çalışma noktamızda, yani bilinen doğrulukta en fazla 5 puan kayıpta, yakaladığı yabancı oranları şöyle:
- Mahalanobis: %27.7
- Birleşik skor: %39.8

Tek sayıya değil kullanacağımız noktaya baktık. (D-11 Sonuç 1)
</details>

<details><summary><b>6.6</b> Monitör takarsak ne der? Bu bir hata mı?</summary>

Çoğunlukla "laptop" der. Monitör ile laptop elektriksel olarak aynı yük: kondansatör girişli anahtarlamalı güç kaynağı. Bu bir başarısızlık değil, modelin yük fiziğini tanıdığını gösteriyor. Dürüst çıktı biçimi şu olur: "elektronik adaptör, muhtemelen laptop". (D-11 Yorum 1–2, D-15)
</details>

---

## 7. Olay tespiti ve canlı hat

<details><summary><b>7.1</b> Bir cihazın takıldığını nasıl anlıyorsunuz?</summary>

Her periyodun akım RMS'inin logaritmasına bakıyoruz. Bir periyotta ~2.2 kattan fazla değişirse bu bir olay. Proje sınıflarında:
- Açma olaylarının %99.1'ini yakalıyor.
- Saatte 15.6 yanlış alarm veriyor; çoğu "değişim" türünde, yalnızca yeniden sınıflandırma tetikliyor.

İşin çoğunu karar mantığı yapıyor: 3 saniye içindeki iki sıçramayı tek açılış sayıyoruz. Bu kural kapatılınca yanlış alarm saatte 50'den 105'e çıkıyor. (D-12)
</details>

<details><summary><b>7.2</b> Neden literatürdeki CUSUM değil de basit bir eşik?</summary>

İkisini de denedik. CUSUM küçük ve kalıcı kaymaları gürültünün içinden yakalamak için tasarlanmış bir yöntem. Bizim olaylar küçük değil: takınca akım katlarca sıçrıyor ve iki yöntem de ilk periyotta alarm veriyor. Yakalama oranları aynı çıktı (~0.96), ama basit eşik yanlış alarmı neredeyse yarıya indirdi: saatte 90'a karşı 50.

CUSUM'u ölçüm tabanına yakın küçük yüklerde, örneğin telefon şarjında, kendi kartımızın gürültüsüyle yeniden deneyeceğiz. (D-12)
</details>

<details><summary><b>7.3</b> Takınca kaç saniyede cevap veriyorsunuz? Neden o kadar?</summary>

Sabit bir süre beklemiyoruz, akım oturunca karar veriyoruz. Takmaların %90'ında bu süre 1.4 s'nin altında. Motorlu cihazlarda en fazla 4 s bekliyoruz.

Neden böyle olduğunun hikâyesi: Önce sabit süreyle karar veriyorduk. Bir vantilatör kalkışta 613 W çekip küçük bir ısıtıcıya benzediği için güvenlik katmanı 12 dakikalık bir testte yanlış alarm verdi. Akımın oturmasını beklemeye başlayınca bu alarm kayboldu. 600 takmanın hiçbirinde cevap değişmedi. (T-10)
</details>

<details><summary><b>7.4</b> Demoda gösterdiğiniz cihazları model daha önce görmüş müydü?</summary>

Hayır. Her sınıftan 2 cihazı eğitimden çıkarıp demoda yalnızca onları gösteriyoruz. Ayrıca prizimize benzesin diye yalnızca 230 V'ta kaydedilmiş cihazları kullanıyoruz. Laptoplar BLOND'daki Alman laptopları.

Bu koşulda sonuçlar:
- 300 takmanın hepsi bulunuyor.
- %71'ine doğru isim veriliyor.
- "Rezistif ısıtıcı (muhtemelen …)" cevabıyla birlikte %78'i doğru.
- Laptoplarda 53'te 52.

Rastgele cihaz seçiminde bu oran %94'tü, ama o seçimin çoğu ABD cihazıydı. Dürüst sayı 230 V olanı. (T-04, T-09)
</details>

<details><summary><b>7.5</b> Simülatörde çalışması gerçekte çalışacağını gösterir mi?</summary>

Hayır, ama hatanın nerede aranacağını gösterir. Simülatör veriyi kartın benzetiminden geçiriyor: 12 bit, ×1/×8, gürültü ve kalibrasyon hataları. Gerçek kartın gürültüsü daha büyük çıkarsa bunu ilk sıfır yük kaydı söyleyecek. Aynı testler o zaman ölçülen gürültüyle yeniden çalıştırılacak. (T-03)
</details>

<details><summary><b>7.6</b> Demoda vantilatöre neden "tanınmadı" dedi?</summary>

O vantilatör WHITED'daki Cyclone3000: 280 W çekiyor. O demoda eğitimde kalan 230 V'luk vantilatörlerin hepsi 55 W'ın altında, çünkü en büyük iki vantilatör (Cyclone3000 ve 136 W'lık Honeywell) birlikte "görülmemiş" ayrıldı.

Yabancılık skoru 5.2, eşik 2.7. Fark yalnızca güçten gelmiyor: gücü ve akımı tipik bir vantilatörünkine çektiğimizde bile skor ~4.3'te kalıyor. Açılıştan sonraki yavaşlama ve 5. harmonik de eğitimdeki vantilatörlere benzemiyor.

Yani "tanınmadı" demesi kapının doğru çalıştığını gösteriyor: model, gördüklerine benzemeyen bir cihaza isim uydurmuyor. Bu cihaz 7 takmanın 7'sinde "tanınmadı" aldı. Diğer iki görülmemiş vantilatör (Salco, COOLL Fan_2) 38 takmanın 38'inde doğru tanındı.

Çözüm, farklı büyüklükte vantilatörleri kendi prizimizden kaydetmek. (T-09, T-10)

136 W'lık Honeywell eğitime geri konunca da sonuç değişmiyor (skor ~5, eşik 2.4): Cyclone bilinen en büyük vantilatörün iki katı güç çekiyor. (T-11)
</details>

<details><summary><b>7.7</b> Yalnız kartla yaptığınız demoda cihaz gerçekten takılı mı?</summary>

Hayır. Kart, veri setinden bir kaydın gerilim ve akımını kendi DAC'ından üretiyor, jumper'la kendi ADC'sine veriyor. Örnekleme, ×1/×8 seçimi, aktarım, olay tespiti ve tanıma gerçek zamanlı ve asıl sistemin aynısı. Akım trafosu, ZMPT ve sinyal kartı bu demoda sınanmıyor. Çalınan altı cihaz eğitimde yok, ama gösteri için seçildi; başarı oranımız T-04 ve T-09'daki ölçümler. (T-11)
</details>

---

## 8. Kalibrasyon, güç ve enerji

<details><summary><b>8.1</b> Ölçümünüz ne kadar doğru? Nasıl kalibre ettiniz?</summary>

Kalibrasyon üç adımda yapılıyor:
1. Yük yokken iki kanalın ofsetleri ölçülüyor.
2. Bir lambayla ×8 kanalın gerçek kazancı bulunuyor.
3. Bir kettle ile, multimetreyle ölçülen gerilim ve kettle direnci referans alınarak gerilim, akım ve aradaki faz farkı düzeltiliyor.

30 sanal kartta gerçek güç hatası (medyan / %95):

| | Medyan | %95 |
|---|---|---|
| Kalibrasyonsuz | %7.6 | %19 |
| Kalibrasyonlu | %0.6 | %1.6 |

Kalibrasyondan sonra kalan hata çoğunlukla referanstan geliyor: güç hatası ≈ 2 × gerilim hatası − direnç hatası. Yani ölçümümüz, kalibre ettiğimiz multimetre kadar doğru.

`[kayıtlardan sonra: gerçek kartta ölçülen hata]` (D-14, T-06)
</details>

<details><summary><b>8.2</b> Multimetre gerilimi %0.5 fazla okursa ne olur?</summary>

Güç gerilimin karesiyle orantılı (P = V²/R), bu yüzden hata iki katına çıkar: güç ~%1 fazla ölçülür. (T-06)
</details>

<details><summary><b>8.3</b> Kalibrasyonun göremediği bir hata var mı?</summary>

Var. Kettle testi iki kanalın birbirine göre farkını gösteriyor, ama akım trafosunun farklı harmoniklere verdiği farklı faz kaymalarını göstermiyor. Bu, harmonik faz özniteliklerinde ~0.07 hata bırakıyor ve sınıflandırmada yaklaşık 1 puan kaybettiriyor. (D-14 Yorum 2)
</details>

<details><summary><b>8.4</b> Laptop 0.3 A çekiyor. Gücü 230 × 0.3 = 69 W mı?</summary>

Hayır. 69 VA görünür güç, yani kablonun taşıdığı. Faturaya giren aktif güç bunun güç faktörüyle çarpımı: PF 0.5 ise ~35 W.

Biz formülle uğraşmıyoruz: her örnekte gerilim ile akımı çarpıp ortalamasını alıyoruz, p = ortalama(v·i). Bu, darbeli akımda da faz kaymasında da doğru aktif gücü veriyor. (teori.md 8.1, T-07)
</details>

<details><summary><b>8.5</b> Faturaya etkiyi nasıl hesaplıyorsunuz, ne kadar doğru?</summary>

Her 20 ms'de aktif gücü hesaplayıp süreyle çarparak enerjiyi topluyoruz. Akım sensörün aralığını aşmadıkça simülasyonda enerji gerçeğinden ±%0.01 sapıyor. Aşarsa eksik ölçüyor; bu yüzden yüksek güçlü cihazlarda kablo sensörden 1 tur geçiyor (3.4).

Aylık TL hesabı için 3.24 TL/kWh birim fiyatını kullanıyoruz (EPDK, Nisan 2026). Günlük kullanım süresi bir varsayım, kullanıcı panelden değiştirebiliyor. (T-07)
</details>

---

## 9. Isıtıcı güvenliği

<details><summary><b>9.1</b> Ütüyü kettle'dan ayıramıyorsanız "ütü açık kaldı" uyarısını nasıl veriyorsunuz?</summary>

İsme değil davranışa bakıyoruz. Dalga şekilleri aynı, ama ütü termostatıyla yarım dakikada bir açılıp kapanıyor, kettle ise bir kez çalışıp susuyor.

- Aynı güç 3 dakika içinde geri gelirse bunu aynı cihazın döngüsü sayıyoruz.
- Bir ısıtıcı 10 dakikadan uzun kesintisiz çalışırsa uyarıyoruz.
- En az 3 döngüyle 30 dakikadır çalışıyorsa yine uyarıyoruz.

Simülasyonda 9 uyarının 9'u zamanında geldi, 12 normal kullanımda hiç yanlış alarm olmadı. Davranıştan ütü mü kettle mi olduğu tahmini 21'de 21 doğru çıktı. (T-08)
</details>

<details><summary><b>9.2</b> Bir cihazın ısıtıcı olduğuna nasıl karar veriyorsunuz?</summary>

İki bağımsız yoldan:

1. **Sınıflandırıcı** "kettle" ya da "saç kurutma" diyorsa ve güç en az 250 W ise. 250 W sınırı, 157 W'lık bir cihazın yanlışlıkla ısıtıcı sayıldığı bir durumdan sonra eklendi.
2. **Fizik kuralı** sağlanıyorsa: güç faktörü ≥ 0.97, harmonik bozulma ≤ %10 ve güç ≥ 500 W, yani saf direnç gibi davranan büyük bir yük.

Fizik kuralını modelin hiç görmediği 60 cihaz tipinde denedik. 11 tipi ısıtıcı saydı ve hepsi gerçekten ısıtıcıydı; ütülerin %80'ini yakaladı. Ampul, laptop, vantilatör ve süpürgede hiç tetiklenmedi. (T-08, T-09)
</details>

---

## 10. Dürüstlük ve gelecek

<details><summary><b>10.1</b> Sisteminizin en zayıf yanı ne?</summary>

Üç zayıf yan var:
1. **Açık verinin yarısı ABD'den.** 230 V'ta dürüst başarı 0.84; demoda görülmemiş cihazlarda doğru isim oranı %71.
2. **Kettle ile saç kurutma tam ayrılamıyor.** Elektriksel olarak ikisi de neredeyse saf direnç. Bunu "rezistif ısıtıcı (muhtemelen …)" çıktısıyla dürüstçe işaretliyoruz.
3. **230 V'ta yalnızca bir laptop kaydı var** ve gerçek kart henüz uçtan uca test edilmedi.

Üçünün de cevabı kendi prizimizden toplayacağımız kayıtlar. `[kayıtlardan sonra: sonuç]`
</details>

<details><summary><b>10.2</b> Daha fazla zamanınız olsa neyi değiştirirdiniz?</summary>

- Kendi prizimizden çok daha fazla cihaz: farklı kettle'lar, saç kurutmalar, telefon şarj aletleri, adaptörler.
- "Tanımadım" kapısında "ikisinden biri alarm verirse" kuralını denemek. Mahalanobis bazı tipleri tek başına çok iyi yakalıyordu ve birleşik skor onları kaçırıyor.
- 15 harmonik seçimini deneyle kanıtlamak (4.8).
- CUSUM'u kendi kartımızın gürültüsüyle küçük yüklerde yeniden denemek (7.2).

(D-11 Yorum 3, D-12)
</details>

<details><summary><b>10.3</b> Kendi kayıtlarınız neyi değiştirdi?</summary>

`[kayıtlardan sonra: 18–20 Aralık kayıtları; 230 V makro F1, kettle/saç kurutma, laptop, gerçek kartın gürültüsü ve kalibrasyon hatası]`
</details>
