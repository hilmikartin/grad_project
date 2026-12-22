# Proje kayıt defteri

**Ne için:** Projede yapılan her işin tarih sırasıyla tek satırlık kaydı. Raporu yazarken "ne yaptık, hangi sayıyı bulduk, kanıtı hangi dosyada, raporun hangi bölümüne girer?" sorularının cevabı burada.

**Nasıl tutuluyor:**
- Her iş bitince tabloya bir satır eklenir (Claude ekler, sen de ekleyebilirsin).
- Ayrıntı burada değil: deneyler `teori.md`'de (D-xx, T-xx), yapılacaklar `todo.md`'de. Bu defter onlara işaret eder.
- **Olumsuz sonuçlar da yazılır.** Raporda "denedik, işe yaramadı, çünkü…" demek, hiç denememiş görünmekten iyidir.
- "Raporda" sütunu aşağıdaki taslak bölüm kodlarını kullanır.

---

## Rapor bölümleri (taslak)

| Kod | Bölüm | İçerik |
| --- | --- | --- |
| R1 | Giriş | Problem (NILM, akıllı priz), amaç, kapsam: tek priz, tek cihaz |
| R2 | Literatür | Hart 1992, PLAID/WHITED/COOLL/BLOND, V-I ve harmonik öznitelikleri, açık küme |
| R3 | Sistem tasarımı | Blok diyagram, sensörler, filtre, kart, veri yolu, güvenlik |
| R4 | Sinyal işleme | Örnekleme, örtüşme, sıfır geçişi, periyot ortalaması, kart benzetimi, kalibrasyon |
| R5 | Öznitelikler | Harmonikler, THD, PF, crest, açılış, rezistif artık |
| R6 | Sınıflandırma ve değerlendirme | Veri setleri, cihaz bazlı doğrulama, F1 (bütün veri 0.900 ↔ yalnız 230 V 0.843, D-16), aktarım, "tanımadım" |
| R7 | Canlı sistem | Paket formatı, alıcı, olay tespiti, simülatör, canlı hat, demo |
| R8 | Sonuç ve gelecek çalışma | Bulgular, sınırlar, bahar dönemi |

---

## Kayıtlar

| Tarih | Ne yapıldı | Ana sonuç | Kanıt (dosya / şekil) | Kayıt | Raporda |
| --- | --- | --- | --- | --- | --- |
| Kas 2026 | Konu, danışman (Prof. Koray Kayabol), konu bildirim formu | Konu kesinleşti | `resmi/` | — | R1 |
| Kas 2026 | Donanım kararları: STM32G474RE, 12.8 kHz, SCT-013 + ZMPT101B, ×1/×8 kazanç, RC 2.3 kHz | 256 örnek/periyot, 0.1–12 A | `sistem.md` 1–6 | — | R3 |
| Kas 2026 | Literatür taraması | V-I ve harmonik öznitelikleri öne çıktı (Gao 2015) | Claude Doc (literatür) | — | R2 |
| Kas 2026 | Malzeme siparişi | RCBO, NUCLEO-G474RE, ZMPT101B, SCT-013-020, AC1020, ESP32-C3 | `donanim/Akilli_Priz_Alinacak_Malzemeler.pdf` | — | R3 |
| 29 Kas | FFT alıştırması: senkron olmayan pencerede sızıntı | Pencere fonksiyonu yetmiyor → sıfır geçiş senkronizasyonu | `exercises/ex01_*`, `results/ex01_sizinti.png` | D-01 | R4 |
| 29 Kas | Doğrusal ↔ spline interpolasyon | **Olumsuz:** fark yok, hipotez yanlış | `src/preprocess.py` | D-02 | R4 |
| 29 Kas | Sıfır geçiş filtresinin kenar etkisi | Periyot uzunluğu std 0.47 → 0.04 örnek, 5. harmonik hatası giderildi | `src/preprocess.py` | D-03 | R4 |
| 29 Kas | RC filtre benzetiminin doğrulanması | Teorik kazançla %0.1 içinde uyum | `src/preprocess.py` | D-04 | R4 |
| 29 Kas | Örtüşme deneyi: RC 2.3 kHz yeterli mi? | Yeterli, 2. derece filtre eklenmiyor | `results/02_ortusme_*.png` | D-05 | R4 |
| 29 Kas | Filtre benzetimi şebeke frekansına göre ölçeklendi | 60 Hz veri donanımı periyot cinsinden taklit ediyor | `results/01_*` | D-06 | R4 |
| 29 Kas | PLAID → WHITED aktarımı (60 → 50 Hz) | Laptop ~%100 aktarılıyor; asıl sorun kettle ↔ saç kurutma | `results/03_aktarim_f1.png`, `03_aktarim_karisiklik.png` | D-07 | R6 |
| 29 Kas | Açılış öznitelikleri | PLAID içi XGB F1 0.71 → 0.94 | `results/03_*` | D-08 | R5, R6 |
| 29 Kas | COOLL ile 50 Hz doğrulaması, açılış fazı | Hat 840 kaydın hepsinde çalıştı; **olumsuz:** açılış özniteliği COOLL'da kırılgan (%92.5 → %75) | `results/04_*.png` | D-09 | R5, R6 |
| 29 Kas | Filtre devresi ZMPT'ye göre yeniden tasarlandı, `sistem.md` yazıldı | 5 V + bölücü, yalnız akım kanalında diyot | `sistem.md`, `teori.md` 2.7 | — | R3 |
| 2–6 Ara | Alınacaklar listesi v2: veri yolu USART → CP2102 → izolatör | STLINK-V3 Full-Speed izolatörle çalışmıyor | `sistem.md` 2.1, 6 | — | R3 |
| 6 Ara | Klasör düzeni, git reposu, öğrenme haritası, `iz_surme.ipynb` Durak 1–7 | Hat tek kayıtla adım adım izlendi | `Ogrenme_Haritam.pdf`, `iz_surme.ipynb` | — | — |
| 6 Ara | 6 sınıflı tablo ve ölçüm aracı (`train.py`) | 1279 kayıt, 96 cihaz; cihaz bazlı makro F1 **0.900 ± 0.018** (rastgele bölme 0.997) | `results/06_temel_f1.png`, `06_temel_karisiklik.png` | T-01 | R6 |
| 6 Ara | Saç kurutma kademe etiketi; rezistif artık (en küçük kareler) | **Olumsuz:** kademe etiketi etkisiz (0.900 → 0.898); ikili ayrım 0.84 → hiyerarşik çıktı. Yan bulgu: PLAID/WHITED'da ~4° faz hatası | `results/07_*.png` | D-10 | R5, R6 |
| 6 Ara | "Tanımadım" kapısı (Mahalanobis) ve hiyerarşik çıktı | Yabancıların ~%40'ı yakalanıyor (≤ 5 puan kayıpla); "emin ama yanlış isim" %14.6 → %5 | `results/08_esik_egrisi.png`, `08_hiyerarsik.png` | D-11 | R6 |
| 6 Ara | Olay tespiti (CUSUM ve eşik) | Takma anı %99, aynı periyotta; **olumsuz:** CUSUM basit eşikten iyi değil | `results/09_takas.png`, `09_ornekler.png` | D-12 | R7 |
| 6 Ara | Kart benzetimi: 12 bit, ×1/×8 | Kart darboğaz değil (F1 0.886 → 0.894); alt sınır ~50–100 mA | `results/10_seviye.png` | D-13 | R4 |
| 6 Ara | Kalibrasyon yazılımı (sanal kusurlu kartlarda) | P hatası %7.6 → %0.6 (medyan); **olumsuz ilk deneme:** faz düzeltmesi akıma uygulanınca kötüleştirdi, gerilime uygulanıyor | `results/11_hatalar.png`, `11_faz_ornek.png` | D-14 | R4 |
| 6 Ara | İlk şebeke testi kontrol listesi (izolasyon trafosu olmadan) | Adım adım güvenlik prosedürü | `sistem.md` 8.1 | — | R3 |
| 6 Ara | Paket formatı (sürüm 1) ve `receiver.py` | Kayıp ve bozuk paketler doğru yakalanıyor; C tarafı Python ile bayt bayt aynı | `src/protocol.py`, `firmware/smartplug_firmware/Core/Inc/protocol.h` | T-02 | R7 |
| 6 Ara | Plan değişikliği: sunum 28 Aralık; wattmetre alınmayacak | "%3 doğruluk" iddiası kaldırıldı | `todo.md` | — | R8 |
| 7 Ara | Ek veri seti araştırması; BLOND-50 seçildi, indirme scripti ve okuyucu | 50 Hz'de 14 farklı laptop; fariddinar ve k-nut listesi uygun değil (dalga şekli yok) | `scripts/blond_indir.py`, `src/loader.py` | D-15 | R2, R6 |
| 7 Ara | Kartın yerine geçen simülatör | %1 kayıp/bozulmayla 6/6 olay doğru; öznitelikler tablodakiyle aynı. Kural: pencere açılıştan ≥ 10 periyot önce başlamalı | `src/simulator.py` | T-03 | R7 |
| 7 Ara | Proje kayıt defteri başladı | Tarih, sonuç, kanıt ve rapor bölümü tek tabloda | `kayit-defteri.md` | — | — |
| 7 Ara | Canlı hat: paket → olay → öznitelik → "tanımadım" kapılı sınıflandırıcı → ekran | Görülmemiş 12 cihazla 5 tekrar × 60 takma: 300/300 olay bulundu; doğru isim **0.82 ± 0.04**, hiyerarşik dahil **0.94 ± 0.07**, yanlış isim 0.02; gecikme 1.2 s | `src/live.py`, `results/12_canli_degerlendirme.csv` | T-04 | R7 |
| 7 Ara | Veri toplama aracı | Her tekrarda TAK/ÇIKAR, açılış/kapanış ve veri kaybı kontrolü, düzenli dosyalar ve özet tablo; simülatörle sınandı | `src/collect.py`, `kayitlar/kayitlar.csv` | T-05 | R7 (yöntem: veri toplama protokolü) |
| 7 Ara | Kendi kayıtlarımız git'te; GitHub'da private depo (yedek) | Kayıtlar yeniden üretilemez, artık uzakta da duruyor | `.gitignore`, GitHub | — | — |
| 7 Ara | BLOND-50: hiç görülmemiş Alman laptopları ve ofis cihazları | 11 laptopun hepsi RF'de laptop (demo çıktısı %83–96); eğitime eklenince F1 0.900 → 0.905 (gürültü içinde), 50 Hz laptop cihazı 1 → 8. Monitör/PC "laptop" sanılıyor (aynı SMPS fiziği). **Olumsuz ilk deneme:** D-12'nin sabit "kapalı" eşiği BLOND gürültüsünde açılışları kaçırdı (1 → 221) | `scripts/12_blond.py`, `results/12_blond.png` | D-15 | R6 |
| 7 Ara | Kalibrasyon aracı (gerçek karta bağlantı) | Sanal kusurlu kartlarda ofsetler LSB'sine, ×8 kazancı 4 haneye kadar bulunuyor; referans kusursuzsa P hatası %0.00, multimetre ±%0.5 ile %0.1–3.2. Canlı hatta faz düzeltmesi eksikti, eklendi | `src/calibrate.py` | T-06 | R4 |
| 7 Ara | Kontrol paneli ve proje durum sayfası | Eğitim, tek kayıt, canlı demo ve testler tarayıcıdan çalıştırılıyor; durum sayfası zinciri ve sonuçları tek yerde gösteriyor | `panel.py`, claude.ai artifact "Akıllı Priz Durumu" | — | R7 (demo) |
| 7 Ara | Panel kullanım kılavuzu; canlı demo akış grafiği yorumlandı | 4 cihazlık senaryoda 4/4 takma ve 4/4 çıkarma doğru, boşta yanlış alarm yok, isim ~1.2 s sonra; kettle ve saç kurutma aynı akım seviyesinde (~12 A) | `panel-kullanim.md`, `results/13_canli_akis.png` | T-04 | R7 |
| 11 Ara | Karar zamanlaması: akım oturunca karar ver (en fazla 4 s); kararlı blok alt sınırının referansı pencere sonu | Vantilatör kalkış tepesinde (613 W, "ısıtıcı" görünümü) değil çalışma akımında (281 W) sınıflandırılıyor. 600 takmada 0 cevap değişti; gecikme %90'lık dilim 1.2 → 1.3–1.4 s. 12 dk'lık vantilatörde yanlış "ısıtıcı" uyarısı 1 → 0. Isıtıcı uyarıları ölçümü birebir aynı | `src/live.py`, `src/preprocess.py`, `results/20_karsilastirma.csv` | T-10 | R7 |
| 11 Ara | Canlı demo yalnız 230 V cihazlarla (görülmemiş cihazlar WHITED/COOLL'dan, laptoplar BLOND'dan) ve ölçümü | 300/300 olay; doğru isim **0.71 ± 0.14**, "ısıtıcı" dahil **0.78 ± 0.14** (T-04'te 0.82 / 0.94, ama o seçimin %63'ü ABD cihazıydı). Laptop 52/53. Tanımadım %16 (T-04'te %4). İki düzeltme: aynı cevaplı gereksiz DEĞİŞTİ mesajları (17 → 6), 157 W'lık cihaza ısıtıcı uyarısı riski (alt sınır 250 W) | `src/live.py`, `src/simulator.py`, `results/19_canli_230v.csv`, `19_karsilastirma.csv` | T-09 | R7 |
| 11 Ara | PLAID'siz eğitim 230 V'ta daha mı iyi? | Hayır. Yalnız 230 V testte makro F1: hepsiyle 0.842, PLAID'siz 0.724 (laptop çöküyor: 230 V'ta tek laptop var), laptop hariç 0.877 ↔ 0.869 (gürültü içinde). Yalnız PLAID 0.768. Üç veri seti birlikte kalıyor | `scripts/18_plaidsiz.py`, `results/18_plaidsiz.png` | D-17 | R6 |
| 11 Ara | Panel: canlı demoda uyarılar en alta, genel "Uyarılar" bölümü; hazır senaryolar dengelendi | Panel artık yalnızca ısıtıcıları izliyormuş gibi görünmüyor | `panel.py` | T-08 | — |
| 8 Ara | Isıtıcı güvenliği: davranışa dayalı uyarılar (10 dk kesintisiz, 30 dk termostatla açık), aynı cihazın döngülerini birleştiren oturum, sınıflandırıcıdan bağımsız "direnç" kuralı | Simülasyonda (7 senaryo × 3 tohum) uyarı 9/9 zamanında, yanlış uyarı 0/12, döngü sayısı birebir, davranış tahmini 21/21. Direnç kuralı görülmemiş 60 tipten yalnızca 11 ısıtan cihazı işaretliyor (ütü %80), ampul/laptop/vantilatör/süpürgeyi %0 | `src/alerts.py`, `scripts/17_uyari.py`, `results/17_uyari.png` | T-08 | R7, R8 |
| 8 Ara | Canlı hatta hata bulundu ve düzeltildi: iki kademeli açılan ısıtıcıda sınıflandırıcı yalnızca ilk küçük adıma bakıyordu | Dedektörün birleştirmesi artık izleniyor; kararlı blok en yüksek akımın yarısının altında seçilmiyor (T-10'da referans "pencere sonundaki akım" oldu). T-04 ölçümü yeniden koşuldu: 300/300 satır aynı | `src/live.py` (`_follow_merge`), `src/preprocess.py`, `results/17_canli_degerlendirme_yeni.csv` | T-08 | R7 |
| 7 Ara | Gerilim karışıklığı: model cihazı mı, şebekeyi mi öğreniyor? Başka veri seti araması | Yalnız 230 V kayıtlarda makro F1 **0.843** (bütün veride 0.900); saç kurutma 0.95 → 0.83. Şebeke izi şekil özniteliklerinde de var (sınıf içinde 0.90). g = P/V² ve diğer setler makro F1'i değiştirmedi; ana model aynı. BLOND ve TDHA25/HIFDA/FIRED/LILAC kettle ↔ saç kurutma açığını kapatmıyor | `scripts/16_gerilim.py`, `results/16_gerilim.png`, `16_fark.csv` | D-16 | R6, R8 |
| 7 Ara | Güç, enerji ve aylık fatura (canlı hat + panel) | Ölçülen enerji gerçeğinden ±%0.01 sapıyor (kırpılma yoksa). 2 turda 120 V ısıtıcılar ve süpürgeler ×1 aralığını aşıyor: 30 oturumun 8'inde −%0.3…−3.6; 1 turla en büyük −%0.44. Tarife 3.24 TL/kWh (EPDK, Nisan 2026) | `src/energy.py`, `results/13_enerji_dogrulama_2tur.csv`, `_1tur.csv` | T-07 | R7, R4 (sensör aralığı) |
| 21–22 Ara | Firmware v1 (CubeIDE): 160 MHz, TIM6 12.8 kHz, ADC1+ADC2 dual simultaneous, OPAMP3 PGA ×8 (Vbias'a dayalı), DMA çift tampon, paketleme, LPUART1 (ST-LINK VCP) + USART1 (CP2102) | Derleniyor; C paketleri Python ile bayt bayt aynı (normal 1036 B, kalibrasyon 1548 B). Pinler: PA0 V, PA1/PB0 I (×1/×8), PB2 Vbias, PA9/PA10 USART1 | `firmware/smartplug_firmware/`, `firmware/pin_semasi.pdf` | — | R3 (firmware), R4 |
| 22 Ara | Kartta ilk test (şebekesiz, ST-LINK VCP, 1 Mbaud) ve orta nokta testi (10k/10k bölücü → A0, A1, A3, PB2) | LED 1 s/1 s; 30 s'de 1502 paket (50.07/s), indeks adımı hep 256, CRC 0, kayıp 0, overrun 0. ×8 seçimi %100: ×8 çıkışı 2059.5 kod, gerilim kanalı 2060.0 kod → PGA Vbias'a doğru dayanıyor (fark 0.5 LSB). Gürültü (bölücü, kondansatörsüz, jumper): V 3.9 LSB rms, ×8 çıkışı 10.9 LSB rms (girişe göre ~1.4 LSB). Not: terminalde metin seçmek alıcıyı durdurup PC tarafında paket kaybettiriyor | `kayitlar/test_orta_nokta.npz`, `firmware/test-talimati.md` | — | R3, R4 |
| 22 Ara | Mod testi (T-06): 'N' → 'C' → 'N' komutları, orta nokta bağlantısıyla | Kalibrasyon paketleri geliyor (5 s'de 242), dönüşte yeniden normal; mod değişiminde kayıp 0, CRC 0. Üç kanal aynı noktada: I×1 2059.6, I×8 2059.7, V 2060.0 kod (fark < 0.5 LSB → ×1/×8 ofset farkı ihmal edilebilir). Gürültü I×1 4.1, V 4.2 LSB rms (ortak kaynak: kondansatörsüz bölücü), I×8 çıkışı 12.8 LSB rms (girişe göre ~1.6 LSB) | `scripts/19_kart_mod_testi.py` | T-06 | R4 |
| 22 Ara | Demo modu (B planı): kart, kayıtlı cihaz dalgasını kendi DAC'ından üretip jumper'la ADC'sine veriyor; mavi buton takıp çıkarıyor | Benzetimde (gerçek C kodu + kartta ölçülen gürültü) 6 cihaz × 5 tekrar: 30/30 olay; 5 cihaz doğru, Cyclone vantilatör bilerek "tanımadım". Cihazlar eğitim dışı ama gösteri için seçilmiş: başarı oranı olarak kullanılmaz. **Kartta denendi:** 7 takmanın 7'si beklendiği gibi: laptop (2 kez, %85), kettle %74, saç kurutma %70, süpürge %97, vantilatör %90, Cyclone "tanımadım"; ×8 kazancı 7.19; çıkarma mesajı ~3 s geç | `firmware/demo-modu.md`, `scripts/20_demo_karti.py`, `Core/Src/demo.c` | T-11 | R7 |
| 22 Ara | Çıkarma kararının gecikmesi düzeltildi (kart demosunda bulundu); saç kurutmada çelişen "kettle'a benziyor" notu kaldırıldı | Boştaki gürültü oynayınca çıkarma gecikmesi 3.0 → ~0.1 s (benzetim); 60 + 30 takmada 0 cevap değişti. Kartta panelle doğrulandı: 7/7 takma, çıkarma anında, CRC 0, kayıp 0 | `src/events.py` (`fast_off`), `src/alerts.py` | T-12 | R7 |

---

## Rapora girecek şekiller (aday)

| Şekil | Ne gösteriyor | Bölüm |
| --- | --- | --- |
| `sistem.md` blok diyagram (`blok_diyagram.png`) | Kutunun tamamı | R3 |
| `results/01_temsilci_periyot.png` | Ön işlemenin çıktısı: temsilci periyotlar ve V-I | R4 |
| `results/02_ortusme_hata.png` | Örtüşmenin harmoniklere etkisi | R4 |
| `results/10_seviye.png` | Akım seviyesine göre ölçüm hatası, ×1/×8 | R4 |
| `results/11_hatalar.png` | Kalibrasyon öncesi/sonrası hata | R4 |
| `results/04_acilis_tepe_karsilastirma.png` | Açılış tepesinin cihazlara göre dağılımı | R5 |
| `results/06_temel_karisiklik.png` | 6 sınıflı karışıklık matrisi | R6 |
| `results/08_esik_egrisi.png` | "Tanımadım" eşiği: yakalanan yabancı ↔ bilinen doğruluk | R6 |
| `results/09_ornekler.png` | Olay tespiti örnekleri | R7 |
| `results/12_blond.png` | 11 Alman laptopunun tanınması; ofis cihazlarında "tanımadım" | R6 |
| `results/18_plaidsiz.png` | PLAID'li ve PLAID'siz eğitimin 230 V'taki başarısı | R6 |
| `results/17_iki_kademe.png` | Problem çözme örneği: iki kademeli açılışta eski (bekleme akımı) ve yeni (ısıtıcı) kararlı blok seçimi | R7 |
| `results/17_uyari.png` | Açık unutulmuş ütü ve oda ısıtıcısı: termostat döngüleri ve 30. dakikadaki uyarı | R7 |
| `results/16_gerilim.png` | Yalnız 230 V kayıtlarda puan ve şebeke sızıntısı | R6 |
| `results/13_canli_akis.png` | Canlı hattın bir senaryoya tepkisi: olaylar, gerçek cihaz ↔ sistemin cevabı, gecikme | R7 |
| Panel ekran görüntüsü: "Aylık faturaya etkisi" | Cihaz başına aylık kWh ve TL | R7 (demo) |

## Şekil yorumları (rapor metnine taslak)

Her şekil için rapora neredeyse olduğu gibi girebilecek kısa yorum. Sayılar ölçülmüş değerler.

### Problem çözme örneği: iki kademeli açılan ısıtıcı ve sınıflandırıcıdan bağımsız güvenlik katmanı (R7)

Şekil: `results/17_iki_kademe.png` (üretmek için: `python scripts/17b_iki_kademe_sekil.py`). Ayrıntılar: teori.md T-08.

**Taslak metin:**

**Gözlem.** Isıtıcı güvenliği uyarıları simülatörde 7 senaryo ve 3 tohumla sınandığında, uyarı beklenen 9 koşudan biri sessiz kaldı. 40 dakika boyunca termostatla açılıp kapanan bir ısıtıcı için "açık unutuldu" uyarısı hiç gelmedi. Uyarı mantığı doğru çalışıyordu; sorun, o cihazın hiç "ısıtıcı" olarak tanınmamasıydı. Sınıflandırıcı cihazın her açılışına "tanımadım" demişti.

**Teşhis.** Sorun adım adım daraltıldı:
1. **Kayıt sağlam.** Veri setindeki kayıt (PLAID, bir ABD oda ısıtıcısı) tabloda 1134 W, güç faktörü 0.995 görünüyordu. Hata canlı hattın içindeydi.
2. **Hattın baktığı yer yanlış.** Canlı hattın sınıflandırma anında bu cihaz için hesapladığı güç −2 W, güç faktörü −0.26 çıktı: hat cihazın yanlış kısmına bakıyordu.
3. **Cihaz iki aşamada açılıyor.** Sınıflandırma penceresi periyot periyot incelendi. Fişe takılınca önce ~0.07 A'lik bir bekleme akımı (fan ya da gösterge lambası), ~0.8 s sonra ısıtıcı devreye giriyor. Isıtıcının akımı ısındıkça oturmadan yükselmeye devam ediyor (Şekil).
4. **İki modül birbirini izlemiyordu.** Olay dedektörünün kaydı incelendi. Dedektör ikinci adımı tasarım gereği ayrı bir olay saymıyor, ilk olaya birleştiriyor (D-12: "önce fan, sonra ısıtıcı" durumları için). Ama canlı hat bu birleştirmeyi izlemiyordu ve sınıflandırmayı ilk küçük adıma göre zamanlıyordu.
5. **Yalnızca zamanlamayı düzeltmek yetmedi.** Sınıflandırma ertelense bile, ön işleme "akımı %3 içinde sabit kalan en son blok"u ararken ısıtıcının yükselen akımında böyle bir blok bulamadı ve geriye, sabit duran bekleme akımına kadar gitti (Şekil, kırmızı bölge).

**Kök neden.** İki etken birlikte: (i) dedektör ile canlı hat arasında bir arayüz eksikliği (birleştirilen olay sınıflandırıcıya bildirilmiyordu) ve (ii) kararlı blok aramasının, sıfıra yakın bir bekleme akımını "kararlı çalışma" sayabilmesi.

**Çözüm.**
1. **Birleştirme izleniyor.** Canlı hat dedektörün birleştirmesini izliyor. Sınıflandırma henüz yapılmadıysa ikinci adımın oturmasına erteleniyor; yapıldıysa yeniden yapılıp "DEĞİŞTİ" olarak düzeltiliyor.
2. **Kararlı blok için alt sınır.** Canlı hatta kararlı blok, pencerenin sonundaki akımın en az yarısı seviyesinde olmak zorunda (Şekil, yeşil bölge). İlk sürümde referans penceredeki en yüksek akımdı; T-10'da bunun motorlu cihazlarda kalkış tepesi olduğu ve asıl çalışma akımını elediği görülüp değiştirildi. Bu değişiklik yalnızca canlı hatta geçerli; veri seti tablosunun hesabı değiştirilmedi.
3. **Güvenlik katmanı sınıflandırıcıya bağımlı değil.** "Isıtıcı mı?" sorusu artık iki yoldan cevaplanıyor: sınıflandırıcının kararı ya da fizik. Fiziksel kural: güç faktörü ≥ 0.97, harmonik bozulma ≤ %10, güç ≥ 500 W; saf direncin imzası. Bu kural modelin hiç görmediği 60 cihaz tipinden yalnızca 11'ini işaretliyor ve hepsi ısıtan cihaz (ütü, tost makinesi, ocak, su ısıtıcısı…). Ampul, laptop, vantilatör ve süpürgeyi hiç işaretlemiyor.

**Doğrulama.**
- Düzeltmeden sonra uyarılar 9/9 koşuda zamanında geldi, yanlış uyarı 0/12. Aynı cihaz artık ısıtıcı ailesinde tanınıyor: 706 W, "saç kurutma". Bu fanlı bir ısıtıcı, yani fiziksel olarak bir saç kurutmayla aynı yapıda.
- Canlı hattın çekirdeği değiştiği için önceki değerlendirme (T-04, 300 takma) yeniden koşuldu. **300 satırın hepsi birebir aynı.** O ölçümde bu kayıt hiç seçilmemişti; aynı evden yalnızca saç kurutma kayıtları gelmişti. Hatanın daha önce görünmemesinin sebebi bu.
- Bütün kendini sınama testleri (alıcı, simülatör, kalibrasyon, enerji, uyarı kuralları) yeniden geçti.

**Çıkarılan dersler.**
1. Güvenlik amaçlı bir karar, tek bir öğrenen modele bağlı kalmamalı. Fiziğe dayanan bağımsız bir yol, modelin hata yaptığı durumda da çalışır.
2. Hatayı ortaya çıkaran şey, sistemin uçtan uca ve gerçekçi sürelerle (40 dk) sınanmasıydı. Kısa (8 s) senaryolarla yapılan ölçüm bu durumu yakalamamıştı.
3. Modüller arası varsayımlar açık olmalı. Dedektör "birleştiriyorum" diyordu, ama onu kullanan modül bunu bilmiyordu.
4. Çekirdek bir değişiklikten sonra eski ölçümler yeniden koşulup değişmediği gösterilmeli (regresyon testi).

**Jüri sorarsa:** "Sisteminiz hiç yanıldı mı, nasıl buldunuz?" → Bu örnek doğrudan anlatılabilir: belirti, teşhis adımları, iki parçalı kök neden, çözüm ve regresyon testi.

---

### `results/13_canli_akis.png`: canlı hattın bir senaryoya tepkisi (R7)

**Ne gösteriyor:** Simülatör, kartın göndereceği baytların aynısını üreterek prize sırayla laptop, kettle, saç kurutma ve vantilatör takıp çıkarıyor (37 s). Siyah çizgi akımın RMS değeri. Mavi bant ve mavi yazı cihazın gerçekte takılı olduğu süre ve gerçek cihaz. Mavi kesikli çizgi ve siyah yazı (→) canlı hattın "takıldı, bu X" kararı; turuncu kesikli çizgi "çıkarıldı" kararı. Panelin "Canlı demo" sekmesinden, tohum 0, görülmemiş cihazlar işaretli.

**Taslak metin:**
- Dört takmanın ve dört çıkarmanın hepsi tespit edildi. Boş aralıklarda yanlış olay üretilmedi.
- Cihaz adı, takıldıktan yaklaşık 1.2 s sonra veriliyor. Sistem önce akımın oturmasını bekliyor, ardından 10 periyodun ortalamasından öznitelik çıkarıyor. Çıkarma kararı beklemeye gerek olmadığı için anında veriliyor.
- Laptop (~0.7 A) ve vantilatör (~0.4 A) küçük akım çekiyor; bu cihazlar akım büyüklüğünden değil dalga şeklinden ayırt ediliyor.
- Kettle basamaklı açılıyor (~5 A, ardından ~11.5 A) ve yavaşça ~12.4 A'e yükseliyor. Saç kurutma tek adımda açılıyor, kısa bir tepeden (12.5 A) sonra ~12.3 A'de sabitleniyor.
- Laptop ve vantilatör doğru adlandırıldı. İki ısıtıcıya da "rezistif ısıtıcı" cevabı verildi; bu doğru sayılıyor, ama "muhtemelen" kısmı bu örnekte ters: kettle'a "muhtemelen saç kurutma" (%52), saç kurutmaya "muhtemelen kettle" (%61) dendi. Olasılıkların %50'ye yakın olması sistemin burada gerçekten emin olmadığını gösteriyor.
- Kettle ile saç kurutma aynı akım seviyesinde ve ikisi de rezistif ısıtıcı. Sınıflandırıcının en zor ayrımı bu (D-10). Emin olmadığında sistem "rezistif ısıtıcı (muhtemelen …)" cevabını veriyor (D-11).
- Çıkarılınca her cihazın açık kalma süresi, ortalama gücü ve harcadığı enerji yazılıyor: laptop 6.0 s, 44 W, 0.07 Wh; ısıtıcılar ~1400 W, 2.2–2.4 Wh (T-07). Bu kayıtlar ABD'de 120 V'ta alındığı için güçler Türkiye değerleri değil.

**Rapordaki sayılar:** Görülmemiş 12 cihaz, 5 tekrar × 60 takma: olay tespiti 300/300; doğru isim 0.82 ± 0.04; hiyerarşik cevap dahil 0.94 ± 0.07; gecikme 1.2 s (T-04).

**Jüri sorarsa:** "Neden 1.2 s?" Açılış geçici rejimi bitmeden alınan periyotlar cihazın sürekli halini temsil etmez. Bekleme süresi doğruluk için bilinçli bir seçim.

---

## Olumsuz sonuçlar (raporda "denenen ama işe yaramayan" bölümü için)

- D-02: interpolasyon yöntemi farkı yok; hatanın kaynağı başka yerdeydi (D-03).
- D-09: açılış özniteliğinin kettle ↔ saç kurutma ayrımı üçüncü veri setinde tutmadı.
- D-10: saç kurutma kademe etiketi etkisiz; rezistif artık ikili ayrımı yalnızca 0.84'e çıkarabildi.
- D-12: CUSUM basit eşikten iyi değil (olaylar çok büyük).
- D-14: faz düzeltmesini akıma uygulamak öznitelikleri bozdu; doğrusu gerilime uygulamak.
- T-10: T-08'deki alt sınır ("en yüksek akımın yarısı") motorlu cihazlarda asıl çalışma akımını eliyordu; sabit 1.2 s bekleme de motor kalkışı bitmeden karar verdiriyordu. Bir vantilatör ısıtıcı sanılıp yanlış alarm verebiliyordu. Doğruluk ölçümü (cevap oranı) bunu göstermedi; kullanıcının ekran görüntüsü gösterdi.
- T-09: Demo cihazları rastgele seçilince çoğu ABD'den (120 V) geliyordu; demo ve fatura prizimizi yansıtmıyordu. 230 V'a geçince canlı başarı 0.94'ten 0.78'e indi; dürüst sayı bu.
- T-08: Uyarıların ilk sürümü yalnızca sınıflandırıcıya güveniyordu; sınıflandırıcı "tanımadım" deyince açık unutulmuş ütü uyarısı kaçtı. Ders: güvenlik katmanı sınıflandırıcıdan bağımsız bir yol (fizik kuralı) içermeli. Aynı inceleme canlı hatta iki kademeli açılışla ilgili bir hatayı ortaya çıkardı.
- D-16: g = P/V² ile gerilimden bağımsızlaştırma işe yaramadı (cihazlar kendi şebekesine göre tasarlanıyor; benzer olan güç). Şebeke izi öznitelik seçerek silinemiyor.
- T-07: 2 turla sensörün ×1 kanalı 16.5 A tepede kırpıyor; 120 V ısıtıcılarda ve süpürge açılışlarında enerji %3.6'ya kadar eksik ölçüldü. 1 tur seçeneği bunun için var.
- D-15: D-12'nin sabit "kapalı" eşiği (0.03 A) gürültülü veride açılışları kaçırdı; eşik ölçülen tabana göre olmalı. Monitör ve PC'yi laptoptan ayıramıyoruz (aynı fizik).
