# Akıllı Priz – Sinyal İşleme Önerileri

**Son güncelleme:** 29 Kasım 2026

Bu dosya zorunlu işleri değil, projeyi daha sağlam ve daha iyi sunulabilir hâle getirecek önerileri içeriyor. Öneriler etki/maliyet oranına göre sıralandı. Takip edilecek işler `todo.md`'de.

---

## 🟢 Yüksek etki, düşük maliyet (31 Aralık'tan önce yapılmalı)

### 1. 31 Aralık demosunda sınıflandırma PC'de çalışsın
MCU örneklesin, P/Q/RMS'i hesaplasın ve ham veriyi USB'den aktarsın. Öznitelik çıkarımı ve sınıflandırma PC'de Python'da yapılsın.
- **Neden:** Demo yine canlı olur, ama gömülü ML'deki hata riski ortadan kalkar. Modeli MCU'ya taşımak bahar dönemi için iyi bir hedef: "Faz 2: gömülü çıkarım" diye sunulabilir.

### 2. Veri aktarımında yalnızca 2 kanal gönderin
Üç kanalda (akım ×1, akım ×8, gerilim) 16 bitlik örneklerle 12.8 kHz, saniyede yaklaşık 77 kB eder. Veri STM32'nin bir USART'ından CP2102 USB-UART modülüne, oradan USB izolatörüne gidiyor. ST-LINK'in sanal seri portu (VCP) izolatörün arkasında çalışmıyor: STLINK-V3 yalnızca High-Speed, ADuM3160 ise Full-Speed (`sistem.md` Bölüm 6).
- **Öneri:** MCU'da kazanç seçimini yapıp yalnızca seçilen akım kanalını ve gerilimi gönderin (~51 kB/s, en az ~512 kbaud). Pakete bir başlık, hangi akım kanalının seçildiğini gösteren bir bit ve bir sayaç ekleyin ki kayıp paket görülebilsin. UART yetmezse STM32'nin kendi USB'si (PA11/PA12, Full-Speed) bir USB breakout'la dışarı alınıp USB CDC kullanılır. Bu yol da izolatörle çalışır (`sistem.md` Bölüm 6).

### 2b. Örnekleme hızını firmware'de tek bir parametre yapın
PLAID üzerindeki örtüşme deneyinde (teori.md, D-05) mevcut RC filtre ve 12.8 kHz yeterli çıktı. Ama PLAID 15 kHz'in üstünü içermediği için gerçek adaptörlerin anahtarlama gürültüsü test edilemedi.
- **Öneri:** Timer frekansı bir `#define` ile 12.8 kHz ve 51.2 kHz arasında değişebilsin. Prototip gelince laptop adaptörünü iki hızda kaydedip karşılaştırın. Fark çıkarsa donanım değiştirmeden aşırı örnekleme ve sayısal filtreye geçilir.

### 3. Faz kalibrasyonunda kettle'ı referans yükü olarak kullanın
Kettle saf rezistif bir yük, akım ile gerilim aynı fazda olmalı. Ölçtüğünüz faz farkı doğrudan sistemin hatasıdır: CT, ZMPT modülü ve filtrelerden gelir. Bu değeri yazılımda düzeltin.
- **Neden:** Faz hatası PF'yi, Q'yu ve V-I yörüngesinin şeklini bozar, bu üçü de en önemli özniteliklerin. Ek ekipman gerektirmeyen bir kalibrasyon.
- **ZMPT için ayrıca önemli:** Modülün kart üstü op-amp katı ve kendi filtre elemanları akım kanalındaki RC filtreyle birebir eşleşmez. Bu yüzden iki kanal arasında ek faz kayması beklenmeli. Gerekirse farklı frekanslarda (harmonikler için) faz farkını ayrıca ölçün.
- **Kanıt (D-10):** PLAID ve WHITED'ın ölçüm zincirlerinde kettle akımı gerilimden ~4° önde görünüyor (COOLL'da 0°). Bu hata rezistif bir yükte Q1/P'yi −0.07 yapıyor. Ayrıca harmoniklerde basit bir zaman gecikmesi gibi davranmıyor, yani tek bir gecikme düzeltmesi yetmez; harmonik başına faz ölçün. Hedef: kalibrasyondan sonra kettle'ın eşdeğer fazı 0° ± 0.3° (`features.resistive_residual` → `artik_faz`).
- **Sonuç (D-14, 6 Aralık):** Yazılım hazır (`src/calibration.py`) ve 30 sanal kusurlu kartta sınandı: kettle eşdeğer fazı her kartta ±0.004°, P hatası medyan %0.6. İki ek ders: (1) Kettle şebekedeki küçük harmonikler sayesinde 1, 3, 5, 7, 9, 11. harmoniklerde faz verir; çift harmonikler modelle tahmin edilir. (2) Düzeltme **gerilime** uygulanmalı; akıma uygulanırsa akımın harmonik faz öznitelikleri bozulur.

### 3b. ZMPT modülünü 5 V ile besleyin, çıkışı bölücüyle 3.3 V'a indirin
Çoğu ZMPT101B modülünde LM358 op-amp var. LM358'in çıkışı besleme geriliminin ~1.5 V altına kadar çıkabiliyor: 3.3 V ile beslenirse tepeler kırpılır.
- **Öneri:** Modülü 5 V ile besleyin. Çıkışı 10 kΩ / 20 kΩ bölücüyle 2/3'e indirin: 2.5 V merkez 1.67 V'a iner, sinyal 0–3.3 V'a sığar. Bölücünün çıkışındaki 10 nF kondansatör aynı zamanda anti-aliasing filtresi (teori.md Bölüm 2.7). Kazanç potunu modül çıkışı ±0.9 V civarında salınacak şekilde ayarlayın. Kalibrasyondan sonra potu sabitleyin (bir damla yapıştırıcı yeter), yoksa kalibrasyon kayar.
- **Düzeltme:** Bu maddenin ilk sürümünde "modülü 3.3 V ile besleyin" yazıyordu. LM358'in çıkış sınırı yüzünden bu yanlıştı.
- Kartınızdaki op-amp farklıysa (rail-to-rail bir model gibi) bu öneri değişebilir. Önce kartın üzerindeki entegreyi kontrol edin.

### 4. Ölçüm doğruluğunu bir referansla karşılaştırın
Ucuz, priz tipi bir enerji ölçerle aynı cihazın gücünü yan yana ölçün.
- **Neden:** Sunumda "güç ölçümümüz referansa göre %X hata ile çalışıyor" demek, sayının kendisinden daha ikna edici olur.

### 5. Veri setlerine donanımınızı simüle ederek uygulayın
PLAID ve WHITED'a yalnızca RC filtrenin sayısal karşılığını değil, 12 bit kuantalamayı ve ×1/×8 kanal geçişini de uygulayın.
- **Neden:** Model, kendi donanımınızın göreceği sinyale benzeyen veriyle eğitilmiş olur ve kendi verinize geçişte doğruluk daha az düşer.
- **Sonuç (D-13, 6 Aralık):** Yapıldı (`src/hardware.py`: RC → 12.8 kHz → 12 bit, ×1/×8 kanal seçimi, ADC gürültüsü). 1279 kaydın hepsi karttan geçirilip eğitilince makro F1 değişmedi (0.886 → 0.894). Yani karttan geçirmek doğruluğu artırmıyor ama kartın sonucu bozmadığını gösteriyor. Asıl değeri alt sınırı bulmak: ~50–100 mA, gerçek gürültüye bağlı.

### 6. Değerlendirmede cihaz bazlı ayrımdan taviz vermeyin
Aynı fiziksel cihazın kayıtları hem eğitimde hem testte olursa model cihazı değil o tek örneği ezberler. Sonuç yapay olarak %99'a çıkar.
- **Öneri:** GroupKFold ya da leave-one-house-out kullanın. Sunumda bunu açıkça söyleyin. Hoca bu farkı bilir ve takdir eder.
- **Kanıt (D-09):** COOLL'da aynı model rastgele bölmeyle %99.9, cihaz bazlı bölmeyle %59 doğruluk verdi. Sunumda bu iki sayıyı yan yana göstermek güçlü bir slayt olur.

### 7. Saç kurutma makinesinin modlarını ayrı etiketleyin
Düşük kademede genelde diyotla yarım dalga çalışır, bu da çift harmonik ve DC bileşen demek. Yüksek kademe ise neredeyse rezistif.
- **Öneri:** Önce `sac_kurutma_dusuk` ve `sac_kurutma_yuksek` diye ayrı sınıflar olarak eğitin, sonuçta ikisini "saç kurutma" diye birleştirin. Tek sınıf yaparsanız model iki farklı imzayı tek şeymiş gibi öğrenmeye çalışır.
- **Sonuç (D-10, açık veri):** Denendi, fark çıkmadı (makro F1 0.900 → 0.898). Düşük kademe kayıtları zaten %100 doğru tanınıyor; hata yüksek kademe ile kettle arasında. Seçenek kodda duruyor (`train.evaluate(..., fine=True)`). Kendi verimizde saç kurutmanın her kademesini yine ayrı etiketleyin: kayıt sırasında etiketlemek bedava, sonradan ayırmak zor.

---

## 🟡 Orta etki (zaman kalırsa 31 Aralık'tan önce)

### 8. Olay tespitini istatistiksel olarak formüle edin
Basit bir eşik yerine CUSUM ya da GLRT ile değişim noktası tespiti yapın. Tespit gecikmesi ile yanlış alarm oranı arasındaki dengeyi bir ROC eğrisiyle gösterin.
- **Neden:** Kayabol'un istatistiksel sinyal işleme alanına doğrudan oturuyor. Projenin "akademik" kısmı bu olabilir.
- **Sonuç (D-12, 6 Aralık):** Yapıldı ve öneri kısmen tersine döndü. 3253 kayıtta CUSUM ile tek periyot eşiği aynı yakalamayı veriyor (%96; proje sınıflarında %99, olayın ilk periyodunda). Yanlış alarmda basit eşik daha iyi (saatte 50'ye karşı 90). Sebep: takma/çıkarma akımı 10–1000 kat değiştiriyor, CUSUM'un üstün olduğu "gürültüye gömülü küçük kayma" durumu yok. Raporda bu sonuç bir karşılaştırma olarak yine "akademik" kısım: hangi varsayım altında hangi test, ve neden. Takas eğrisi `results/09_takas.png`. CUSUM'un yeri: ölçüm tabanına yakın küçük yükler (< 50 mA), kendi donanım gürültümüz ölçülünce.

### 9. V-I yörüngesi özniteliklerine öncelik verin
Gao vd. (2015) PLAID üzerinde RF ile yalnız P/Q'da %51.6, yalnız harmoniklerde %49.6, V-I görüntüsünde %81.8, hepsi birlikte %86.0 doğruluk raporluyor.
- **Öneri:** V-I'dan türetilen birkaç basit sayıyı (alan, asimetri, tepeden tepeye akım) ilk günden öznitelik setine koyun. Ucuz ve en bilgilendirici grup bu.

### 10. Canlı demo için basit bir arayüz yapın
Ekranda anlık akım dalga şekli, harmonik spektrumu, ölçülen güç, tahmin edilen cihaz ve güven skoru görünsün. Matplotlib animasyonu ya da Streamlit yeterli.
- **Neden:** Jüri sinyal işlemeyi göremez, ama spektrumun cihaz değişince değiştiğini görür. Sunumun en akılda kalan anı bu olur.

### 11. Kendi veri toplama protokolünü önceden yazın
Donanım geldiği gün düşünmek zorunda kalmayın: her cihaz ve mod için kaç kayıt alınacak, kayıt süresi, dosya adlandırma, metadata CSV'si (tarih, cihaz, mod, priz, not).
- **Açılışı mutlaka kaydedin (D-08):** Kayıt, cihaz prize takılmadan ya da açılmadan 1–2 saniye önce başlamalı ve kararlı duruma geldikten sonra en az 2–3 saniye sürmeli. Kettle ile saç kurutma makinesi kararlı durumda neredeyse aynı, onları ayıran bilgi açılışta.
- **Açılış anını çeşitlendirin (D-09):** Aynı cihazı 20 kez açarken hep aynı anda açmayın. Gerçek kullanımda fiş rastgele bir anda takılacak. COOLL'da akkor lambanın anlık tepesi açılış anına göre 3 kat değişti. Elle takıp çıkarmak zaten rastgele bir faz verir; yeter ki her kayıt aynı otomatik zamanlamayla yapılmasın.
- **Neden:** Donanım geç gelirse elinizde bir hafta bile olmayabilir. Hazır protokol zamanı yarıya indirir.

### 12. Kod ve sonuç düzeni
Notebook'ları keşif için, `src/` altındaki modülleri asıl kod için kullanın. Rastgelelik için sabit seed koyun. Her deneyin sonucunu `results/` altına tarihli kaydedin.
- **Neden:** Rapor yazarken "o grafik hangi ayarla çıkmıştı" sorusu yaşanmaz.

---

## 🔵 Bahar dönemi için

### 13. Bilinmeyen cihaz tespiti
Eğitimde olmayan bir cihaz takılınca model yanlış bir sınıf söylemek yerine "tanımadım" demeli. Sınıflandırıcı olasılığına eşik koymak ya da öznitelik uzayında mesafe tabanlı bir yöntem kullanmak mümkün.
- **Kanıt (D-09):** 3 sınıflı model COOLL'daki elektronik lambaları (PF 0.35–0.56) %100 "laptop", akkor lambaları "rezistif" ya da "saç kurutma" diye etiketledi. Demoda jüri listede olmayan bir cihaz takarsa aynısı olur. Sunumdan önce en azından basit bir olasılık eşiği (ör. en yüksek sınıf olasılığı < 0.6 ise "emin değilim") eklemek ucuz bir önlem.
- **Sonuç (D-11, 6 Aralık):** 31 Aralık'tan önce yapıldı. Olasılık ve Mahalanobis mesafesini birleştiren kapı, bilinen doğrulukta ≤ 5 puan kayıpla yabancıların ~%40'ını yakalıyor. Elektronik lamba (D-09'un örneği) bu kez: LED lamba %88, CFL %0–50 (ikincisi laptop sanılıyor). Asıl ders: aynı fiziğe sahip yükler (her SMPS, her fırçalı motor) bu özniteliklerle ayrılamıyor; çıktı "yük tipi · muhtemelen cihaz" olmalı. Kod: `src/openset.py` → `OpenSetClassifier`.

### 14. Sınıflandırıcıyı MCU'ya taşımak
RF ve XGBoost modelleri emlearn, m2cgen ya da STM32Cube.AI ile C koduna çevrilebilir. Öznitelik hesabı zaten CMSIS-DSP ile MCU'da yapılabilir (`arm_rfft_fast_f32`, `arm_rms_f32`).

### 15. CNN ile karşılaştırma
V-I yörüngesini 32×32 görüntüye çevirip küçük bir CNN eğitmek. Hocanın görüntü sınıflandırma uzmanlığıyla örtüşüyor ve raporda "elle çıkarılmış öznitelik ve derin öğrenme" karşılaştırması olarak güçlü durur.

### 16. Gürbüzlük analizi
Gürültü, ±0.2 Hz şebeke frekansı kayması, kuantalama ve faz hatası eklenince doğruluğun nasıl değiştiğini ölçmek. Raporun tartışma bölümü için iyi malzeme.

---

## ⚠️ Güvenlik notu
Şebeke gerilimiyle çalışırken ölçüm devresi ile PC arasına bir **USB izolatörü** koyun. CT ve ZMPT modülü izolasyon sağlıyor, ama prototip aşamasında yapılan bir bağlantı hatası PC'ye ve size zarar verebilir. Ucuz ve vazgeçilmez bir önlem.

ZMPT modüllerinde şebeke tarafının vida klemensleri ve lehim noktaları açıkta olur. Modülü kapalı bir kutuya koyun ve devre enerjiliyken karta dokunmayın.
