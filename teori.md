# Akıllı Priz – Sinyal İşlemenin Teorik Altyapısı

**Son güncelleme:** 6 Aralık 2026

Bu dosya, şimdiye kadar yazdığımız kodun arkasındaki teoriyi anlatır. Her bölüm önce bir **sezgi** kutusuyla başlıyor: formül yok, benzetme ve somut sayı var. Formüller ve ayrıntılar onun altında. Bir kavramı ilk kez okuyorsan önce Bölüm 0.5'teki sözlüğe bak. Denediğimiz her şeyin sonucu ve verdiğimiz kararlar Bölüm 11'deki **deney ve karar günlüğünde**. Her bölümde şu sıra var: **ne yaptık → teori → hesap → kodda nerede → kaynak**. Sayılar ya kendi hesaplarımızdan ya da PLAID üzerinde çalıştırdığımız kodun çıktısından geliyor.

---

## 0. Büyük resim

```
 şebeke ─► akım trafosu (SCT-013) ─┐
        └► ZMPT101B gerilim modülü ─┤
                                    ▼
                    RC anti-aliasing filtresi (fc ≈ 2.3 kHz)
                                    ▼
                    STM32G474 ADC, 12.8 kHz, 12 bit
                                    ▼ USB
 ┌──────────────────────── PC (Python) ─────────────────────────┐
 │ sıfır geçiş bul → periyotları 256 örneğe getir →             │
 │ kararlı durumdaki 10 periyodu ortala → temsilci periyot →    │
 │ öznitelikler (harmonikler, THD, P, Q, PF, crest, V-I) →       │
 │ sınıflandırıcı (RF / XGBoost) → "bu bir saç kurutma makinesi"│
 └──────────────────────────────────────────────────────────────┘
```

Geliştirmeyi PLAID veri setiyle yapıyoruz. Kod, PLAID'i bizim donanımımızın göreceği hâle getirecek şekilde tasarlandı. Prototip gelince yalnızca veri kaynağı değişecek.

---

## 0.5 Temel kavramlar sözlüğü (formülsüz)

Projedeki her şey bu kavramların üzerine kuruluyor. Formüllere geçmeden önce her birinin ne anlama geldiğini kendi cümlenle söyleyebilmen yeterli.

**Sinüs ve frekans.** Prizdeki gerilim saniyede 50 kez artıp azalan düzgün bir dalga. Bu dalganın bir turuna **periyot** denir: 1/50 = 20 ms. Saniyedeki tur sayısı da **frekans** (50 Hz).

**Örnekleme.** Bilgisayar sürekli bir dalgayı göremez, ancak belli aralıklarla "fotoğrafını" çekebilir. Biz saniyede 12.800 fotoğraf çekiyoruz, bu da bir periyotta 256 nokta demek. Bir periyot = 256 sayı.

**Doğrusal yük (ayna gibi).** Rezistansta akım her an gerilimle orantılı: i = v / R. Gerilim hangi şekildeyse akım da o şekilde, sadece boyutu farklı. Kettle, ısıtıcı ve akkor ampul böyle davranır.

**Doğrusal olmayan yük (kapı gibi).** Laptop adaptörünün içinde bir doğrultucu ve kondansatör var. Kapı yalnızca gerilim tepeye yaklaşınca açılıyor, akım da yalnızca o kısa anda akıyor. Akımın şekli artık gerilimin kopyası değil, kesik kesik darbeler.

**Harmonik.** Tekrar eden her şekil, 50, 100, 150, 200 Hz... sinüslerinin toplamı olarak yazılabilir. 50 Hz'lik parçaya **temel bileşen** (1. harmonik), katlarına **harmonik** denir. Ayna gibi bir yükte yalnızca temel bileşen var, kapı gibi bir yükte 150, 250, 350 Hz de var. Harmonikler, şeklin bir **tarifi**: "1 ölçü 50 Hz, 0.8 ölçü 150 Hz, 0.6 ölçü 250 Hz...".

**FFT.** Bu tarifi çıkaran hesap. Akımı sırayla her frekanstaki sinüsle çarpıp toplar. Sonuç büyükse "şeklin içinde bu sinüsten çok var" demektir. Bir tür benzerlik ölçüsü.

**RMS.** Değişen bir akımın "ortalama büyüklüğü". Her noktanın karesini al, ortala, karekökünü al. Kare alıyoruz çünkü akım pozitif ve negatif gidip geliyor, düz ortalama sıfır çıkar.

**Gerçek güç (P), görünür güç (S), güç faktörü (PF).**
- **P:** Her anda gerilim × akım çarpılır, ortalaması alınır. Cihazın gerçekten harcadığı güç (W).
- **S = V_rms × I_rms:** Bu kadar akım akarken alınabilecek en fazla güç.
- **PF = P / S:** Akımın ne kadarı gerçekten iş yapıyor?

Kettle'da PF = 1, akımın tamamı iş yapıyor. Laptopta PF ≈ 0.5, hattan akan akım işin gerektirdiğinin yaklaşık iki katı.

**Faz kayması.** Akım düzgün bir sinüs olabilir ama gerilimden zamanca geride kalabilir. Bunu motorlar ve bobinler yapar: manyetik alan her periyotta enerji depolayıp geri verir. Kaymış akımda bazı anlarda v × i negatif çıkar ve ortalamayı (P'yi) düşürür.

**Düşük PF'nin iki farklı sebebi.**
- **Şekil bozukluğu** (laptop): harmonikler hatta gidip gelir, RMS'i büyütür ama P'ye katkı vermez.
- **Faz kayması** (fan motoru): şekil düzgün ama kaymış.

İki cihaz aynı PF'yi verebilir. Onları ayıran şey harmonikler: laptopta THD yüksek, motorda sıfıra yakın.

**Crest factor.** Tepe değer / RMS. Akım ne kadar sivri? Düzgün sinüste 1.41. Laptopta akım çoğu zaman sıfır, kısa anlarda büyük olduğu için 3'ün üstünde. Benzetme: sınıftaki en uzun kişinin boyunu sınıfın ortalama boyuna bölmek. Herkes aynı boydaysa oran düşük, bir dev varsa yüksek.

**THD.** Temel bileşen dışındaki bütün harmoniklerin toplam büyüklüğü, temel bileşene oranla. "Şekil düzgün sinüsten ne kadar sapıyor?" sorusunun tek sayılık cevabı. Kettle'da ~0, laptopta 1'in üstünde (%100'den fazla).

**Öznitelik (feature).** 256 sayılık bir periyodu modelin kullanabileceği birkaç anlamlı sayıya indirmek. RMS, PF, crest, THD ve harmonik oranları birer öznitelik. Her biri dalga şekli hakkında tek bir soruyu cevaplıyor.

**Sınıflandırıcı.** Özniteliklere bakıp "bu laptop" diyen model. Önce etiketli örneklerle eğitiliyor, sonra hiç görmediği cihazlarda test ediliyor.

---

## 1. Örnekleme

> **Sezgi:** Dalgayı bilgisayara almak için saniyede 12.800 kez ölçüm alıyoruz. Bu sayıyı rastgele seçmedik: 50 Hz'lik bir periyoda tam 256 ölçüm düşüyor ve 256, bilgisayarın en sevdiği sayılardan biri (2⁸). Her periyot aynı sayıda noktayla temsil edildiği için periyotları birbiriyle karşılaştırmak ve FFT'ye vermek kolay. Nyquist kuralı da şunu söylüyor: bir dalgayı yakalayabilmek için onu her turda en az iki kez ölçmen gerekir. 12.8 kHz'de 6.4 kHz'e kadar olan her şeyi yakalayabiliyoruz. Bu, 128. harmoniğe kadar demek, bizim ihtiyacımız ise ilk 15–40 harmonik.

### 1.1 Nyquist kriteri
Bir sinyali örneklerinden hatasız geri elde edebilmek için örnekleme frekansı, sinyaldeki en yüksek frekansın iki katından büyük olmalı:

$$f_s > 2 f_{max} \quad\Longleftrightarrow\quad f_{max} < \frac{f_s}{2} = f_{Nyquist}$$

Bizde $f_s = 12.8$ kHz, dolayısıyla $f_{Nyquist} = 6.4$ kHz.

### 1.2 Neden tam olarak 12.8 kHz? → 256 örnek/periyot
Bir şebeke periyoduna düşen örnek sayısı:

$$N_{periyot} = \frac{f_s}{f_0} = \frac{12800}{50} = 256 = 2^8$$

Bu seçimin üç faydası var:

1. **Tam sayı örnek/periyot (koherent örnekleme):** Şebeke tam 50 Hz iken her periyot tam 256 örneğe denk gelir. Bir periyotluk FFT'de frekans çözünürlüğü $\Delta f = f_s/N = 12800/256 = 50$ Hz olur. Yani FFT'nin **k. kutusu tam olarak k. harmoniktir**. Bölüm 3'te bunun neden önemli olduğunu göreceğiz.
2. **2'nin kuvveti:** Radix-2 FFT algoritması N = 2^m için en verimli hâlini alır. STM32'deki CMSIS-DSP kütüphanesinin `arm_rfft_fast_f32` fonksiyonu 256 noktayı doğrudan destekler.
3. **Yeterli harmonik kapsamı:** Teorik olarak görülebilecek en yüksek harmonik $f_{Nyquist}/f_0 = 6400/50 = 128$. Pratikte sınırı anti-aliasing filtresi koyuyor (Bölüm 2).

### 1.3 Veri hızı
MCU'da ×1/×8 kazanç seçimi yapılıp yalnızca **2 kanal** (seçilen akım kanalı ve gerilim) gönderiliyor: 2 × 12800 örnek/s × 2 bayt = **51.2 kB/s**. UART'ta her bayt 10 bit (başlangıç + 8 veri + bitiş) taşıdığı için bu en az ~512 kbaud demek. Hedef **1 Mbaud** (~100 kB/s), yani yaklaşık 2 kat pay var. Veri yolu: STM32 USART → CP2102 → ADuM3160 USB izolatörü → PC (`sistem.md` Bölüm 6).

> İlk tasarımda 3 kanal (76.8 kB/s) ve USB CDC düşünülmüştü. ST-LINK V3'ün yalnızca High-Speed USB'de çalışması ve izolatörün Full-Speed olması yüzünden bu yol bırakıldı, kazanç seçimi MCU'ya alındı.

**Kodda:** `src/config.py` → `FS_HW`, `SAMPLES_PER_CYCLE`

---

## 2. Anti-aliasing filtresi

> **Sezgi:** Filmlerde araba hızlanırken tekerleklerin yavaşlıyor, hatta geri dönüyormuş gibi görünmesini hatırla. Kamera saniyede belli sayıda kare çektiği için çok hızlı dönen tekerlek kareler arasında neredeyse tam bir tur atıyor ve göz onu yavaş dönüyormuş gibi algılıyor. Örneklemede de aynısı oluyor: 6.4 kHz'den hızlı bir titreşim, örneklerde yavaş bir dalga gibi görünür. Buna **örtüşme (aliasing)** denir. Sorun şu ki bu "sahte" dalga gerçek bir harmonikle ayırt edilemez ve örneklemeden sonra düzeltilemez. Tek çare, hızlı titreşimleri **ölçmeden önce** bir filtreyle bastırmak. RC filtre de bu işi yapıyor: yavaş değişimleri geçiriyor, hızlıları zayıflatıyor.

### 2.1 Örtüşme (aliasing) nedir?
Nyquist frekansının üstündeki bir bileşen örneklemeden sonra kaybolmaz, **daha düşük bir frekansa katlanır**:

$$f_{görünen} = |f - k \cdot f_s|, \quad k \text{ en yakın tam sayı}$$

**Örnek:** Bir laptop adaptörünün anahtarlama frekansı 65 kHz olsun. Filtre yoksa:

$$|65000 - 5 \times 12800| = |65000 - 64000| = 1000 \text{ Hz}$$

Bu gürültü 1000 Hz'de, yani **20. harmonik gibi** görünür ve cihaz tanımada kullandığımız harmonik özniteliklerini doğrudan bozar. Bu yüzden ADC'den önce analog bir alçak geçiren filtre şart. Örneklemeden sonra bu hatayı düzeltmenin yolu yok.

### 2.2 Birinci dereceden RC filtre
$$H(f) = \frac{1}{1 + j\,f/f_c}, \qquad f_c = \frac{1}{2\pi RC} \approx 2.3 \text{ kHz}$$

$$|H(f)| = \frac{1}{\sqrt{1 + (f/f_c)^2}}, \qquad \angle H(f) = -\arctan(f/f_c)$$

Bizim $f_c$ için hesaplanmış değerler:

| Frekans | Ne? | Kazanç | dB | Faz |
| --- | --- | --- | --- | --- |
| 50 Hz | temel | 0.9998 | 0.0 | −1.2° |
| 250 Hz | 5. harmonik | 0.9941 | −0.1 | −6.2° |
| 750 Hz | 15. harmonik | 0.9507 | −0.4 | −18.1° |
| 2000 Hz | 40. harmonik | 0.7546 | −2.4 | −41.0° |
| 2300 Hz | kesim | 0.7071 | −3.0 | −45.0° |
| 6400 Hz | Nyquist | 0.3382 | −9.4 | −70.2° |
| 65 kHz | SMPS anahtarlama | 0.0354 | −29.0 | −88.0° |

**Yorum:**
- Kullandığımız ilk 15 harmonik neredeyse hiç zayıflamıyor (en fazla %5).
- 65 kHz'lik anahtarlama gürültüsü ~30 kat bastırılıyor.
- Birinci dereceden filtre Nyquist'te yalnızca −9.4 dB bastırıyor, yani ideal bir filtre değil. Kesimi Nyquist'in epey altına (2.3 kHz) koymamızın sebebi bu: Nyquist'e yakın bileşenlere karşı biraz daha pay bırakıyor.

### 2.3 İki kanalda aynı filtre neden şart?
Filtre her frekansta bir faz kayması ekler (tablodaki son sütun). Akım ve gerilim kanalında **aynı** filtre varsa iki kanal aynı miktarda kayar, aralarındaki faz farkı korunur. Farklı olursa gerilim ile akım arasına yapay bir faz farkı $\delta$ girer ve gerçek güç bozulur:

$$P = V_{rms} I_{rms} \cos(\varphi + \delta)$$

ZMPT101B modülünün kendi op-amp katı olduğu için bu eşleşme kalibrasyonla (kettle testi) doğrulanacak.

### 2.4 Filtreyi PLAID'e uygulamak (sayısal benzetim)
PLAID 30 kHz'de, bizim filtremiz olmadan kaydedildi. Modeli bizim donanımın göreceği bant genişliğiyle eğitmek için aynı RC filtrenin sayısal karşılığını veriye uyguluyoruz.

Analog filtre **bilineer dönüşümle** ayrık zamana çevriliyor:

$$s \;\rightarrow\; 2 f_s \frac{1 - z^{-1}}{1 + z^{-1}}$$

Bu dönüşüm frekans eksenini büker. Kesim frekansının doğru yerde kalması için $f_c$ önceden "prewarp" ediliyor (`scipy.signal.bilinear_zpk` bunu `fs` parametresiyle yapıyor). Filtre 30 kHz'de uygulanıyor, çünkü gerçekte de analog filtre ADC'den önce çalışır.

**Şebeke frekansına göre ölçekleme (D-06):** Öznitelikler harmonik cinsinden, filtre ise Hz cinsinden çalışıyor. 60 Hz'lik PLAID'de 15. harmonik 900 Hz'de, bizim şebekede 750 Hz'de, dolayısıyla aynı 2.3 kHz'lik filtre ikisini farklı zayıflatır (0.931'e karşı 0.951). Bu yüzden PLAID'e filtre uygulanırken kesim aynı oranla ölçekleniyor:

$$f_c' = f_c \cdot \frac{f_{şebeke}}{50} = 2300 \cdot \frac{60}{50} = 2760 \text{ Hz}$$

O zaman $H(60h;\, 2760) = \dfrac{1}{1 + j\,60h/2760} = \dfrac{1}{1 + j\,50h/2300} = H(50h;\, 2300)$ olur. Yani her harmonik, bizim donanımda göreceği zayıflamayı **ve** faz kaymasını birebir görür. 50 Hz'lik veri setlerinde (WHITED, COOLL) ölçek 1 olduğu için kesim 2.3 kHz kalır.

**Kodda:** `src/preprocess.py` → `hw_cutoff_for()`

**Doğrulama:** Sentetik 60 Hz sinyalde filtre 3. ve 5. harmoniği 0.9972 ve 0.9923 oranında zayıflattı. Teorik değerler 0.9969 ve 0.9916. Uyum %0.1'in içinde.

**Kodda:** `src/preprocess.py` → `simulate_rc_filter()`
**Kaynak:** Oppenheim & Schafer, *Discrete-Time Signal Processing*, bilineer dönüşüm bölümü.

### 2.5 Kesim frekansı neden Nyquist'te (6.4 kHz) değil de 2.3 kHz?

> **Sezgi:** Filtre bir kapı bekçisi gibi değil, yavaş yavaş kısılan bir musluk gibi çalışıyor. Kesim frekansı "kısmaya başladığı yer". Musluğu tam 6.4 kHz'de kısmaya başlarsan 6.4 kHz'in hemen üstündekiler hâlâ neredeyse tam akar ve katlanır. Daha erken (2.3 kHz) kısmaya başlayınca 6.4 kHz'e gelene kadar akış epey azalmış oluyor. Bedeli, istediğimiz harmoniklerin de biraz kısılması. Ama bu kısılmanın miktarını tam olarak bildiğimiz için yazılımda geri düzeltebiliyoruz. Katlanmayı ise geri düzeltmenin yolu yok.
Nyquist şartı **ADC'ye ulaşan** sinyal için geçerli: 6.4 kHz'in üstünde hiçbir şey kalmamalı. Filtrenin kesim frekansı ise filtrenin sinyali zayıflatmaya **başladığı** yer. Kesimi Nyquist'e koyarsak, tam Nyquist'te bile sinyal yalnızca −3 dB zayıflar ve üstündeki her şey neredeyse olduğu gibi banda katlanır.

Birinci dereceden RC, kesimin üstünde yalnızca **20 dB/dekad** düşer. İki kesim değerinin karşılaştırması:

| Bileşen | Katlandığı yer | fc = 6.4 kHz | fc = 2.3 kHz |
| --- | --- | --- | --- |
| 8 kHz | 4.8 kHz | −4.1 dB | −11.2 dB |
| 10 kHz | 2.8 kHz | −5.4 dB | −13.0 dB |
| 20 kHz | 5.6 kHz | −10.3 dB | −18.8 dB |
| 65 kHz | 1.0 kHz | −20.2 dB | −29.0 dB |
| *İstenen: 750 Hz (15. harmonik)* | | −0.1 dB | −0.4 dB |
| *İstenen: 2 kHz (40. harmonik)* | | −0.4 dB | −2.4 dB |

**Bant içi kayıp ile katlanma arasındaki denge:**
- Bant içindeki kayıp **biliniyor ve geri alınabiliyor**. $H(f)$ belli olduğu için her harmonik yazılımda $1/|H(f)|$ ile çarpılarak düzeltilebilir.
- Katlanma **geri alınamaz**. Örneklemeden sonra 2.8 kHz'deki gerçek bir bileşenle 10 kHz'den katlanmış bir bileşeni ayırmanın yolu yok.

Bu yüzden kural: analog filtrede biraz bant içi kayıp, katlanmaya her zaman tercih edilir.

**Sınır:** 2.3 kHz bile ideal değil. 12 bitlik ADC'nin dinamik aralığı ~72 dB, filtre Nyquist'te yalnızca 9.4 dB bastırıyor. Birinci dereceden filtreyle Nyquist'te 40 dB bastırma için kesimi ~64 Hz'e indirmek gerekir, bu da harmonikleri yok eder. Bu açığın pratikte önemli olup olmadığını Deney D-05'te ölçtük.

### 2.6 Alternatifler
| Seçenek | Nyquist'te bastırma | 15. harmonikte faz | Ek donanım | Firmware |
| --- | --- | --- | --- | --- |
| RC, 2.3 kHz (mevcut) | −9.4 dB | −18° | yok | 12.8 kHz örnekleme |
| 2. derece Butterworth, 3 kHz (Sallen-Key) | −13.4 dB | −21° | kanal başına op-amp ve R-C | aynı |
| Aşırı örnekleme (51.2 kHz) ve sayısal FIR ile 12.8 kHz'e indirme | 60–80 dB (sayısal filtreye bağlı) | lineer faz, iki kanalda eşit gecikme | yok | timer frekansı ve FIR (PC'de ya da `arm_fir_decimate_f32`) |

- **2. derece filtre:** Nyquist'te yalnızca 4 dB kazanç sağlıyor. Faz kayması daha büyük olduğu için eleman toleransları akım ve gerilim kanalları arasında daha fazla faz farkı yaratır. Değeri düşük, maliyeti yüksek.
- **Aşırı örnekleme:** ADC 51.2 kHz'de örneklenir, böylece RC'nin bastırması gereken yer 25.6 kHz'in üstü olur (−21 dB). 6.4 kHz'in üstünü keskin bir sayısal filtre temizler. 65 kHz'lik SMPS anahtarlaması 51.2 kHz'de 13.8 kHz'e katlanır, bu da bandın dışında kalır ve sayısal filtre onu siler. Modern güç analizörleri bu yöntemi kullanır. **Veri yolu sınırı:** 2 kanal × 51.2 kHz × 2 bayt ≈ 205 kB/s, bu da 1 Mbaud UART'ın (~100 kB/s, Bölüm 1.3) iki katı. Yani bu seçenekte ham veri CP2102 üzerinden gönderilemez: sayısal filtre ve 12.8 kHz'e indirme MCU'da yapılmalı (`arm_fir_decimate_f32`), PC'ye yine 51.2 kB/s gider. D-05 takibindeki 51.2 kHz'lik laptop karşılaştırması için ham veri gerekiyorsa kısa bir kayıt MCU belleğinde tutulup sonra yavaşça gönderilir: STM32G474'ün 128 KB RAM'i ~0.5 s'lik (25 periyot) 2 kanallı kayda yeter, kararlı durum karşılaştırması için bu kadarı yeterli.

Karar için bkz. D-05.

---

### 2.7 Prototipteki filtre devresi

> **Sezgi:** RC filtre iki parçadan ibaret: sinyal yoluna seri bir direnç, ondan sonra toprağa bir kondansatör. ADC pini kondansatörün üstüne bağlanıyor. Kondansatör hızlı değişimleri toprağa "kısa devre ediyor", yavaşları geçiriyor. İnce nokta şu: filtrenin R'si yalnızca koyduğumuz direnç değil, **sinyalin geldiği kaynağın direnci de** R'nin parçası. İki kanalın zaman sabiti (R·C) eşit olmalı, yoksa akım ile gerilim arasına yapay bir faz farkı girer ve PF bozulur.

**Akım kanalı (SCT-013-020, gerilim çıkışlı akım trafosu):**

SCT-013-020'nin yük direnci içinde, sensör doğrudan gerilim veriyor (20 A'de 1 V rms, 50 mV/A). Harici yük direnci konmuyor. Sensörün iç direnci (~100 Ω, tam değeri bilinmiyor) filtrenin R'sine ekleniyor. Tur sayısı kararı ve sinyal seviyeleri: `sistem.md` Bölüm 4.1.

```
 SCT-013-020 ──────── [910 Ω] ──┬──── ADC (×1)
 (3.5 mm jak)                   │└─── OPAMP PGA (×8) → ADC
 SCT-013-020 ── Vbias           ═ 68 nF
               (1.65 V)         │
                               GND
```

- R ≈ 910 Ω + ~100 Ω (sensörün iç direnci) ≈ 1010 Ω, C = 68 nF → τ ≈ 68.7 µs, $f_c$ ≈ 2.32 kHz.
- ×1 ve ×8 kanalları filtreden **sonra** ayrılıyor, ikisi de aynı filtreyi görüyor.

**Gerilim kanalı (ZMPT101B modülü, 5 V besleme):**

```
 ZMPT OUT (2.5 V ± ~0.9 V) ── [10 kΩ] ──┬──────── ADC
                                        │
                                     [20 kΩ]  ═ 10 nF
                                        │      │
                                       GND    GND
```

- Modüldeki LM358'in çıkışı beslemenin ~1.5 V altına kadar çıkabildiği için modül 5 V ile besleniyor. 10k/20k bölücü çıkışı 2/3'e indiriyor: merkez 2.5 V → 1.67 V.
- Bölücünün Thevenin direnci 10k ∥ 20k = 6.67 kΩ filtrenin R'si gibi davranıyor. C = 10 nF → τ = 66.7 µs, $f_c$ ≈ 2.39 kHz.
- 20 kΩ, iki 10 kΩ'un seri bağlanmasıyla elde ediliyor (direnc.net'te %1'lik 20 kΩ yok). Oran (2/3) ve Thevenin direnci (6.67 kΩ) aynı kalıyor. İki %1'lik direncin serisinin toleransı yine ~%1.

**İki kanalın eşleşmesi:** Sensörün iç direnci ~100 Ω ise τ'lar arasındaki fark ~%3. Kanallar arası faz farkı 50 Hz'de 0.04°, 250 Hz'de 0.2°, 1 kHz'de 0.6°. İç direnç bilinmediği için kesin değer kalibrasyonla belirlenecek. ZMPT modülünün kendi op-amp katının faz kayması bu hesaba dahil değil, kettle kalibrasyonuyla ölçülüp düzeltilecek (`recommendations.md` madde 3).

**Uygulama notları:**
- %1'lik dirençler, C0G/NP0 ya da film kondansatörler. X7R seramiklerin değeri gerilim ve sıcaklıkla %10–20 değişir.
- **Koruma diyotları yalnız akım kanalında:** Akım girişine iki Schottky kenetleme diyotu (biri 3.3 V'a, biri GND'ye), bacaklı **1N5819**. SCT-013, laptop açılışı gibi ani akımlarda ADC aralığının dışına çıkabiliyor: 2 turda 50 A'lik bir tepe, Vbias'ın ~5 V üstü demek. Diyot ~0.3 V'ta iletmeye başlayıp fazlalığı besleme hatlarına boşaltıyor, STM32'nin kendi iç diyotlarından önce devreye giriyor. Seri direnç diyottan geçen akımı birkaç mA'de tutuyor. 1N5819 bir güç diyotu (~100 pF kapasite, yüksek sızıntı), ama akım kanalında bu önemsiz: iki diyotun ~0.2 nF'ı 68 nF'ın yanında %0.3, ~1 kΩ'luk kaynak direncinde sızıntı hatası ölçülemeyecek kadar küçük. (İlk sürümde SMD BAT54S, sonra BAT85 yazıyordu. BAT85 tükendi, tarihçeye bak.)
- **Gerilim kanalında diyot yok:** ZMPT modülündeki LM358 5 V tek besleme ile çalıştığı için çıkışı 0 V'un altına inemiyor, üstte de beslemenin ~1.5 V altında (~3.5 V) kalıyor. 10k/20k bölücü bunu en fazla ~2.3 V'a indiriyor. Op-amp beslemeye kadar çıksa bile 5 × 2/3 = 3.33 V eder. Yani sinyal fiziksel olarak ADC aralığının dışına çıkamıyor, şebeke sıçramalarını da trafo ve op-amp kesiyor. Buraya 1N5819 konsaydı, iki diyotun sinyale göre değişen ~0.2 nF'ı 10 nF'a ~%2 ekleyip kalibrasyonla düzeltilemeyen bir τ farkı yaratacaktı. Sızıntısı da 6.67 kΩ'luk kaynak direncinde mV seviyesinde, sıcaklıkla kayan bir hata yapabilirdi.
- Gerilim kanalının kaynak direnci 6.67 kΩ olduğu için ADC örnekleme süresi uzun seçilmeli.
- Kesin parça değerleri belli olunca `src/config.py`'deki `AAF_CUTOFF_HZ` güncellenmeli (şu an 2300 Hz, bu tasarımla ~2380 Hz). Fark küçük: 15. harmonikte (750 Hz) |H| 2300 Hz'de 0.9507, 2380 Hz'de 0.9538, yani %0.3. Bu yüzden şimdilik 2300 Hz'de bırakıldı, çünkü değiştirmek bütün önbellekleri ve D-05…D-09'u yeniden üretmeyi gerektiriyor. Gerçek kesim, parçalar takılınca sinyal jeneratörüyle ölçülüp tek seferde güncellenecek.

**Tarihçe:**
- **İlk tasarım (Kasım 2026):** Gerilim için AC-AC adaptör ve 120k/10k bölücü + 6.8 nF. Akım için AC1020 + 75 Ω yük direnci + 1 kΩ + 68 nF.
- **ZMPT101B'ye geçiş:** Gerilim kanalı 10k/20k bölücü + 10 nF olarak yeniden tasarlandı. Akım kanalındaki direnç, yük direnci de hesaba katılıp iki kanal eşleşsin diye 910 Ω'a çekildi.
- **SCT-013-020'ye geçiş (sipariş listesiyle doğrulandı):** Harici 75 Ω yük direnci kalktı, sensörün iç direnci (~100 Ω) onun yerini aldı. 910 Ω + 68 nF korundu.
- **Diyot seçimi (29 Kasım, alınacaklar listesi v2):** 1N5819 → BAT85. Gerekçe yukarıdaki uygulama notunda: kapasite ve sızıntı filtrenin kanallar arası eşleşmesini bozuyordu.
- **Diyot ve 20 kΩ (4 Aralık, sipariş sırasında):** BAT85 direnc.net'te tükendi. Bakınca gerilim kanalının diyota ihtiyacı olmadığı görüldü (LM358 çıkışı ve bölücü sinyali 0–3.33 V'ta tutuyor). Akım kanalına 1N5819 konuyor, kapasitesi 68 nF'ın yanında önemsiz. 20 kΩ da yoktu, 2 × 10 kΩ seri kullanılıyor.

## 3. DFT / FFT

> **Sezgi:** FFT, bir şeklin "tarifini" çıkarır: içinde hangi frekanstan ne kadar olduğunu. Ama tek bir şartı var: verdiğin pencerede dalganın **tam sayı kadar turu** olmalı. Pencerenin sonu ile başı birbirine düzgün bağlanmalı, çünkü FFT pencereyi sonsuza kadar tekrar eden bir dalga gibi görür. Şebeke 50 Hz'den biraz kayarsa (49.8 Hz) son tur yarım kalır ve uç uca eklenince bir "kırık" oluşur. FFT bu kırığı açıklamak için şekle var olmayan frekanslar ekler. Enerji komşu frekanslara "sızar", harmonikler yanlış ölçülür. Buna **spektral sızıntı** denir. Çözüm: pencereyi sabit uzunlukta kesmek yerine her periyodu tam başından sonuna kadar kesmek (Bölüm 5–6).

### 3.1 Tanım ve frekans ekseni
$N$ örneklik bir sinyalin DFT'si:

$$X[k] = \sum_{n=0}^{N-1} x[n]\, e^{-j 2\pi k n / N}, \qquad k = 0, 1, \dots, N-1$$

$k$. kutunun frekansı $f_k = k \cdot f_s / N$, iki kutu arası mesafe (frekans çözünürlüğü):

$$\Delta f = \frac{f_s}{N}$$

FFT, DFT'yi $O(N^2)$ yerine $O(N \log N)$ işlemle hesaplayan algoritmadır. Sonuç aynıdır.

### 3.2 Genlik ölçeklemesi: neden 2/N?
$x[n] = A \cos(2\pi f n / f_s)$ ve $f$ tam bir kutuya denk geliyorsa, sinüs pozitif ve negatif frekansa ikiye bölünür:

$$|X[k]| = \frac{A N}{2} \quad\Rightarrow\quad A = \frac{2}{N}|X[k]|$$

DC ($k=0$) ikiye bölünmediği için orada katsayı $1/N$'dir.

**Kodda:** `src/features.py` → `harmonic_spectrum()`; `exercises/ex01_fft_harmonikler.py` → `amplitude_spectrum()`

### 3.3 İki pencere seçeneği

| | Pencere | N | Δf | h. harmonik nerede? |
| --- | --- | --- | --- | --- |
| Alıştırma 1 | 10 periyot (IEC 61000-4-7) | 2560 | 5 Hz | 10·h. kutu |
| Proje (preprocess sonrası) | 1 temsilci periyot | 256 | 50 Hz | h. kutu |

10 periyot ve 200 ms, harmonik ölçen cihazlar için IEC 61000-4-7 standardının 50 Hz şebekede öngördüğü pencere.

### 3.4 Spektral sızıntı
DFT, penceredeki sinyali sonsuz kez tekrar eden periyodik bir sinyal gibi görür. Pencerede **tam sayı periyot yoksa** pencerenin başı ile sonu birleşmez. Bu süreksizlik enerjiyi komşu kutulara yayar. Buna **spektral sızıntı** denir.

Bir bileşen en yakın kutunun $\delta$ kutu kadar yanına düşerse (dikdörtgen pencerede) ölçülen genlik yaklaşık

$$A_{ölçülen} \approx A \cdot \left|\frac{\sin(\pi\delta)}{\pi\delta}\right| = A \cdot |\text{sinc}(\delta)|$$

kadar küçülür.

**Alıştırma 1'deki örnek:** Şebeke 49.8 Hz, pencere 50 Hz'e göre 2560 örnek. h. harmonik $h \times 49.8$ Hz'de, en yakın kutudan $h \times 0.2$ Hz uzakta. Δf = 5 Hz olduğu için $\delta = h \times 0.04$ kutu:

| h | δ (kutu) | sinc(δ) | Tahmini hata | Ölçülen hata |
| --- | --- | --- | --- | --- |
| 1 | 0.04 | 0.9974 | %0.3 | %1.1 |
| 3 | 0.12 | 0.9765 | %2.4 | %2.8 |
| 5 | 0.20 | 0.9355 | %6.5 | %5.4 |

Ölçülen değerler tahminden biraz farklı, çünkü sinc formülü tek bileşen varsayıyor. Gerçekte diğer harmoniklerin sızıntısı da kutulara karışıyor. Ana ders aynı: **hata harmonik derecesiyle büyüyor**, çünkü aynı frekans kayması yüksek harmoniklerde kat kat büyüyor.

### 3.5 Pencere fonksiyonları
Hann penceresi $w[n] = 0.5\,(1 - \cos(2\pi n/N))$ pencerenin kenarlarını sıfıra indirerek süreksizliği yumuşatır. Bedeli genliğin yarıya inmesi ("coherent gain" = ortalama(w) = 0.5), bu yüzden genlik ortalama(w) ile bölünerek düzeltilir.

Alıştırma 1'de Hann, 5. harmonik hatasını %5.4'ten %2.6'ya indirdi ve sızıntının tabanını ~100 kat düşürdü, ama hatayı tamamen gidermedi.

**Asıl çözüm pencerelemek değil, pencereyi sinyale uydurmak**: her periyodu gerilimin sıfır geçişinden kesip tam 256 örneğe getirmek. O zaman δ = 0 olur ve sızıntı hiç oluşmaz (Bölüm 5-6).

**Kaynak:** Harris, F. J. (1978). On the use of windows for harmonic analysis with the discrete Fourier transform. *Proc. IEEE*, 66(1).

---

## 4. Harmonikler ve THD

> **Sezgi:** Harmonikler şeklin parmak izi. Kettle'da sadece 50 Hz var, çünkü rezistans ayna gibi davranıyor ve şekle yeni bir şey eklemiyor. Laptopta 150, 250, 350 Hz de güçlü, çünkü adaptör kapı gibi davranıp akımı kesik darbelere dönüştürüyor. Bir de **simetri** meselesi var: çoğu cihaz pozitif ve negatif yarım periyotta aynı şeyi yapıyor, yalnızca işaret ters. Bu simetri varken çift numaralı harmonikler (100, 200 Hz) otomatik olarak sıfırlanıyor. Saç kurutma makinesinin düşük kademesinde bir diyot akımı yalnızca bir yarım periyotta geçiriyor. Simetri bozuluyor ve 2. harmonik ortaya çıkıyor. PLAID'de düşük kademeyi bu sayede tanıdık.

### 4.1 Periyodik akımın Fourier serisi
Kararlı durumdaki bir cihazın akımı periyodiktir ve harmoniklerin toplamı olarak yazılabilir:

$$i(t) = \sum_{h=1}^{\infty} I_h \cos(2\pi h f_0 t + \theta_h)$$

### 4.2 Neden çoğunlukla tek harmonikler?
Çoğu cihazın akımı **yarım dalga simetrisine** sahiptir: pozitif yarım periyot, negatifin ters işaretlisidir:

$$i(t + T/2) = -i(t)$$

$\cos(2\pi h f_0 (t + T/2)) = \cos(2\pi h f_0 t + h\pi)$ olduğundan bu koşul yalnızca tek $h$ için sağlanır. Yani **simetrik bir akımda çift harmonikler sıfırdır.**

### 4.3 Cihazlara göre (PLAID'den, 10 periyot ortalaması)

![Harmonikler](results/01_harmonikler.png)

| Sınıf | Kayıt / ev | I_rms [A] | P [W] | PF | THD | Crest |
| --- | --- | --- | --- | --- | --- | --- |
| Heater | 35 / 7 | 9.85 | 1152 | 0.990 | 0.056 | 1.415 |
| Hairdryer | 156 / 32 | 5.46 | 643 | 0.973 | 0.138 | 1.490 |
| Laptop | 172 / 34 | 0.39 | 28 | 0.588 | 1.276 | 3.245 |

- **Laptop (SMPS):** Adaptörün girişinde köprü doğrultucu ve büyük bir kondansatör var. Kondansatör yalnızca gerilim tepe değerine yaklaşınca dolar, akım da yalnızca o kısa anda akar. Sonuç, gerilimin tepesinde dar akım darbeleri: ortalama 3. harmonik %81, 5. %63, 7. %48. THD %100'ün üstünde.
- **Heater (rezistif):** $i = v/R$, yani akım gerilimin kopyası. THD'nin sıfır yerine 0.056 çıkması, ABD şebeke geriliminin kendisinin biraz bozuk olmasından (tepesi basık) geliyor. Rezistif yük bu bozulmayı aynen akıma taşıyor. Isıtıcı kayıtlarından birinde akım periyodun ortasında aniden başlıyor. Bu, güç ayarı için faz açısı kontrolü (triyak) kullanan bir ısıtıcı olabilir.
- **Hairdryer:** Bölüm 4.4.

### 4.4 Saç kurutma makinesinin iki modu: simetri bozulursa ne olur?

![Saç kurutma modları](results/01_sac_kurutma_modlari.png)

PLAID'deki 156 saç kurutma kaydının **34'ünde** 2. harmonik temel harmoniğin %30'undan büyük. Çoğu model düşük kademede ısıtıcıya seri bir **diyot** bağlar ve akım yalnızca bir yarım periyotta akar. Bu durumda $i(t+T/2) \neq -i(t)$ olur, yarım dalga simetrisi bozulur ve çift harmonikler (2., 4.) ortaya çıkar. Ölçülen ortalama: 2. harmonik %45, 4. harmonik %10. Yüksek kademede ise 2. harmonik ~%2.

Grafikte düşük kademe akımı temiz bir yarım dalga yerine eğimli çizgilerle görünüyor. Bu, DC bileşeni geçiremeyen bir ölçüm zincirinin (akım trafosu gibi) yarım dalga akıma verdiği tepkiye benziyor. Bizim SCT-013 de bir akım trafosu olduğu için kendi verimizde de benzer bir şekil beklemeliyiz.

**Sonuç (projeye etkisi):** İki modu ayrı sınıf olarak etiketlemek gerekiyor (`recommendations.md`, madde 7). Tek sınıf yaparsak model iki çok farklı imzayı tek şeymiş gibi öğrenmeye çalışır.

### 4.5 THD
$$THD = \frac{\sqrt{I_2^2 + I_3^2 + I_4^2 + \dots}}{I_1}$$

Temel bileşene göre ne kadar "fazladan" harmonik enerji olduğunu tek bir sayıyla özetler.

**Kodda:** `src/features.py` → `harmonic_spectrum()`, `thd()`
**Kaynak:** Srinivasan, Ng, Liew (2006), IEEE Trans. Power Delivery (harmonik imzalarıyla cihaz sınıflandırma); IEC 61000-3-2 (SMPS'li cihazlar için ayrı harmonik sınıfı, Class D).

---

## 5. Sıfır geçiş tespiti

> **Sezgi:** Her periyodu tam başından kesmek için bir "başlangıç işaretine" ihtiyacımız var. Bu işaret gerilimin aşağıdan yukarı sıfırı geçtiği an. Gerilimi kullanıyoruz çünkü o her cihazda aynı ve düzgün bir sinüs, akım ise cihaza göre çok değişiyor. Bu anı iki ölçüm noktasının arasında bile bulabiliyoruz: bir nokta −3 V, sonraki +1 V ise sıfır, aradaki mesafenin dörtte üçünde. İki noktayı düz bir çizgiyle birleştirip sıfırı kestiği yeri hesaplıyoruz. Gürültü sıfır civarında sahte geçişler yaratabileceği için önce gerilimi 50 Hz çevresini geçiren bir filtreden geçiriyoruz. Filtreyi ileri ve geri iki kez uyguluyoruz (filtfilt), böylece filtrenin yarattığı gecikmeler birbirini götürüyor ve geçiş anı kaymıyor.

### 5.1 Neden gerilim?
Gerilim neredeyse sinüs ve yükten bağımsız. Akım ise cihaza göre çok değişiyor (laptopta periyodun çoğunda sıfır). Periyot sınırlarını **gerilimin yükselen sıfır geçişleri** belirliyor. Bu aynı zamanda akımın gerilime göre fazını korumamızı sağlıyor: her periyodun ilk örneği gerilim sıfır geçişine denk geliyor.

### 5.2 Alt-örnek hassasiyeti: doğrusal interpolasyon
Gerilim $n$. örnekte negatif, $(n+1)$. örnekte pozitifse geçiş arada bir yerdedir. İki noktadan geçen doğrunun sıfır kestiği yer:

$$n_{zc} = n + \frac{-v[n]}{v[n+1] - v[n]}$$

Böylece geçiş anı örnekleme aralığından çok daha hassas bulunur. Bizim donanımda örnekleme aralığı 1/12800 = 78 µs. Bu hassasiyet olmasa her periyodun başlangıcı ±78 µs titrer, 5. harmonikte bu ±7° faz hatası demek.

### 5.3 Önce bant geçiren filtre (ve neden filtfilt)
Gürültü ve harmonikler sıfır civarında birden fazla geçiş yaratabilir. Bu yüzden geçişleri 25–75 Hz (60 Hz için 30–90 Hz) bant geçiren filtreden geçmiş gerilimde arıyoruz.

Ama filtre faz kaydırır ve geçişleri kaydırırsa periyotlar yanlış yerden kesilir. Bu yüzden `filtfilt` kullanıyoruz: sinyal filtreden önce ileri, sonra geri geçirilir. Toplam cevap $|H(f)|^2$ olur ve **faz tamamen sıfırlanır.**

### 5.4 Kenar etkisi (ilk sürümdeki hata)
Dar bantlı bir filtre her başlangıçta oturmak için birkaç periyot ister. `filtfilt` ileri-geri çalıştığı için bu bozulma **hem başta hem sonda** oluşur. İlk sürümde kararlı durumu kaydın sonundan seçtiğimiz için tam bu bozuk bölgeye denk geldik ve 5. harmonikte %0.5 hata oluştu. Çözüm: filtreye uzun bir uzatma (`padlen` = 10 periyot) vermek ve ilk/son 3 periyottaki geçişleri atmak. Hata %0.1'in altına indi.

### 5.5 Şebeke frekansı kestirimi
$$\hat f_0 = \frac{f_s}{\text{ortalama}(n_{zc}[k+1] - n_{zc}[k])}$$

PLAID'deki 363 kayıtta kestirilen frekans **59.83 – 60.03 Hz** arasında. Şebeke frekansının nominalden kaydığının gerçek veriden gösterimi.

**Kodda:** `src/preprocess.py` → `rising_zero_crossings()`
**Kaynak:** Gustafsson, F. (1996). Determining the initial states in forward-backward filtering. *IEEE Trans. Signal Processing* (filtfilt'in kenar davranışı).

---

## 6. Periyotları 256 örneğe yeniden örnekleme

> **Sezgi:** Sıfır geçişlerden kestiğimiz periyotlar her zaman tam 256 nokta uzunluğunda değil. Şebeke 49.9 Hz'e kayarsa bir periyot 256.5 noktaya, PLAID'de (60 Hz, 30 kHz) ise ~500 noktaya denk geliyor. Her periyodu esnek bir cetvel gibi gerip tam 256 eşit parçaya bölüyoruz. Ara noktalardaki değerleri komşu noktalardan tahmin ediyoruz (interpolasyon). Sonuçta her periyot tam 256 nokta ve ilk noktası tam gerilimin sıfır geçişi. Bu, FFT'nin şartını kusursuz sağlıyor. Bir de bonusu var: 60 Hz'lik ABD verisi ile 50 Hz'lik bizim verimiz aynı forma giriyor. Model şebeke frekansını değil, sadece şekli görüyor.

### 6.1 Neden gerekli?
- PLAID'de bir periyot $30000/59.99 \approx 500.1$ örnek, tam sayı değil.
- Bizim donanımda şebeke 49.9 Hz'e kayarsa bir periyot $12800/49.9 \approx 256.5$ örnek olur.

İki durumda da sabit uzunluklu FFT penceresi sızıntı yapar (Bölüm 3.4).

### 6.2 Nasıl?
İki sıfır geçişi arasını ($n_a$'dan $n_b$'ye) 256 eşit parçaya bölüp sinyali bu kesirli noktalarda hesaplıyoruz:

$$t_m = n_a + (n_b - n_a)\frac{m}{256}, \qquad m = 0, \dots, 255$$

Kesirli noktalardaki değerleri **kübik spline interpolasyonu** ile buluyoruz. Spline, noktaları birinci ve ikinci türevleri sürekli olacak şekilde üçüncü dereceden polinom parçalarıyla birleştirir. Teoride doğrusal interpolasyona göre yüksek harmonikleri daha az bastırır. Bizim testimizde ise ölçülebilir bir fark çıkmadı (D-02).

### 6.3 Sonuç
- Her periyot tam 256 örnek ve ilk örnek gerilim sıfır geçişinde.
- FFT'nin h. kutusu tam olarak h. harmonik, pencere fonksiyonuna gerek yok.
- **60 Hz PLAID ve 50 Hz kendi verimiz aynı formda:** ikisinde de "bir periyot = 256 örnek". Model şebeke frekansını değil, dalga şeklini öğrenir.

**Kodda:** `src/preprocess.py` → `extract_cycles()`
**Kaynak:** Periyotları gerilimin sıfır geçişine göre hizalayıp sabit örnek sayısına getirmek, PLAID üzerindeki V-I çalışmalarında standart ön işleme adımı: Hassan vd. (2014); De Baets vd. (2018); Gao vd. (2015).

---

## 7. Kararlı durum ve periyot ortalaması

> **Sezgi:** Cihaz prize takıldığı anda akım bir süre dalgalanır: bir sıçrama yapar, sonra oturur. Cihazın "gerçek kimliği" oturduktan sonraki şeklinde. Bu yüzden kaydın sonundan geriye doğru akımın sakinleştiği 10 periyotluk bir bölüm arıyoruz. Sonra bu 10 periyodun ortalamasını alıyoruz. Her periyotta şekil aynı ama gürültü rastgele: bazen yukarı, bazen aşağı. Ortalamada rastgele kısımlar birbirini götürüyor, şekil kalıyor. Aynı fotoğrafın 10 bulanık kopyasını üst üste koyup netleştirmek gibi. 10 periyotla gürültü yaklaşık üçte birine iniyor.

### 7.1 Kararlı durumu bulmak
PLAID kayıtları cihazın **açılışını** içerir (`off-on`). Başta ani akım (inrush) ve oturma süreci, sonda kararlı çalışma var. Algoritma kaydın sonundan geriye doğru, akım RMS'i medyanına göre %3'ten az değişen **10 periyotluk** bir blok arar.

**PLAID'de sonuç:**

| Sınıf | Kararlı blok bulunan |
| --- | --- |
| Heater | 35 / 35 |
| Hairdryer | 156 / 156 |
| Laptop | **93 / 172** |

Laptop adaptörlerinde akım periyottan periyoda dalgalanıyor (`results/01_ham_kayit.png`, kayıt #28). Bunun sebebi, adaptörün kondansatörünün her periyotta farklı miktarda dolması ve yükün (laptopun çektiği güç) sürekli değişmesi olabilir. Blok bulunamayınca algoritma son 10 periyodu alıyor, ortalama yine anlamlı. Ama bu, laptop için %3 eşiğinin fazla sıkı olduğunu gösteriyor. İleride sınıfa göre eşik ya da başka bir kararlılık ölçütü denenebilir.

### 7.2 Neden ortalama?

> **Sezgi:** Bir masanın boyunu cetvelle 10 kez ölçüp ortalamasını almak gibi. Her ölçümde biraz farklı hata yaparsın, ama hatalar rastgele olduğu için bazen fazla, bazen eksik çıkar ve ortalamada birbirini götürür. 10 ölçümle hata yaklaşık üçte birine (1/√10) iner.
Her periyot = (aynı) gerçek dalga şekli + bağımsız gürültü. $N$ periyodun ortalamasında dalga şekli aynı kalır, gürültünün varyansı $N$ kat azalır:

$$\sigma_{ortalama}^2 = \frac{\sigma^2}{N} \quad\Rightarrow\quad \sigma_{ortalama} = \frac{\sigma}{\sqrt N}$$

10 periyotla gürültü genliği $1/\sqrt{10} \approx 0.32$'ye iner, yaklaşık **10 dB SNR kazancı**. Bu, akımın düşük olduğu cihazlarda (laptop ~0.4 A) özellikle önemli.

Bu yöntem, Kayabol'un istatistiksel sinyal işleme dersindeki "bilinmeyen sabit sinyalin gürültülü gözlemlerden kestirimi" probleminin doğrudan uygulaması: beyaz Gauss gürültüsü altında örnek ortalaması, en küçük varyanslı yansız kestiricidir.

**Kodda:** `src/preprocess.py` → `steady_state_slice()`, `process_record()`
**Kaynak:** Kay, S. M. *Fundamentals of Statistical Signal Processing, Vol. I: Estimation Theory* (örnek ortalamasının optimalliği); IEC 61000-4-7 (10 periyot penceresi).

---

## 8. Güç büyüklükleri

> **Sezgi:** Bu bölümdeki sayıların her biri tek bir soruyu cevaplıyor. RMS: ne kadar akım akıyor? Gerçek güç (P): cihaz gerçekte ne kadar enerji harcıyor? PF: akımın ne kadarı iş yapıyor? Crest: akım ne kadar sivri? Ayrıntılı ve formülsüz anlatım Bölüm 0.5'te. En önemli fikir şu: **düşük PF'nin iki farklı sebebi olabilir.** Laptopta akım şekli bozuk, harmonikler hatta gidip geliyor ama iş yapmıyor. Fan motorunda şekil düzgün ama akım gerilimden geride kalıyor. İkisini ayıran şey THD.

Hepsi temsilci periyot (256 örnek) üzerinden hesaplanıyor.

### 8.1 Tanımlar
$$V_{rms} = \sqrt{\frac{1}{N}\sum v[n]^2}, \qquad I_{rms} = \sqrt{\frac{1}{N}\sum i[n]^2}$$

$$P = \frac{1}{N}\sum v[n]\, i[n] \quad \text{(gerçek güç, ortalama anlık güç)}$$

$$S = V_{rms} I_{rms} \quad \text{(görünür güç)}, \qquad PF = \frac{P}{S}$$

**Kontrol:** PLAID'deki kayıtlarda $V_{rms}$ medyanı 119.9 V, ABD şebekesinin nominal 120 V'una uyuyor.

### 8.2 Güç faktörünün iki parçası
Gerilim neredeyse sinüs olduğunda yalnızca temel akım bileşeni gerçek güç taşır:

$$PF = \underbrace{\frac{I_1}{I_{rms}}}_{\text{bozulma faktörü}} \cdot \underbrace{\cos\varphi_1}_{\text{yer değiştirme faktörü}}, \qquad \frac{I_1}{I_{rms}} = \frac{1}{\sqrt{1 + THD^2}}$$

**PLAID'deki laptop ortalamalarıyla kaba bir kontrol:** THD = 1.276 → bozulma faktörü $1/\sqrt{1+1.276^2} = 0.617$. Ölçülen PF = 0.588 → $\cos\varphi_1 \approx 0.588/0.617 = 0.95$.

Yani laptopun düşük PF'si **faz kaymasından değil, harmonik bozulmadan** geliyor. Bu ayrım cihaz tanımada önemli: motorlu bir cihazda (fan gibi) düşük PF faz kaymasından gelir, adaptörde ise harmoniklerden. İkisi aynı PF'yi verebilir ama farklı öznitelik imzası bırakır.

### 8.3 Temel bileşen reaktif gücü (IEEE 1459)
Sinüs olmayan durumda "reaktif güç"ün tek bir kabul görmüş tanımı yok. IEEE Std 1459, temel bileşen için:

$$Q_1 = V_{1,rms}\, I_{1,rms} \sin\varphi_1 = \frac{V_1 I_1}{2}\sin\varphi_1$$

($V_1, I_1$ tepe genlikler, $\varphi_1$ gerilim ile akımın temel bileşenleri arasındaki faz farkı.)

### 8.4 Crest factor
$$CF = \frac{I_{tepe}}{I_{rms}}$$

Saf sinüste $\sqrt 2 = 1.414$. PLAID'de heater **1.415** (neredeyse saf sinüs), laptop **3.25** (dar ve sivri darbeler).

**Kodda:** `src/features.py` → `power_quantities()`
**Kaynak:** Hart, G. W. (1992). Nonintrusive appliance load monitoring. *Proc. IEEE*, 80(12) (cihazları P-Q düzleminde ayırma); IEEE Std 1459 (sinüs olmayan durumda güç tanımları).

---

## 9. V-I yörüngesi

> **Sezgi:** Bir periyot boyunca yatay eksene gerilimi, dikey eksene akımı koyup nokta nokta çizersen bir şekil çıkar. Rezistansta akım gerilimle birlikte hareket ettiği için bu şekil düz bir çizgi. Motorda akım geride kaldığı için çizgi açılıp bir elipse dönüşüyor. Laptopta akım yalnızca gerilim tepedeyken aktığı için uçlarında dikey sıçramalar olan yatay bir çizgi çıkıyor. Bu çizim, akımın hem şeklini hem de gerilime göre zamanlamasını tek bakışta gösteriyor. Literatürde en başarılı özniteliklerin bu şekilden çıkması bu yüzden.

![Temsilci periyotlar ve V-I yörüngeleri](results/01_temsilci_periyot.png)

Bir periyot boyunca akımı gerilime karşı çizince elde edilen eğri. Hem genliği hem de **akımın gerilime göre zamanlamasını** tek bir şekilde gösterir. Bu, genlik spektrumunun kaybettiği bilgi (Alıştırma 1, "kendin dene" 1).

| Yük | V-I şekli | Neden |
| --- | --- | --- |
| Rezistif (heater) | düz çizgi | $i = v/R$, aynı fazda |
| Endüktif/kapasitif | elips | faz farkı, elipsin açıklığı $\sin\varphi$ ile orantılı |
| SMPS (laptop) | yatay çizgi + uçlarda dikey sıçrama | akım yalnızca gerilim tepedeyken akıyor |
| Diyotlu (düşük kademe saç kurutma) | kırık, asimetrik | yarım periyot iletim |

Hafta 2'de bu eğriden sayısal öznitelikler çıkaracağız: kapalı alan, asimetri, orta bölüm eğimi, tepeden tepeye akım.

**Kaynak:** Lam, Fung, Lee (2007), IEEE Trans. Consumer Electronics (8 şekil özniteliği); Hassan, Javed, Arshad (2014), IEEE Trans. Smart Grid; Gao vd. (2015): PLAID'de RF ile V-I görüntüsü %81.8, P/Q %51.6, harmonikler %49.6, hepsi birlikte %86.0 doğruluk.

---

## 10. Veri seti ve değerlendirme

> **Sezgi:** Kendi verimiz henüz yok, bu yüzden yöntemi başkalarının topladığı veriyle geliştiriyoruz. PLAID ABD'de toplandı (120 V, 60 Hz), WHITED çoğunlukla Avrupa'da (230 V, 50 Hz). Önemli kural şu: modeli test ederken **hiç görmediği** cihazlarla test etmek gerekiyor. Aynı laptopun 5 kaydından bazıları eğitimde, bazıları testte olursa model "laptopları" değil "o laptopu" ezberler ve sınav kâğıdını önceden görmüş öğrenci gibi yüksek not alır. Gerçek hayatta ise karşısına hep yeni cihazlar çıkacak.

### 10.1 PLAID 2014
- 1074 kayıt, 11 cihaz tipi, 55 ev (Pittsburgh, ABD).
- 30 kHz örnekleme, 120 V / 60 Hz, kayıt başına ~2 s, cihazın açılışını içerir.
- Dosya yapısı: `6170897.zip` → `meta_2014.json` + `2014.zip` → `2014/<id>.csv` (sütunlar: akım, gerilim).

Bizim sınıflar: Heater 35 kayıt / 7 ev, Hairdryer 156 / 32, Laptop 172 / 34.

**Dikkat:** Heater az ve yalnızca 7 evden. İlk fikir, rezistif sınıfı PLAID'deki **akkor ampulle** (114 kayıt) güçlendirmekti: kararlı durumda o da saf rezistif. **D-09'dan sonra vazgeçildi.** Soğuk tungsten tel açılışta kararlı akımın ~3 katını çekiyor, kettle ise hiç tepe yapmıyor. İkisi aynı sınıfa konursa açılış özniteliği anlamını yitirir. Rezistif sınıf WHITED kettle'larıyla ve kendi kettle kayıtlarımızla güçlendirilecek.

### 10.2 60 Hz'lik PLAID'den 50 Hz'lik Türkiye şebekesine
PLAID ABD'de, 120 V / 60 Hz şebekede kaydedildi. Bizim şebeke 230 V / 50 Hz. Farkları üç gruba ayırıyoruz:

**1. Sinyal işlemeyle çözülen: frekansın kendisi.** Her periyot gerilimin sıfır geçişinden kesilip 256 örneğe getiriliyor (Bölüm 6). PLAID'de bir periyot ~500 örnek, bizde 256. İkisi de aynı forma giriyor ve h. harmonik her iki durumda da FFT'nin h. kutusunda. Model şebeke frekansını değil, bir periyodun şeklini görüyor. Donanım filtresinin benzetimi de şebeke frekansına göre ölçekleniyor (Bölüm 2.4, D-06).

**2. Öznitelik seçimiyle hafifletilen: gerilim seviyesi.** Aynı güçteki bir cihaz 230 V'ta 120 V'a göre yaklaşık yarı akım çeker ve cihazların güç dağılımları ülkeye göre farklı. Bu yüzden:
- **Ölçekten bağımsız öznitelikler** büyük ölçüde aktarılır: harmonik oranları ($I_h/I_1$), THD, PF, crest factor, normalize V-I şekli.
- **Mutlak öznitelikler** ($I_{rms}$, P) aktarılmaz. Bunlar ancak 50 Hz / 230 V verisiyle eğitilen modelde kullanılmalı.

**3. Ancak 50 Hz verisiyle kapanan: fizik ve cihaz farkları.**
- Endüktif reaktans $X = 2\pi f L$ frekansla değiştiği için motorlu cihazların faz açısı farklıdır.
- Adaptörlerde kondansatör 50 Hz'de iki dolum arasında daha uzun boşalır. Bu, akım darbesinin genişliğini ve harmonik içeriğini değiştirir.
- Şebeke geriliminin kendi harmonik bozulması ülkeden ülkeye değişir, rezistif yüklerin akımı bu bozulmayı aynen taşır (Bölüm 4.3).
- Cihaz tasarımları farklı.

**Strateji:**
1. Yöntem PLAID'de geliştiriliyor: kayıt sayısı fazla ve literatürde karşılaştırma noktası çok.
2. 50 Hz veri setleri ekleniyor:
   - **WHITED** (Kahl vd., 2016): 44.1 kHz, farklı ülkelerden, v1.1'de 1259 ölçüm. Ana klasörde 1339 kayıt ve 56 sınıf var. Bölgeler Almanya, Avusturya ve Endonezya (230/220 V, 50 Hz) ile **Kanada (r8: 120 V, 60 Hz)**. Yani WHITED'ın tamamı 50 Hz değil: iki laptoptan biri (Lenovo) Kanada'da ölçülmüş.
   - **COOLL** (Picon vd., 2016): Fransa, 50 Hz, 100 kHz, 42 cihaz / 12 tip.
3. Aktarım deneylerle ölçüldü: PLAID ↔ WHITED (D-07, D-08), PLAID + WHITED → COOLL (D-09).
4. Son model kendi 50 Hz / 230 V kayıtlarımızla eğitilecek. Açık veri setleri ön eğitim ve destek için kullanılacak.

### 10.3 Neden ev bazlı ayrım (GroupKFold / LOHO)?
Aynı evdeki aynı laptopun 5 kaydı birbirine neredeyse özdeştir. Rastgele bölmede bunların bir kısmı eğitimde, bir kısmı testte olur ve model **cihaz tipini değil o tek cihazı** ezberleyerek yüksek doğruluk alır. Gerçek kullanımda ise model hiç görmediği bir laptopla karşılaşacak. Bu yüzden testteki evler eğitimde hiç bulunmamalı. Gao vd. (2015) bunun için leave-one-house-out (LOHO) kullanıyor.

**Kodda:** `src/loader.py` → `Record.location`
**Kaynak:** Medico vd. (2020), *Scientific Data* 7:49 (PLAID); Gao vd. (2014), BuildSys (ilk PLAID sürümü).

### 10.4 WHITED'ı okumak
- **Format:** FLAC ses dosyası, 44.1 kHz, iki kanal: kanal 0 gerilim, kanal 1 akım. Değerler [−1, 1] aralığında normalize.
- **Ölçek:** Gerçek değer = örnek × ölçüm kitinin katsayısı (`_readme.txt`). MK1: gerilim × 1033.64, akım × 61.4835. MK2: gerilim × 861.15, akım × 60.200.
  - **Doğrulama:** 1800 W'lık kettle (MK2) için 0.2586 × 861.15 = 223 V ve 0.1225 × 60.2 = 7.4 A. 230 V şebekede 1800 W ile uyumlu.
- **Dosya adı:** `<Sınıf>_<Model>_<bölge>_<kit>_<zaman>.flac`. Grup olarak cihaz (Sınıf/Model) kullanılıyor, her cihazın ~10 kaydı var.
- **Şebeke frekansı:** Kanada kayıtları yüzünden her kayıtta gerilim spektrumundan tespit ediliyor.
- **Hazırlık:** Orijinal `WhiteD.zip` 2 GB. Ana kayıtlar ve `_readme.txt`, `whited_ana_kayitlar.zip` (322 MB) olarak ayrıldı. Deney klasörleri (mp3, sıkıştırma testleri) alınmadı. Orijinal zip kodda kullanılmadığı için 6 Aralık'ta proje klasöründen çıkarıldı (`_arsiv/disari_tasinacak/` → harici disk); gerekirse WHITED sitesinden yeniden indirilir.

**Kodda:** `src/loader.py` → `iter_whited()`, `parse_whited_name()`, `estimate_grid_freq()`

### 10.5 COOLL'u okumak
- **Ne?** Fransa'da (Orléans, 230 V / 50 Hz) ölçülmüş 42 cihaz, 12 tip: matkap, testere, taşlama, zımpara, planya, freze, çit budama, süpürge, fan, saç kurutma, sıcak hava tabancası (Paint_stripper) ve lamba. Çoğu **üniversal motorlu el aleti**. Kettle ve laptop yok.
- **Asıl özelliği:** Her cihaz **20 kez** açılmış ve her seferinde açılış anı 1 ms kaydırılmış (0, 1, …, 19 ms). 50 Hz'de bir periyot 20 ms olduğu için, aynı cihaz gerilim dalgasının bütün noktalarında açılmış oluyor. Başka hiçbir veri setinde bu kontrol yok.
- **Format:** 100 kHz, 6 s, 16 bit tek kanallı FLAC. Akım `scenarioC1_<id>.flac`, gerilim `scenarioV1_<id>.flac`. Değerler [−1, 1] aralığında; gerçek değer = örnek × `scaleFactors.txt` (satır = id; 1. sütun akım [A], 2. sütun gerilim [V]). Doğrulama: gerilim 225–230 V rms, frekans 49.94–50.05 Hz.
- **Zaman yapısı:** Cihaz ~0.5. saniyede açılıyor, ~5. saniyede kapanıyor (bazı kayıtlarda 1. saniyede açılıyor).
- **İki tuzak:**
  1. **Okuma:** `soundfile` (libsndfile) bu dosyalarda ilk 100.000 örnekten sonra "flac decoder lost sync" hatası veriyor. `ffmpeg` dosyanın tamamını hatasız çözüyor; ilk 100.000 örnek iki okuyucuda birebir aynı. Yükleyici bu yüzden ffmpeg kullanıyor.
  2. **Kapanış:** Kararlı blok kaydın sonundan geriye doğru aranıyor (Bölüm 7). COOLL'da son saniyede cihaz kapalı ve akım ~0, bu "sıfır akım" da sabit göründüğü için yanlışlıkla kararlı blok sayılabilir. Yükleyici kaydı kapanıştan 2 periyot önce kesiyor (`trim_after_off`).
- **Grup:** Aynı cihazın 20 kaydı neredeyse özdeş. Değerlendirmede grup = cihaz (leave-one-appliance-out).
- **Şifre:** Veri seti şifreli zip olarak dağıtılıyor, şifre yazarlardan isteniyor. Klasörde `Configs.zip` ve `Headers.zip` (cihazların güç, model bilgisi) yok, yalnızca veri ve üç metin dosyası var.

**Kodda:** `src/loader.py` → `iter_cooll()`, `cooll_metadata()`, `read_flac_ffmpeg()`, `trim_after_off()`

### 10.6 Altı sınıflı ortak tablo

> **Sezgi:** Üç veri seti aynı cihazlara farklı adlar veriyor: PLAID "Heater", WHITED "Kettle" diyor. Hepsini ortak bir dile çevirip tek tabloda topluyoruz. Ama asıl önemli sayı kayıt sayısı değil, **kaç farklı cihaz** olduğu. Aynı kettle'ın 10 kaydı, model için tek bir kettle demek. Cihaz bazlı değerlendirmede bir sınıfta 2 cihaz varsa, model o sınıfı test ederken yalnızca 1 cihazdan öğrenmiş olur.

**Sınıflar ve gerekçeleri:** Her sınıf fiziksel olarak farklı bir yük tipi (eylem-plani.md 4.1). Konu formundaki "5–8 ev aleti, farklı yük türleri" maddesini karşılıyor.

| Sınıf | Yük tipi | PLAID | WHITED | COOLL |
| --- | --- | --- | --- | --- |
| rezistif | saf direnç | Heater | Kettle | — |
| sac_kurutma | direnç + küçük fan motoru | Hairdryer | HairDryer | Hair_drayer |
| laptop | SMPS (kondansatör girişli) | Laptop | Laptop | — |
| vantilator | küçük motor | Fan | Fan | Fan |
| akkor_ampul | soğuk tel, açılışta ~3 kat akım | Incandescent Light Bulb | LightBulb | Lamp_3, Lamp_4 |
| supurge | üniversal motor | Vacuum | VacuumCleaner | Vacuum_cleaner |

**Dışarıda bırakılanlar:** WHITED Heater (tek cihaz; 03 deneyiyle tutarlılık için), COOLL Lamp_1 ve Lamp_2 (elektronik lamba, D-09). Bu ikisi "tanımadım" deneyinde (D-11) bilinmeyen cihaz olarak kullanılabilir.

**Sayılar** (grup = PLAID'de ev, WHITED ve COOLL'da cihaz):

| Sınıf | Grup (PLAID / WHITED / COOLL) | Toplam grup | 50 Hz grup | Kayıt | Kararlı blok bulunamayan |
| --- | --- | --- | --- | --- | --- |
| rezistif | 7 / 9 / 0 | 16 | 9 | 124 | 0 |
| sac_kurutma | 32 / 7 / 4 | 43 | 11 | 306 | 9 (hepsi WHITED) |
| laptop | 34 / 2 / 0 | 36 | **1** | 192 | 85 |
| vantilator | 23 / 6 / 2 | 31 | 8 | 215 | 0 |
| akkor_ampul | 23 / 7 / 2 | 32 | 9 | 224 | 0 |
| supurge | 8 / 4 / 7 | 19 | 11 | 218 | 0 |

1279 kaydın hepsi ön işlemeden hatasız geçti.

![Altı sınıfın öznitelik uzayı](results/05_oznitelik_uzayi.png)

**İlk gözlemler:**
- Akkor ampul açılış tepesiyle (~3) ayrılıyor, laptop yüksek THD ile (>1), süpürge yüksek açılış tepesi ve 3. harmonikle. Rezistif ile saç kurutma üst üste (D-07…D-09). Vantilatörler PF 0.5–0.99 arasında geniş bir alana yayılmış: "küçük motor" tek tip değil.
- **50 Hz'de yalnızca 1 laptop var.** Laptop sınıfının neredeyse tamamı PLAID'den (60 Hz). 50 Hz laptop için kendi kayıtlarımız kritik.
- **Laptopta veri setleri farklı şey kaydetmiş:** Açılış tepesinin medyanı PLAID'de 1.02, WHITED'da 2.08 (en fazla 269). WHITED kayıtları kondansatörün ilk dolma anını içeriyor, PLAID'dekiler çoğunlukla içermiyor gibi görünüyor. Açılış öznitelikleri laptop için veri setine bağlı.
- **Rezistif yük şebekenin bozulmasını taşıyor, ama ülkeye göre değil:** Ampullerin 3. harmonik oranı (medyan) COOLL'da 0.006, PLAID'de 0.017, WHITED'da 0.023. WHITED'ın PLAID'den yüksek çıkması, farkın yalnızca "ABD şebekesi daha bozuk" diye açıklanamayacağını gösteriyor; ölçüm yeri ve zamanına göre değişiyor olabilir. Kaynağı belirsiz.

**Kodda:** `src/loader.py` → `PROJECT_CLASSES_6`, `project_label()`; `scripts/05_veri_tablosu.py`
**Çıktılar:** `results/05_oznitelikler_6sinif.csv`, `results/05_sinif_ozeti.csv`, `results/05_oznitelik_uzayi.png`, `results/05_log.txt`

---

## 11. Deney ve karar günlüğü

Denediğimiz her şey, olumsuz sonuç verse bile buraya yazılıyor. Amaç, raporda "neden böyle yaptık" sorusuna veriyle cevap verebilmek. Her kayıtta şunlar var: **soru → yöntem → sonuç → karar**. Kod ve çıktı dosyaları belirtiliyor, böylece her sonuç yeniden üretilebilir.

**D** kayıtları deneyler. **T** kayıtları ölçüm aracının kendisi ve temel çizgi (T-01): D-10'dan itibaren her deneyin sonucu T-01'deki sayılarla karşılaştırılıyor.

### D-01 · Senkron olmayan pencere ve spektral sızıntı

- **Basitçe:** Şebeke 50 Hz'den biraz kayınca FFT harmonikleri yanlış ölçüyor. Pencere fonksiyonu yardımcı oluyor ama yetmiyor. Çözüm: her periyodu tam başından kesmek.
- **Tarih:** 29 Kasım 2026
- **Soru:** Şebeke frekansı 50 Hz'den kayınca sabit uzunluklu FFT penceresi harmonikleri ne kadar yanlış ölçer? Pencere fonksiyonu yeterli mi?
- **Yöntem:** Sentetik akım (temel + 3. + 5. harmonik). 12.8 kHz, 2560 örnek (50 Hz için 10 periyot). Şebeke 50.0 Hz ve 49.8 Hz. Dikdörtgen ve Hann penceresi.
- **Sonuç:**

| h | Dikdörtgen, hata | Hann, hata |
| --- | --- | --- |
| 1 | %1.1 | %0.1 |
| 3 | %2.8 | %0.9 |
| 5 | %5.4 | %2.6 |

  Hata harmonik derecesiyle büyüyor. Hann iyileştiriyor ama hatayı gidermiyor.
- **Karar:** Pencere fonksiyonu yerine **sıfır geçiş senkronizasyonu** kullanılacak: periyotlar gerilimin sıfır geçişinden kesilip tam 256 örneğe getirilecek (Bölüm 5–6).
- **Dosyalar:** `exercises/ex01_fft_harmonikler.py`, `results/ex01_sizinti.png`

### D-02 · Periyot yeniden örneklemede doğrusal ve kübik spline interpolasyon

- **Basitçe:** Küçük bir hatanın sebebini interpolasyon yöntemi sandık. Değiştirdik, hiçbir şey değişmedi. Hipotez yanlış çıktı, gerçek sebep D-03'te.
- **Tarih:** 29 Kasım 2026
- **Soru:** Ön işlemenin ilk sürümünde 5. harmonik %0.5 eksik çıktı (0.2985 / 0.3). Sebep doğrusal interpolasyon mu?
- **Yöntem:** Sentetik 60 Hz kayıt, 30 kHz. Aynı boru hattı önce doğrusal, sonra kübik spline interpolasyonla çalıştırıldı.
- **Sonuç:** 5. harmonik doğrusal ile 0.2985, spline ile 0.2983. **Fark yok.** Hipotez yanlış çıktı, hatanın kaynağı başka bir yerdeydi (D-03).
- **Karar:** Kübik spline tutuldu. Zararsız, ve bant sınırlı sinyalde teorik olarak daha doğru. Ancak bunu bir iyileştirme olarak raporlamıyoruz.
- **Dosyalar:** `src/preprocess.py` → `extract_cycles()`

### D-03 · Sıfır geçiş filtresinin kenar etkisi

- **Basitçe:** Filtre kaydın başında ve sonunda bozulma yapıyordu, biz de kararlı durumu tam sondan alıyorduk. Kenarları atınca hata kayboldu.
- **Tarih:** 29 Kasım 2026
- **Soru:** D-02'deki %0.5 hata nereden geliyor?
- **Yöntem:** Gürültüsüz sentetik kayıtta sıfır geçişleri arasındaki mesafeler incelendi.
- **Sonuç:** Kaydın ortasında periyot uzunluğu 499.750 örnek (doğru), son periyotlarda 497.4–505.5 arasında. Bant geçiren filtrenin `filtfilt` ile ileri-geri uygulanması kaydın iki ucunda da bozulma yaratıyor. Kararlı durum kaydın sonundan seçildiği için tam bu bölgeye denk geliyordu. Düzeltmeden sonra periyot uzunluklarının standart sapması 0.47'den 0.04 örneğe, 5. harmonik hatası %0.5'ten %0.1'e indi.
- **Karar:** `filtfilt`'e 10 periyotluk uzatma (`padlen`) verildi ve ilk/son 3 periyottaki geçişler atıldı.
- **Dosyalar:** `src/preprocess.py` → `rising_zero_crossings()`

### D-04 · RC filtre benzetiminin doğrulanması

- **Basitçe:** Bilgisayarda taklit ettiğimiz filtrenin, gerçek filtrenin teorik davranışıyla birebir uyuştuğunu kontrol ettik.
- **Tarih:** 29 Kasım 2026
- **Soru:** PLAID'e uyguladığımız sayısal RC filtre, analog filtrenin teorik cevabını doğru veriyor mu?
- **Yöntem:** Sentetik 60 Hz kayıt, filtreli ve filtresiz boru hattı. Harmoniklerdeki zayıflama, $|H(f)| = 1/\sqrt{1+(f/f_c)^2}$ ile karşılaştırıldı.
- **Sonuç:** 3. harmonik 0.9972 (teorik 0.9969), 5. harmonik 0.9923 (teorik 0.9916). Uyum %0.1'in içinde.
- **Karar:** Benzetim kabul edildi. PLAID'e eğitimden önce uygulanacak.
- **Güncelleme:** D-06'da kesim frekansının şebeke frekansına göre ölçeklenmesi gerektiği anlaşıldı. Bu test filtrenin Hz cinsinden doğruluğunu gösteriyor ve geçerliliğini koruyor.
- **Dosyalar:** `src/preprocess.py` → `simulate_rc_filter()`

### D-05 · Örtüşme (aliasing): mevcut RC filtre yeterli mi?

- **Basitçe:** Basit RC filtre, hızlı titreşimlerin harmonik gibi görünmesini yeterince engelliyor mu? Gerçek veriyle ölçtük: evet, hata ihmal edilebilir düzeyde.
- **Tarih:** 29 Kasım 2026
- **Soru:** 12.8 kHz'de örnekleyen ADC'nin önünde yalnızca birinci dereceden RC (2.3 kHz) var ve bu filtre Nyquist'te sadece −9.4 dB bastırıyor. Katlanan bileşenler öznitelikleri ne kadar bozuyor? 2. derece filtreye ya da aşırı örneklemeye (Bölüm 2.6) geçmek gerekli mi?
- **Yöntem:** PLAID'in 363 kaydı (Heater 35, Hairdryer 156, Laptop 172). 30 kHz veriye dört ölçüm zinciri uygulandı, hepsi aynı boru hattından geçti:
  - **B (mevcut):** RC → doğrudan 12.8 kHz örnekleme
  - **A (B'nin referansı):** RC → keskin sayısal filtre (5.8 kHz, >80 dB) → 12.8 kHz. Katlanma yok, aşırı örnekleme seçeneğinin karşılığı.
  - **D (filtresiz):** doğrudan 12.8 kHz örnekleme
  - **A0 (D'nin referansı):** keskin sayısal filtre → 12.8 kHz, RC yok

  Karşılaştırmalar B↔A ve D↔A0. Her çiftte tek fark katlanmanın engellenip engellenmemesi. Ölçüt: 2.–15. harmoniklerde, temel genliğe göre en büyük mutlak fark (yüzde puan). Hem 10 periyot ortalaması hem de tek periyot için hesaplandı.
- **Referansın doğrulanması:** A zinciri, 30 kHz'deki orijinal veriden hesaplanan özniteliklerden en fazla 0.002 yüzde puan sapıyor.
- **Sonuç (ilk sürüm, ölçeksiz: 60 Hz veri 12.8 kHz'de, yani periyot başına 213 örnek; RC 2.3 kHz):** Akımın Nyquist üstündeki gücü, temel bileşene göre (medyan): Laptop −31.9 dB, Hairdryer −55.4 dB, Heater −58.6 dB. Katlanmanın yol açtığı en büyük harmonik hatası (temel genliğin yüzde puanı):

| Sınıf | Zincir | Tek periyot, medyan | 10 periyot, medyan | 10 periyot, %95 | 10 periyot, en kötü |
| --- | --- | --- | --- | --- | --- |
| Laptop | filtresiz | 0.30 | 0.087 | 0.27 | 2.41 |
| Laptop | **RC 2.3 kHz** | 0.020 | **0.005** | **0.016** | **0.13** |
| Hairdryer | filtresiz | 0.018 | 0.005 | 0.016 | 0.042 |
| Hairdryer | **RC 2.3 kHz** | 0.001 | **<0.001** | **0.001** | **0.002** |
| Heater | filtresiz | 0.022 | 0.003 | 0.029 | 0.034 |
| Heater | **RC 2.3 kHz** | 0.001 | **<0.001** | **0.001** | **0.004** |

  Mevcut tasarımda en kötü laptop kaydında bile THD hatası %0.26, gerçek güç hatası %0.11, PF hatası 0.001. Crest factor'de en kötü hata %1.1.

  ![Örtüşme hatası, ölçeksiz](results/02_ortusme_hata_olceksiz.png)

- **Sonuç (eşdeğer mod, D-06'dan sonra tekrar):** İlk sürüm 60 Hz veriyi periyot başına 213 örnekle örnekliyordu. Bizim donanım ise periyot başına 256 örnek alacak, yani ilk sürüm donanımımızdan **daha zor** bir testti. Deney, donanımı periyot cinsinden birebir taklit edecek şekilde tekrarlandı: ADC 12.8 × 60/50 = 15.36 kHz (256 örnek/periyot), RC kesimi 2.76 kHz.

| Sınıf | Zincir | Tek periyot, medyan | 10 periyot, medyan | 10 periyot, %95 | 10 periyot, en kötü |
| --- | --- | --- | --- | --- | --- |
| Laptop | filtresiz | 0.18 | 0.063 | 0.18 | 1.53 |
| Laptop | **RC (eşdeğer)** | 0.003 | **0.001** | **0.003** | **0.038** |
| Hairdryer | filtresiz | 0.010 | 0.003 | 0.011 | 0.022 |
| Hairdryer | **RC (eşdeğer)** | <0.001 | **<0.001** | **<0.001** | **<0.001** |
| Heater | filtresiz | 0.011 | 0.002 | 0.007 | 0.019 |
| Heater | **RC (eşdeğer)** | <0.001 | **<0.001** | **<0.001** | **<0.001** |

  En kötü laptop kaydında THD hatası %0.08, gerçek güç hatası %0.02, crest factor hatası %0.96. Ölçeksiz modun sonuçları bu tekrarda birebir yeniden üretildi.

  ![Örtüşme hatası, eşdeğer](results/02_ortusme_hata.png)

- **Yorum:**
  1. **RC filtre katlanmayı ~15–20 kat azaltıyor.** Laptop medyanı 0.087 → 0.005 yüzde puan.
  2. **10 periyot ortalaması katlanmayı ayrıca ~3–7 kat azaltıyor.** Katlanan bileşenler şebekeyle tam senkron olmadığı için fazları periyottan periyoda değişiyor ve ortalamada sönümleniyor (Bölüm 7.2).
  3. **Kalan hata, sınıf içi değişkenliğin yanında ihmal edilebilir.** Laptopun 3. harmonik oranı kayıttan kayda ±30 yüzde puan değişiyor (`results/01_harmonikler.png`), katlanma hatası ise en kötü durumda 0.13 yüzde puan (eşdeğer modda 0.04).
- **Karar:** Prototip için **mevcut tasarım (RC 2.3 kHz ve doğrudan 12.8 kHz örnekleme) korunuyor.** 2. derece filtre eklenmiyor.
- **Kısıt ve açık risk:** PLAID 30 kHz'de kaydedildiği için 15 kHz'in üstünde bilgi içermiyor. Gerçek adaptörlerin onlarca kHz'deki anahtarlama gürültüsü bu deneyde **temsil edilmiyor**. Yani sonuç "katlanma en az bu kadar" diye okunmalı, gerçek donanımda daha kötü olabilir.
- **Takip:**
  - Firmware'de örnekleme hızı tek bir parametre olacak (12.8 / 51.2 kHz).
  - Prototip gelince laptop adaptörü 12.8 ve 51.2 kHz'de kaydedilecek ve aynı karşılaştırma gerçek veriyle tekrarlanacak.
  - Fark anlamlı çıkarsa donanım değişikliği gerektirmeyen aşırı örnekleme seçeneğine geçilecek.
- **Yöntem hataları ve düzeltmeleri** (raporda "doğrulama" başlığında anlatılabilir):
  1. İlk sürümde filtresiz zincir (D), RC'li referansla (A) karşılaştırılmıştı. Bu durumda RC'nin harmonikleri normal olarak zayıflatması da "katlanma hatası" gibi görünüyordu: laptop medyanı 1.4 yüzde puan, gerçek değer 0.087. A0 referansı eklenerek düzeltildi.
  2. İkinci sürümde zincirler kararlı durum bloğunu bağımsız seçiyordu. Laptop kaydı #180'de mevcut zincir 113–122. periyotları, referans 108–117. periyotları seçti. Akım periyottan periyoda değiştiği için fark katlanma gibi göründü (0.27 yüzde puan, filtresizden bile büyük). Test zinciri referansın periyotlarıyla değerlendirilecek şekilde düzeltildi. Düzeltmeden sonra RC'li zincir hiçbir kayıtta filtresizden kötü çıkmadı.
- **Dosyalar:** `scripts/02_ortusme_deneyi.py` (eşdeğer mod varsayılan, `--olceksiz` ile ilk sürüm), `results/02_ortusme_ozet.csv`, `results/02_ortusme_hata.png`, `results/02_ortusme_spektrum.png` ve aynılarının `_olceksiz` ekli sürümleri

### D-06 · RC filtre benzetiminin şebeke frekansına göre ölçeklenmesi

- **Basitçe:** 60 Hz verinin harmonikleri 50 Hz'dekinden farklı frekanslara düşüyor. Filtreyi de aynı oranla kaydırınca her harmonik bizim donanımdaki davranışı birebir görüyor.
- **Tarih:** 29 Kasım 2026
- **Soru:** PLAID 60 Hz, bizim şebeke 50 Hz. Filtre benzetimi PLAID'e 2.3 kHz kesimle uygulanınca harmonikler, bizim donanımda göreceği zayıflamayı görüyor mu?
- **Teori:** Öznitelikler harmonik cinsinden, filtre Hz cinsinden. PLAID'in h. harmoniği $60h$ Hz'de, bizimki $50h$ Hz'de. Kesim $2300 \times 60/50 = 2760$ Hz alınırsa $H(60h; 2760) = H(50h; 2300)$ olur (Bölüm 2.4).
- **Yöntem:** Sentetik 60 Hz kayıt (1., 3., 5., 9., 15. harmonik), 30 kHz. Filtre 2.3 kHz ve 2.76 kHz ile uygulandı. Temel bileşene göre harmonik zayıflaması, 50 Hz donanımın teorik cevabıyla karşılaştırıldı.
- **Sonuç:**

| h | Ölçeksiz (2.3 kHz) | Ölçekli (2.76 kHz) | Hedef: 50 Hz donanım |
| --- | --- | --- | --- |
| 3 | 0.9973 | 0.9981 | 0.9981 |
| 5 | 0.9919 | 0.9944 | 0.9944 |
| 9 | 0.9738 | 0.9816 | 0.9816 |
| 15 | 0.9312 | 0.9507 | 0.9510 |

  Ölçeksiz filtre 15. harmonikte %2 fazla zayıflatıyordu. Ölçekli filtre hedefi birebir veriyor.
- **PLAID'e etkisi:** Kayıt başına değişim küçük: THD'de medyan 0.0002, en fazla 0.019; PF'de en fazla 0.003. Laptop ortalamaları THD 1.271 → 1.276, crest 3.229 → 3.245.
- **Karar:** `process_record`, filtreyi kaydın şebeke frekansına göre ölçeklenmiş kesimle uyguluyor (`hw_cutoff_for()`). D-05 bu eşdeğer koşullarla tekrarlandı.
- **Dosyalar:** `src/preprocess.py` → `hw_cutoff_for()`, `process_record()`; `results/01_*` (yeniden üretildi)

### D-07 · PLAID ↔ WHITED aktarımı (60 Hz → 50 Hz)

- **Basitçe:** ABD verisiyle eğitilen model Avrupa verisinde çalışıyor mu? Laptop için evet. Asıl sorun ülke farkı değil, kettle ile saç kurutma makinesinin tek periyotta birbirine çok benzemesi.
- **Tarih:** 29 Kasım 2026
- **Soru:** PLAID'de (ABD, 60 Hz) eğitilen model WHITED'da (çoğunlukla Avrupa, 50 Hz) çalışıyor mu? Ölçekten bağımsız öznitelikler daha iyi mi aktarılıyor? PLAID'i eğitime eklemek 50 Hz'de faydalı mı?
- **Yöntem:** Ortak 3 sınıf. **rezistif:** PLAID Heater (35 kayıt / 7 ev) ve WHITED Kettle (89 / 9 cihaz). **saç kurutma:** PLAID 156 / 32 ev ve WHITED 70 / 7 cihaz. **laptop:** PLAID 172 / 34 ev ve WHITED 20 / 2 cihaz. RF ve XGBoost, dengeli sınıf ağırlıkları, seed 0. Beş senaryo:
  - **S1 PLAID içi:** GroupKFold(5), grup = ev
  - **S2 WHITED içi:** leave-one-device-out
  - **S3 PLAID → WHITED** ve **S4 WHITED → PLAID**
  - **S5 PLAID + WHITED → WHITED:** leave-one-device-out, PLAID'in tamamı eğitimde

  Öznitelik setleri: `olceksiz` (harmonik oranları, THD, PF, cos φ1, crest, form, göreli harmonik fazları) ve `olceksiz+mutlak` (+ I_rms, P, Q1).
- **Sonuç (makro F1):**

| Senaryo | RF, ölçeksiz | XGB, ölçeksiz | RF, +mutlak | XGB, +mutlak |
| --- | --- | --- | --- | --- |
| S1 PLAID içi | 0.63 | 0.71 | 0.62 | 0.82 |
| S2 WHITED içi | 0.67 | 0.64 | 0.72 | 0.69 |
| S3 PLAID → WHITED | 0.80 | 0.70 | 0.77 | 0.78 |
| S4 WHITED → PLAID | 0.67 | 0.66 | 0.69 | 0.67 |
| S5 PLAID+WHITED → WHITED | 0.64 | 0.70 | 0.75 | 0.79 |

- **Yorum:**
  1. **Laptop neredeyse her senaryoda %100 tanınıyor** (yalnızca S2'de XGB ile %90). SMPS ile rezistif yük ayrımı 60 → 50 Hz'e sorunsuz aktarılıyor.
  2. **Asıl sorun aktarım değil, kettle ile saç kurutma makinesinin ayrılamaması.** Bu, veri seti içinde bile geçerli: S1'de PLAID ısıtıcılarının duyarlılığı %0–37. İkisi de rezistif ısıtıcı ve kararlı durumdaki tek periyotları neredeyse özdeş: PF ≈ 0.994–0.997, THD 0.02–0.04 (`results/03_oznitelik_uzayi.png`).
  3. **PLAID → WHITED (S3), WHITED içinden (S2) bile iyi.** WHITED'da sınıf başına az cihaz var (laptopta 2). Leave-one-device-out bu yüzden zor ve sonuçlar oynak.
  4. **Mutlak özniteliklerin ve PLAID eklemenin etkisi tutarsız.** Bu veriyle net bir sonuç çıkarılamıyor.
  5. **Domain farkının kanıtları da görüldü:**
     - Rezistif yükün THD'si PLAID'de 0.027, WHITED'da 0.016. ABD şebeke gerilimi daha bozuk (Bölüm 4.3).
     - PLAID'deki saç kurutma makinelerinin bir kısmı diyotlu düşük kademeye sahip, WHITED'dakiler değil.
     - WHITED laptopları daha düşük THD'ye sahip (0.47'ye karşı 1.46).
- **Karar:** 60 → 50 Hz aktarımı bu sınıflar için kabul edilebilir. Asıl iyileştirme kettle ile saç kurutma ayrımında gerekiyor. Bu, D-08'e götürdü.
- **Dosyalar:** `scripts/03_aktarim_deneyi.py`, `results/03_oznitelikler.csv`, `results/03_aktarim_sonuclar.csv`, `results/03_aktarim_f1.png`, `results/03_aktarim_karisiklik.png`, `results/03_oznitelik_uzayi.png`

### D-08 · Açılış (geçici durum) öznitelikleri

- **Basitçe:** Kettle ile saç kurutma makinesi kararlı durumda aynı, ama açılışta farklı davranıyor: kettle anında oturuyor, saç kurutma küçük bir sıçrama yapıyor. Bunu modele ekleyince ayrım belirgin iyileşti.
- **Tarih:** 29 Kasım 2026
- **Soru:** Kararlı durumda ayırt edilemeyen kettle ve saç kurutma makinesi, açılış davranışından ayrılabilir mi?
- **Ön inceleme:** Periyot RMS'i, kararlı RMS'e bölünerek izlendi.

| | WHITED kettle | WHITED saç kurutma | PLAID ısıtıcı | PLAID saç kurutma |
| --- | --- | --- | --- | --- |
| Açılış tepesi / kararlı (medyan, %25–75) | 1.01 (1.00–1.01) | 1.03 (1.02–1.05) | 1.00 (0.65–1.01) | 1.05 (1.03–1.13) |
| Oturma süresi, periyot (medyan, %75) | 1, 1 | 2, 6 | 1, 48 | 2, 3 |

  Kettle anında oturuyor. Saç kurutma makinesi %3–5'lik bir tepe yapıp birkaç periyotta oturuyor. PLAID ısıtıcılarının bir kısmı ise yavaşça yükseliyor (0.65), muhtemelen fanlı ya da termostatlı ısıtıcılar.
- **Fiziksel hipotez (doğrulanmadı):** Kettle'ın rezistansı suyun içinde olduğu için soğuk kalıyor ve direnci sabit. Saç kurutma makinesinin teli havada hızla ısınıyor, direnci artıyor ve akım düşüyor. Fan motorunun kalkışı da tepeye katkı veriyor.
- **Yöntem:** Üç öznitelik eklendi, hepsi ölçekten ve şebeke frekansından bağımsız: `acilis_tepe` (ilk 10 periyottaki en büyük RMS / kararlı RMS), `oturma_s` (kararlı değerin %5'ine girme süresi, saniye), `kayma_25` (25 periyot sonra RMS / kararlı − 1). D-07 senaryoları `olceksiz+acilis` setiyle tekrarlandı.
- **Sonuç (makro F1, ölçeksiz → ölçeksiz+açılış):**

| Senaryo | RF | XGB |
| --- | --- | --- |
| S1 PLAID içi | 0.63 → **0.78** | 0.71 → **0.94** |
| S2 WHITED içi | 0.67 → 0.66 | 0.64 → 0.72 |
| S3 PLAID → WHITED | 0.80 → **0.85** | 0.70 → **0.85** |
| S4 WHITED → PLAID | 0.67 → 0.71 | 0.66 → 0.63 |
| S5 PLAID+WHITED → WHITED | 0.64 → **0.76** | 0.70 → **0.75** |

  PLAID içinde ısıtıcı duyarlılığı XGB ile %14'ten %77'ye çıktı. Laptop duyarlılığı S2/RF'de %60'a düştü. Bu, yalnızca 2 laptop cihazıyla yapılan leave-one-device-out'un oynaklığı.

  ![Aktarım sonuçları](results/03_aktarim_f1.png)
- **Karar:** Açılış öznitelikleri öznitelik setine ekleniyor. Eğitim verisinin bol olduğu senaryolarda (S1, S3, S5) tutarlı bir iyileşme var.
- **Kısıtlar:**
  - WHITED kayıtları açılışla birlikte başlıyor. Sıfır geçiş tespitinde ilk 3 periyot atıldığı için (D-03) açılışın bir kısmı kayboluyor. Açılış için kenar atmayan ayrı bir bölütleme gerekiyor.
  - WHITED'da cihaz sayısı az. Tek seed ile çalışıldı, sonuçlar oynak olabilir.
  - Fiziksel açıklama henüz bir hipotez.
- **Projeye etkisi:** Kendi veri toplamamızda **kayıt, cihaz prize takılmadan önce başlamalı**. Açılış anı kaydedilmezse bu bilgi kaybolur.
- **Sonradan (D-09):** Üçüncü bir veri setinde (COOLL) bu iyileşme tutmadı. Ayrım %1–5'lik bir farka dayanıyor ve bazı saç kurutma makinelerinde bu fark yok. Ayrıntı D-09'da.
- **Dosyalar:** `src/features.py` → `transient_features()`; `scripts/03_aktarim_deneyi.py` (`olceksiz+acilis` seti); `results/03_*`

### D-09 · COOLL: 50 Hz'de doğrulama, açılış fazı ve açılış özniteliğinin kırılganlığı

- **Basitçe:** Fransız veri seti COOLL üç şey gösterdi. (1) Ön işleme hattı gerçek 230 V / 50 Hz verisinde sorunsuz çalışıyor ve ABD + Almanya verisiyle eğitilen model Fransız saç kurutma makinelerini kararlı durumdan %92 doğru tanıyor. (2) Bizim açılış özniteliğimiz (periyot RMS'ine dayalı) cihazın hangi anda açıldığından neredeyse etkilenmiyor; bu iyi. (3) Ama D-08'de kettle ile saç kurutmayı ayıran "küçük açılış tepesi" her saç kurutmada yok. Açılış özniteliği eklenince COOLL'daki saç kurutmaların tanınması %92'den %75'e düştü. Kettle/saç kurutma ayrımının cevabı kendi kayıtlarımızdan gelecek.
- **Tarih:** 29 Kasım 2026
- **Sorular:**
  - A) Hat Fransa şebekesinden gelen 100 kHz veride çalışıyor mu?
  - B) Hiç görmediği bir cihazı ne kadar tanıyor? Rastgele bölme ile cihaz bazlı bölme arasında ne fark var?
  - C) Açılış öznitelikleri açılış fazına ne kadar duyarlı? (Kullanıcı fişi rastgele bir anda takacak.)
  - D) PLAID + WHITED ile eğitilen 3 sınıflı proje modeli COOLL'daki saç kurutma makinelerini tanıyor mu?
- **Yöntem:** 840 kaydın hepsi `process_record()` ile işlendi (RC filtre benzetimi dahil, 50 Hz için kesim 2.3 kHz). D-08'deki öznitelikler ve ek olarak iki ölçüm hesaplandı:
  - `acilis_faz_derece`: akımın başladığı an, gerilimin son yükselen sıfır geçişinden kaç derece sonra (0° sıfır geçiş, 90° gerilim tepesi).
  - `anlik_tepe`: açılıştan sonraki ilk 10 periyottaki en büyük |i| / kararlı tepe akım. `acilis_tepe` periyot RMS'ine, bu ise tek bir örneğe bakıyor.

  B için Random Forest (300 ağaç, dengeli, seed 0) iki bölmeyle: cihaz bazlı (leave-one-appliance-out) ve rastgele 5 katlı. Tek cihazı olan üç tip (sıcak hava tabancası, planya, freze) cihaz bazlı bölmede öğrenilemeyeceği için çıkarıldı: 9 tip, 39 cihaz, 780 kayıt. D için 03 deneyindeki PLAID + WHITED tablosunun tamamıyla eğitilip COOLL'da test edildi.
- **Sonuç A:** 840 kaydın hepsi işlendi, hepsinde kararlı blok bulundu. Şebeke frekansı 49.94–50.05 Hz ölçüldü. Ölçülen açılış fazları 0–360°'ye eşit dağılmış (45°'lik dilimlerde 77–129 kayıt). "Faz − 18°×gecikme" farkının dairesel yayılımı 28° (~1.5 ms), yani gecikme etiketleri açılış fazını gerçekten kaydırıyor. Bu, açılış anı tespitinin de doğru çalıştığını gösteriyor.
  - **Ara hata:** İlk sürümde açılış anı "|i| kaydın en büyük değerinin %5'ini ilk aştığı an" diye aranıyordu. Fan gibi küçük akımlı cihazlarda (0.17 A) gürültü sıçramaları eşiği aştığı için anlık tepe 0.2 gibi anlamsız değerler çıktı. Düzeltme: önce periyot RMS'iyle açılış periyodu bulunuyor, sonra yalnızca o periyodun içinde |i|'nin kararlı tepenin %10'unu aştığı örnek aranıyor.
- **Sonuç B (9 tip):**

| Öznitelik seti | Cihaz bazlı doğruluk | Cihaz bazlı makro F1 | Rastgele doğruluk |
| --- | --- | --- | --- |
| ölçeksiz | 0.46 | 0.40 | 0.996 |
| ölçeksiz + mutlak | 0.58 | 0.49 | 0.996 |
| ölçeksiz + açılış | 0.48 | 0.41 | 0.995 |
| hepsi | 0.59 | 0.50 | 0.999 |

  Rastgele bölme %99.9 diyor, gerçek (cihaz bazlı) başarı %59. Aynı cihazın 20 kaydı birbirinin neredeyse kopyası olduğu için rastgele bölmede model **tipi değil cihazı** ezberliyor (Bölüm 10.3). Cihaz bazlı başarının düşük olmasının nedeni de COOLL'un yapısı: 9 tipin 7'si aynı fiziksel yük, yani üniversal motor. Matkap, testere, çit budama, taşlama birbirine karışıyor (`results/04_cooll_karisiklik.png`). Saç kurutma (80/80) ve süpürge (120/140) en iyi tanınanlar. Bizim projedeki sınıflar ise fiziksel olarak farklı (rezistif, motor + ısıtıcı, SMPS), o yüzden bu zorluk bizde daha az.
- **Sonuç C (açılış fazı):**

  ![Açılış fazı](results/04_acilis_fazi.png)

  - **Akkor lamba (Lamp_3):** Anlık tepe açılış fazına göre **4.5 ile 12.9** arasında değişiyor, en büyük değer gerilim tepesinde (90° ve 270°). `acilis_tepe` ise yalnızca **2.7–3.3** arasında.
  - **Motorlar:** Matkapta (Drill_1) anlık tepe 8.9–9.9, `acilis_tepe` 8.5–10.4. `acilis_tepe` yükselen sıfır geçişin yakınında (0°/360°) en büyük, 90–250° arasında daha düşük. Nedeni net değil. Endüktif bir yükte sıfır geçişte açmak büyük kalkış akımı verir, ama o zaman 180°'deki (düşen) sıfır geçişte de aynı büyüklük beklenirdi, ölçümde öyle değil. Çekirdekteki kalıcı mıknatıslanma gibi yöne bağlı bir etki olabilir (doğrulanmadı).
  - **Saç kurutma:** Faz etkisi yok (`acilis_tepe` değişim katsayısı %0.1).
  - Tiplerin çoğunda `acilis_tepe` cihaz içinde %3–8 oynuyor. Lamba istisna (%30): orada elektronik lambalar ortalamayı bozuyor.
  - **`oturma_s` güvenilmez:** Aynı cihazın 20 kaydında bile değişim katsayısı tip medyanında %4–65.
  - **Elektronik kontrollü cihazlar:** 4 cihazda (Lamp_1 dimmerli lamba, Vacuum_cleaner_1 ve _5, Drill_2) akım anahtar ne zaman kapanırsa kapansın **hep aynı fazda** başlıyor (faz yayılımı < 2°). Yumuşak kalkış ya da dimmer devresi akımı kendisi başlatıyor.
- **Sonuç D (PLAID + WHITED → COOLL):**

| COOLL cihazı | ölçeksiz: tahmin (rezistif / saç kurutma / laptop) | ölçeksiz + açılış |
| --- | --- | --- |
| Saç kurutma 1–4 (80 kayıt) | 6 / **74** / 0 → %92.5 doğru | 20 / **60** / 0 → %75 doğru |
| Akkor/halojen lamba 3–4 (PF 0.999, THD %3) | 26 / 14 / 0 | 0 / 40 / 0 |
| Elektronik lamba 1–2 (PF 0.35–0.56) | 0 / 0 / 40 | 0 / 0 / 40 |
| Sıcak hava tabancası (ısıtıcı + fan) | 4 / 16 / 0 | 0 / 20 / 0 |

  Açılış özniteliği eklenince **Hair_drayer_1'in 20 kaydının hepsi kettle sanıldı.** Bu makinenin açılış tepesi 1.015. Bu, kettle'ların aralığında: PLAID ısıtıcılarında %90'lık dilim 1.015, WHITED kettle'larında %75'lik dilim 1.015. Diğer üç makinede tepe 1.03, 1.03 ve 1.10.

  ![Açılış tepesi karşılaştırması](results/04_acilis_tepe_karsilastirma.png)

- **Yorum:**
  1. Kararlı durumdaki ölçeksiz öznitelikler 60 → 50 Hz aktarımını üçüncü, bağımsız bir veri setinde de geçti. 10.2'deki strateji doğrulandı.
  2. D-08'deki iyileşme **kırılgan**. Kettle ile saç kurutmayı ayıran fark %1–5'lik bir açılış tepesi ve bu fark makineden makineye değişiyor. Bazı saç kurutmalarda neredeyse hiç yok. PLAID ve WHITED'da işe yaraması, o veri setlerindeki makinelerin özelliği olabilir.
  3. Akkor lamba "büyük tepe yapan rezistif yük". Açılış özniteliğiyle saç kurutma sanılıyor, çünkü model "tepe yapan rezistif = saç kurutma" diye öğrenmiş. Model akkor lambayı hiç görmedi.
  4. Elektronik lambalar laptop sanılıyor. Model yalnızca 3 sınıf bildiği için her cihazı birine yerleştirmek zorunda. "Bilinmeyen cihaz" diyebilen bir yapı gerekiyor.
  5. Periyot RMS'ine dayalı açılış ölçüsü, anlık tepeye göre açılış fazından çok daha az etkileniyor. Öznitelik tanımı doğru seçilmiş.
- **Karar:**
  - `acilis_tepe` öznitelik setinde kalıyor ama **kettle/saç kurutma ayrımı bu özniteliğe emanet edilmeyecek**. Karar kendi kayıtlarımızla verilecek: kettle ve saç kurutma makinesi her biri en az 20 kez, rastgele anlarda açılacak (COOLL protokolü).
  - Anlık tepe öznitelik olarak **kullanılmayacak**: açılış fazına çok duyarlı.
  - Akkor ampul ilk güvenli test yükü olarak kalıyor, ama rezistif sınıfa eklenmeyecek. Açılışı (3 kat tepe) kettle'dan çok farklı. Ya ayrı bir sınıf olacak ya da yalnızca test yükü olarak kalacak.
  - "Bilinmeyen cihaz" (open-set) seçeneği öneriler listesine eklendi.
- **Kısıtlar:** COOLL'da kettle ve laptop yok, yalnızca saç kurutma projeyle ortak. 4 saç kurutmanın güç kademeleri bilinmiyor (`Headers.zip` klasörde yok). Tek seed.
- **Dosyalar:** `src/loader.py` → `iter_cooll()`; `scripts/04_cooll_deneyi.py`; `results/04_cooll_oznitelikler.csv`, `04_cooll_siniflandirma.csv`, `04_cooll_karisiklik.png`, `04_acilis_fazi.png`, `04_acilis_fazi_cihaz.csv`, `04_acilis_fazi_ozet.csv`, `04_aktarim_cooll.csv`, `04_acilis_tepe_karsilastirma.png`, `04_log.txt`

> **Sezgi: Neden akkor lambanın tepesi açılış anına bu kadar bağlı?** Soğuk tungsten telin direnci sıcakken olduğunun yaklaşık onda biri. Lamba gerilimin tepesinde (90°) açılırsa, tel daha ısınmadan tam 325 V'u görür ve akım bir anda kararlı tepenin ~13 katına fırlar. Sıfır geçişte (0°) açılırsa gerilim sıfırdan yavaş yavaş yükselir. Tel bu çeyrek periyotta (5 ms) ısınmaya başladığı için tepe ~5 katta kalır. Periyot RMS'i ise bir periyodun tamamının ortalaması. Tel birkaç periyot boyunca ısınmaya devam ettiği için ilk periyodun RMS'i, açılış hangi anda olursa olsun benzer çıkıyor (~3 kat). Tek bir örneğe bakmak "şansa" bağlı, periyodun ortalamasına bakmak değil.


### T-01 · Ölçüm aracı (`train.py`) ve 6 sınıflı temel çizgi

- **Basitçe:** Bütün deneyleri aynı cetvelle ölçmek için bir araç yazdık: hiç görmediği cihazlarla test, 10 farklı seed, ortalama ± sapma. 6 sınıfta, üç veri setinde makro F1 **0.90 ± 0.02**. Aynı model rastgele bölmeyle 0.997 diyor. En zayıf halka yine kettle: kettle kayıtlarının %36'sı saç kurutma sanılıyor.
- **Tarih:** 6 Aralık 2026
- **Soru:** (1) Altı sınıfta cihaz bazlı başarı nedir? (2) Bu sayı ne kadar oynuyor, iki yöntem arasındaki fark ne zaman gerçek bir fark sayılır? (3) Hangi öznitelik grubu neye katkı veriyor?
- **Yöntem:** Bölüm 10.6'daki tablo (1279 kayıt, 96 farklı ev/cihaz). RF (300 ağaç) ve XGBoost (300 ağaç, derinlik 4), ikisi de dengeli sınıf ağırlığıyla. Dört öznitelik seti: `olceksiz` (25), `+mutlak` (I_rms, P, Q1), `+acilis` (açılış tepesi, oturma süresi, kayma), `hepsi`. Her biri için 10 seed × 5 katlı çapraz doğrulama:
  - **Cihaz bazlı:** `StratifiedGroupKFold`, grup = veri seti/ev ya da cihaz. Aynı grubun kayıtları hiçbir katta hem eğitimde hem testte değil (kodda doğrulandı).
  - **Rastgele:** `StratifiedKFold`, yalnızca karşılaştırma için.

  Seed iki şeyi değiştiriyor: hangi cihazların teste düştüğünü ve modelin kendi rastgeleliğini. Her seed'de her kayıt tam bir kez testte. Metrik bütün test tahminlerinden hesaplanıyor.

> **Sezgi: Neden 10 seed?** Tek bir F1 değeri, masanın boyunu bir kez ölçmek gibi. Burada hangi cihazların teste düştüğü şansa bağlı: zor bir kettle bir seferde testte, bir seferde eğitimde olabiliyor. 10 kez farklı karıştırıp ölçünce iki sayı çıkıyor. **Standart sapma (std):** tek bir çalıştırmanın ne kadar oynayabileceği, burada ~0.015. **Standart hata (sh = std/√10):** ortalamanın kendisinin ne kadar güvenilir olduğu, ~0.005. Durak 7'deki "10 periyodun ortalaması gürültüyü √10 kat azaltır" fikrinin aynısı, bu sefer periyotlara değil sonuçlara uygulanıyor.

> **Sezgi: Makro F1.** F1, bir sınıf için "doğru yakaladıklarım" ile "yakaladım dediklerimin doğruluğu" arasındaki dengeyi tek sayıya indiriyor. Makro F1, altı sınıfın F1'inin düz ortalaması. 306 kayıtlı saç kurutma ile 124 kayıtlı kettle aynı ağırlığı alıyor. Düz doğruluk kalabalık sınıfların arkasına saklanabilir, makro F1 saklanamaz.

- **Sonuç (makro F1, 10 seed, ortalama ± std):**

| Öznitelik seti | RF, cihaz bazlı | XGB, cihaz bazlı | RF, rastgele | 50 Hz kayıtlarda doğruluk (RF, cihaz bazlı) |
| --- | --- | --- | --- | --- |
| ölçeksiz | 0.800 ± 0.013 | 0.785 ± 0.017 | 0.997 | 0.78 |
| + mutlak | 0.819 ± 0.016 | 0.809 ± 0.023 | 0.999 | 0.80 |
| + açılış | 0.896 ± 0.014 | 0.851 ± 0.021 | 0.997 | 0.89 |
| hepsi | **0.900 ± 0.018** | 0.888 ± 0.018 | 0.997 | 0.88 |

  ![Temel çizgi](results/06_temel_f1.png)

  **Sınıf bazlı F1 (RF):**

| Sınıf | ölçeksiz | + açılış | hepsi |
| --- | --- | --- | --- |
| rezistif | 0.56 | 0.74 | 0.69 ± 0.07 |
| saç kurutma | 0.81 | 0.88 | 0.89 |
| laptop | 0.91 | 0.91 | 0.96 |
| vantilatör | 0.72 | 0.92 | 0.93 |
| akkor ampul | 0.85 | 0.99 | 0.97 |
| süpürge | 0.94 | 0.94 | 0.96 |

  ![Karışıklık matrisi](results/06_temel_karisiklik.png)

- **Yorum:**
  1. **Rastgele bölme yine yanıltıcı:** 0.997'ye karşı 0.900. Fark D-09'daki kadar büyük değil, çünkü burada sınıflar fiziksel olarak farklı. Ama 0.997'nin ölçtüğü şey "bu cihazı daha önce gördüm mü", tanıma değil.
  2. **Açılış öznitelikleri büyük katkı veriyor (+0.10), ve fiziksel olarak anlamlı yerlerden:** vantilatör 0.72 → 0.92 (motor yavaş kalkıyor), akkor ampul 0.85 → 0.99 (soğuk tel tepesi), rezistif 0.56 → 0.74. D-09'daki uyarı geçerliliğini koruyor: kettle/saç kurutma ayrımında açılışa güvenilmiyor. Ama ampul ve motorlarda açılış, cihazın fiziğinden gelen sağlam bir iz.
  3. **Rezistif en zayıf sınıf (F1 0.69 ± 0.07, sapması da en büyük).** Kettle'ların %36'sı saç kurutma sanılıyor, tersi %7. Asimetri kayıt sayısından geliyor (124'e karşı 306): dengeli ağırlığa rağmen belirsiz durumda model kalabalık sınıfa kayıyor. Rezistif sınıfın yalnızca 16 grubu var, hangisinin teste düştüğü sonucu çok oynatıyor.
  4. **Hangi fark gerçek?** Kaba kural: iki sonucun farkı, standart hatalarının birleşiminin (√(sh₁² + sh₂²)) 2 katından büyükse gerçek sayılır. Burada bu eşik ~0.015.
     - ölçeksiz → + açılış: +0.096. Eşiğin ~6 katı, **gerçek**.
     - + açılış → hepsi: +0.004. **Fark yok.**
     - RF ile XGB (hepsi): 0.012. Eşiğin altında, **ayırt edilemiyor**.
  5. **Mutlak öznitelikler bu karışık veride az katkı veriyor (+0.02).** I_rms ve P, 120 V (PLAID) ile 230 V (WHITED, COOLL) arasında aynı cihaz için farklı. Kendi 230 V verimizde daha anlamlı olmalarını bekliyoruz. 50 Hz kayıtlardaki doğruluk sütunu bu yüzden ayrıca tutuluyor.
- **Karar:**
  - **Ölçüm standardı:** cihaz bazlı, 10 seed, makro F1 ortalama ± std. Rastgele bölme yalnızca karşılaştırma satırı olarak raporlanacak.
  - **Varsayılan model RF.** XGB'den kötü değil ve daha basit. XGB karşılaştırma olarak raporlanmaya devam edecek.
  - **Temel çizgi:** RF, hepsi, **0.900 ± 0.018** (sh 0.006). Sonraki deneylerde bir iyileşme, en az ~0.015 fark ederse gerçek sayılacak.
  - **Sıradaki iş D-10 (rezistif artık):** En zayıf sınıf tam olarak onun hedeflediği yer.
- **Kısıtlar:**
  - 10 seed, ölçüm aracının oynamasını söylüyor. Bu 96 cihazın dünyadaki bütün kettle'ları ne kadar temsil ettiğini söylemiyor. Onu ancak yeni cihazlar (kendi kayıtlarımız) gösterir.
  - 50 Hz'de yalnızca 1 laptop var (10.6). Laptop sonuçları neredeyse tamamen 60 Hz verisinden.
  - Hiperparametreler ayarlanmadı (300 ağaç, varsayılanlar). Ayar yapılırsa iç içe çapraz doğrulama gerekir, yoksa test verisi ayara sızar.
- **Dosyalar:** `src/train.py` (`evaluate()`, `summarize()`, `python -m src.train`); `results/06_temel_ozet.csv`, `06_temel_seed.csv`, `06_temel_f1.png`, `06_temel_karisiklik.png`, `06_log.txt`

### D-10 · Kettle ile saç kurutma: kademe etiketi ve rezistif artık

- **Basitçe:** İki fikri denedik. (1) Saç kurutmanın düşük kademesini ayrı öğretmek: hiçbir şey değiştirmedi, çünkü düşük kademe zaten %100 doğru tanınıyordu. (2) Saç kurutmanın fan motorunu, akımın "gerilimle açıklanamayan" kısmında aramak: motor izi ölçüm gürültüsünün altında kaldı, hipotez doğrulanmadı. Ayrımda küçük bir katkı var (ikili F1 0.83 → 0.84, anlamlı değil). Beklenmedik ve değerli bir bulgu da çıktı: PLAID ile WHITED'ın ölçüm zincirinde **~4°'lik bir faz hatası** var. Bizim donanımda da benzeri olacak, kalibrasyon bu yüzden şart.
- **Tarih:** 6 Aralık 2026
- **Soru:** T-01'deki en zayıf halka (rezistif F1 0.69; kettle'ların %36'sı saç kurutma sanılıyor) güçlendirilebilir mi?

**Bölüm A · Isınma: saç kurutmanın düşük kademesi ayrı etiket (iş I)**
- **Yöntem:** 2. harmonik / temel > 0.3 olan saç kurutma kayıtları `sac_kurutma_dusuk` diye etiketlendi. Dağılım çift tepeli, eşik keyfi değil: 0.2–0.4 arasında hiç kayıt yok. Sonuç 34 kayıt, hepsi PLAID'den, 7 evden; bu 7 evin bütün kayıtları düşük kademe. Model ince etiketle eğitildi, tahminler ana sınıfa geri çevrilip puanlandı (`train.evaluate(..., fine=True)`).
- **Sonuç:** Makro F1 0.900 → 0.898 (RF, hepsi, 10 seed), yani **fark yok**. Doğrusal bir modelle (LDA) de fark yok (0.828 → 0.828).
- **Neden:** Düşük kademe kayıtlarının **hepsi** zaten doğru tanınıyor (3 seed'de %100). 2. harmoniği o kadar belirgin ki (h2/h1 ≈ 0.45) karıştırılacak başka bir şey yok. Hatanın tamamı yüksek kademe ile kettle arasında. Karar ağaçları zaten bir sınıfın içindeki farklı "adacıkları" ayrı ayrı öğrenebiliyor.
- **Karar:** `fine` seçeneği kodda kalıyor (kendi verimizde kademeler önemli olabilir), varsayılan değil. recommendations madde 7 bu sonuçla güncellendi.

**Bölüm B · Rezistif artık**

> **Sezgi: En küçük kareler bir izdüşümdür.** Bir periyodun 256 gerilim değerini 256 boyutlu uzayda bir ok (v) gibi, akımı da başka bir ok (i) gibi düşün. Kettle'da i, v ile aynı doğrultuda: i = g·v. En iyi g, i'nin v üzerine düşürdüğü **gölge**: ĝ = (v·i)/(v·v) = Σvi/Σv². Gölgeden geriye kalan r = i − ĝv, v'ye **dik** olan kısım. Yani "akımın gerilimle açıklanamayan payı" geometrik olarak bir dik bileşen. ρ = ‖r‖/‖i‖ bu dik bileşenin, akımın tamamına oranı. Kettle'da sıfır olmalı.

> **Sezgi: Faz hatası neden artık bırakır?** Akım gerilime göre δ kadar kaymışsa akım oku v'den δ açısıyla ayrılır. Dik bileşen ‖i‖·sin δ olur. 1° → ρ = 0.017, 4° → 0.07. Aradığımız motor izi %1–3 civarında, yani 1°'lik ölçüm hatası bile izi gömer. Çözüm: v'nin yanına 90° kaydırılmış bir kopyasını (v₉₀) da açıklayıcı olarak koymak: i ≈ a·v + b·v₉₀. Bu model faz kaymasını ve doğrusal her şeyi yutar. Geriye yalnızca gerilimin şeklini takip etmeyen (doğrusal olmayan) akım kalır: ρ_lin.

- **Yöntem:** Her kaydın temsilci periyodundan (`05_periyotlar.npz`) `features.resistive_residual()`:
  - `artik_rho`: saf direnç modelinin artığı.
  - `artik_rho_lin`: faz düzeltmeli modelin artığı.
  - Faz düzeltmeli artığın 2., 3., 5. harmonikleri, çift harmonikleri ve 8–15. harmonikleri (akımın temel genliğine oranla).
  - `artik_faz`: eşdeğer faz kayması. Yalnızca tanı için; modele girmiyor.

  **Sentetik doğrulama:** 1°'lik gecikmede ρ = 0.0175 (sin 1° = 0.01745), ρ_lin = 0.0009. Akımın %3'ü kadar doğrultuculu bir motor akımında ρ = ρ_lin = 0.011, yani faz düzeltmesi motor izini silmiyor.

  **Değerlendirme:** İkili problem (rezistif ↔ saç kurutma; 430 kayıt, 54 grup) ve 6 sınıf; cihaz bazlı, 10 seed, RF.
- **Sonuç 1 · Veri setlerinin faz hatası** (rezistif yüklerde, saf dirençte 0° olmalı):

| | Faz (medyan) | Artık, faz düzeltmesiz | Artık, faz düzeltmeli |
| --- | --- | --- | --- |
| PLAID ısıtıcı | **−4.0°** | 0.086 | 0.011 |
| WHITED kettle | **−4.2°** | 0.074 | 0.011 |
| COOLL saç kurutma / akkor lamba | **+0.3° / 0.0°** | — | 0.008 |

  PLAID ve WHITED'da akım gerilimden ~4° **önde** görünüyor. Bir kettle için fiziksel olarak anlamsız; bu, ölçüm zincirinin hatası. Gerilim tarafındaki trafo ya da bölücü gerilimi biraz geç ölçüyor olabilir (doğrulanmadı). Faz düzeltmesiz artığın neredeyse tamamı bu hata: sin 4.2° = 0.073. COOLL'un ölçüm zinciri ise fazda doğru. Üç PLAID ısıtıcı kaydı +11°'de: triyaklı güç ayarı (Bölüm 4.3).
- **Sonuç 2 · Motor izi:** Faz düzeltmeli artık (medyan):

| | Kettle | Saç kurutma (yüksek kademe) |
| --- | --- | --- |
| PLAID | 0.011 | 0.016 |
| WHITED | 0.011 | 0.008 |
| COOLL | — | 0.008 |

  Saç kurutmalar kettle'lardan **ayrışmıyor**. WHITED ve COOLL'da saç kurutmanın artığı kettle'ınkinden bile küçük. Kettle'larda ~%1'lik bir taban var, motorun izi bu tabanın altında kalıyor. Bu taban ölçüm zincirinin kendi doğrusalsızlığı ve gürültüsü olabilir. Bazı cihazlarda artık 0.03–0.06'ya çıkıyor (`07_artik_dagilim.png`), ama bu sınıfa değil cihaza bağlı.

  ![Artık dağılımı ve faz hatası](results/07_artik_dagilim.png)

- **Sonuç 3 · Sınıflandırma** (makro F1, 10 seed):

| Öznitelik seti | İkili (kettle ↔ saç kurutma) | Rezistif F1 |
| --- | --- | --- |
| ölçeksiz | 0.737 ± 0.031 | 0.60 |
| ölçeksiz + artık | 0.782 ± 0.033 | 0.67 |
| ölçeksiz + açılış | 0.825 ± 0.035 | 0.74 |
| ölçeksiz + açılış + artık | **0.839 ± 0.031** | 0.76 |
| yalnız artık (7 öznitelik) | 0.793 ± 0.036 | 0.71 |

  6 sınıfta: T-01 0.900 ± 0.018 → hepsi + artık 0.908 ± 0.018 (rezistif 0.69 → 0.72).

  ![İkili sonuç](results/07_ikili_f1.png)

  **Hangi fark gerçek?** İkilide standart hata ~0.011, eşik (T-01'deki kural) ~0.03. Bu ölçüyle:
  - ölçeksiz → + artık: +0.045. Eşiğin biraz üstünde, **zayıf ama gerçek**.
  - + açılış → + açılış + artık: +0.014. **Anlamlı değil.**
  - 6 sınıfta +0.008. Eşik 0.017, **anlamlı değil**.
- **Yorum:**
  1. **Motor hipotezi doğrulanmadı.** Fan motorunun akımı bu veri setlerinde ölçüm tabanının (~%1) altında. Artığın küçük katkısı ρ'nin kendisinden değil, artığın yüksek harmoniklerindeki küçük farklardan geliyor.
  2. **"Yalnız artık" (7 öznitelik), 25 öznitelikli ölçeksiz setten iyi (0.79'a karşı 0.74).** Muhtemel sebep: artık, gerilimin kendi bozulmasını dışarıda bırakıyor. THD ve harmonik oranları ise şebekeye bağlı, yani ülkeden ülkeye değişiyor (D-07). Bu bir hipotez, ayrıca sınanmadı.
  3. **Asıl değerli bulgu faz hatası.** İki büyük açık veri setinde 4°'lik sistematik bir hata var. `cos_phi1` ve `q1` öznitelikleri bu hatayı taşıyor: rezistif bir yükte Q1 sıfır yerine negatif çıkıyor (Q1/P medyanı PLAID'de −0.071, WHITED'da −0.074; tan 4° = 0.070). Bu, modelin veri setini "tanımasına" yol açabilecek bir iz. Bizim ZMPT modülü de bir trafo ve op-amp katı içeriyor; benzer bir faz hatası beklemeliyiz.
- **Karar:**
  - **Karar kapısı (eylem-plani 3.5):** İkili F1 en iyi 0.84, yani 0.75–0.90 bandında. Kettle ve saç kurutma için **hiyerarşik çıktı** planlanıyor: önce "rezistif ısıtıcı", sonra güven skoruyla alt tahmin ("muhtemelen kettle, %72"). Son karar kendi verimizle (sınıf başına en az 3 cihaz) verilecek.
  - **Artık öznitelikleri varsayılan sete eklenmiyor:** katkıları anlamlı değil. `features.RESIDUAL` olarak kodda duruyor.
  - **Kalibrasyon (iş H) için zorunlu adım:** Kettle ile faz kalibrasyonu. Hedef: kettle'ın eşdeğer fazı 0° ± 0.3° (`artik_faz` bunu ölçmek için hazır bir araç). recommendations madde 3 bu bulguyla güncellendi.
  - **Yeni fikir (sınanmadı):** Açık veri setlerinde veri seti başına faz düzeltmesi (PLAID ve WHITED'a +4°). Hem öznitelikleri bizim kalibre edilmiş donanıma benzetir hem de veri seti izini siler. todo'ya eklendi.
- **Ek gözlem (faz hatasının türü):** Bir WHITED kettle'ının akımı FFT ile tam 4.2° geciktirilince (her harmonik h × 4.2°, yani sabit bir zaman gecikmesi) saf direnç artığı 0.0745 → 0.0168'e iniyor, ama faz düzeltmeli artık 0.0109 → 0.0168'e **çıkıyor**. Yani ölçüm hatası harmoniklerde basit bir zaman gecikmesi gibi değil, frekanstan bağımsız bir faz kayması gibi davranıyor. Tek bir gecikme düzeltmesi yetmiyor; kalibrasyonda (iş H) **harmonik başına** faz düzeltmesi planı bu yüzden doğru.
- **Kısıtlar:** Artık tabanının (~%1) kaynağı belirlenmedi. Tek bir 90° bileşen, harmonik başına farklı faz kaymasını (sabit zaman gecikmesi) tam yakalamıyor; tahmini etkisi ~0.003, tabanın yanında küçük. Saç kurutma motor devreleri markaya göre değişiyor (bazılarında AC motor; onun akımı doğrusal olduğu için artıkta görünmez).
- **Dosyalar:** `src/features.py` → `resistive_residual()`, `quadrature()`, `RESIDUAL`; `src/train.py` → `add_fine_labels()`, `evaluate(fine=...)`, `load_table()`; `scripts/05_veri_tablosu.py` (artık `05_periyotlar.npz` da yazıyor); `scripts/07_rezistif_artik.py`; `results/07_ince_etiket.csv`, `07_artik_oznitelikler.csv`, `07_sonuclar.csv`, `07_artik_dagilim.png`, `07_ikili_f1.png`, `07_log.txt`

---

### D-11 · "Tanımadım" demek ve hiyerarşik çıktı

- **Basitçe:** Model şimdiye kadar her prize takılan şeye altı isimden birini veriyordu; buzdolabını da "vantilatör" diye çağırıyordu. Bu deneyde modele **"tanımadım" deme hakkı** verdik ve bu hakkı ne kadar iyi kullandığını, hiç görmediği 60 tip, 1964 kayıtlık bir "yabancılar havuzu"yla ölçtük. Bilinen cihazlarda en fazla 5 puan doğruluk kaybetmeye razı olunca yabancıların **~%40'ını** yakalıyor. Yakalayamadıkları rastgele değil: monitör, modem, oyun konsolu "laptop" sanılıyor (hepsi aynı anahtarlamalı güç kaynağı), matkap, testere, planya "süpürge" sanılıyor (hepsi aynı fırçalı motor), ütü, tost makinesi, ocak "rezistif" sanılıyor (hepsi direnç). **Öznitelikler cihazın kimliğini değil yükün fiziğini anlatıyor.** Fiziği aynı olanı ayırmak bu yöntemle mümkün değil. Kettle ↔ saç kurutma karışıklığı için de D-10'da planlanan hiyerarşik çıktı yazıldı: "emin ama yanlış isim" %14.6'dan %5'e iniyor.
- **Tarih:** 6 Aralık 2026
- **Soru:** (1) Model, eğitimde görmediği bir cihaz takıldığında bunu fark edebilir mi? En iyi "yabancılık" ölçüsü hangisi, bedeli ne? (2) Kettle ↔ saç kurutma karışıklığı, yanlış isim vermek yerine dürüst bir "ısıtıcı, muhtemelen X" çıktısına çevrilebilir mi?

> **Sezgi: Olasılık neden yetmez?** Rastgele orman (RF) her kayda altı sınıf arasında paylaştırılmış bir olasılık verir; toplamı her zaman 1. Buzdolabını gördüğünde "hiçbiri" diyemez, 1'i altı sınıfa bölmek zorunda. Buzdolabı motorlu olduğu için olasılığın çoğu "vantilatör"e gider, model kendinden emin görünür. Olasılık, "bu altısından hangisi?" sorusunun cevabı; "bu altısından biri mi?" sorusunun değil.

> **Sezgi: Mahalanobis mesafesi.** Her sınıfın eğitim kayıtlarını 31 boyutlu öznitelik uzayında bir **bulut** gibi düşün. Yeni kayıt hangi bulutun içinde? Sıradan (Öklid) mesafe bulutun şeklini bilmez. Oysa bulutlar yuvarlak değil, uzun ve yatık: örneğin laptop bulutunda THD çok oynar, güç faktörü az. Mahalanobis mesafesi, mesafeyi bulutun o yöndeki **yayılmasıyla** böler: d² = (x−μ)ᵀ Σ⁻¹ (x−μ). Bulutun uzun ekseni boyunca 3 birim gitmek "normal", kısa ekseni boyunca 3 birim gitmek "çok tuhaf" sayılır. d² ≈ boyut sayısı (≈ 31) bulutun tipik bir üyesi demek. d² ≈ 120 (log d² ≈ 4.8, Mahalanobis'in çalışma noktasındaki eşiği) bulutun çok dışında demek. Kayıt **en yakın** buluta göre ölçülür. Bir sınıfta 100–300 kayıt var, 31×31 = 961 sayılık kovaryans tahmini gürültülü olurdu. Bunun için Ledoit–Wolf "büzme" (shrinkage) kullanıldı: kovaryansı bir miktar küreye doğru çeker, tersini kararlı kılar.

> **Sezgi: Eşik, AUROC ve çalışma noktası.** Her kayda bir "yabancılık" skoru veriyoruz. Bir eşik seçip üstünü "tanımadım" diyoruz. Eşiği düşürürsen daha çok yabancı yakalarsın ama bilinen cihazlara da "tanımadım" demeye başlarsın. Bu bir **takas**. AUROC, "rastgele bir yabancı ile rastgele bir bilinen seçsem, yabancının skoru daha yüksek mi?" sorusuna evet deme olasılığı. 0.5 yazı tura, 1.0 kusursuz. AUROC bütün eşiklerin ortalaması, oysa cihaz tek bir eşikle çalışacak. Bu yüzden asıl ölçü **çalışma noktası**: bilinen cihazlarda doğruluktan en fazla 5 puan vazgeçerek en çok kaç yabancıyı yakalıyoruz? Eşik **yalnızca bilinen cihazlardan** seçiliyor; sahada da elimizde yalnızca onlar olacak.

- **Yöntem:**
  - **Bilinen veri:** 6 sınıflı tablo (1279 kayıt), öznitelik seti `hepsi` (ölçeksiz + mutlak + açılış, 31 öznitelik). Cihaz bazlı 5 kat, 10 seed. Her katta RF ve Gauss kapısı yalnız eğitim cihazlarıyla eğitiliyor; test cihazları ve havuz ona sorulup skorlanıyor.
  - **Yabancılar havuzu** (`08_bilinmeyen_havuz.csv`): 1964 kayıt, 60 tip. PLAID'den klima, CFL, buzdolabı, mikrodalga, çamaşır makinesi; WHITED'dan proje eşlemesinde olmayan tüm etiketler (Heater hariç, çünkü rezistif sınıfına çok yakın); COOLL'dan eşlenmeyen bütün aletler ve elektronik lambalar. Fiziğe göre üç tür: elektronik 784, motor 840, rezistif benzeri 340.
  - **Üç skor** (büyük = daha yabancı):
    1. olasılık: −max p
    2. mesafe: log d², en yakın sınıfa
    3. birleşik: ikisi bilinen test kayıtlarına göre standartlaştırılıp toplanıyor, z₁ + z₂
  - **Sınıf dışarıda bırakma:** Altı sınıftan biri eğitimden tamamen çıkarılıp "yabancı" yapılıyor (3 seed).
  - **Hiyerarşik çıktı:** En yüksek olasılık kettle ya da saç kurutmaysa ve `heater_p`'nin altındaysa çıktı "rezistif ısıtıcı (muhtemelen X, %p)". `heater_p` 0.5'ten 1'e taranıyor.
  - **Log dönüşümü:** Çarpık öznitelikler (THD, crest, I_rms, açılış tepesi, oturma süresi, harmonikler) Gauss kapısına girmeden önce log1p'den geçiyor. Bulutlar daha "yuvarlak" olsun, Gauss varsayımı daha az yanlış olsun diye. RF dönüşümsüz.

- **Sonuç 1 · Çalışma noktası** (10 seed; bilinen cihazlarda taban doğruluk 0.915 ± 0.014):

| Skor | AUROC | Yabancı yakalama | Bilinende doğru ve kabul |
| --- | --- | --- | --- |
| olasılık | 0.661 ± 0.010 | 0.338 ± 0.040 | 0.868 |
| Mahalanobis | **0.804** ± 0.006 | 0.277 ± 0.024 | 0.866 |
| birleşik | 0.778 ± 0.008 | **0.398** ± 0.036 | 0.867 |

  ![Eşik eğrisi](results/08_esik_egrisi.png)

  **Çelişki gibi görünen durum:** Mahalanobis'in AUROC'u en yüksek ama çalışma noktasında en az yakalayan o. Eğriye bakınca sebep görünüyor: Mahalanobis'in üstünlüğü eğrinin **sağında**, yani yabancıların %50'sinden fazlasını yakalamaya razı olup bilinenlerden çok kaybettiğimiz bölgede. Bizim ilgilendiğimiz sol üst köşede (az kayıp) birleşik skor önde. İki skor farklı yabancıları yakalıyor: olasılık "iki sınıf arasında kalmış" kayıtları, mesafe "hiçbir buluta benzemeyen" kayıtları. Toplam ikisinin ortak işini yapıyor. **AUROC tek başına yöntem seçmek için yanıltıcı olabilir.** Seçimi çalışma noktası belirlemeli.

- **Sonuç 2 · Neyi yakalıyor, neyi yakalayamıyor?**

| Tür | olasılık | Mahalanobis | birleşik |
| --- | --- | --- | --- |
| elektronik (784) | 0.32 | 0.43 | **0.45** |
| motor (840) | 0.31 | 0.19 | **0.37** |
| rezistif benzeri (340) | **0.45** | 0.14 | 0.34 |

  ![Tip bazında](results/08_tip_bazinda.png)

  - **Kolay yakalananlar:** bilinen hiçbir sınıfa fiziksel olarak benzemeyenler. Buzdolabı, klima, çamaşır makinesi, su pompası (indüksiyon motoru: neredeyse sinüs akım, düşük güç faktörü, hiçbir sınıfta yok); masaüstü PC, mikrodalga, lazer yazıcı (aktif PFC'li ya da çok yüksek güçlü elektronik); havya, düz ütü, sivrisinek kovucu (WHITED'da tip başına 1–2 cihaz; muhtemelen güç seviyeleri ya da açılışları bilinen sınıfların dışında).
  - **Hiç yakalanmayanlar ve neye benzetildikleri:**
    - Monitör, kablo modem, oyun konsolu, ağ anahtarı, HiFi, CFL → **laptop** (hepsi köprü doğrultucu + kapasitör + anahtarlamalı güç kaynağı, aynı sivri akım)
    - Taşlama, planya, freze, çit budama, dekupaj testere → **süpürge** (hepsi fırçalı üniversal motor)
    - Ocak, kahve makinesi, fritöz, fanlı ısıtıcı → **rezistif**; halojen → **akkor**; boya sökücü → **saç kurutma**
  - **Sınıf dışarıda bırakma** (birleşik skor, yakalama):
    - laptop 0.98, süpürge 1.00: bunlar fiziksel olarak tek; çıkarılınca hiçbir şeye benzemiyorlar.
    - vantilatör 0.56 (→ akkor sanılıyor), saç kurutma 0.43 (→ rezistif), akkor 0.19 (→ vantilatör), rezistif 0.04 (→ saç kurutma).
    - Kettle'ı eğitimden çıkarınca model onu %98 "saç kurutma" sanıyor ve neredeyse hiç "tanımadım" demiyor. Bu, D-10'un bulgusunun başka bir açıdan doğrulanması: bu iki sınıf öznitelik uzayında **aynı bulut**.

- **Sonuç 3 · Hiyerarşik çıktı** (kettle ve saç kurutma kayıtları, 10 seed):

| heater_p | Emin ve doğru isim | "Rezistif ısıtıcı (muhtemelen …)" | Emin ama yanlış isim | Başka sınıf sanıldı |
| --- | --- | --- | --- | --- |
| 0.50 (hiyerarşi yok) | 0.820 | 0.027 | **0.146** | 0.007 |
| **0.67** | 0.675 | 0.268 | **0.050** | 0.007 |
| 1.00 (hep hiyerarşik) | 0.000 | 0.993 | 0.000 | 0.007 |

  ![Hiyerarşik çıktı](results/08_hiyerarsik.png)

  `heater_p` = 0.67, "emin ama yanlış isim ≤ %5" kuralını sağlayan en küçük değer. Bedeli: doğru isimlerin bir kısmı da (%82 → %67.5) "muhtemelen …" diye çekingen söyleniyor. Bunların çoğunda "muhtemelen" kısmındaki isim zaten doğru.

- **Sonuç 4 · Demo paketi uçtan uca** (`OpenSetClassifier`, seed 0, cihaz bazlı 5 kat). Eşiği ve normalizasyonu kendi içinde, yalnızca eğitim cihazlarının iç çapraz doğrulamasından seçiyor; test cihazları ve havuz ona hiç gösterilmiyor:

| Bilinen cihazlarda | Oran |
| --- | --- |
| tam doğru isim | 0.859 |
| doğru grupta hiyerarşik ("rezistif ısıtıcı …") | 0.052 |
| "tanımadım" (gereksiz) | 0.052 |
| yanlış isim | 0.036 |

  Yabancılara "tanımadım" deme oranı **0.346**. Ölçülen çalışma noktasından (0.398) biraz düşük; çünkü burada eşik dışarıdan ayarlanmıyor, sahadaki gibi eğitim verisinden kendisi seçiyor. Gerçekçi beklenti bu sayı.

- **Yorum:**
  1. **Asıl bulgu: öznitelikler yük tipini tanımlıyor.** Altı sınıfımız aslında altı **yük fiziği**: saf direnç, direnç + küçük motor, anahtarlamalı güç kaynağı, kondansatörlü indüksiyon motoru, ısınan tungsten tel, fırçalı motor. "Tanımadım" kapısı yalnızca bu altı fiziğin hiçbirine uymayan yükleri yakalayabilir. Monitör ile laptop elektriksel olarak aynı şey; onları ayırmak için ya başka bir bilgi (güç seviyesi, kullanım zamanı) ya da daha ince bir imza gerekir.
  2. **Bu bir başarısızlık değil, tasarım bilgisi.** Demo çıktısını buna göre çerçevelemek dürüst olur: "Anahtarlamalı güç kaynağı · muhtemelen laptop". Jüri monitör takarsa model "laptop" demek yerine "elektronik adaptör, muhtemelen laptop" der ve doğru söylemiş olur.
  3. **Birleşik skor iki yöntemin ortalaması gibi davranıyor, ikisinin birleşimi gibi değil.** Mahalanobis'in tek başına çok iyi yakaladığı bazı tipleri (ağ anahtarı 0.97, meyve sıkacağı 0.97, projeksiyon 1.00) birleşik skor kaçırıyor; olasılık skoru onları "normal" bulduğu için toplam eşiği aşmıyor. **"İkisinden biri alarm verirse" (VEYA kapısı)** denenmedi; todo'ya eklendi.
- **Karar:**
  - **Demo:** `OpenSetClassifier` (RF + Gauss kapısı + birleşik skor, bilinen doğrulukta ≤ 5 puan kayıp, `heater_p` = 0.67).
  - **Çıktı biçimi (öneri, kendi verimizle kesinleşecek):** "Yük tipi · muhtemelen cihaz (%p)". Rezistif ısıtıcı hiyerarşisi bu genel kuralın özel bir hali. Ekranda/uygulamada tek satır.
  - **Kendi verimizde tekrar:** Kendi ölçtüğümüz cihazlarla eşik yeniden seçilecek. Kalibrasyonlu donanımımızın gürültüsü ve faz hatası farklı olduğu için bulutların şekli değişecek; açık veri setlerinden seçilen eşik doğrudan taşınmamalı.
- **Kısıtlar:**
  - Havuz WHITED ağırlıklı (60 tipin 40'ı). WHITED'ın her tipte az cihazı var; tip bazında oranların çoğu 1–3 cihaza dayanıyor.
  - Gauss kapısı her sınıfı tek bir bulut sayıyor; saç kurutmanın iki kademesi gibi çok tepeli sınıflarda bulut gereğinden geniş çıkıyor.
  - Açılış öznitelikleri D-09'da kırılgan bulunmuştu. Kapı onları da kullanıyor; açılışı farklı ölçülmüş bir cihaz "yabancı" görünebilir.
- **Dosyalar:** `src/openset.py` → `GaussianGate`, `decide()`, `OpenSetClassifier`; `scripts/08_tanimadim.py`; `results/08_bilinmeyen_havuz.csv`, `08_havuz_log.txt`, `08_calisma_noktasi.csv`, `08_tip_bazinda.csv`, `08_sinif_disarida.csv`, `08_hiyerarsik.csv`, `08_demo_paketi.csv`, `08_esik_egrisi.png`, `08_tip_bazinda.png`, `08_hiyerarsik.png`, `08_log.txt`

---

### D-12 · Olay tespiti: cihaz ne zaman takıldı?

- **Basitçe:** Canlı demoda akım hiç durmadan akıyor. Sınıflandırıcıya "şimdi yeni bir cihaz geldi, şu periyotlara bak" diyecek bir bekçi lazım. 3253 gerçek kayıtta (4.3 saat, ~3800 açma/kapama olayı) iki bekçiyi yarıştırdık: ders kitabının önerdiği **CUSUM** ve en basit **tek periyot eşiği**. Proje sınıflarında ikisi de cihazların **%99'unun** takıldığı anı **aynı periyotta** (20 ms içinde) yakalıyor. Sürpriz: basit eşik CUSUM'dan kötü değil, yanlış alarmda daha iyi. Sebebi, takma/çıkarma olaylarının akımı 10–1000 kat değiştirmesi; CUSUM'un üstün olduğu "gürültüye gömülü küçük kayma" durumu bizde yok. Asıl işi istatistik değil **karar mantığı** yapıyor: oturmayı beklemek, iki kademeli açılışı tek olay saymak, tek periyotluk sıçramaları atmak. Bir de canlı hat için önemli bir sayı çıktı: cihaz takıldıktan sonra akımın oturması medyan **0.18 s**, %90'ında **0.74 s**. Yani sınıflandırma takmadan ~1 s sonra yapılabilir.
- **Tarih:** 6 Aralık 2026
- **Soru:** (1) Takma ve çıkarma anlarını ne kadar hızlı ve kaç yanlış alarmla yakalarız? (2) CUSUM tek periyotluk eşikten daha mı iyi? (3) Takmadan sonra kararlı duruma ne zaman geçiliyor (canlı hatta sınıflandırma ne zaman yapılabilir)?

> **Sezgi: Neden log?** Bir periyot için tek bir sayı kullanıyoruz: x = log(I_rms + I0). Log'un iyi yanı, "iki katına çıktı" değişiminin her akım seviyesinde aynı büyüklükte (log 2 ≈ 0.7) görünmesi. 0.2 A'lik laptoptan 0.4 A'e ve 5 A'lik ısıtıcıdan 10 A'e çıkmak aynı sayılır. I0 = 10 mA, cihaz yokken log'un −∞'a kaçmasını engelleyen ölçüm tabanı.

> **Sezgi: CUSUM bir kumbara.** Her periyotta "beklenenden ne kadar saptım?" farkını bir kumbaraya atıyorsun, ama her seferinde ν kadar da geri alıyorsun: g ← max(0, g + (x − μ) − ν). Sapma ν'den küçükse kumbara boş kalır (gürültü). Küçük ama kalıcı bir sapma varsa kumbara yavaş yavaş dolar; h'yi geçince alarm. Tek periyotluk eşik ise kumbarasız: "bu periyot tek başına h'den fazla saptı mı?" Kumbaranın üstünlüğü, tek tek fark edilmeyen küçük kaymaları biriktirmesi. Kumbaranın bir hediyesi daha var: alarm geldiğinde, kumbaranın **en son boş olduğu an** değişimin başladığı andır (Page'in değişim noktası kestirimi).

> **Sezgi: Olay bitti mi?** Takma anını bilmek yetmiyor, akımın **oturduğu** anı da bilmek gerekiyor: kettle 2 periyotta oturuyor, süpürgenin motoru 1–2 saniyede. Kural: son 5 periyot birbirine ν/2'den yakınsa oturdu. Olay anı ile oturma anı arası açılış (geçici durum) bölümü, sonrası kararlı durum. Bu bölütleme, şimdiki ön işlemenin ilk 3 periyodu atma sorununu da (D-03, D-08 kısıtı) canlı hatta ortadan kaldırıyor.

- **Yöntem:**
  - **Veri:** Üç veri setinin ham kayıtları, periyot RMS'i olarak (`09_rms.npz`): PLAID'in önbellekteki 11 sınıfı, WHITED'ın tamamı ve COOLL'un tamamı (kapanış kesilmeden). Toplam 3253 kayıt, 4.26 saat. PLAID ve WHITED kayıtları kapalı başlıyor (açma olayı, 2943), COOLL kayıtları kapalı bitiyor (kapama olayı, 869). 310 kayıt zaten açık başlıyor; bunlar yalnızca yanlış alarm ölçmeye yarıyor.
  - **"Doğru cevap"** (`oracle_events`): kaydın tamamına bakılarak geriye dönük. Açma: akımın kapalı seviyenin 2 katını geçip sonraki 5 periyodun en az 3'ünde üstte kaldığı ilk periyot. Laptopun 1–2 periyotluk kondansatör darbesi açma sayılmıyor. Kapama: açık seviyenin %20'sinin altına inilen an. COOLL'daki bazı aletler kapandıktan sonra bir süre ~0.1 A çekiyor.
  - **Eşleşme:** Kestirilen başlangıç gerçek anın ±3 periyodu içinde ve alarm en geç 25 periyot (0.5 s) sonra. Eşleşmeyen her alarm yanlış alarm.
  - **İki dedektör, aynı karar mantığı** (`src/events.py`):
    - CUSUM: ν ∈ {0.05, 0.1, 0.2, 0.5}, h ∈ {0.1 … 2}.
    - Tek periyot eşiği: h ∈ {0.1 … 2}.
    - Ortak karar mantığı:
      - Alarmdan sonra oturmayı bekle (en fazla 3 s).
      - Yeni taban eskisine ν'den yakınsa sıçrama say ve at.
      - Olay türünü belirle: açma (kapalıdan açığa ya da 5 kattan fazla artış), kapama (tersi) ya da değişim.
      - 3 s içinde gelen ikinci yükselmeyi aynı olaya kat. Kapama hiç birleştirilmiyor.
  - **Çalışma noktası:** Açma yakalamada en iyiden en fazla 1 puan geride kalan ayarlar içinde yanlış alarmı en az olan.

- **Sonuç 1 · İki dedektör** (bütün kayıtlar):

| Ayar | Açma yakalama | Kapama yakalama | Gecikme | Yanlış alarm / saat | Bunların açma/kapama türünde olanı |
| --- | --- | --- | --- | --- | --- |
| CUSUM ν = 0.1, h = 0.5 | 0.969 | 0.969 | 1.5 ms | 108 | 36 |
| CUSUM ν = 0.2, h = 2 (CUSUM'un en iyisi) | 0.962 | 0.972 | 3.8 ms | 90 | 42 |
| **Tek periyot eşiği, h = 0.8** (seçilen) | 0.963 | 0.953 | 1.2 ms | **50** | **28** |

  ![Takas](results/09_takas.png)

  Gecikme 1–4 ms: alarm neredeyse her zaman olayın **ilk periyodunda** geliyor. h'yi büyütmek yakalamayı pek değiştirmiyor ama yanlış alarmı azaltıyor; olaylar o kadar büyük ki eşik nerede olursa olsun geçiliyor.

- **Sonuç 2 · Sorun nerede?** Açık durumdaki akım seviyesine göre (seçilen ayar):

| Cihazın akımı | Olay | Yakalama | Yanlış alarm / saat |
| --- | --- | --- | --- |
| < 50 mA | 75 | 0.55 | 157 |
| 50–200 mA | 552 | 0.88 | 118 |
| 0.2–1 A | 945 | 0.96 | 45 |
| > 1 A | 2240 | **0.996** | 28 |

  - **Proje sınıflarının 1329 kaydında:** açma yakalama **0.991**, kapama 0.946, yanlış alarm saatte 15.6. Bunların 6.2'si açma/kapama türünde, gerisi "değişim".
  - Kaçırılan olayların ve yanlış alarmların çoğu **küçük elektronik yüklerde**: şarj aleti, LED, CFL, TV, ağ anahtarı. Bunlar ölçüm tabanına (I0) yakın. Ayrıca güçleri kendiliğinden dalgalanıyor.
  - Büyük yüklerdeki yanlış alarmların kaynağı ise cihazların **gerçek** davranışı: buzdolabı ve çamaşır makinesinde motor kademeleri, mikrodalgada magnetronun açılıp kapanması, laptopun değişen yükü. Bunlar "gürültü" değil, cihazın kendi olayları.

  ![Örnekler](results/09_ornekler.png)

- **Sonuç 3 · Oturma süresi** (yakalanan açma olayları): medyan 9 periyot (0.18 s), %90'ı 37 periyot (0.74 s), %1'i 3 s içinde oturmuyor. Kettle 2–4 periyotta, süpürge ve el aletleri 1–2 s'de oturuyor.

- **Yorum:**
  1. **CUSUM neden kazanmadı?** CUSUM, sabit ve bilinen gürültü altında **küçük, kalıcı** bir kaymayı en hızlı yakalayan testtir (Page 1954; Basseville & Nikiforov 1993). Bizim olaylarda kayma küçük değil: kapalıdan açığa geçişte log RMS 2–7 birim sıçrıyor, eşikler ise 0.1–2. İlk periyotta her iki test de alarm veriyor. "Gürültü" de beyaz gürültü değil, cihazın kendi yavaş dalgalanması: laptopta periyottan periyoda %3. CUSUM bu sürekli küçük sapmaları biriktirip "değişim" alarmı veriyor. Basit eşik ise 2 kattan (log 0.8 ≈ 2.2 kat) küçük her şeyi görmezden geliyor. Bizim istediğimiz de bu.
  2. **Kitaptaki yöntemin üstünlüğü, kitaptaki varsayımlar sağlanınca geçerli.** Sınav sorusu gibi: "Hangi koşulda CUSUM'u seçerdiniz?" Cevap: ölçüm tabanına yakın, küçük yükleri (telefon şarjı) beyaz gürültüye gömülü olarak yakalamak gerektiğinde. Kendi donanımımızın gürültüsü ölçülünce (iş C), < 50 mA bandında yeniden denenmeli.
  3. **Asıl işi karar mantığı yapıyor.** Ölçülen etki: 3 s birleştirme kuralı kapatılınca yanlış alarm saatte 50'den **105**'e çıkıyor (iki kademeli açılışlar iki olay sayılıyor). Sıçrama kuralı da laptop adaptörünün kondansatör darbesini olaydan sayılmaktan kurtarıyor.
  4. **Canlı hat için zamanlama:** olaydan sonra oturmayı bekle (çoğunlukla < 1 s), sonra 10 periyot (0.2 s) al, sınıflandır. Kullanıcı takar takmaz ~1 s içinde cevap. Açılış öznitelikleri olay anından itibaren, ilk periyotlar atılmadan hesaplanabilir.
- **Karar:**
  - **Demo:** tek periyot eşiği, h = 0.8 (≈ 2.2 kat değişim) ve ortak karar mantığı (`ThresholdDetector(h=0.8)`).
  - CUSUM kodda kalıyor; < 50 mA bandında ve kendi donanımımızın ölçülmüş gürültüsüyle yeniden karşılaştırılacak (iş C ile birlikte).
  - "Değişim" olayı demoda yalnızca yeniden sınıflandırma tetikler. Sınıf aynı çıkarsa ekranda değişiklik olmaz.
- **Kısıtlar:**
  - "Doğru cevap" da bir algoritma (geriye dönük eşik). İki kademeli açılışlarda ve yavaş sönen kapanışlarda "olay anı" tanım gereği biraz keyfi.
  - Kayıtlar kısa (2–6 s). Saatte kaç yanlış alarm, bu kısa kayıtlardan çıkarılmış bir oran. Gerçek kullanımda cihaz saatlerce takılı kalır; uzun bir kendi kaydımızla (≥ 1 saat, laptop + buzdolabı) doğrulanmalı.
  - Dedektör ilk 5 periyotla tabanını kuruyor. Kaydın ilk 5 periyodunda gelen olay ancak 1 periyot geç görülüyor. Canlı akışta önemsiz.
  - Laptop gibi yükü değişen cihazlar için "değişim" olayı gerçekten bir şey ifade ediyor mu (örneğin şarj bitti), henüz bakılmadı.
- **Dosyalar:** `src/events.py` → `cycle_rms_blocks()`, `to_log()`, `CusumDetector`, `ThresholdDetector`, `Event`, `oracle_events()`; `scripts/09_olay_tespiti.py`; `results/09_rms.npz` (önbellek, git'e girmez), `09_kayitlar.csv`, `09_tarama.csv`, `09_calisma_noktasi.csv`, `09_sinif_bazinda.csv`, `09_seviye.csv`, `09_takas.png`, `09_ornekler.png`, `09_log.txt`

---

### D-13 · Kendi kartımızın benzetimi: 12 bit, ×1/×8 ve ölçülebilir en küçük akım

- **Basitçe:** Açık veri setleri pahalı, çok sessiz ölçüm cihazlarıyla kaydedildi. Bizim kartımızda 12 bitlik bir ADC, iki kazançlı (×1, ×8) bir akım kanalı ve gürültü var. Kartı bilgisayarda birebir taklit eden bir model yazdık (`src/hardware.py`) ve iki soru sorduk. (1) **Bütün açık veriyi kartımızdan geçirince model aynı başarıyı veriyor mu?** Evet: makro F1 0.886 → 0.894, fark yok. Kart, proje cihazları için darboğaz değil. (2) **Ne kadar küçük bir akımı ölçebiliriz?** Varsayılan (veri sayfası düzeyinde) gürültüyle **100 mA ve üstünde hiçbir kayıp yok**. 50 mA'de 2 puan, 20 mA'de (telefon şarjı) 3 puan, 5 mA'de 8 puan kayıp var. İlk bozulan öznitelikler küçük harmoniklerin **fazları**: küçük bir oku gürültü içinde ölçmeye çalışmak gibi. Ama gerçek gürültü bunun birkaç katıysa sınır 100 mA'e çıkıyor. Bu yüzden kart gelince ilk ölçülecek şey sıfır yükteki gürültü.
- **Tarih:** 6 Aralık 2026
- **Soru:** (1) Açık veri setleriyle elde ettiğimiz sonuçlar kendi kartımızın sinyaline taşınabilir mi? (2) Risk R1 (telefon şarjı ~20 mA, LED ~40 mA): kart hangi akımın altında güvenilmez olur?

> **Sezgi: LSB ve kazanç.** 12 bit ADC, 0–3.3 V aralığını 4096 basamağa böler: bir basamak (LSB) 0.806 mV. Akım trafosu 2 turda amper başına 100 mV veriyor, yani ×1 kanalda bir basamak 8 mA. Laptopun 0.3 A'i bu kanalda yalnızca ~37 basamak tutar. ×8 kanal aynı sinyali 8 ile çarpar: bir basamak 1 mA olur, laptop ~300 basamak. Bedeli: ×8 kanal 2 A tepenin üstünde taşar. MCU her periyotta ×8 taşmıyorsa onu, taşıyorsa ×1'i seçiyor. Cetvelin ince ve kalın yüzü gibi: küçük şeyi ince yüzle, büyük şeyi kalın yüzle ölçüyorsun.

> **Sezgi: Gürültüdeki küçük okun yönü.** Bir harmoniği bir ok gibi düşün: uzunluğu genliği, yönü fazı. Gürültü okun ucuna rastgele küçük bir ok ekliyor. Ok uzunsa (büyük harmonik) bu küçük ek yönü pek değiştirmez. Ok kısaysa (kettle'ın 7. harmoniği, temelin binde biri) yönü neredeyse rastgele döner. Faz hatası ≈ gürültü / genlik. Akım 10 kat azalınca küçük harmoniklerin faz hatası da ~10 kat artıyor. Ölçülen: 200 → 20 mA'de 0.003 → 0.04.

- **Yöntem:**
  - **Kart modeli** (`Board`):
    - SCT-013-020, 2 tur, 100 mV/A, Vbias 1.65 V; ×8 kanal.
    - ZMPT + bölücü: 325 V tepe → ±0.6 V, merkez 1.67 V.
    - 12 bit, 0–3.3 V ADC.
    - Gürültü: STM32G4'ün tipik ENOB'unun ~10.8 bit olduğu varsayıldı (veri sayfasındaki değer kart gelmeden doğrulanmalı; 12 bit SAR ADC'lerde 10.5–11 bit olağan). Bu, kuantalamayla birlikte ~0.66 LSB rms; kuantalamanın dışında kalan 0.59 LSB rms Gauss gürültüsü olarak eklendi. **Varsayım**, kart gelince ölçülecek.
    - Kanal seçimi: periyot başına, ×8 kanal aralığın %95'ini aşarsa ×1.
  - **Bölüm A (seviye taraması):** 1279 temsilci periyodun her biri 5 mA – 8 A arası 9 seviyeye ölçeklendi, 10 kez tekrarlanıp karttan geçirildi, ortalanıp öznitelikler yeniden hesaplandı.
    - Sınıflandırma: aynı cihaz bazlı katlarda **temiz** veriyle eğitilen RF, test cihazlarının **karttan geçmiş** öznitelikleriyle sınandı (3 seed, ölçeksiz + açılış seti; açılış öznitelikleri temiz bırakıldı).
    - Ek gürültü duyarlılığı: +2 ve +5 LSB.
  - **Bölüm B (uçtan uca):** 6 sınıflı tablonun 1279 ham kaydı karttan geçirildi: RC filtre → periyot başına 256 örnek (50 Hz'de 12.8 kHz) → ADC ve kanal seçimi → aynı ön işleme ve öznitelikler. Sonra T-01'deki gibi eğitim ve test (5 seed).

- **Sonuç 0 · Kartın sayıları:**

| | 1 LSB | Taşmadan en büyük tepe | Sıfır yükte gürültü |
| --- | --- | --- | --- |
| ×1 | 8.06 mA | 16.5 A | — |
| ×8 | 1.01 mA | 2.06 A | 0.66 mA rms/örnek, 10 periyot ortalamasında 0.20 mA |

- **Sonuç 1 · Akım seviyesine göre** (varsayılan gürültü; temiz veride makro F1 0.901):

| Cihazın akımı | THD hatası (medyan) | Crest hatası | Makro F1 | +2 LSB ek gürültü | +5 LSB |
| --- | --- | --- | --- | --- | --- |
| 5 mA | 0.003 | 0.067 | 0.821 | 0.725 | 0.484 |
| 10 mA | 0.001 | 0.029 | 0.853 | 0.794 | 0.712 |
| 20 mA (telefon şarjı) | 0.0005 | 0.013 | 0.870 | 0.850 | 0.756 |
| 50 mA (LED) | 0.0002 | 0.004 | 0.878 | 0.880 | 0.849 |
| 100 mA (tasarım alt sınırı) | 0.0001 | 0.002 | 0.891 | 0.883 | 0.877 |
| ≥ 200 mA | < 0.0001 | < 0.001 | 0.897–0.901 | 0.88–0.90 | 0.88–0.90 |

  ![Seviye taraması](results/10_seviye.png)

  - THD ve PF hataları her seviyede küçük (5 mA'de bile THD'de 0.003).
  - Sınıflandırmayı bozan, en çok **küçük harmoniklerin fazları**. 20 mA'de rezistif yüklerde 7. harmonik fazının hatası 0.04, 200 mA'de 0.003.
  - 8 A'de laptop dalgası (crest ~3, tepe ~25 A) ×1 kanalı da taşırıyor: THD hatası 0.09. Gerçekte 8 A çeken bir laptop yok; ama 2 turda yüksek crest'li büyük yüklerin taşacağını gösteriyor.

- **Sonuç 2 · Uçtan uca** (cihaz bazlı, 5 seed):

| Veri | Ölçeksiz | Hepsi | Rezistif F1 (hepsi) |
| --- | --- | --- | --- |
| Temiz (açık veri) | 0.792 ± 0.010 | 0.886 ± 0.012 | 0.65 |
| Kartımızdan geçmiş | 0.789 ± 0.018 | 0.894 ± 0.013 | 0.68 |

  Fark yok (T-01 kuralı: eşik ~0.02).

  **Kanal kullanımı:**
  - Laptop, vantilatör ve ampul periyotlarının %80–100'ü ×8'de; kettle, saç kurutma ve süpürge çoğunlukla ×1'de.
  - Kayıt başına ortalama kanal değişimi laptop ve saç kurutmada ~3: açılış tepesi ×8'i taşırıyor, sonra geri dönülüyor.
  - Kanal değişimi **açılış penceresinin içinde** oluyor. Bu yüzden ×8'in gerçek kazancı (OPAMP'ın kazanç hatası) kalibre edilmezse açılış öznitelikleri o kadar bozulur. Kalibrasyonda (iş H) ×1/×8 oranı ölçülmeli.

- **Yorum:**
  1. **Kart darboğaz değil.** Proje cihazlarının hepsi ≥ 100 mA. Benzetimde kartımızın 12 bitlik ölçümü, açık veri setlerinin 16–24 bitlik kayıtları kadar iyi sonuç veriyor. Bunda ×8 kanalın ve 10 periyot ortalamasının (gürültüyü √10 ≈ 3 kat azaltıyor; 0.66 → 0.20 mA) payı büyük.
  2. **Telefon şarjı (20 mA) ölçülebilir ama sınırda.** Varsayılan gürültüyle 3 puan, 2 LSB fazla gürültüyle 5 puan kayıp. Ölçüm tabanına yakın; D-12'de de olay tespiti bu bölgede zorlanıyordu. Telefon şarjı kapsam dışı ve "bilinmeyen" testinde kalıyor (eylem-plani 4.5).
  3. **Gerçek gürültüyü bilmeden kesin sınır yok.** Veri sayfasındaki 0.6 LSB iyi bir laboratuvar değeri. Delikli pertinakste, şebekenin yanında 2–5 LSB görmek şaşırtıcı olmaz; o zaman sınır ~100 mA'e çıkar. Kart gelince ilk iş sıfır yükte 10 s kayıt alıp `np.std` hesaplamak. Bu tek sayı bu tablonun hangi sütununda olduğumuzu söyler.
- **Karar:**
  - Tasarım alt sınırı 0.1 A geçerli; ölçülmüş gürültüyle kesinleştirilecek.
  - Model kendi verimizle eğitilene kadar, açık veriyle eğitilmiş model kartımızın sinyaline güvenle uygulanabilir (Sonuç 2).
  - Kalibrasyon (iş H): Vbias ofseti ve ×1/×8 kazanç oranı ölçülmeli, çünkü kanal değişimi açılışta oluyor. Ayrıca harmonik başına faz (D-10).
- **Kısıtlar:**
  - Gürültü beyaz ve Gauss varsayıldı. 50 Hz'e kilitli parazit (şebekeden kapasitif kuplaj) gerçekte daha zararlı olabilir: periyot ortalamasıyla azalmaz.
  - ×8 kazancı tam 8, Vbias tam biliniyor varsayıldı. Kalibrasyonsuz durum iş H'de.
  - Bölüm A'da açılış öznitelikleri temiz bırakıldı. Bölüm B'de onlar da karttan geçti.
- **Dosyalar:** `src/hardware.py` → `Board` (`measure_current`, `measure_voltage`, `record`); `scripts/10_donanim_benzetimi.py`; `results/10_seviye.csv`, `10_gurultu.csv`, `10_seviye.png`, `10_kanal.csv`, `10_kart_ozet.csv`, `10_oznitelikler_kart.csv` (önbellek), `10_log.txt`

---

### D-14 · Kalibrasyon yazılımı, kart gelmeden

- **Basitçe:** Gerçek kartın her parçası biraz "yanlış". Ofsetler kayık, akım trafosunun hassasiyeti ±%3, ZMPT'nin potu elle ayarlanıyor (±%20), ×8 kazancı tam 8 değil. En önemlisi: iki kanal sinyali biraz farklı geciktiriyor, üstelik her harmonikte farklı miktarda. Bunları üç basit kayıtla ölçüp düzelten bir yazılım yazdık:
  1. Prize hiçbir şey takılı değilken bir kayıt.
  2. Bir lamba.
  3. Yanında priz tipi wattmetre ile bir kettle.

  Kart gelmeden sınamak için 30 tane rastgele kusurlu **sanal kart** ürettik. Kalibrasyondan sonra gerçek güç hatası **%7.6'dan %0.6'ya** (medyan) iniyor; %95'i **%1.6** içinde, ki bu da çoğunlukla wattmetrenin kendi hatası. "≤ %3" hedefi tutuyor. Kettle'ın eşdeğer fazı her kartta 0° ± 0.004°: D-10'daki ±0.3° hedefinin çok içinde. Bir de ders çıktı: kalibrasyon düzeltmesini akıma değil, **gerilime** uygulamak gerekiyor; ilk denemede tersini yaptık ve akımın öznitelikleri bozuldu.
- **Tarih:** 6 Aralık 2026
- **Soru:** (1) Elimizdeki araçlarla (wattmetre, kettle, lamba) kart ne kadar iyi kalibre edilebilir? (2) Konu formundaki "güç ölçümünde ≤ %3 hata" sözü tutulabilir mi? (3) D-10'da bulunan "harmonik başına faz düzeltmesi gerekli" fikri işe yarıyor mu? (4) Kalibrasyonun düzeltemediği bir şey kalıyor mu?

> **Sezgi: Kettle neden mükemmel bir kalibrasyon yükü?** Kettle saf direnç: akımı, gerilimin birebir küçültülmüş kopyası (i = v/R). Şebeke geriliminde küçük harmonikler var (bizim örnekte 3.: %0.5, 5.: %1.6, 7.: %2.1). Kettle'ın akımında da aynı harmonikler, **aynı fazda** olmalı. Kartımız 7. harmoniği akım kanalında gerilim kanalından 1.2° farklı gösteriyorsa, bu 1.2° kettle'dan değil karttan geliyor. Yani şebekenin kendi küçük bozukluğunu bir "test sinyali" gibi kullanıyoruz. Bedava bir sinyal jeneratörü.

> **Sezgi: Neden a/h + b + c·h?** Faz hatasının üç fiziksel kaynağı var ve her biri frekansla farklı değişiyor. (1) **Trafolar** (akım trafosu, ZMPT), mıknatıslanma akımı yüzünden düşük frekansta faz öne kaçırır. Bu etki frekans arttıkça azalır: **a/h**. (2) **RC filtreler ve op-amp**, yüksek frekansta gecikme gibi davranır. Bu etki frekansla artar: **c·h**. (3) Bir de sabit kısım: **b**. Kettle bize yalnızca birkaç harmonikte (1, 3, 5, 7, 9, 11) ölçüm veriyor. Üç parametreli fizik modeli aradaki ve üstteki harmonikleri dolduruyor. D-10'daki "tek bir zaman gecikmesi (yalnız c·h) yetmiyor" bulgusu bu modelin gerekçesi.

> **Sezgi: Düzeltmeyi neden gerilime uyguluyoruz?** Kettle bize yalnızca iki kanalın **farkını** söylüyor: "akım, gerilime göre 7. harmonikte 1.2° önde". Bu farkı akımı geri çevirerek de, gerilimi ileri çevirerek de kapatabilirsin. P, PF gibi büyüklükler için ikisi aynı. Ama akımın kendi harmonik faz öznitelikleri (h3_faz, h7_faz) yalnızca akıma bakıyor. Akımı çevirirsen, ona gerilim zincirinin (ZMPT'nin, daha büyük) kusurunu eklemiş olursun. Gerilimi çevirmek akımı olduğu gibi bırakıyor. İki saatin farkını düzeltirken, sınavda kullanacağın saati değil, duvardakini ayarlamak gibi.

- **Yöntem:**
  - **Kusurlu kart** (`Board`'a eklenen kusurlar). Aralıklar varsayım; gerekçeleri `scripts/11_kalibrasyon.py` → `KUSURLAR`:
    - Ofsetler: ×1 ±40, ×8 ±30, gerilim ±40 LSB.
    - Ölçekler: akım trafosu ±%3, ZMPT ±%20.
    - ×8 kazanç hatası ±%1.5.
    - Faz:
      - Akım trafosunun 50 Hz'de 0.3–2°, ZMPT'nin 0.5–5° faz öncülüğü (∝ 1/f).
      - ZMPT modülündeki op-amp'ın kutbu 5–20 kHz.
      - İki RC filtrenin kesimi ±%5.
  - **Kalibrasyon** (`src/calibration.py`):
    1. **Sıfır yük, 1 s:** kodların ortalaması → üç kanalın gerçek merkezi.
    2. **Lamba (~0.4 A, ×8 aralığında):** iki akım kanalı birlikte gönderiliyor. Bunun için firmware'de bir "kalibrasyon modu" gerekiyor. ×8 kanalın ×1'e en küçük kareler oranı → gerçek ×8 kazancı.
    3. **Kettle + wattmetre:** wattmetrenin V ve I okuması / bizim ölçtüğümüz → iki ölçek (wattmetre hatası ±%1 varsayıldı). Gerilimde temelin en az %0.3'ü olan harmoniklerde e(h) = ∠I_h − ∠V_h ölçülüyor ve e(h) = a/h + b + c·h ağırlıklı en küçük karelerle uyduruluyor.
    4. **Uygulama:** her ölçümde ofset → ölçek → kanal seçimi (gerçek ×8 kazancıyla) → 10 periyot ortalaması → gerilimin 1–15. harmonikleri +e(h) kadar döndürülüyor.
  - **Test:** 30 kart × 300 rastgele cihaz periyodu (05'in temsilci periyotları, 6 sınıf). Her biri kalibrasyonsuz (tasarım değerleriyle) ve kalibrasyonlu ölçülüp gerçek değerle karşılaştırıldı.
    - Kettle hedefi: kalibrasyonda kullanılmayan başka bir gerilim dalgası ve başka bir dirençle.
    - Sınıflandırma: 6 kusurlu kart; temiz veriyle eğitilmiş RF, kartın ölçtüğüyle test edildi.

- **Sonuç 1 · Hatalar** (30 kart × 300 periyot; mutlak hata, medyan / %95):

| | Kalibrasyonsuz | Kalibrasyonlu |
| --- | --- | --- |
| Gerçek güç P | %7.6 / %19 | **%0.6 / %1.6** |
| I_rms | %1.8 / %3.3 | %0.4 / %1.0 |
| PF | 0.004 / 0.022 | < 0.0001 / 0.0003 |
| Temel faz (V–I) | 1.73° / 3.2° | 0.002° / 0.013° |
| 7. harmonik faz (cos) | 0.068 / 0.18 | 0.068 / 0.18 (**değişmiyor**) |

  ![Hatalar](results/11_hatalar.png)

  - P hatası > %3 olan periyot: kalibrasyonsuz %71, kalibrasyonlu %1.3. Kalan hatanın büyüğü wattmetrenin ±%1'lik hatası: V ve I'nın hatası P'de toplanıyor.
  - Saç kurutmada %95 dilimi %2.9. Düşük kademede güçlü çift harmonikler (2., 4.) var; kettle bu harmoniklerde ölçüm vermiyor, faz modeli onları ara değerle tahmin ediyor.
  - ×8 kazancı %0.02 doğrulukla kestiriliyor. Temel faz hatası 0.001° doğrulukla.
  - 1–15. harmoniklerde faz modelinin en büyük hatası medyan 0.33°, en kötü kartta 0.97°. Ölçülmeyen harmoniklerde, özellikle 2. ve 4.'de.
  - **Kettle'ın eşdeğer fazı** (başka gerilim, başka direnç): kalibrasyonsuz medyan 1.7°, kalibrasyonlu 0.001°, en kötü 0.004°. 30 kartın hepsi ±0.3° hedefinin içinde.

  ![Faz kalibrasyonu](results/11_faz_ornek.png)

- **Sonuç 2 · İlk deneme yanlıştı.** Düzeltme önce **akıma** uygulandı (3 kartlık ön deneme): P ve PF yine düzeldi, ama 7. harmonik faz özniteliğinin hatası medyan 0.044'ten **0.079'a çıktı**. Gerilime uygulanınca 0.043'te kaldı (ikinci Sezgi kutusu).

- **Sonuç 3 · Sınıflandırma** (temiz veriyle eğitilmiş RF, 6 kusurlu kart; temiz veride 0.900):

| | Kalibrasyonsuz | Kalibrasyonlu |
| --- | --- | --- |
| ölçeksiz + açılış | 0.878 (en kötü kart 0.849) | **0.890** (en kötü 0.883) |
| aynısı, harmonik faz öznitelikleri olmadan | 0.870 (0.843) | 0.877 (0.866) |

- **Yorum:**
  1. **"≤ %3" sözü tutuluyor ve darboğaz wattmetre.** Kalibrasyonsuz bir kart (yalnızca ZMPT potu yüzünden) %20'ye kadar yanlış ölçebilir. Kalibrasyondan sonra hatanın çoğu referansın kendisinden geliyor. Raporda bunu söylemek önemli: "Ölçümümüz, kalibre ettiğimiz cihaz kadar doğru."
  2. **Kalibrasyonun göremediği bir kusur var:** akım trafosunun harmonikler arası faz dağılımı. Kettle yalnızca iki kanalın farkını gösteriyor, akım zincirinin "kendi" hatasını değil. Bu, harmonik faz özniteliklerinde 0.07 (medyan) hata bırakıyor ve sınıflandırmada ~1 puan kaybettiriyor (0.900 → 0.890). Faz özniteliklerini atmak çözüm değil: onlarsız sonuç daha kötü (0.877). Gerçek çözüm, **modeli kendi kartımızla toplanan veriyle eğitmek**: o zaman kartın kusuru hem eğitimde hem testte aynı olur.
  3. **Şebekenin kendi bozukluğu bir ölçüm aracı oldu.** Kettle'ın akımındaki %0.5–2'lik harmonikler, D-10'da "gerilim bozuk olduğu için THD sıfır değil" diye bir rahatsızlıktı. Burada aynı harmonikler faz kalibrasyonunun test sinyali.
- **Karar:**
  - Kalibrasyon prosedürü bu üç adım. Kart gelince donanım haftasının ilk günü yapılacak, değerler bir dosyada saklanacak (kartın "kimliği").
  - **Firmware gereksinimi:** iki akım kanalını birlikte gönderen bir kalibrasyon modu (birkaç saniye; veri hızı geçici olarak 3 kanal).
  - Faz düzeltmesi gerilime uygulanacak. 1–15. harmonikler, a/h + b + c·h modeliyle.
  - Kendi verimizle eğitim önceliği artıyor (Yorum 2).
- **Kısıtlar:**
  - Kusur aralıkları ve fiziksel faz modeli varsayım. Gerçek ZMPT'nin faz eğrisi farklı biçimdeyse 3 parametre yetmeyebilir. Kart gelince bir sinyal jeneratörüyle (bölüm laboratuvarı) birkaç frekansta doğrudan ölçüp model sınanmalı.
  - Kanallar doğrusal varsayıldı. Akım trafosunun büyük akımda doyması ve ZMPT'nin doğrusalsızlığı yok.
  - Wattmetrenin hatası ±%1 düzgün dağılım varsayıldı. Gerçek doğruluğu kılavuzundan okunmalı.
- **Dosyalar:** `src/calibration.py` → `Calibration`, `convert()`, `correct_phase()`, `step_offsets()`, `step_gain8()`, `step_kettle()`; `src/hardware.py` → `Board.codes()` ve kusur alanları; `scripts/11_kalibrasyon.py`; `results/11_kartlar.csv`, `11_hatalar.csv`, `11_ozet.csv`, `11_siniflandirma.csv`, `11_hatalar.png`, `11_faz_ornek.png`, `11_log.txt`

---

### T-02 · Kart ile bilgisayarın ortak dili: paket formatı ve `receiver.py`

- **Basitçe:** Kart saniyede 12 800 kez iki sayı ölçüyor ve bunları seri kablodan bayt bayt bilgisayara yolluyor. Kablo yalnızca bir bayt akışı taşır: nerede bir ölçümün başladığını, bir baytın yolda bozulup bozulmadığını, arada veri kaybolup kaybolmadığını söylemez. Bu yüzden veriyi 20 ms'lik paketlere koyup her pakete bir başlangıç işareti, bir sayaç ve bir sağlama ekledik. Bilgisayar tarafı (`receiver.py`) bozuk paketi atıyor, kaybolanı sayıyor ve kalanını volta ve ampere çeviriyor. Firmware'in birebir aynısını göndermesi için C karşılığı da hazır (`firmware/smartplug_firmware/Core/Inc/protocol.h`); iki taraf bir testle bayt bayt karşılaştırıldı.
- **Tarih:** 6 Aralık 2026

> **Sezgi: Sync, sayaç, CRC.** Kalabalık bir istasyonda anons dinlediğini düşün. **Sync** (`A5 5A`), anonstan önce çalan "ding dong": cümlenin nerede başladığını bilirsin. Ortasından dinlemeye başlasan bile bir sonraki ding dong'u bekleyip yakalarsın. **Sayaç** (ilk örneğin indeksi), anonsların numarası: 41'den sonra 43 geldiyse 42'yi kaçırdığını anlarsın; sadece "bir şey kaçtı" değil, tam olarak kaç örnek kaçtığını. **CRC**, anonsun sonunda okunan bir kontrol rakamı: cümlenin her harfinden hesaplanır, tek bir harf bozulsa rakam tutmaz ve o anonsu güvenilmez sayıp atarsın. 16 bitlik bir CRC, rastgele bir bozulmayı 65 536'da 1 ihtimalle kaçırır.

- **Kararlar ve gerekçeleri:**
  - **Paket = 256 örnek (20 ms):** STM32'de DMA çift tamponunun yarısı. Yarısı dolunca gönderilir, diğer yarısı dolarken. Kanal seçimi (×1/×8) de bu blok için yapılır. Kart gelmeden yazılan benzetim (D-13) aynı kuralı periyot başına kullanıyordu.
  - **Kodlar uint16 olarak:** 12 bit kodu 3 bayta iki tane sıkıştırmak bant genişliğini %25 azaltırdı. Ama 1 Mbaud'un yalnızca yarısını kullandığımız için gerek yok. Basit format firmware'de hata ihtimalini azaltıyor.
  - **Sayaç olarak örnek indeksi:** Paket numarası yerine ilk örneğin indeksi. Kaybolan paket sayısını değil, kaybolan **örnek** sayısını veriyor; akışın koptuğu yeri bilmek, olay tespitini (D-12) ve periyot kesmeyi orada sıfırlamak için gerekiyor.
  - **Ham kodlar kaydediliyor, volt/amper değil:** Kalibrasyon sonradan değişse de kayıtlar yeni değerlerle yeniden çevrilebilsin diye.
- **Doğrulama (`python -m src.receiver test`):** 2 saniyelik sanal bir akış (0.3 A, 230 V) içine bir kayıp paket, bir bozuk bayt ve 37 baytlık çöp kondu; akış seri port gibi rastgele boyda parçalarla verildi. Sonuç: 98 paket doğru çözüldü, 1 CRC hatası yakalandı, 512 örnek (2 paket) kayıp olarak sayıldı, akış 2 yerde koptu, I = 0.300 A, V = 229.8 V. 10 saniyelik verinin çözülmesi 0.03 s sürüyor; gerçek zamanın 300 katı hızlı.
- **C tarafı:** `firmware/smartplug_firmware/Core/Inc/protocol.h` → `pkt_crc16`, `pkt_choose_gain`, `pkt_build_normal`. Aynı girdiyle Python'un `encode`'u ile aynı baytları üretiyor (gcc ile derlenip karşılaştırıldı). CRC kontrolü: "123456789" → 0x29B1.
- **Dosyalar:** `src/protocol.py`, `src/receiver.py`, `firmware/smartplug_firmware/Core/Inc/protocol.h`; sistem.md 6 (paket formatı özeti)

---

### T-03 · Kartın yerine geçen benzetici: `simulator.py`

- **Basitçe:** Kart henüz yok, ama canlı demoyu şimdiden kurmak istiyoruz. `simulator.py` veri setlerindeki kayıtları alıp kartımızın USB'den göndereceği baytların aynısını üretiyor: "laptop takıldı, 10 s çalıştı, çıkarıldı, kettle takıldı…" gibi bir senaryoyu saniyede 50 paket olarak akıtıyor. Alıcı (`receiver.py`) ile olay tespiti (D-12) bu akışı gerçek karttan geliyormuş gibi işliyor. Kart gelince yalnızca veri kaynağı değişecek. Kart son anda çalışmazsa sunumdaki B planı da bu.
- **Tarih:** 7 Aralık 2026

> **Sezgi: Uçuş simülatörü.** Pilotlar uçağa binmeden önce simülatörde uçar: kokpit aynı, düğmeler aynı, yalnızca camın dışındaki dünya gerçek değil. Bizim simülatörde de "kokpit" (alıcı, olay tespiti, sınıflandırıcı) gerçek kodun kendisi. Değişen tek şey, verinin karttan değil kayıtlardan gelmesi. Bu yüzden simülatörde çalışan hat, kart gelince değişmeden çalışmalı. Fark çıkarsa sorun büyük ihtimalle karttadır, kodda değil: hata aramayı yarıya indirir.

- **Nasıl çalışıyor:**
  1. Senaryodaki her cihaz için 05 tablosundan bir kayıt seçilir, RC filtreden geçirilir ve gerilimin sıfır geçişlerinden 256'şar örneklik periyotlara bölünür (ön işlemedekiyle aynı adımlar).
  2. Kayıtlar 2–6 s. Daha uzun çalışma için kararlı 10 periyot, periyot başına %0.2 rastgele oynamayla tekrar edilir. Tamamen aynı tekrar, gerçek bir cihazdan daha "sakin" olurdu.
  3. Priz boşken akım sıfır, gerilim bir önceki kaydın son periyodu. Her periyot sıfır geçişinden başladığı için birleşme yerlerinde faz kopmuyor.
  4. Her periyot kartın benzetiminden geçer (D-13: 12 bit, gürültü, ×1/×8) ve bir paket olur (T-02). Bir periyot = 256 örnek = bir paket.
- **Kararlar:**
  - **Gerilim kaydın kendisinden:** PLAID 120 V. Bunu 230 V'a çevirseydik P ve I_rms eğitimdekinden farklı çıkardı. Simülatörün işi kartı taklit etmek, veriyi değiştirmek değil.
  - **Doğruluk tablosu:** Her cihazın gerçekten açıldığı periyot da yazılıyor. Kayıtlar açılıştan biraz önce başlıyor; örneğin bir PLAID laptop kaydında açılış 2.3 s sonra. Olay tespiti bu tabloyla karşılaştırılarak sınanıyor.
- **Doğrulama (`python -m src.simulator test`):** 26 saniyelik bir senaryo (laptop, kettle, saç kurutma, aralarında boşluk). Paketlerin %1'i kayboldu, %1'i bozuldu, akış seri port gibi rastgele parçalarla verildi. 3 farklı tohumda 6 olayın 6'sı da doğru türde ve doğru periyotta bulundu. Simülatörden geçen 12 kaydın öznitelikleri tablodakiyle aynı çıktı (I_rms, PF, THD, crest en fazla %0.3 farkla).
- **Yan bulgu (canlı hat için kural):** `process_record` ilk ~4 periyodu sıfır geçişini oturtmak için harcıyor. Canlı hatta açılıştan yalnızca 3 periyot önce başlayan bir pencere alınırsa açılış tepesi kayboluyor: akkor ampulde 3.38 yerine 1.57. **Pencere açılıştan en az 10 periyot önce başlamalı.**
- **Dosyalar:** `src/simulator.py`

---

### T-04 · Canlı hat: takınca tanıyan zincir (`live.py`)

- **Basitçe:** Projenin bütün parçaları ilk kez tek zincirde çalıştı. Kart ya da simülatör paket gönderiyor. Her 20 ms'lik periyodun akımı olay dedektörüne gidiyor (D-12). Cihaz takılınca akımın oturması bekleniyor, sonra o pencere eğitimdeki ön işleme ve özniteliklerden geçiyor. "Tanımadım" kapılı sınıflandırıcı (D-11) karar veriyor ve ekrana "TAKILDI → laptop (%100) · 0.73 A, 44 W" yazılıyor. Cihaz çıkarılınca "ÇIKARILDI (laptop)".
- **Tarih:** 7 Aralık 2026

> **Sezgi: Kapıdaki görevli.** Bir binanın kapısında, içeri girenleri tanıyan bir görevli düşün. Kapı sürekli açılıp kapanmıyor, görevli de her saniye yüzlere bakmıyor. Kapı açılınca (olay) bakıyor, kişinin içeri girip durmasını bekliyor (oturma), sonra yüzüne bakıp "Ahmet geldi" diyor. Yüzü tanımıyorsa isim uydurmuyor: "tanımadığım biri" diyor (D-11). Bizim hatta kapı = olay dedektörü, yüze bakmak = öznitelikler, görevlinin hafızası = eğitilmiş model.

- **Nasıl çalışıyor (`LivePipeline`):**
  1. Her paket volta ve ampere çevrilir. Paket kaybolduysa yeri bir öncekinin kopyasıyla doldurulur, zaman ekseni kaymasın diye.
  2. Periyodun RMS'i `ThresholdDetector(h=0.8)`'e gider. Dedektör olayı akım oturunca bildirir.
  3. Karar için en az 60 periyot (1.2 s) beklenir: `kayma_25` açılıştan 25 periyot sonrasını istiyor ve kararlı blok için 10 periyot gerekiyor.
  4. Pencere açılıştan 10 periyot önce başlar (T-03 kuralı). `process_record` + `feature_vector` + `transient_features`: eğitimdekinin aynısı.
  5. `OpenSetClassifier` (31 öznitelik, RF 300 ağaç, "tanımadım" eşiği, `heater_p` = 0.67).
- **Dürüst demo:** Simülatörün seçtiği cihazlar eğitimde olmamalı; yoksa model ezberlediği kaydı tanır. `holdout_groups` her sınıftan 2 cihazı (toplam 12) eğitimden çıkarır ve simülatör yalnızca onlardan seçer. Bu, cihaz bazlı çapraz doğrulamanın (T-01) canlı hattaki karşılığı.
- **Sonuç (`python -m src.live degerlendir`; 5 farklı dışarıda tutulan cihaz seti × 60 takma = 300 olay):**

| Ölçü | Değer |
| --- | --- |
| Takma olayı bulundu | 300 / 300, fazladan olay 0, "çıkarıldı" mesajı 300 / 300 |
| Doğru isim | **0.817 ± 0.041** |
| Doğru isim ya da doğru "rezistif ısıtıcı (muhtemelen …)" | **0.943 ± 0.070** |
| Emin ama yanlış isim | 0.017 ± 0.037 |
| "Tanımadım" | 0.040 ± 0.072 |
| Takmadan karara gecikme | 1.2 s (beklenen süreyle sınırlı) |

  Sınıf bazında: laptop, vantilatör ve akkor ampul %100. Kettle'ların %77'si "rezistif ısıtıcı (muhtemelen …)" çıktısıyla dürüstçe işaretleniyor (D-10'un bilinen sınırı). Saç kurutmaların %85'i doğru, 5 takma kendinden emin şekilde "kettle" sanıldı. Süpürgelerin %21'i "tanımadım": model yanlış isim söylemek yerine çekiniyor.
- **T-01 ile tutarlı:** Çevrimdışı cihaz bazlı F1 0.90 idi. Canlı hatta doğru isim 0.82, hiyerarşik çıktı sayılınca 0.94. Zincire eklenen parçalar (paketler, olay tespiti, pencere seçimi) doğruluğu bozmuyor.
- **Sınırlar:** Simülatör kayıtları tekrar ederek uzatıyor ve kartın gürültüsü varsayım (D-13). Gerçek kartla aynı değerlendirme kendi kayıtlarımızla tekrarlanacak.
- **Dosyalar:** `src/live.py`; `results/12_canli_degerlendirme.csv`

---

### T-05 · Veri toplama aracı (`collect.py`)

- **Basitçe:** Kart gelince kendi kayıtlarımızı alacağız: her cihazı 20 kez takıp çıkaracağız. Bunu elle, dosya adlarını kâğıda yazarak yapmak hem yavaş hem hataya açık. `collect.py` her tekrarda kaydı başlatıyor, ekrana "TAK" ve "ÇIKAR" yazıyor, sonra kaydı kontrol ediyor (paket kaybı var mı, açılış ve kapanış görüldü mü). Kaydı düzenli bir klasöre yazıp özet tabloya bir satır ekliyor.
- **Tarih:** 7 Aralık 2026

> **Sezgi: Laboratuvar defteri tutan bir asistan.** Deney yaparken her ölçümü "hangi cihaz, hangi kademe, kaçıncı deneme, bir sorun oldu mu" diye deftere yazarsın. Unutulan tek bir not, o kaydı işe yaramaz yapabilir: kettle mıydı saç kurutma mı? Bu araç defteri senin yerine tutuyor ve kayıt bozuksa hemen söylüyor. Laboratuvardayken söylemesi önemli, çünkü eve dönünce tekrar almak mümkün değil.

- **Kararlar:**
  - **Kayıt cihaz takılmadan önce başlar** (`--once`, varsayılan 3 s). D-08'in dersi: açılış anı kaçarsa açılış öznitelikleri hesaplanamaz.
  - **Takma elle yapılır.** Elle takmak açılış anını gerilim periyodunun rastgele bir yerine düşürür. COOLL'un 0–19 ms gecikmelerle yaptığı da buydu (D-09). Açılış özniteliklerinin faza duyarlılığı böylece eğitim verisine yansır.
  - **Ham kodlar kaydedilir, volt/amper değil** (T-02 ile aynı). Kalibrasyon sonradan değişse de kayıtlar yeniden çevrilebilir.
  - **Kontrol kaydın hemen ardından:** D-12 dedektörü açılışı ve kapanışı arar. Bulunamazsa ya da veri kaybı varsa uyarır ve tekrar almayı önerir.
  - **Sıfır yük kaydı aynı araçla** (`--sinif bos --acik 0`): akımın gürültü tabanını verir. D-13'ün "ölçülebilir en küçük akım" sorusunun gerçek kartla ilk cevabı bu olacak.
- **Doğrulama (simülatörle):** Laptop ve kettle kayıtlarında açılış ve kapanış doğru bulundu. Kettle 8.5–9.4 A ve ~2 kW ölçüldü. Kayıtlar `iter_records()` ile okunup aynı ön işleme ve özniteliklerden geçti: kettle PF 0.997, açılış tepesi 1.01. Sıfır yük gürültüsü 0.66 mA (benzetimin varsayımı, ×8 kanalda ~0.66 LSB). Gerçek kartta bu sayı ölçülecek.
- **Dosyalar:** `src/collect.py`; kayıtlar `kayitlar/<tarih>/<cihaz>/<kademe>_NN.npz` ve `kayitlar/kayitlar.csv`

---

### D-15 · BLOND-50: 50 Hz'de hiç görülmemiş Alman laptopları

- **Soru:** 6 sınıflı tablomuzda 50 Hz'de yalnızca 1 laptop vardı. Model, 60 Hz'de (PLAID) öğrendiği laptopu 230 V / 50 Hz'deki başka laptoplarda da tanıyor mu? Proje dışı ofis cihazları (monitör, PC, projeksiyon…) "tanımadım" kapısında ne oluyor?
- **Tarih:** 7 Aralık 2026

> **Sezgi: Başka bir şehrin trafiği.** Ankara'da araba kullanmayı öğrenmiş biri İstanbul'da da kullanabilir mi? Kurallar aynı ama yollar, sürücüler, işaretler farklı. Bunu öğrenmenin tek yolu İstanbul'da birkaç tur atmaktır. BLOND bizim "İstanbul turumuz": başka bir ülkede, başka bir şebekede, başka insanların gündelik kullandığı laptoplar. Laptopun şebekeden akımı nasıl çektiği (kondansatörlü doğrultucu, dar akım darbeleri) her yerde aynı fizik olduğu için tanınması beklenir. Ama bunu varsaymak yerine ölçtük.

- **Veri:** BLOND-50 (Kriechbaumer ve Jacobsen, 2018): Münih'te bir ofis, soket başına 6.4 kHz dalga şekli. İndirilen parça: 14 Mart 2017'de 13 ünitenin 07:15–13:00 arası, medal-13'ün bütün günü, 8 Kasım 2016'da 3 ünite (441 dosya, 14 GB; `scripts/blond_indir.py`).
- **Yöntem (`scripts/12_blond.py`):**
  1. **Açılış kesitleri:** Kesintisiz kayıtlarda D-12 dedektörü her soketi tarar; her açılıştan 6 s'lik bir kesit alınır.
  2. **Kararlı kesitler:** Açılışı hiç görülmeyen cihazlar için (sabah zaten açık olanlar) saatte bir, 6 s'lik kararlı bir kesit alınır.
  3. Kesitler eğitimdeki ön işleme ve özniteliklerden geçer. Kararlı kesitlerde açılış öznitelikleri olmadığı için onlar `olceksiz+mutlak` setiyle değerlendirilir.
- **Yol üstünde düzeltilen iki şey (olumsuz ilk deneme):**
  - **"Kapalı" seviyesi:** D-12'de kapalı soket 0.03 A'in altı sayılıyordu. BLOND'un gürültü tabanı 0.04–0.05 A olduğu için kapalı soket hep "açık" görünüyordu: ilk taramada 320 dosyada yalnızca **1 açılış** bulundu. Eşik soketin kendi tabanına göre yapıldı (2.5 × taban): **221 açılış**. Ders: bizim kartta da sıfır yük kaydından sonra bu eşik ölçülen gürültüye göre ayarlanmalı.
  - **Tek cihazın baskınlığı:** Lenovo T420, şarj durumu değiştikçe 178 kez "açıldı" (195 laptop açılışının %91'i). Sonuç tek bir laptopun sonucu olmasın diye cihaz başına en fazla 10 açılış alındı.
- **Sonuç:**

| Soru | Sonuç |
| --- | --- |
| A. Hiç görülmemiş laptoplar, açılıştan (7 cihaz, 27 açılış) | RF %100 laptop; demo çıktısı %96 laptop, %4 "tanımadım" |
| A2. Hiç görülmemiş laptoplar, kararlı durumdan (8 cihaz, 29 kesit) | RF %100 laptop; demo çıktısı %83 laptop, %17 "tanımadım" (en düşük akımlı iki laptop: 0.10–0.12 A) |
| B. BLOND eğitime eklenince (cihaz bazlı, 10 seed) | Makro F1 0.900 ± 0.018 → **0.905 ± 0.010**; 50 Hz doğruluğu 0.884 → 0.890; 50 Hz'deki laptop cihazı **1 → 8** |
| C. Proje dışı ofis cihazları | Monitör ve PC çoğunlukla "laptop" sanılıyor ("tanımadım": monitör %0–28, PC %11–22); projeksiyon %83 "tanımadım" |

  Toplam 11 farklı Alman laptopu en az bir yoldan değerlendirildi; hepsi RF tarafından laptop olarak tanındı.

  ![BLOND sonuçları](results/12_blond.png)
- **Yorum:**
  1. **Laptop 50 Hz'e sorunsuz aktarılıyor.** "50 Hz'de tek laptop" endişesi kapandı. B'deki F1 artışı gürültü içinde; asıl kazanç sayı değil, kanıt: artık 8 farklı 50 Hz laptopu var.
  2. **Monitör ve PC'nin "laptop" sanılması bir hata değil, D-11'in bulgusunun tekrarı.** Üçü de aynı tür güç kaynağı (kondansatör girişli SMPS); akımı aynı biçimde çekiyorlar. Öznitelikler yük fiziğini tanımlıyor, cihaz kimliğini değil. Dürüst ekran metni: "laptop (adaptörlü cihaz)".
  3. **Düşük akımda belirsizlik artıyor:** 0.10–0.12 A'lik laptoplar "tanımadım"a kayıyor. Bu, D-13'ün ölçüm tabanına yakın bölge.
- **Kısıtlar:**
  - O gün kettle hiç kullanılmamış (medal-13, soket 1: bütün gün < 0.2 A), vantilatör de hiç açılmamış. Bu yüzden rezistif ve vantilatör sınıfına BLOND'dan katkı yok.
  - Bilgisayardaki sanal makine bazı dosyaları paralel okurken hata verdi (her çalıştırmada farklı 5–7 soket/dosya, < %0.3). Dosyalar bozuk değil; atlanan kısım sonucu etkilemiyor.
  - Tek gün, tek ofis.
- **Karar:** BLOND laptopları ileride tabloya eklenebilir (B: zarar yok, 50 Hz kanıtı var), ama T-01 temel çizgisi şimdilik değişmiyor. Demo ekranında laptop sınıfı "laptop (adaptörlü cihaz)" olarak yazılacak.
- **Dosyalar:** `scripts/12_blond.py`, `src/loader.py` → `iter_blond` (soket tabanına göre kapalı seviyesi); `results/12_blond.png`, `12_blond_egitim.csv`, `12_blond_aktarim.csv`, `12_blond_laptop_kararli.csv`, `12_blond_tanimadim*.csv`, `12_log.txt`

---

### T-06 · Kalibrasyon aracı (`calibrate.py`): D-14'ün hesabını gerçek karta bağlamak

- **Basitçe:** `calibration.py` (D-14) kalibrasyonun hesabını yapıyordu, ama yalnızca hazır dizilerle ve sanal kartlarda. `calibrate.py` bu hesabı gerçek kartla kullanılır hale getiriyor:
  - üç kaydı ekranda talimatlarla alıyor: sıfır yük, lamba, kettle,
  - multimetre değerlerini soruyor,
  - sonucu bir dosyaya (`kalibrasyon/kal_<tarih>.json`) yazıyor; canlı hat ve kayıt aracı `--kalibrasyon` ile bu dosyayı okuyor,
  - kalibrasyon öncesi ve sonrası ölçümleri referansla karşılaştıran kısa bir rapor veriyor.
- **Tarih:** 7 Aralık 2026

> **Sezgi: Terazinin darasını almak ve ayarlamak.** Mutfak terazisini kullanmadan önce boşken sıfırlarsın (dara): bu bizim 1. adım, ofsetler. Sonra ağırlığını bildiğin bir şeyi koyup doğru gösteriyor mu diye bakarsın: bu 3. adım, kettle ve multimetre. Terazinin iki ayrı hassasiyet kademesi varsa, ikisine aynı anda aynı şeyi tartıp oranlarını bulursun: bu 2. adım, lamba ile ×8/×1 oranı. Ayarı yaparken kullandığın "bilinen ağırlık" ne kadar doğruysa ayarın da o kadar doğru olur.

- **Kararlar:**
  - **Kalibrasyon modu bir komutla açılıyor.** Bilgisayar karta `'C'` gönderiyor; kart iki akım kanalını birlikte gönderen kalibrasyon paketlerine geçiyor. `'N'` ile normal moda dönüyor (`protocol.py` / `protocol.h`: `CMD_CAL`, `CMD_NORMAL`). Firmware'e eklenecek tek şey, RX kesmesinde bir bayrağı değiştirmek.
  - **Firmware bunu henüz desteklemiyorsa yedek yol var:**
    - ×8 ofseti, boştaki normal paketlerden (boşta ×8 seçilir).
    - ×1 ofseti, kettle kaydından (rezistif akımda DC bileşen yok; tam periyot ortalaması ×1'in merkezini verir).
    - ×8 kazancı nominal 8 kalır ve araç bunun için uyarı verir.
  - **Referans wattmetre değil multimetre** (6 Aralık kararı): V, kettle çalışırken multimetreden okunur; I = V / R, R kettle'ın fişi çekiliyken ölçülen direncidir.
  - **Canlı hat artık faz düzeltmesini de uyguluyor:** `live._classify`'da `correct_phase`. Eksikti; ofset ve ölçek uygulanıyordu, faz uygulanmıyordu.
- **Doğrulama (`python -m src.calibrate --sim`, kusurları bilinen sanal kartlar, D-14 aralıkları):**
  - Ofsetler LSB'sine kadar bulunuyor. Örneğin bir kartta ×1 −33.1, ×8 −15.8, V +24.1 LSB; gerçek değerler de aynı.
  - ×8 kazancı 4 haneye kadar bulunuyor: 7.9835 ↔ gerçek 7.9840.
  - Kalibrasyonsuz güç hatası −20 ile +2% arasındaydı.
  - **Referans kusursuz olsaydı kalibrasyon sonrası P hatası 5 kartın hepsinde %0.00 çıkıyor.** Multimetre hatası ±%0.5 (V ve R ayrı ayrı) varsayılınca P hatası %0.1–3.2. Yani kalan hatanın tamamı referanstan geliyor: P ≈ V²/R olduğu için hata yaklaşık 2·δV − δR.
  - Faz modeli, ölçülebilen harmoniklerde (gerilimde ≥ %0.3) gerçeğe 0.3–0.8° yakın. Ölçülemeyen harmoniklerde model tahmin ediyor.
  - Firmware'de kalibrasyon modu yokken (yedek yol): ofsetler ve ölçekler yine doğru; ×8 kazancı ±%1.5'e kadar hatalı kalabiliyor.
- **Dikkat (gerçek kettle):** Simülasyonda kettle akımı saf direnç olarak üretildi. Veri setlerindeki kettle kayıtlarında 3. harmoniğin fazı −21°'ye kadar sapıyor; bunun nedeni ölçüm zincirleri ya da kettle'ın tam saf direnç olmaması. Gerçek kettle'da faz modelinin 3., 5. ve 7. harmoniklerdeki değeri bu yüzden şüpheli olabilir; araç ölçülen e(h)'yi raporluyor, aşırı değerler gözle kontrol edilmeli.
- **Dosyalar:** `src/calibrate.py`; `src/calibration.py` (`save_json`, `load_json`); `src/protocol.py`, `firmware/smartplug_firmware/Core/Inc/protocol.h` (komutlar); `src/live.py` (faz düzeltmesi)

---

### T-07 · Güç, enerji ve aylık fatura (`energy.py`, canlı hat, panel)

- **Basitçe:** Canlı hat artık cihazı tanımakla kalmıyor, ne kadar enerji harcadığını da sayıyor. Cihaz takılınca sayaç başlıyor; çıkarılınca "6.0 s açık kaldı, ortalama 44 W, 0.07 Wh" diye yazıyor. Panel bu güçten, günlük kullanım süresinden ve elektrik birim fiyatından **aylık faturaya etkiyi** (kWh ve TL) hesaplıyor. Projenin başında "cihazın faturaya etkisini göstereceğiz" demiştik; bu iş onu karşılıyor.
- **Tarih:** 7 Aralık 2026

> **Sezgi: Taksimetre.** Taksimetre her saniye "şu an ne kadar hızla para yazıyorum" sorusunun cevabını toplar. Bizde hız yerine güç var: her 20 ms'de bir anlık gücü (ortalama v·i) hesaplayıp süreyle çarpıyor ve topluyoruz; toplam, harcanan enerji. Fatura da aynı şeyin büyüğü: güç × günde kaç saat × 30 gün = aylık kWh, × birim fiyat = TL. 1000 W'lık bir cihaz günde 1 saat çalışırsa ayda 30 kWh harcar, ~97 TL.

- **Formüller:**
  - Bir periyodun aktif gücü: $p_k = \frac{1}{N}\sum v[n]\,i[n]$ (Bölüm 8.1'deki P, ama her periyot için ayrı).
  - Enerji: $E = \sum_k p_k \cdot T$, $T = 1/50$ s. 3600 J = 1 Wh.
  - Aylık: $kWh = P \cdot h \cdot 30 / 1000$, $TL = kWh \cdot c$.
- **Kararlar:**
  - **Sayaç tespitten değil açılış anından başlıyor.** Olay tespiti açılışı birkaç periyot sonra fark ediyor; aradaki periyotlar geçmişten (son 30 s'lik tampon) ekleniyor. Kapanışta da kapanış anından sonraki periyotlar çıkarılıyor.
  - **Birim fiyat: 3.24 TL/kWh** (mesken, tek zamanlı, vergiler ve dağıtım bedeli dahil). EPDK'nın 4 Nisan 2026 tarifesinde aylık 100 kWh kullanan mesken abonesi 323,8 TL ödüyor. Tarife değişince `energy.TARIFE_TL_KWH` güncellenir; panelde kutudan da değiştirilebilir.
  - **Günlük kullanım süresi bir varsayım** (laptop 4 sa, kettle 15 dk, saç kurutma 9 dk, vantilatör 4 sa, akkor ampul 5 sa, süpürge 18 dk). Panelde değiştirilebilir. Bahar döneminde sistem uzun süre takılı kalırsa bu süreyi gerçekten ölçebilir.
  - **Simülasyondaki güç, kaydın alındığı şebekedeki güç.** PLAID 120 V (ABD). Rezistif bir cihaz 230 V'ta (230/120)² ≈ 3.7 kat güç çeker; laptop adaptörü ise aynı gücü çeker. Bu yüzden gücü 230 V'a "çevirmedik"; panelde gerilim sütunu gösteriliyor. Gerçek prizde kart 230 V'ta ölçecek.
- **Doğrulama:** Simülatörün kartı taklit etmeden önceki gerçek periyotlarıyla canlı hattın ölçtüğü enerji karşılaştırıldı. 5 tohum × 6 cihaz = 30 oturum, görülmemiş cihazlar (`results/13_enerji_dogrulama_2tur.csv`, `_1tur.csv`):

  | Sensörden geçiş | Hatası > %0.1 olan oturum | En büyük hata | Süre farkı |
  | --- | --- | --- | --- |
  | 2 tur (şu anki tasarım) | 8 / 30 | −%3.6 | ≤ 0.14 s |
  | 1 tur | 2 / 30 | −%0.44 | ≤ 0.14 s |

  - **2 turdaki hata kırpılmadan geliyor.** ×1 kanalının tam ölçeği 2 turla 16.5 A tepe. PLAID'in 120 V ısıtıcıları ~13 A RMS çektiği için tepeleri 17–19 A'e çıkıyor; elektrikli süpürgelerin açılış tepesi 45–49 A. Tepe kesilince güç eksik ölçülüyor. Kırpılmayan 22 oturumda hata ±%0.01'in içinde.
  - **1 turla tam ölçek 33 A tepe**; yalnızca süpürgenin açılış tepesi aşıyor (−%0.44).
  - Bu sonuç kalibrasyon hatasını içermiyor (nominal kart). Gerçek kartta buna multimetre referansının hatası eklenir (T-06: %0.1–3.2).
- **Tasarıma etkisi (`sistem.md` 4.1):** 230 V'ta 2.8 kW'lık bir kettle 12.2 A RMS, yani 17.2 A tepe çeker; 2 turla kırpılır. Yani karar kuralı ("≤ 2.2 kW ise 2 tur") enerji ölçümü için de doğru. Etiket gücü 2.2 kW'ı aşan bir cihaz varsa 1 tur. **Tur sayısı değişirse alıcıya da söylenmeli** (`Board(turns=1)`); söylenmezse bütün akımlar ve güçler tam yarısı okunuyor (denemede tam −%50 çıktı).
- **Dosyalar:** `src/energy.py` (yeni); `src/live.py` (`_open_session`, `_close_session`, `open_session`, `Message.energy_wh / duration_s / vrms`); `panel.py` (Canlı demo: güç ve enerji tablosu, aylık fatura; Tek kayıt: güç satırı)

---

### D-16 · Model cihazı mı öğreniyor, şebekeyi mi? (gerilim karışıklığı)

- **Soru:** Eğitim verisinde sınıflar gerilime göre dengesiz dağılmış. Laptopların neredeyse hepsi ABD'den (120 V), kettle'ların çoğu Avrupa'dan (230 V), saç kurutmaların çoğu ABD'den. Model "bu kayıt 120 V'ta alınmış, o halde saç kurutma" gibi bir kestirme öğrenmiş olabilir mi? Gerçek prizde her şey 230 V olacağı için böyle bir kestirme işe yaramaz. Ayrıca soru şu: BLOND'dan daha fazla veri bunu çözer mi?
- **Tarih:** 7 Aralık 2026

> **Sezgi: Fotoğraftaki arka plan.** Kurtları köpeklerden ayıran bir model eğittiğini düşün. Kurt fotoğraflarının çoğu karda çekilmiş. Model kurdu değil karı öğrenebilir: çimde duran bir kurda "köpek" der. Bizim "kar"ımız şebeke: 120 V'luk ABD prizi ya da 230 V'luk Avrupa prizi. Bunu anlamanın yolu, modeli yalnızca "çimde" (230 V) çekilmiş fotoğraflarla sınamak ve öznitelikler arka planı ne kadar ele veriyor, onu ölçmek.

- **Karışıklık (cihaz sayısı, 120 V ↔ 230 V):** laptop 35 ↔ **1**, saç kurutma 32 ↔ 11, rezistif 7 (ABD ısıtıcıları) ↔ 9 (kettle), akkor ampul 23 ↔ 9, vantilatör 23 ↔ 8, süpürge 8 ↔ 11.
- **Deneyler** (`scripts/16_gerilim.py`, RF, cihaz bazlı 5 kat, 10 seed; aynı seed'de bütün setler aynı bölmelerle sınandı, farklar eşleştirilmiş):
  1. **Yalnız 230 V kayıtlarda puanlama.** T-01 modeli (hepsi) bütün kayıtlarda 0.900, **yalnız 230 V kayıtlarda 0.843 ± 0.015**. Sınıf başına (120 V → 230 V): kettle 0.61 → 0.72, saç kurutma **0.95 → 0.83**, vantilatör 0.94 → 0.92, akkor ampul 0.97 → 0.97, süpürge 0.93 → 0.96, laptop 0.98 → 0.67. Laptopun 230 V puanı tek cihaza (10 kayıt) dayanıyor, temsil edici değil; 230 V laptop için daha iyi kanıt BLOND'daki 11/11 (D-15).
  2. **Sızıntı testi:** Aynı türden cihazlar arasında, öznitelikler kaydın hangi şebekede alındığını ele veriyor mu? (Sınıf içinde, dengeli doğruluk, şans 0.50.) Yalnızca şekil öznitelikleri (`olceksiz`) bile **0.90**; akkor ampulde 1.00. Yani şebekenin izi yalnızca akım ve güçte değil, **dalganın şeklinde** de var. Sebebi fiziksel: bir direncin akımı gerilimin kopyasıdır, gerilimdeki bozulma da her şebekede farklı. Mutlak öznitelikler: 0.86. Hiçbir öznitelik seti 0.78'in altına inmiyor.
  3. **Gerilime bağlı öznitelikleri değiştirmek:**

     | Set | Makro F1 (hepsi) | Makro F1 (230 V) | Kettle F1 (230 V) | Fark: kettle 230 V (eşleştirilmiş) |
     | --- | --- | --- | --- | --- |
     | hepsi (T-01) | 0.900 ± 0.018 | 0.843 ± 0.015 | 0.716 ± 0.048 | — |
     | olceksiz+acilis (mutlak yok) | 0.896 ± 0.014 | 0.831 ± 0.034 | 0.770 ± 0.043 | +0.054 ± 0.051 (9/10 seed) |
     | hepsi_g (g = P/V², b, y) | 0.907 ± 0.011 | 0.845 ± 0.014 | 0.724 ± 0.031 | +0.009 ± 0.034 |
     | guc (irms yok; p, q1) | 0.900 ± 0.014 | 0.840 ± 0.019 | 0.711 ± 0.042 | −0.005 ± 0.023 |
     | yalniz_p (mutlaklardan yalnız p) | 0.906 ± 0.015 | 0.849 ± 0.018 | 0.751 ± 0.037 | +0.035 ± 0.029 (9/10 seed) |

- **Sonuç:**
  - **Gerçek prizde beklenen puan ~0.84, 0.90 değil.** Raporda iki sayı birlikte verilecek: 0.900 (bütün veri) ve 0.843 (yalnız 230 V).
  - **İletkenlik (g = P/V²) işe yaramadı.** Hipotez yanlıştı: cihazlar kendi şebekelerine göre tasarlanıyor. 120 V'luk bir saç kurutmanın direnci, 230 V'luğunkinden ~3.7 kat küçük. Ülkeler arasında benzer olan büyüklük iletkenlik değil, **güç**.
  - **Hiçbir değişiklik makro F1'i gürültünün dışına taşımadı.** Kettle F1'inde iki aday var (mutlak öznitelik yok: +0.054; yalnız p: +0.035), 10 seed'in 9'unda iyileşme. Ama ikisi de seed oynaklığı düzeyinde ve makro F1 aynı kalıyor.
  - **Karar: ana model (hepsi) değişmiyor.** `yalniz_p` kendi kayıtlarımız geldikten sonra yeniden sınanacak; gerçek 230 V kettle ve saç kurutmalarla fark netleşebilir.
  - **Şebeke izi öznitelik seçerek silinemiyor** (şekilde de var). Asıl çözüm aynı şebekede, farklı cihazlardan veri: kendi kayıtlarımız.
- **BLOND sorusunun cevabı:** BLOND bir ofis. 1 kettle, 1 vantilatör var, saç kurutma yok. Hata kettle ↔ saç kurutmada olduğu için daha fazla BLOND verisi bunu düzeltmez. Değerlendirme cihaz bazlı olduğu için aynı kettle'ın yüzlerce kaydı da yalnızca 1 cihaz eder.
- **Başka veri seti araması (7 Aralık):**
  - LILAC endüstriyel cihazlardan oluşuyor.
  - HIFDA'da yalnızca kararlı durum var, her türden 1 cihaz.
  - FIRED tek bir daire.
  - TDHA25: 220 V / 50 Hz, 51.2 kHz, gerilim ve akım kayıtlı, ama her türden tek cihaz (1 kettle, 1 saç kurutma). Dış sınav olarak kullanılabilir.
- **Olumsuz sonuç:** g = P/V² ile gerilimden bağımsızlaştırma (hipotez yanlış; yukarıda).
- **Dosyalar:** `scripts/16_gerilim.py`; `results/16_gerilim.png`, `16_siniflandirma.csv`, `16_fark.csv`, `16_sizinti.csv`, `16_karisiklik.csv`, `16_sinif_bant.csv`, `16_seed.csv`, `16_log.txt`

---

### D-17 · PLAID'siz eğitim 230 V'ta daha mı iyi?

- **Soru:** PLAID ABD'den (120 V, 60 Hz), prizimiz 230 V / 50 Hz. D-16, modelin kısmen şebekeyi öğrendiğini gösterdi. O zaman yalnızca 230 V veriyle (WHITED + COOLL) eğitmek daha doğru olmaz mı?
- **Tarih:** 11 Aralık 2026

> **Sezgi: Yabancı ülkede ehliyet kursu.** İstanbul'da araba süreceksin. Yalnızca İstanbul'da birkaç saat ders alan biri mi, yoksa birkaç saat İstanbul'da, çok saat de soldan akan trafikte (Londra) ders alan biri mi daha iyi sürer? Londra'daki saatler bazı alışkanlıkları ters öğretir, ama kavşağı, freni, aynayı yine öğretir. Asıl soru, İstanbul'daki dersin tek başına yetip yetmediği. Bizde de öyle: 230 V'ta yalnızca **1 laptop** var. PLAID'i atarsak model laptopu neredeyse hiç görmez.

- **Deney** (`scripts/18_plaidsiz.py`): Test her zaman yalnız 230 V kayıtlar (cihaz bazlı 5 kat, 10 seed). Aynı test bölmelerinde üç eğitim seti: A) 230 V eğitim katları + bütün 120 V kayıtlar (şu anki), B) yalnız 230 V eğitim katları, C) yalnız 120 V (PLAID). RF, `hepsi` öznitelikleri.

  | F1 (yalnız 230 V test) | A: hepsiyle | B: PLAID'siz | C: yalnız PLAID |
  | --- | --- | --- | --- |
  | makro F1 | **0.842 ± 0.011** | 0.724 ± 0.026 | 0.768 ± 0.012 |
  | makro F1, laptop hariç | **0.877 ± 0.013** | 0.869 ± 0.031 | 0.788 ± 0.015 |
  | laptop | 0.667 | **0.000** | 0.667 |
  | kettle | 0.694 | 0.681 | 0.642 |
  | saç kurutma | 0.819 | 0.801 | 0.806 |
  | akkor ampul | 0.982 | **1.000** | 0.841 |
  | süpürge | 0.960 | 0.938 | 0.846 |
  | vantilatör | 0.929 | 0.923 | 0.806 |

  Eşleştirilmiş fark (B − A): makro F1 −0.118 ± 0.018 (10 seed'in hiçbirinde B daha iyi değil); laptop hariç −0.008 ± 0.021 (gürültü içinde); kettle −0.013 ± 0.059; akkor ampul +0.018 ± 0.018 (10/10 seed'de B daha iyi).

- **Sonuç:**
  - **PLAID'i çıkarmak 230 V'ta doğruluğu artırmıyor.** Laptop dışındaki sınıflarda fark gürültü içinde; yalnızca akkor ampulde PLAID'siz model küçük ama tutarlı biçimde daha iyi.
  - **PLAID olmadan laptop sınıfı çöküyor (F1 0).** 230 V'taki tek laptop test katındayken eğitimde hiç laptop kalmıyor.
  - **Yalnız PLAID ile eğitmek her sınıfta daha kötü** (0.768). 230 V verisi de gerekli; iki kaynak birbirini tamamlıyor.
  - **Karar: üç veri seti birlikte kullanılmaya devam.** Model kayıt değil cihaz öğreniyor; PLAID en çok farklı cihazı (96'nın 46'sı) getiren kaynak. Gerilim karışıklığının (D-16) asıl çözümü PLAID'i atmak değil, 230 V'ta farklı cihaz eklemek: kendi kayıtlarımız ve BLOND'un 50 Hz laptopları (D-15).
- **Yan not:** A'da 230 V laptopun F1'i 0.667, bütün seed'lerde aynı. Bu tek bir WHITED laptopu (10 kayıt). 230 V laptop başarısının daha iyi ölçüsü BLOND'daki 11/11 (D-15).
- **Dosyalar:** `scripts/18_plaidsiz.py`; `results/18_plaidsiz.png`, `18_plaidsiz.csv`, `18_plaidsiz_ozet.csv`, `18_log.txt`

---

### T-08 · Isıtıcı güvenliği: davranışa dayalı uyarılar (`alerts.py`)

- **Basitçe:** Önerideki "Ölç · Tanı · **Uyar**" üçlüsünün uyarı ayağı. En tehlikeli cihazlar ısıtıcılar: açık unutulan ütü, gece boyu çalışan oda ısıtıcısı. Sistem bir ısıtıcının ne kadar süredir açık olduğunu ve termostatla açılıp kapanıp kapanmadığını izliyor. Olağan dışı bir durumda uyarı veriyor: "Bir ısıtıcı 30 dakikadır termostatla açılıp kapanıyor (ütüye benziyor). Ütü açık mı unutuldu?"
- **Tarih:** 7–8 Aralık 2026

> **Sezgi: Cihazı adından değil huyundan tanımak.** Kettle, ütü ve oda ısıtıcısı üçü de bir dirençtir; prizden bakınca dalgaları neredeyse aynı (D-10, D-16). Ama huyları farklı. Kettle bir kez 2–5 dakika çalışıp susar. Ütü fişte kaldıkça termostatıyla yarım dakika açık, yarım dakika kapalı, durmadan tekrar eder. Oda ısıtıcısı dakikalarca açık kalır. Tehlikeli olan da cihazın adı değil bu huy: kesintisiz uzun çalışma ya da saatlerce süren termostat döngüsü. Bu yüzden uyarı için ismi kesin bilmek gerekmiyor, "ısıtıcı" olduğunu bilmek yetiyor.

- **Nasıl çalışıyor:**
  1. **Isıtıcı mı?** Sınıflandırıcı "kettle / saç kurutma / rezistif ısıtıcı" dediyse ya da fizik "direnç" diyorsa (güç faktörü ≥ 0.97, THD ≤ %10, güç ≥ 500 W). İkinci yol sınıflandırıcıdan bağımsız: güvenlik katmanı sınıflandırıcının hatasına bel bağlamasın.
  2. **Oturum ve döngü:** Termostatın kapatması ile fişin çekilmesi elektriksel olarak aynı görünür; ikisinde de akım sıfıra iner. Ayırt eden, aynı gücün (±%25) kısa süre içinde (≤ 3 dk) geri gelmesi. Bu olursa aynı cihazın bir sonraki döngüsü sayılır.
  3. **Kurallar:**
     - R1: Bir ısıtıcı 10 dk'dan uzun süre hiç kapanmadan çalışıyor. Kettle bu kadar uzun çalışmaz.
     - R2: En az 3 döngü yaptı ve oturum 30 dk'yı geçti; açık unutulmuş ütü ya da ısıtıcı.
     - Aynı uyarı en erken 10 dk sonra tekrarlanır.
     - "Tanımadım" ayrıca bilgi mesajı olarak gösterilir.
  4. **Davranış tahmini (yalnızca ısıtıcı ailesinde):**
     - ≥ 3 döngü ve ortalama açık kalma ≤ 90 s: "ütüye benziyor".
     - ≥ 2 döngü ve daha uzun açık kalma: "oda ısıtıcısına benziyor".
     - Tek seferlik çalışma ≤ 6 dk: "kettle'a benziyor".
     - Eşikler tipik değerler; kendi uzun kayıtlarımızla (ütü, kettle, varsa ısıtıcı) güncellenecek.
- **Fizik kuralının sınanması** (05 tablosu ve hiç görülmemiş 60 tiplik yabancı havuzu, D-11):
  - Proje sınıflarında işaretlenen oran:

    | Sınıf | Oran |
    | --- | --- |
    | kettle | %98 |
    | saç kurutma | %64 (düşük kademede motor öne çıkıyor; onları sınıflandırıcı tanıyor) |
    | akkor ampul, laptop, vantilatör, süpürge | **%0** |

  - Görülmemiş yabancılarda 60 tipten 11'i işaretlendi, hepsi ısıtan cihaz:
    - %100: kahve makinesi, fritöz, fanlı ısıtıcı, tost makinesi, ocak, sandviç makinesi, su ısıtıcısı, boya sökücü.
    - %80: ütü.
    - %40: lazer yazıcı (içinde ısıtıcı var).
    - %2: klima.
- **Doğrulama** (`scripts/17_uyari.py`; 7 senaryo × 3 tohum, görülmemiş cihazlar):
  - **Uyarı beklenen 9 koşunun 9'unda uyarı tam eşikte geldi** (R1 10.1. dk, R2 30.1. dk).
  - **Uyarı beklenmeyen 12 koşuda yanlış uyarı 0.** Bu koşular: kettle'ı 5 dk arayla iki kez kaynatmak, 7 dk saç kurutma, 5 dk ütü (bir gömlek), 25 dk laptop + vantilatör + süpürge.
  - **Döngü sayısı her koşuda gerçeğiyle birebir aynı** (ütüde 34–37, ısıtıcıda 8).
  - **Davranış tahmini 21/21 doğru.**
  - Simülatörde ütü ve ısıtıcı yok: bir rezistif kayıt, termostat desenine göre açılıp kapatılıyor (ütü 15–45 s açık / 20–60 s kapalı; ısıtıcı 2–5 dk / 1–3 dk). Gerçek davranış kendi kayıtlarımızla doğrulanacak.
- **Yol üstünde bulunan hata (canlı hat, T-04'ü ilgilendiriyor):**
  - **Belirti:** İlk ölçümde 9 koşunun 1'inde uyarı gelmedi. ABD'den bir oda ısıtıcısı (PLAID/house32) **iki kademeli açılıyor**: fişe takılınca 0.07 A'lik bekleme akımı (fan ya da lamba), ~1 s sonra ısıtıcı (10 A'e kadar yükselen). Sınıflandırıcı yalnızca 0.07 A'lik kısma baktı ve "tanımadım" dedi.
  - **Sebep 1:** Olay dedektörü ikinci adımı tasarım gereği ilk olaya birleştiriyor (`events.merge`, "önce fan, sonra ısıtıcı"). Ama canlı hat bu birleştirmeyi izlemiyordu.
  - **Sebep 2:** Akımı oturmadan yükseldiği için kararlı blok araması geriye, sıfıra yakın bekleme akımına kadar gidiyordu.
  - **Düzeltme:**
    - `live._follow_merge`: birleştirme olunca sınıflandırma ertelenir; çoktan yapıldıysa yeniden yapılır ve "DEĞİŞTİ" yazılır.
    - `preprocess.steady_state_slice(min_level_frac=0.5)`: yalnızca canlı hatta; kararlı blok penceredeki en yüksek akımın yarısından düşük olamaz. **(T-10'da değişti:** referans artık pencerenin sonundaki akım. En yüksek akım motorlu cihazlarda kalkış tepesi olduğu için asıl çalışma akımını eliyordu.)
    - Veri seti tablosunun (05) hesabı değişmedi.
  - **Etki:** T-04 ölçümü (300 takma) yeniden koşuldu, **300 satırın hepsi birebir aynı**. Bu hata o ölçümde hiç ortaya çıkmamıştı.
- **Bilinen sınırlamalar:**
  - İki farklı ısıtıcı benzer güçte 3 dk içinde art arda takılırsa tek oturum sayılır. Elektriksel olarak ayırt edilemiyor; uyarı üretmiyor, özet "belirsiz" diyor.
  - Fişin çekilmesi ile termostatın kapatması ayırt edilemediği için "ÇIKARILDI" mesajı termostatta da çıkıyor.
  - Uyarılar şimdilik ekranda. Telefona bildirim (ESP32, Wi-Fi) baharda.
- **Panel:**
  - Canlı demoda hazır senaryolar: "Dört cihaz", "Karışık bir gün" ve "Isıtıcı uyarıları · kısaltılmış süreler". Gerçek sürelerle denemek için senaryoya `utu:2400` ya da `isitici:2400` yazılıyor.
  - "Uyarı süreleri" seçeneği: gerçek (10/30 dk) ya da demo için 10 kat kısa.
  - Sayfanın en altında genel bir "Uyarılar" bölümü: güvenlik uyarıları ve "tanımadım" bilgisi. Isıtıcı oturumları tablosu yalnızca bir ısıtıcı takıldıysa, kapalı bir bölümde çıkıyor (11 Aralık: ilk sürümde ısıtıcı bölümü grafiğin hemen altındaydı ve panel sanki yalnızca ısıtıcıları izliyormuş gibi görünüyordu).
  - Testler sekmesinde kural testi.
- **Dosyalar:**
  - Yeni: `src/alerts.py`, `scripts/17_uyari.py`.
  - Değişen: `src/live.py` (izleyici, `finish`, `_follow_merge`), `src/simulator.py` (`THERMO`: `utu`, `isitici`), `src/preprocess.py` (`min_level_frac`), `panel.py`.
  - Sonuçlar: `results/17_uyari.csv`, `17_uyari.png`, `17_log.txt`, `17_direnc_kurali_yabancilar.csv`, `17_canli_degerlendirme_yeni.csv`.

---

### T-09 · 230 V canlı demo: görülmemiş cihazlar 230 V'tan, laptoplar BLOND'dan

- **Soru:** Canlı demoda simülatöre verilen "görülmemiş" cihazların çoğu neden hep PLAID'den (ABD, 120 V)? Prizimiz 230 V; demo ve fatura bunu yansıtmalı.
- **Tarih:** 11 Aralık 2026

> **Sezgi: Torbadan bilye çekmek.** Torbada 46 kırmızı (PLAID), 35 mavi (WHITED) ve 15 yeşil (COOLL) bilye varsa, gözü kapalı çekilen bilyelerin çoğu kırmızı olur. Demo da her sınıftan 2 cihazı rastgele çekiyordu. 10 tohumda çekilen cihazların %63'ü PLAID'dendi; laptopta bu oran neredeyse %100 (36 laptopun 35'i PLAID'de). Çözüm: torbayı değiştirmek. Yalnızca 230 V bilyeler, laptop için de BLOND'un Alman laptopları.

- **Ne değişti:**
  - **Panel:** Canlı demoya "Yalnız 230 V cihazlar" seçeneği geldi, varsayılan açık. CLI karşılığı: `python -m src.live sim --yalniz230` ve `degerlendir --yalniz230`.
  - **Görülmemiş cihazlar:** `live.holdout_groups(only_230=True)` her sınıftan 2 cihazı yalnızca 230 V'ta kaydedilmiş cihazlar arasından seçiyor. Gerilim, her cihazın temsilci periyotlarından ölçülüyor (`group_vrms`, eşik 170 V, D-16).
  - **Laptoplar:** Laptop için tablodan cihaz çıkarılmıyor. Simülatör laptopları BLOND-50'nin açılış kesitlerinden alıyor (`simulator.BLOND_230`, `blond_clip`): 7 farklı laptop, 230 V / 50 Hz. BLOND eğitimde hiç olmadığı için bunlar zaten görülmemiş. Önce cihaz, sonra o cihazın bir açılışı seçiliyor; böylece 178 açılışı olan Lenovo T420 havuzu tek başına doldurmuyor.
  - **Eski mod aynen duruyor.** Seçenek kapalıyken seçim birebir eskisi gibi; T-04 sonuçları değişmedi.
- **Ölçüm** (`python -m src.live degerlendir --yalniz230`; T-04 ile aynı düzen: 5 tohum × 60 takma; `results/19_canli_230v.csv`, `19_karsilastirma.csv`, `19_sinif.csv`):

  | | T-04 (rastgele; çoğu 120 V) | **T-09 (yalnız 230 V)** |
  | --- | --- | --- |
  | Olay bulundu | 300/300 | 300/300 |
  | Doğru isim | 0.817 ± 0.041 | **0.710 ± 0.143** |
  | Doğru + hiyerarşik ("ısıtıcı") | 0.943 ± 0.070 | **0.777 ± 0.135** |
  | Tanımadım | %4 | %16 |
  | Yanlış isim | %1.7 | %6.3 |
  | Gecikme (ortanca) | 1.2 s | 1.2 s |

  Sınıf başına (230 V):

  | Sınıf | Doğru | Hiyerarşik | Tanımadım | Yanlış |
  | --- | --- | --- | --- | --- |
  | laptop (BLOND) | **0.98** | – | 0.02 | 0 |
  | saç kurutma | 0.88 | 0.08 | 0.02 | 0.02 |
  | akkor ampul | 0.74 | – | 0.26 | 0 |
  | vantilatör | 0.69 | – | 0.12 | 0.19 |
  | süpürge | 0.66 | – | 0.34 | 0 |
  | kettle | 0.28 | 0.34 | 0.23 | 0.15 |

- **Sonuç:**
  - **Gerçek prizimize en yakın canlı ölçüm bu: doğru isim ~0.71, "ısıtıcı" cevabı dahil ~0.78.** Çevrimdışı ölçümle (D-16, makro F1 0.84) tutarlı. Raporda T-04 ile birlikte verilecek.
  - **Tohumdan tohuma oynama büyük (± 0.14).** Sonuç büyük ölçüde hangi cihazların "görülmemiş" seçildiğine bağlı. Birkaç cihaz sistemi hep zorluyor:
    - Philips 40 W ampul: her seferinde "tanımadım".
    - Cyclone3000 vantilatör: "tanımadım".
    - Honeywell CL25AE: WHITED'da "vantilatör" etiketli bir hava soğutucu; sınıflandırıcı ona "ısıtıcı" diyor.
  - **Laptoplar 230 V'ta neredeyse kusursuz** (52/53). BLOND'daki D-15 sonucunu canlı hatta da doğruluyor.
  - **"Tanımadım" oranı 4 kat arttı** (%4 → %16, en çok süpürge ve ampulde). Kapı 230 V cihazlara daha "yabancı" bakıyor. Kendi kayıtlarımızla eşiğin yeniden ayarlanması gerekecek (todo).
- **Yolda yapılan iki düzeltme:**
  - **Gereksiz "DEĞİŞTİ" mesajları:**
    - Belirti: Şarja başlayan laptoplarda dedektör ikinci adımı ilk olaya birleştiriyor. Canlı hat yeniden sınıflandırıyor (T-08) ve cevap aynı olsa da "DEĞİŞTİ → laptop" yazıyordu.
    - Düzeltme: Cevap aynıysa artık mesaj yazılmıyor. Ek mesajlar 17 → 6 oldu; kalan 6'sı dalgalanan laptoplardaki gerçek seviye değişiklikleri. 300 takmanın hiçbirinde cevap değişmedi.
  - **Isıtıcı uyarısında yanlış alarm riski:**
    - Belirti: Sınıflandırıcı 157 W'lık hava soğutucusuna "ısıtıcı" diyordu. 10 dakikadan uzun çalışsa "ısıtıcı kesintisiz çalışıyor" uyarısı çıkardı.
    - Düzeltme: Sınıflandırıcı yoluna güç alt sınırı eklendi (`alerts.Rules.heater_p_min` = 250 W). Gerçek ısıtıcılar en az birkaç yüz watt çeker. Fizik kuralı (≥ 500 W) zaten etkilenmiyordu. `alerts` kendini sınamasına bu durum için bir kontrol eklendi.
- **Not:** Varsayılan demo artık `results/12_blond_kesitler.npz` dosyasına ihtiyaç duyuyor. Bu dosya git dışında; başka bilgisayara kopyalanırken unutulmamalı. Yoksa panel ne yapılacağını söyleyen bir hata gösteriyor.
- **Dosyalar:**
  - Kod: `src/simulator.py` (`BLOND_CUTS`, `BLOND_230`, `blond_clip`, `ClipPool(blond_labels=…)`), `src/live.py` (`group_vrms`, `holdout_groups(only_230)`, `demo_pool`, `evaluate(only_230)`, CLI `--yalniz230`, `birlesim`), `src/alerts.py` (`heater_p_min`), `panel.py`.
  - Sonuçlar: `results/19_canli_230v.csv`, `19_karsilastirma.csv`, `19_sinif.csv`.

---

### T-10 · Karar zamanlaması: akım oturunca karar ver

- **Soru:** Canlı demoda bir vantilatöre neden "ısıtıcı (muhtemelen saç kurutma)" dendi? (Kullanıcının ekran görüntüsü, 11 Aralık; WHITED/Fan/Cyclone3000.)
- **Tarih:** 11 Aralık 2026

> **Sezgi: Koşucunun nabzı.** Bir koşucunun dinlenme nabzını ölçmek istiyorsun. Koşudan dönüp kapıdan girdiği anda ölçersen 150 bulursun ve "bu adam hasta" dersin. Doğrusu nabzın düşmesini, oturmasını beklemek. Vantilatör motoru da takıldığı an hızlanmak için 3.3 A çekiyor, motor dönmeye başladıkça ~1 s'de 1.4 A'e iniyor. Sistem kararı "kapıdan girdiği anda" veriyordu.

- **Teşhis:**
  - **İlk hipotez yarı doğruydu.** T-08'deki "kararlı blok, penceredeki en yüksek akımın yarısından düşük olamaz" kuralından şüphelenildi. Bu kural tek başına değiştirilince cevap değişmedi, çünkü ikinci bir sebep de vardı:
    1. **Sabit bekleme süresi.** Sistem açılıştan sabit 1.2 s sonra karar veriyordu. Bu vantilatörde 1.2. saniyede akım henüz oturmamıştı (son 10 periyot 1.46 → 1.39 A, %5 değişim). Kararlı blok araması geriye gitti ve bulduğu tek düz bölüm kalkış tepesiydi (3.2 A).
    2. **T-08'deki alt sınır.** Referans en yüksek akım olduğu için, motor kalkış tepesi (3.3 A) bu sınırı 1.65 A'e çekiyordu. Asıl çalışma akımı (1.38 A) bunun altında kalıp eleniyordu. Sistem 4 s beklese bile yine tepeye bakıyordu.
  - **Kalkış tepesinde vantilatör küçük bir ısıtıcıya benziyor:** 613 W, güç faktörü 0.98, THD %6. Bu değerler T-08'deki "direnç" fizik kuralının üç koşulunu da (PF ≥ 0.97, THD ≤ %10, P ≥ 500 W) sağlıyor.
- **Düzeltme:**
  - **Akım oturunca karar ver.** Sınıflandırıcının seçtiği kararlı blok pencerenin sonunda değilse akım hâlâ değişiyor demektir. Karar 5 periyot sonra yeniden denenir; en fazla açılıştan 4 s beklenir (`live.MAX_WAIT`). Cihaz bu sırada çıkarılırsa ve en az 1.2 s takılı kaldıysa eldeki veriyle karar verilir. "Oturdu mu?" sorusu, sınıflandırıcının kullandığı ölçütle aynı ölçütle cevaplanıyor (`preprocess.steady_state_slice`).
  - **Alt sınırın referansı pencerenin sonundaki akım** (son 10 periyodun ortancası), en yüksek akım değil. İki kademeli ısıtıcıda (T-08) pencerenin sonu ~6 A, bekleme akımı (0.07 A) yine eleniyor; motorda ~1.4 A, çalışma akımı elenmiyor.
- **Ölçüm** (`results/20_karsilastirma.csv`, `20_canli_t04_yeni.csv`, `20_canli_230v_yeni.csv`):

  | | T-04 önce | T-04 sonra | 230 V önce | 230 V sonra |
  | --- | --- | --- | --- | --- |
  | Olay bulundu | 300/300 | 300/300 | 300/300 | 300/300 |
  | Doğru + hiyerarşik | 0.943 | 0.943 | 0.777 | 0.777 |
  | Cevabı değişen takma | – | **0/300** | – | **0/300** |
  | Gecikme ortanca / %90 / en çok | 1.2 / 1.2 / 1.2 s | 1.2 / 1.31 / 2.4 s | 1.2 / 1.2 / 3.0 s | 1.2 / 1.4 / 4.0 s |

  - **12 dakikalık vantilatör senaryosu** (Cyclone3000):
    - Eski mantık kalkış tepesine (619 W, PF 0.980, THD 0.062) bakıp fizik kuralıyla onu ısıtıcı saydı ve 10.1. dakikada **yanlış "ısıtıcı kesintisiz çalışıyor" uyarısı** verdi.
    - Yeni mantık çalışma akımına (285 W, THD 0.140) bakıyor: ısıtıcı sayılmıyor, **uyarı yok**.
    - İki mantıkta da cevap "tanımadım". 281–285 W'lık bir vantilatör eğitimdeki vantilatörlerin (onlarca W) çok dışında; dürüst cevap bu.
  - **Isıtıcı uyarıları ölçümü (17_uyari, 21 koşu) birebir aynı:** 9/9 uyarı zamanında, 0/12 yanlış uyarı. İki kademeli ısıtıcı şekli (`17_iki_kademe.png`) aynı sonucu veriyor: 706 W, ısıtıcı ailesi. Bütün kendini sınama testleri geçti.
- **Sonuç:** Sınıflandırma sonuçları değişmedi. Değişen, kararın dayandığı ölçüm: motorlu cihazlarda kalkış tepesi yerine gerçek çalışma akımı. Bunun somut etkisi:
  - ekranda gösterilen güç doğru (613 W değil 281 W),
  - güvenlik katmanında yanlış ısıtıcı alarmı yok.

  Bedeli, akımı yavaş oturan az sayıda cihazda (%10'dan azı) birkaç saniyeye kadar daha geç karar.
- **Ders:**
  1. "Bekle, sonra karar ver" kuralında bekleme süresi sabit olmamalı; sinyalin kendisi "oturdum" demeli.
  2. Bir düzeltmenin (T-08'in alt sınırı) varsayımı ("en yüksek akım = cihazın çalışma seviyesi") başka bir cihaz türünde (motorlar) yanlış çıkabilir.
  3. Kullanıcının tek bir ekran görüntüsü, 600 takmalık ölçümün göstermediği bir şeyi gösterdi. Ölçüm cevaplara bakıyordu, gücün ve güvenlik katmanının neye dayandığına bakmıyordu.
- **Dosyalar:** `src/live.py` (`MAX_WAIT`, `RECHECK`, `_classify(may_wait)`, kapanışta bekleyen olay); `src/preprocess.py` (`steady_state_slice` alt sınırı); `scripts/17b_iki_kademe_sekil.py` (etiket); `results/20_*`

### T-11 · Demo modu: kart kendi DAC'ını dinliyor (B planı)

- **Soru:** Sensör kutusu sunuma yetişmezse, yalnız NUCLEO ile canlı tanıma gösterilebilir mi?
- **Tarih:** 22 Aralık 2026

> **Sezgi:** Kart hem hoparlör hem mikrofon. Hoparlör laptopun kaydını çalıyor, mikrofon onu gerçekten dinliyor.

- **Yöntem:** DAC1 gerilimi, DAC2 akımı 12.8 kHz'de üretir. DAC'ın saati (TIM7) ADC'ninkinden (TIM6) yarım örnek kaydırıldı: çıkış, ADC örnek almadan 39 µs önce değişip oturuyor. Her cihaz için açılıştan 40–110 periyot ve dönen 10 kararlı periyot saklanıyor (periyot başına 1 KB). İlk sürümde hepsi 40'tı; laptop 0.8 s'de oturmadığı için kayıtta olmayan bir basamak çıktı (grafikte kullanıcı fark etti), süre cihaza göre uzatıldı.
- **Kazanç hesabı:** ×8 yükselteci PB2'ye ~10 kΩ üzerinden bağlı; bölücünün iç direnci buna ekleniyor. G = 1 + 70 / (10 + R_iç). 10k/10k'da R_iç = 5 kΩ → 5.7; 910/910'da 0.455 kΩ → 7.7. (70k/10k ağ değerleri veri sayfasından doğrulanmalı.)
- **Ofset:** DAC'ın ortası ile Vbias arasındaki fark ×8'de 8 kat büyür. d = m₈ − m₁ = 7·(DAC − Vbias); firmware açılışta DAC'ı d/7 kaydırıyor.
- **Sonuç (benzetim):** 30/30 takma ve çıkarma bulundu. Laptop, kettle, saç kurutma, süpürge ve 22 W'lık vantilatör 5/5 doğru; 280 W'lık Cyclone 5/5 "tanımadım".
- **Olumsuz:** ×8 kanalı olmadan (yalnız ×1) küçük akımlı laptopların çoğu hiç algılanmadı. İki kazançlı tasarımın gerekçesi.
- **Sınır:** Cihazlar eğitim dışı ama gösteri için seçildi; bu bir başarı ölçümü değil.
- **Kartta (22 Aralık):** 7 takmanın 7'si beklendiği gibi: laptop (2 kez, %85), kettle %74, saç kurutma %70, süpürge %97, vantilatör %90, Cyclone "tanımadım". ×8 kazancı 7.19 (4 × 4.7 kΩ bölücü; hesap 7.26). Açık konu: çıkarma mesajı ~3 s geç; boştaki gürültü "oturdu" ölçütünü sağlamayınca 3 s'lik üst sınır bekleniyor.
- **Karar:** B planı bu; hiçbir şey olmazsa yalnız yazılımla simülatör. Ayrıntı: `firmware/demo-modu.md`.

### T-12 · Çıkarma mesajı neden 3 saniye gecikti?

- **Soru:** Kart demosunda "ÇIKARILDI" mesajı çıkarmadan ~3 s sonra geliyordu; benzetimde 0.1 s idi. Neden?
- **Tarih:** 22 Aralık 2026

> **Sezgi:** Boş bir terazinin göstergesi 1 ile 2 gram arasında oynuyorsa, "değer %5 içinde sabitlensin" diye beklersen hiç bitmez: %100 oynuyor. Ama terazinin boş olduğu ilk bakışta belli.

- **Neden:** Dedektör, son 5 periyodun log RMS'i 0.05 (~%5) içinde kalınca "oturdu" diyor, olmazsa 3 s bekliyor. Priz boşken yalnız gürültü var (~0.013 A) ve küçük sayının bağıl oynaması büyük. Benzetimde gürültünün genliği sabitti; ±%20 oynatılınca aynı 3.0 s çıktı. (Kartın boştaki kaydıyla ayrıca doğrulanmadı; düzeltmeden sonra kartta gecikme görülmedi.)
- **Düzeltme:** Canlı hatta `fast_off`: son 5 periyodun hepsi kapama seviyesindeyse ve aralarındaki fark 0.4'ten küçükse karar hemen verilir. Açma kararı değişmedi.
- **Sonuç:** Oynayan gürültüde gecikme 3.0 → 0.08–0.12 s. Regresyon: 60 takma (deneme sürümü) ve 230 V'ta 30 takma, cevapların hepsi aynı.
- **Yan düzeltme:** Adı kesin "saç kurutma" olan cihazın oturum özetinde artık "kettle'a benziyor" yazmıyor.
- **Ders:** Benzetimde gürültünün yalnız büyüklüğü değil, zamanla oynaması da önemli.

---

## Kaynakça

1. Hart, G. W. (1992). Nonintrusive appliance load monitoring. *Proceedings of the IEEE*, 80(12), 1870–1891.
2. Harris, F. J. (1978). On the use of windows for harmonic analysis with the discrete Fourier transform. *Proceedings of the IEEE*, 66(1), 51–83.
3. Srinivasan, D., Ng, W. S., & Liew, A. C. (2006). Neural-network-based signature recognition for harmonic source identification. *IEEE Transactions on Power Delivery*, 21(1).
4. Lam, H. Y., Fung, G. S. K., & Lee, W. K. (2007). A novel method to construct taxonomy of electrical appliances based on load signatures. *IEEE Transactions on Consumer Electronics*, 53(2).
5. Hassan, T., Javed, F., & Arshad, N. (2014). An empirical investigation of V-I trajectory based load signatures for non-intrusive load monitoring. *IEEE Transactions on Smart Grid*, 5(2).
6. Gao, J., Kara, E. C., Giri, S., & Bergés, M. (2015). A feasibility study of automated plug-load identification from high-frequency measurements. *IEEE GlobalSIP*.
7. De Baets, L., Ruyssinck, J., Develder, C., Dhaene, T., & Deschrijver, D. (2018). Appliance classification using VI trajectories and convolutional neural networks. *Energy and Buildings*, 158.
8. Medico, R. vd. (2020). A voltage and current measurement dataset for plug load appliance identification in households. *Scientific Data*, 7, 49.
9. Gustafsson, F. (1996). Determining the initial states in forward-backward filtering. *IEEE Transactions on Signal Processing*, 44(4).
10. Kay, S. M. (1993). *Fundamentals of Statistical Signal Processing, Vol. I: Estimation Theory*. Prentice Hall.
11. Oppenheim, A. V., & Schafer, R. W. *Discrete-Time Signal Processing*. Prentice Hall.
12. Downey, A. B. *Think DSP*. Green Tea Press.
13. IEC 61000-4-7: Harmonik ve ara harmonik ölçüm yöntemleri.
14. IEC 61000-3-2: Harmonik akım emisyon sınırları.
15. IEEE Std 1459: Sinüzoidal, sinüzoidal olmayan, dengeli ve dengesiz koşullarda güç büyüklüklerinin tanımları.
16. Kahl, M., Haq, A. U., Kriechbaumer, T., & Jacobsen, H.-A. (2016). WHITED – A Worldwide Household and Industry Transient Energy Data Set. *3rd International Workshop on Non-Intrusive Load Monitoring*.
17. Picon, T. vd. (2016). COOLL: Controlled On/Off Loads Library, a public dataset of high-sampled electrical signals for appliance identification. arXiv:1611.05803.
18. Hendrycks, D., & Gimpel, K. (2017). A baseline for detecting misclassified and out-of-distribution examples in neural networks. *ICLR*. (olasılık eşiği; D-11)
19. Lee, K., Lee, K., Lee, H., & Shin, J. (2018). A simple unified framework for detecting out-of-distribution samples and adversarial attacks. *NeurIPS*. (sınıf başına Gauss + Mahalanobis; D-11)
20. Ledoit, O., & Wolf, M. (2004). A well-conditioned estimator for large-dimensional covariance matrices. *Journal of Multivariate Analysis*, 88(2). (kovaryans büzme; D-11)
21. Fawcett, T. (2006). An introduction to ROC analysis. *Pattern Recognition Letters*, 27(8). (ROC/AUROC; D-11)
22. Page, E. S. (1954). Continuous inspection schemes. *Biometrika*, 41(1/2), 100–115. (CUSUM; D-12)
23. Basseville, M., & Nikiforov, I. V. (1993). *Detection of Abrupt Changes: Theory and Application*. Prentice Hall. (CUSUM, değişim noktası kestirimi; D-12)
24. STMicroelectronics. *STM32G474xB/xC/xE Datasheet* (DS12288), ADC ve OPAMP elektriksel karakteristikleri. (ENOB, PGA; D-13)
25. Kester, W. (ed.) (2005). *The Data Conversion Handbook*. Analog Devices / Newnes. (kuantalama gürültüsü, SINAD ↔ ENOB; D-13)
26. IEC 61869-2: Ölçü transformatörleri – Akım transformatörleri için ek gereksinimler (oran ve faz hatası sınıfları). (akım trafosunun faz öncülüğü; D-14)
27. Koopman, P., & Chakravarty, T. (2004). Cyclic redundancy code (CRC) polynomial selection for embedded networks. *DSN 2004*. (CRC'nin hata yakalama gücü; T-02)
28. Kriechbaumer, T., & Jacobsen, H.-A. (2018). BLOND, a building-level office environment dataset of typical electrical appliances. *Scientific Data*, 5, 180048. (D-15)
