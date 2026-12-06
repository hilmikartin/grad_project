# Cevaplar

**Önce tahmin et, sonra çalıştır, en son buraya bak.** Buradaki sayılar alıştırmaların varsayılan ayarlarla ve sorudaki değişiklikle çalıştırılmasından alındı. Rastgele sayı üreteçleri sabit tohumla (`SEED`) çalıştığı için kendi bilgisayarında da aynı ya da çok yakın sayılar çıkmalı.

Her cevapta önce **sonuç** var, sonra **neden**. Nedeni anlamadan sonucu ezberlemek işe yaramaz.

---

## ex01 — FFT ve sızıntı (sorular: `kavrama ve özümseme.md` 3.1)

**`F_REAL = 49.0`:** Hata büyür. 3. harmonik 0.600 yerine 0.445 ölçülüyor (%26 hata, 49.8 Hz'te %3 idi). THD %67 yerine %58.
Şebeke 50 Hz'ten ne kadar uzaklaşırsa pencerenin sonu ile başı o kadar uyumsuz olur.
**Bulmaca:** 49.0 Hz'te 5. harmonik neredeyse kusursuz ölçülüyor (0.3002). Neden? 5 × 49 = 245 Hz. FFT çözünürlüğü 5 Hz olduğu için 245 Hz tam olarak bir kutunun üstüne düşüyor (49. kutu). 3 × 49 = 147 Hz ise iki kutunun arasında. Sızıntı, frekans kutunun **tam üstüne** düşmediğinde oluşuyor. Bunu bir tesadüf olarak not et: gerçek şebekede böyle bir şansa güvenemezsin.

**`F_REAL = 50.0` ve Hann:** Hann penceresi de kusursuz sonuç veriyor (bu sinyalde). Pencere senkron olunca zaten sızıntı yok. Hann'ın genlik ölçeklemesi (0.5 ile bölme) doğru yapıldığı için zarar da vermiyor. Ama gerçek sinyalde Hann komşu frekansları birbirine karıştırır (ana lobu geniştir), o yüzden senkron kesme mümkünse pencereye gerek yok.

**`N_CYCLES = 1`:** Çözünürlük 12 800 / 256 = 50 Hz. h. harmonik h. kutuya düşüyor. Projenin temsilci periyot yaklaşımı tam olarak bu: bir periyot, 256 örnek, k. kutu = k. harmonik.

**3. harmoniğin fazı `np.pi`:** THD değişmez (%67.08), çünkü THD sadece genliklere bakar. Ama dalga şekli değişir: tepe sivri değil basık olur (`ex01_zaman.png`). Bu yüzden `features.py`'de göreli harmonik fazları ayrı öznitelik olarak var: genlikleri aynı ama şekli farklı iki cihazı ayırmak için.

**`amp[0] /= 2` satırını silmek:** Bu sinyalde DC bileşen yok, o yüzden hiçbir şey değişmez. Ama DC'si olan bir sinyalde (örn. yarım dalga akım) DC iki kat büyük ölçülürdü. Bir kodun "hiçbir şey değişmedi" sonucu vermesi, o kodun gereksiz olduğunu göstermez. Yalnızca bu test o durumu sınamıyor olabilir.

---

## ex02 — Örtüşme

**S1.** 7 000 Hz → |7 000 − 12 800| = **5 800 Hz**. RC filtreden sonra genliği 0.312.

**S2.** 12 950 Hz → |12 950 − 12 800| = **150 Hz = 3. harmonik**. Tehlikeli çünkü 12 800 = 256 × 50. Bu yüzden 50 Hz'in her tam katı (her harmonik) Nyquist'in üstündeyse **tam olarak başka bir harmoniğin üstüne** katlanıyor: 259. harmonik → 3. harmonik. Şebekeyle senkron olduğu için 10 periyot ortalaması bunu silemez (ex05'te ara harmoniklerin nasıl silindiğini göreceksin; bu öyle değil). RC filtre onu 0.175'e indiriyor.
Gerçekte bir cihazın 259. harmoniği çok küçüktür. 02 deneyinde PLAID laptoplarında Nyquist üstü güç, temel bileşenden ~33 dB aşağıdaydı. Bu yüzden ölçülen hata çok küçük çıktı.

**S3.** 65 123 Hz → **1 123 Hz**, 22.46. harmonik, yani iki harmoniğin **arasına** düşüyor. Anahtarlama frekansı şebekeye kilitli değil, bu yüzden fazı her periyotta değişiyor ve ortalama onu büyük ölçüde siler. Üstelik 750 Hz'in üstünde, yani öznitelik bandımızın dışında. RC onu zaten 0.035'e indiriyor.

**S4.** RC kapalıyken bütün tonların görünen genliği 1.000. En büyük değişim yüksek frekanslarda: 12 950 Hz için 0.175 → 1.000 (5.7 kat), 65 123 Hz için 0.035 → 1.000 (28 kat). 150 Hz'te değişim 0.998 → 1.000, yani hiç yok denecek kadar az. Filtre işini yapıyor: yararlı bandı geçiriyor, katlanacak olanı kısıyor.

**S5.** 51.2 kHz'te Nyquist 25.6 kHz. 7 000, 12 200 ve 12 950 Hz artık **olduğu yerde** görünüyor, katlanmıyor. 65 123 Hz hâlâ katlanıyor ama 13 923 Hz'e, yani bizim 750 Hz'lik bandımızdan çok uzağa. Sonra sayısal bir filtre bunları temizce atar ve sinyal 12.8 kHz'e indirilir. Aşırı örneklemenin (Seçenek 2) fikri bu: analog filtre zayıf olsa bile katlananlar yararlı banda düşmesin diye örnekleme hızını yükselt.

**S6.** fc = 1 kHz'te katlanan tonlar yaklaşık yarıya iner (12 950 Hz: 0.175 → 0.077). Bedeli: 15. harmonik (750 Hz) %95 yerine **%80** geçer ve faz kayması 18° yerine 37° olur. Yararlı sinyali de kısmaya başlarsın. 2.3 kHz bu iki ihtiyaç arasında bir denge.

---

## ex03 — RC filtre

**S1.** 150 Hz: 1 / √(1 + (150/2300)²) = **0.998** (%99.8). 750 Hz: **0.951** (%95).

**S2.** Hayır, PF etkilenmez. İki kanal da aynı filtreden geçtiğinde temel bileşen ikisinde de aynı miktarda (1.25°) kayar. PF ise akım ile gerilim **arasındaki** farka bakar. Fark değişmediği için PF de değişmez.
Bir derin nokta daha: tablonun sonunda h3'ün göreli fazının filtreden etkilenmediğini görüyorsun (0.00°), h15'inki ise çok az (0.62°). Çünkü düşük frekanslarda RC filtre neredeyse **saf bir zaman gecikmesi** gibi davranıyor: faz frekansla doğru orantılı (yaklaşık −f/fc radyan). Bütün sinyali biraz geciktirmek dalganın şeklini değiştirmez. Şekli değiştiren, yüksek frekanslarda bu orantının bozulması.

**S3.** Temel bileşende faz hatası **0.037°**. Saf rezistif yükte ölçülen PF = 1.000000 (cos 0.037° ≈ 0.9999998). Etki yok denecek kadar küçük. cos φ = 0.8 olan bir motorda bile PF yaklaşık 0.0004 kayar.
Asıl risk RC'deki %3'lük fark değil: ZMPT101B modülünün kendi op-amp katı gerilim kanalına ayrıca bir faz kayması ekleyebilir. Planda kettle kalibrasyonunun olmasının sebebi bu.

**S4.** %30 farkta temel faz hatası 0.37°, PF 0.999979. Yine çok küçük. h15'in göreli fazına eşleşmezliğin katkısı +0.69°, yani bu öznitelik PF'ye göre daha çok etkileniyor. Sebebi: göreli faz yalnızca akım kanalından hesaplanıyor. Eşleşmezlik ona akım filtresinin fc'si değiştiği için dokunuyor ve etkisi yüksek harmoniklerde büyüyor. Sonuç: öznitelikler kanal eşleşmezliğine karşı oldukça dayanıklı.

**S5.** 12.8 kHz'te benzetince 750 Hz'te fark küçük (0.9497 / 0.9507, −0.19°) ama 5 kHz'te büyük (0.198 / 0.418). Sayısal filtreye çevirmekte kullanılan bilineer dönüşüm frekans eksenini büküyor ve örnekleme hızı düştükçe bükülme artıyor.
Filtreyi verinin kendi yüksek hızında uygulamanın asıl sebebi ise fiziksel: gerçek RC filtre ADC'den **önce**, sürekli zamanda çalışıyor. Önce 12.8 kHz'e indirip sonra süzseydin, katlanma çoktan olmuş olurdu. Filtrenin katlanmayı engelleme etkisini benzetemezdin.

---

## ex04 — Sıfır geçişi

**S1.** 12.8 kHz'te bir örnek **78.1 µs**. Saf yöntem (A) ortalama +37.75 µs geç kalıyor, en kötü durumda 77 µs. Bu sistematik bir hata, çünkü A geçişten sonraki ilk pozitif örneği seçiyor: ortalamada yarım örnek geç. 78 µs, 50 Hz'te 1.4°. Kesirli yöntem (B) gürültüsüz sinyalde kusursuz (0.00 µs). Proje yöntemi (C) ortalamada 0, en kötü durumda 4 µs. Kalan 4 µs, bant geçiren filtrenin kaydın uçlarına yakın periyotlardaki küçük kalıntısı.

**S2.** 2 V gürültüde sahte geçiş **çıkmıyor**. Sıfır civarında gerilim bir örnekte yaklaşık 2π·50·325 / 12 800 ≈ **8 V** değişiyor. Komşu bir örneğin işaretini çevirmek için gürültünün bu adımın yarısı kadar, yani ~4 V olması gerekiyor. Ölçtüm: 4 V'ta 2 sahte geçiş, 6 V'ta 12, 8 V'ta 19 çıkıyor. 2 V'ta sahte geçiş olmasa bile B'nin hatası artmaya başlıyor (en kötü 39 µs).

**S3.** 20 V gürültüde A ve B 137 geçiş buluyor, bunların 88'i sahte. Frekansı 140 Hz kestiriyorlar, yani tamamen bozuklar. Proje yöntemi hâlâ doğru sayıda geçiş buluyor (0 sahte). Ortalama hatası −7.5 µs, en kötü durumda 38 µs = **0.7°**. Sebebi: 25–75 Hz bant geçiren filtre gürültünün neredeyse tamamını atıyor.

**S4.** 5. harmonik %5, faz 90° iken A ve B **sistematik olarak** ~120–155 µs (2–3°) erken buluyor. Ham gerilimin sıfır noktası, harmonik yüzünden temel bileşeninkinden farklı yerde. C neredeyse hiç kaymıyor (−0.3 µs), çünkü 250 Hz'lik 5. harmonik 25–75 Hz bandının dışında kalıp filtreleniyor. Gerçek şebekede gerilimde birkaç yüzde 5. harmonik olması olağan, yani bu bir senaryo değil, gerçek bir durum.
**Derin nokta:** Sabit bir kayma projede çok az şeyi bozardı. `features.py`'deki öznitelikler kaymaya bilerek dayanıklı tasarlanmış: göreli harmonik fazı φh − h·φ1 ve cos φ1 (akım-gerilim farkı) zamanın tamamını kaydırınca değişmiyor. Asıl zarar verecek olan **titreme** (her periyotta farklı kayma, ortalamayı bulanıklaştırır) ve **sahte geçişler** (periyotları yanlış böler). Proje yöntemi ikisini de engelliyor.

**S5.** +10 V DC'de ham gerilim yukarı kaydığı için yükselen kenarda sıfırı **erken** kesiyor (B: −98 µs). C etkilenmiyor (−0.01 µs), çünkü bant geçiren filtre 0 Hz'i (DC'yi) atıyor. Gerçek devrede ADC'ye giden sinyal 1.65 V ofsetin üstünde salınıyor; bu yüzden DC'yi doğru çıkarmak önemli.

**S6.** 49.5 Hz'te üçü de doğru: A 49.5005, B 49.5000, C 49.5003. Proje yöntemi 50 Hz varsayımını yalnızca filtrenin bandını (25–75 Hz) ve "iki geçiş arasında en az yarım periyot" kuralını belirlemek için kullanıyor. ±0.5 Hz'lik bir kayma bunların ikisini de etkilemiyor.

---

## ex05 — Periyot ortalaması

**S1.** 49.8 Hz'te SENKRON yolun hatası her N için **0.0000**. SABİT yolun hatası N = 1'de %0.29 iken N = 16'da **%9.1**'e çıkıyor. Yani sabit pencerede pencereyi uzatmak hatayı **büyütüyor**. Bu, sezgiye ters.
Sebep: N × 256 örneklik pencere 50 Hz'e göre N periyot ama 49.8 Hz'te N × 0.996 periyot. Eksik kalan kısım N ile büyüyor ve h. harmonik için h kat daha büyük faz hatası demek. Uzun pencere, uyumsuzluğu biriktiriyor.

**S2.** 50.0 Hz'te iki yol da kusursuz. Ama gerçek şebeke hiçbir zaman tam 50 Hz değil: COOLL'un Fransa ölçümlerinde 49.94–50.05 Hz ölçüldü. Sabit pencere hep biraz yanlış olur. Senkron kesme şebeke nereye kayarsa kaysın onu takip eder.

**S3.** Gürültü 0.05'te hata N = 1'de %0.71, N = 4'te %0.36 (√4 = 2 kat ✓), N = 10'da %0.25 (beklenen √10 ≈ 3.2 kat, ölçülen 2.9), N = 16'da %0.16 (beklenen 4, ölçülen 4.5). √N kuralı tutuyor.

**S4.** 175 Hz ara harmonikte N = 1'de hata %6.7, N = 2'de **%0.30**, N = 3'te %2.2, N = 4'te %0.29. 175 / 49.8 = 3.51, yani bu bileşen bir periyotta 3.51 tur atıyor: tam turlardan sonra her periyotta yaklaşık **yarım tur** (≈180°) ileride oluyor. Ardışık iki periyotta işareti ters, toplayınca birbirini götürüyor. Tek sayıda N'de bir periyot "eşsiz" kalıyor. Hata tam sıfıra inmiyor çünkü kayma tam 180° değil.

**S5.** 160 Hz'te bir periyottaki kayma 0.21 tur ≈ **77°**. Tam bir turu tamamlaması 4–5 periyot sürüyor. Bu yüzden N = 4'te %2.0, N = 10'da %0.72, N = 16'da %1.05 (16 tam tur sayısına denk gelmiyor). Genel kural: ortalama, şebekeyle senkron olmayan bileşenleri siler, ama ne kadar iyi sildiği bileşenin periyot başına ne kadar döndüğüne bağlı. N büyüdükçe kalan genelde küçülür. Şebekeyle senkron olanlar ise (ex02 S2) hiç silinmez.

---

## ex06 — Cihaz dalga şekilleri

Varsayılan tablo:

| cihaz | PF | cos φ1 | THD | crest | h2 | h3 | h5 |
|---|---|---|---|---|---|---|---|
| rezistif | 1.000 | 1.000 | 0.000 | 1.414 | 0 | 0 | 0 |
| yarim_dalga | 0.707 | 1.000 | 0.435 | 2.000 | 0.424 | 0 | 0 |
| smps | 0.455 | 0.995 | 1.909 | 3.892 | 0 | 0.968 | 0.907 |
| motor | 0.819 | 0.819 | 0.030 | 1.371 | 0 | 0.030 | 0 |
| dimmer (90°) | 0.713 | 0.847 | 0.616 | 1.987 | 0.001 | 0.532 | 0.177 |

**S1.** Gerçek veriyle karşılaştır: PLAID laptoplarında medyan PF 0.52, crest 3.56. Bizim basit smps modeli (0.46, 3.89) gerçeğe yakın.

**S2.** yarim_dalga'da **2. harmonik** (temelin %42'si) ortaya çıkıyor, 3. ve 5. ise sıfır. Kural: bir akımın negatif yarısı pozitif yarısının ayna görüntüsüyse (i(t + T/2) = −i(t), "yarım dalga simetrisi"), bütün çift harmonikler sıfır olur. Rezistif, smps, motor ve dimmer bu simetriye sahip, yarım dalga değil. Diyot negatif yarıyı tamamen kesip simetriyi bozuyor.
İlginç ayrıntı: sinüsün sadece pozitif yarısı DC + temel + çift harmoniklerden oluşur, tek harmonikleri (3., 5.) yoktur. Tablo da bunu gösteriyor.

**S3.** smps'te PF 0.455 ama cos φ1 0.995. Faz neredeyse hiç kaymamış; PF'yi düşüren **dalga şeklinin bozukluğu**. PF iki parçanın çarpımı:
PF = cos φ1 × (temel akımın RMS'i / toplam RMS) ≈ cos φ1 × 1 / √(1 + THD²)
= 0.995 × 1 / √(1 + 1.909²) = 0.995 × 0.464 ≈ 0.46 ✓
Akımın büyük kısmı harmoniklerde; harmonikler ortalamada güç taşımadığı için "boşa" dolaşan akım.

**S4.** Dimmer akımı her yarım periyotta geç başlatıyor. Akım "ağırlık merkezi" olarak geriye kayıyor, bu yüzden temel bileşen gerilimin gerisinde kalıyor ve cos φ1 < 1 oluyor. Saf bir direnç sürse bile dışarıdan endüktif bir yük gibi görünüyor.
α = 30°: PF 0.985, cos φ1 0.997, THD 0.14. α = 120°: PF 0.44, cos φ1 0.63, THD 0.98. Tetikleme ne kadar geçse bozulma o kadar büyük.

**S5.** R_SERIES = 1 Ω: crest 4.67, THD 2.16. 3 Ω: 3.89 / 1.91. 10 Ω: 3.18 / 1.50. Kondansatör her periyotta aynı yükü geri almak zorunda (yük aynı güç çekiyor). Direnç küçüldükçe bu yükü daha kısa ve daha yüksek bir darbeyle alıyor. Kısa, sivri darbe = yüksek crest ve çok harmonik. Gerçek adaptörlerde bu yüzden NTC ya da PFC devresi kullanılır.
Serbest deneme (C_UF): Kondansatör küçükse her periyotta çok boşalıyor ve dolum daha uzun sürüyor; büyükse az boşalıyor ve dolum kısa sürüyor. Bu iki etki crest'i ters yönlerde etkilediği için değişim düzgün değil.

**S6.** motor: THD 0.03, crest 1.37 (sinüse yakın). dimmer: THD 0.62, crest 1.99, h3 0.53. Yani cos φ1 tek başına bu ikisini ayıramaz, harmonik öznitelikleri ayırır. Projenin tek bir sayı yerine birçok öznitelik kullanmasının sebebi bu.

---

## ex07 — Açılış

Varsayılan çıktının özeti (CV = std / ortalama):

| cihaz | acilis_tepe aralığı | CV | anlik_tepe aralığı | CV |
|---|---|---|---|---|
| kettle | 1.00 | 0.000 | 1.00 | 0.000 |
| ampul | 3.57–5.38 | 0.127 | 4.93–10.00 | 0.244 |
| motor | 4.65–6.95 | 0.134 | 5.64–8.25 | 0.145 |
| smps | 9.09–25.83 | 0.338 | 5.99–66.87 | 0.490 |

**S1.** Kettle her fazda **1.00**, CV = 0. Direnci sıcaklıkla neredeyse değişmeyen bir telden geçen akım açıldığı anda kararlı değerine ulaşıyor. Açılış fazının önemi yok.

**S2.** smps'te anlik_tepe 0°'de 5.99, 90°'de **66.87**: 11 kat fark. Boş kondansatör bir an için kısa devre gibi davranır. Sıfır geçişinde takarsan gerilim sıfırdan başlayıp yavaşça yükseldiği için kondansatör onunla birlikte, yumuşakça dolar. Tepede takarsan 325 V aniden boş kondansatörün üstüne biner ve akımı sadece 2 Ω'luk hat direnci sınırlar. Gerçek adaptörlerde bu yüzden darbe akımını sınırlayan bir NTC termistör olur.

**S3.** anlik_tepe her cihazda daha duyarlı (ampul 0.24'e karşı 0.13, smps 0.49'a karşı 0.34). Periyot RMS'i, bir periyottaki bütün örneklerin ortalaması gibi davranıyor. Tek bir sivri anı yumuşatıyor. anlik_tepe ise tek bir örneğe, yani tam o andaki şansa bakıyor. COOLL'da da aynısı görüldü: lambada anlik_tepe CV 0.80, acilis_tepe CV 0.30 (D-09). Projede acilis_tepe'nin seçilmesinin bir nedeni bu.

**S4.** DC bileşenin büyüklüğü |sin(θ − φ)|. En büyük değeri θ − φ = 90°'de, yani θ ≈ 40 + 90 = **130°** (ve 310°) civarında. 30°'lik adımlarla ölçtüğümüz en yakın fazlar 150° ve 330°: anlik_tepe 8.25 ile en büyük. En küçük değer θ ≈ φ = 40° civarında (30–60° ve 210–240°: 5.6–5.8). Akımın "olması gereken" değeri o anda zaten sıfır, DC bileşene gerek kalmıyor.

**S5.** K_LAMP = 3'te acilis_tepe 3.6–5.4'ten **1.8–2.4**'e iniyor. Açılış tepesini soğuk ve sıcak direnç arasındaki oran belirliyor. Kettle'ın teli sıcaklıkla çok az değişiyor (≈1.00), saç kurutmanın teli ve küçük motoru ise çok az bir tepe yapıyor (≈1.03, D-08). Yani ayırt etmemiz gereken fark yalnızca %3 civarında. Herhangi bir ölçüm belirsizliği ya da cihazdan cihaza fark bunu kolayca örter. Kettle ile saç kurutmayı ayırmanın zor olmasının sebebi bu.

---

## ex08 — Değerlendirme tuzağı

10 tekrarın ortalaması:

| ayar | rastgele | cihaz bazlı |
|---|---|---|
| varsayılan | 0.998 | 0.760 ± 0.168 (0.45–1.00) |
| IC_STD = 0.02 | 1.000 | 0.708 ± 0.182 |
| N_CIHAZ = 20 | 0.992 | 0.816 ± 0.066 (0.72–0.91) |
| ARA_STD = 0.2 | 1.000 | 0.995 ± 0.014 |

**S1.** Rastgele bölme neredeyse kusursuz (%99.8), cihaz bazlı %76. Rastgele bölmede test kaydının "kardeşleri" (aynı cihazın diğer kayıtları) eğitimde var. Model o cihazı tanıyor, cihaz **tipini** öğrenmesine gerek kalmıyor. Ayrıca cihaz bazlı sonucun 0.45 ile 1.00 arasında oynadığına dikkat et: cihaz sayısı az olunca sonuç hangi cihazların seçildiğine çok bağlı.

**S2.** Rastgele bölme 1.000'e çıkıyor (kayıtlar birbirinin kopyası gibi). Cihaz bazlı değişmiyor (0.71, oynama payının içinde), çünkü onu belirleyen cihazlar arası farklılık (ARA_STD), cihaz içi değil.

**S3.** Ortalama 0.76'dan 0.82'ye çıkıyor. Daha önemlisi oynama 0.17'den **0.07**'ye iniyor: en kötü sonuç 0.45 yerine 0.72. Çok farklı cihaz görmek hem modeli daha iyi genelleştiriyor hem de değerlendirmeyi güvenilir hale getiriyor. Veri toplama dersi: **aynı cihazdan çok kayıt değil, çok farklı cihazdan birkaç kayıt.** Kendi ölçümlerini planlarken arkadaşlarından farklı marka saç kurutma ve kettle'ları ödünç almak, aynı kettle'ı 100 kez ölçmekten daha değerli.

**S4.** İkisi de ≈1.0 oluyor. Aynı tipteki cihazlar birbirine çok benziyorsa bir cihazı ezberlemek, tipi öğrenmekle aynı şey. İki test arasındaki fark, tam olarak "cihazlar ne kadar farklı" sorusunun ölçüsü.

**S5.** COOLL'a benzeyen ayar: **IC_STD küçük ve ARA_STD büyük**. COOLL'da her cihaz kontrollü ortamda 20 kez ölçülmüş, kayıtlar neredeyse aynı. 12 tipin çoğu (matkap, testere, taşlama, zımpara) benzer üniversal motorlu el aletleri, yani tipler arası fark küçük, aynı tipteki cihazlar arası fark ise büyük.

---

## ex09 — Kaç harmonik yeterli?

Sonuç (makro F1):

| N | PLAID, sadece harmonik | WHITED, sadece harmonik | PLAID, harm.+temel | WHITED, harm.+temel |
|---|---|---|---|---|
| 3 | 0.685 | **0.730** | **0.773** | 0.691 |
| 5 | 0.636 | **0.743** | 0.694 | 0.656 |
| 7 | 0.643 | 0.626 | 0.628 | 0.717 |
| 9 | 0.653 | 0.444 | 0.632 | 0.626 |
| 11 | 0.663 | 0.525 | 0.630 | 0.632 |
| 13 | 0.625 | 0.515 | 0.625 | 0.562 |
| 15 | 0.653 | 0.458 | 0.623 | 0.578 |

**S1.** N = 3'te başarı zaten en iyiler arasında. Laptop'un F1'i her N'de **1.00**: 3. harmonik (laptopta temelin %93'ü, ötekilerde %1–2) tek başına laptopu ayırmaya yetiyor.

**S2.** Başarı artmıyor; aksine N büyüdükçe **düşme eğiliminde**, özellikle WHITED'da (0.74 → 0.46). Bu, beklemediğin bir sonuç olabilir ve projenin gerçek bir bulgusu.

**S3.** Rezistif ile saç kurutmayı ayırmak harmoniklerle zor: F1 0.2–0.64 arasında ve N büyüdükçe kötüleşiyor (saç kurutma 0.45 → 0.20). Bu iki cihazın 5. harmoniğin üstündeki oranları ~0.002, yani pratikte gürültü. Model bu gürültüde eğitim cihazlarına özgü tesadüfi desenler buluyor ve yeni cihazda yanılıyor. Bu, `kavrama ve özümseme.md` Bölüm 5'teki "az veriyle çok öznitelik riskli" gerekçesinin canlı örneği (ex08'deki aşırı uyumun gerçek veride karşılığı).

**S4.** Dürüst bir rapor cümlesi şöyle olabilir: "Üç hedef sınıf için ilk 5–7 harmonik yeterli; daha fazlası bilgi eklemiyor, cihaz bazlı değerlendirmede başarıyı düşürüyor. 15 harmonik, ileride eklenebilecek sınıflar (motorlu cihazlar, dimmer'lar) için yüksek harmoniklerde bilgi taşıyabileceğinden öznitelik çıkarımında tutuldu; sınıflandırıcıya verilen küme ayrıca seçildi."

**Dikkat (aşırı yorumlama):** WHITED'da yalnızca 18 cihaz var. ex08'de gördüğün gibi az cihazla sonuç ±0.17 oynayabiliyor. Bu yüzden tek tek sayılara değil **eğilime** bak: iki senaryoda da N büyüdükçe iyileşme yok. Bu bulguyu `teori.md`'ye D-10 olarak yazmadan önce birkaç farklı `SEED` ile tekrarlayıp eğilimin tutup tutmadığını kendin kontrol et. Bu, bir bulguyu sağlamlaştırmanın standart yolu.
