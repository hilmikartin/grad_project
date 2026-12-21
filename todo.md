# Akıllı Priz – Sinyal İşleme TODO

**Son güncelleme:** 6 Aralık 2026
**Hedef:** 31 Aralık 2026 dönem sonu sunumu. Cihazı takınca tanıyan, çalışan bir prototip demosu.
**Kapsam:** Prizde tek seferde tek cihaz var. Hedef cihazlar kettle, saç kurutma makinesi ve laptop adaptörü.

> Kullanım: Her görevi bitirince `[ ]` işaretini `[x]` yap. Haftanın sonunda "Durum notu" satırını güncelle.
> Kodlar Claude ile birlikte, adım adım öğrenerek yazılacak.

---

## 0. Güncel plan (5 Aralık): her açık iş bir teori ünitesi

> **Sezgi:** Proje öneriden epey ayrıldı ve öyle ya da böyle bitecek. Asıl soru, bitene kadar bana ne kattığı. Bu yüzden kalan işler, notun yanında **öğrettikleri teoriye** göre de sıralandı. Bir kavram, onu kullanarak yeni bir özellik yazınca kalıcı oluyor. Her iş bitince sonucu (olumsuz da olsa) `teori.md`'ye D-xx olarak yazılıyor: soru → yöntem → sonuç → karar. Not tarafındaki öncelikler `eylem-plani.md` Bölüm 0'da.

**Bitti sayılması için:** Sonuç `teori.md`'de ve jüri sorduğunda arkasındaki teoriyi bir formül ve bir sayıyla anlatabiliyorum.

**Her işin öğrenme paketi** (bir iş, bunlar da tamamlanmadan bitmiş sayılmaz; 6 Aralık'ta A için geriye dönük yapıldı):
1. `teori.md`: D-xx (deney) ya da T-xx (araç) kaydı, en az bir **Sezgi** kutusuyla.
2. `kodlar nasıl çalışıyor.md`: yeni dosyanın ya da fonksiyonun içi adım adım.
3. `kod haritası.md`: dosya kartı, `import` haritası, önbellek ve "şunu değiştirirsem" satırı.
4. `kavrama ve özümseme.md`: 3–5 boz-gör denemesi ve **ölçülmüş Kontrol cevapları** (çalıştırmadan tahminini karşılaştırabilmen için), Bölüm 10'a jüri sorusu.
5. `kayit-defteri.md`: tarih, ne yapıldı, ana sonuç, kanıt dosyası, raporun hangi bölümüne girdiği (tek satır).
6. Git kaydı ve proje kopyalarının eşitlenmesi.

### 0.1 Taban: hattı tanı (5–8 Aralık, 2 oturum)
- [x] `iz_surme.ipynb` Durak 1–6 (6 Aralık, Projedeki ayrı bir sohbette): tek bir laptop ve bir ısıtıcı kaydı boru hattında adım adım. Her duraktaki ❓ soruyu teori.md'ye bakmadan cevapla, sonra karşılaştır. Alıştırmaları (ex02–ex06) yalnızca takılınan durakta aç.
- [x] Durak 7 (boz-gör, 6 Aralık): tahminler yazıldı, hücreler çalıştırılmadan Kontrol ile karşılaştırıldı. Çıkan dersler:
  - A: Ortalama, rastgele oynamayı √N kat azaltır (10 periyot → ~3.2 kat). Tekrarlanabilirliği artırır, sistematik hatayı düzeltmez. Laptopta ortalamanın crest'i (3.64) tek periyotların hepsinden küçük: prototipte de aynı 10 periyot ortalaması kullanılmalı.
  - B: "Bariz" tahmini tutmadı. PLAID'de Nyquist üstü enerji olmadığı için değişim çok küçük (laptop THD +0.011). Filtre bir sigorta; gerçek risk kendi laptop kaydımızda ölçülecek (D-05).
  - C: Doğru. Periyot sınırlarının titremesi ~80 kat artıyor (std 0.041 → 3.165 örnek). Akımı sıfıra yakın cihazlarda geçiş hiç bulunamaz.
- **Öğrenme haritası: `Ogrenme_Haritam.pdf`** (6 Aralık). Her oturumun başında buna bak: neredeyim, bu durağın tek sorusu ne? Kod haritası ve diğer belgeler yalnızca sözlük olarak.

### 0.2 Geliştirme işleri ve öğrettikleri

| # | İş | Projeye katkısı | Öğrenilecek teori | Kaynak | Dönem |
| --- | --- | --- | --- | --- | --- |
| A | `train.py`: cihaz bazlı bölme, 10 seed, ortalama ± std; 3 → 6 sınıf (vantilatör, akkor ampul, süpürge) | Bütün sonuçların ölçüm aracı; konu formundaki 5–8 cihaz | Kestiricinin varyansı, grup bazlı çapraz doğrulama, makro F1, sınıf dengesizliği | teori 10.3, ex08, eylem-planı 2.2, 4.1 | 8–13 Ara |
| I | Saç kurutma düşük/yüksek kademe ayrı etiket (h2/h1 > 0.3) | Ucuz doğruluk artışı | Yarım dalga simetrisi, çift harmonikler | teori 4.2, 4.4 | 8–13 Ara |
| B | **D-10 rezistif artık** (kettle ↔ saç kurutma) | En zayıf nokta; olumlu çıkarsa özgün katkı | **En küçük kareler** (ĝ = Σvi / Σv² bir izdüşüm), artık analizi, faz hatasının artığa girişi | Kay Vol. I Böl. 8, eylem-planı 3.2 | 8–13 Ara |
| C | 12 bit kuantalama + ×1/×8 geçiş benzetimi; ölçülebilir en küçük akım | Risk R1'e (telefon şarjı) sayısal cevap; model kendi donanımının sinyaliyle eğitilir | **Kuantalama gürültüsü** (q²/12, SNR ≈ 6.02N + 1.76 dB), ortalamanın SNR kazancı | recommendations 5, eylem-planı 4.5 | 8–13 Ara |
| D | V-I öznitelikleri: alan, asimetri, orta bölüm eğimi | Literatürde en bilgilendirici grup (Gao 2015: tek başına %81.8) | Yörünge geometrisi, alanın sin φ ile ilişkisi | teori 9, Lam 2007, Hassan 2014 | 14–20 Ara |
| E | **D-11 "tanımadım"** (open-set) | Demoda yanlış isim söylememek | **Mahalanobis uzaklığı**, Gauss sınıf modeli, eşik seçimi, ROC | Kay Vol. II (sezim), eylem-planı 4.2 | 14–20 Ara |
| F | `events.py` (CUSUM) + açılış için kenar atmayan bölütleme | Canlı demonun önkoşulu; Kayabol'un alanı | **CUSUM / GLRT** değişim noktası tespiti, gecikme ↔ yanlış alarm | recommendations 8, Bölüm 3 D-08 görevi | 14–20 Ara |
| H | Kalibrasyon yazılımı (ofset, kazanç, ×1/×8, harmonik başına faz) sentetik veriyle | Donanım gelince haftayı kurtarır; wattmetrede ≤ %3'ün dayanağı | H(f) ile genlik/faz düzeltmesi, kanal eşleşmezliği | teori 2.3, 2.7, recommendations 3 | 14–20 Ara |
| G | Laptopta kararlı blok (93/172): sınıfa göre eşik ya da başka ölçüt | Ön işlemenin zayıf noktası | Gürbüz istatistik, değişkenlik katsayısı | teori 7.1 | zaman kalırsa / bahar |

**A'nın ilerleyişi:**
- [x] Adım 1 (6 Aralık): 6 sınıflı öznitelik tablosu (`scripts/05_veri_tablosu.py`, teori.md 10.6). 1279 kayıt, 96 farklı ev/cihaz. 50 Hz'de yalnızca 1 laptop var.
- [x] Adım 2 (6 Aralık): `src/train.py` ve temel çizgi (teori.md T-01). Cihaz bazlı makro F1: RF/hepsi **0.900 ± 0.018** (rastgele bölme 0.997). En zayıf sınıf rezistif (F1 0.69): kettle'ların %36'sı saç kurutma sanılıyor. Bundan sonra bir iyileşme ≥ ~0.015 ise gerçek sayılır.

**Durak 5 (I ve B) tamam, 6 Aralık** (teori.md D-10):
- [x] I: saç kurutma düşük kademe ayrı etiket. **Fark yok** (0.900 → 0.898): düşük kademe zaten %100 doğru. Seçenek kodda (`fine=True`), varsayılan değil.
- [x] B: rezistif artık. İkili (kettle ↔ saç kurutma) en iyi 0.839 ± 0.031 → **hiyerarşik çıktı** bandı. Motor izi ölçüm tabanının altında; artık varsayılan sete eklenmedi.
- Yan bulgu: PLAID ve WHITED'da ~4° ölçüm faz hatası (COOLL 0°). H'ye girdi.

**D-10'dan çıkan görevler:**
- [x] H'ye ekle: kettle ile **harmonik başına** faz kalibrasyonu; hedef kettle `artik_faz` = 0° ± 0.3°. → D-14: sanal kartlarda ±0.004°.
- [ ] Fikir (sınanmadı): açık veride veri seti başına faz düzeltmesi (PLAID ve WHITED'a +4°). Öznitelikleri kalibre edilmiş donanıma benzetir, veri seti izini siler. T-01'e karşı ölç.
- [x] Hiyerarşik çıktı: "rezistif ısıtıcı → muhtemelen kettle %x". E ile birlikte yazıldı (D-11, `heater_p` = 0.67).

**Durak 6 (E) tamam, 6 Aralık** (teori.md D-11):
- [x] E: "tanımadım" kapısı. 60 tiplik yabancılar havuzunda, bilinen doğrulukta ≤ 5 puan kayıpla birleşik skor yabancıların **~%40'ını** yakalıyor (demo paketi, eşiğini kendisi seçince %35). Yakalanamayanlar fiziksel ikizler: monitör/modem → laptop, el aletleri → süpürge, ütü/ocak → rezistif. **Öznitelikler yük fiziğini tanımlıyor, cihaz kimliğini değil.**
- [x] Hiyerarşik çıktı: "emin ama yanlış isim" %14.6 → %5.
- [x] Demo paketi: `src/openset.py` → `OpenSetClassifier`.

**D-11'den çıkan görevler:**
- [ ] Demo çıktısını "yük tipi · muhtemelen cihaz (%p)" biçiminde tasarla (canlı demo arayüzüyle birlikte).
- [ ] Fikir (sınanmadı): VEYA kapısı. Mesafe ya da olasılık **kendi** eşiğini aşarsa "tanımadım". Mahalanobis'in tek başına yakaladığı tipleri (ağ anahtarı, projeksiyon, meyve sıkacağı) birleşik skor kaçırıyor.
- [ ] Açık soru: büzmesiz (EmpiricalCovariance) kapının 10 seed'de çalışma noktası nasıl? Tek katta AUROC'u daha yüksek çıktı (0.83 > 0.78), ama bilinenlerin mesafesi de 10 kat büyüdü (kavrama 3.7, Kontrol 3).
- [ ] Kendi verimizle eşiği yeniden seç (donanım haftası sonrası).

**Durak 7 (F) tamam, 6 Aralık** (teori.md D-12):
- [x] `src/events.py`: olay tespiti (CUSUM ve tek periyot eşiği, ortak karar mantığı: oturma, sıçrama, birleştirme). 3253 kayıtta, proje sınıflarında takma anını %99 yakalıyor, aynı periyotta. Oturma medyan 0.18 s, %90'ı 0.74 s.
- [x] CUSUM basit eşikten iyi çıkmadı: olaylar çok büyük (10–1000 kat). Demo: `ThresholdDetector(h=0.8)`.
- [x] Açılış için kenar atmayan bölütleme: olay anı ile oturma anı arası (D-08 görevinin canlı hat karşılığı).

**D-12'den çıkan görevler:**
- [x] Canlı hat (uçtan uca), T-04: görülmemiş cihazlarda 300/300 olay, doğru isim 0.82 ± 0.04, hiyerarşik dahil 0.94 ± 0.07, gecikme 1.2 s.
- [ ] Canlı hat için ekran (demo arayüzü): "yük tipi · muhtemelen cihaz (%p)", anlık W, son olaylar.
- [ ] Kart gelince: `python -m src.live port --port COMx` ve aynı değerlendirmeyi kendi kayıtlarımızla tekrarla.
- [ ] Kendi uzun kaydımızla (≥ 1 saat; laptop, buzdolabı) saatte yanlış alarmı doğrula. Açık veri kayıtları 2–6 s.
- [ ] İş C ile birlikte: < 50 mA bandında, ölçülmüş donanım gürültüsüyle CUSUM ↔ eşik yeniden.

**Durak 8 (donanıma hazırlık) başladı, 6 Aralık:**
- [x] C: kart benzetimi (`src/hardware.py`, teori.md D-13). Açık veri karttan geçince F1 aynı (0.886 → 0.894). Varsayılan gürültüyle ≥ 100 mA kayıpsız, 20 mA'de −3 puan; gerçek gürültü 2–5 LSB ise sınır ~100 mA.
- [x] H: kalibrasyon yazılımı (`src/calibration.py`, teori.md D-14). 30 sanal kusurlu kartta P hatası %7.6 → %0.6 (medyan), %95'i %1.6; kettle eşdeğer fazı her kartta ±0.004° (hedef ±0.3°). Düzeltme gerilime uygulanıyor.

**D-14'ten çıkan görevler:**
- [ ] Firmware: kalibrasyon modu. USART RX'te `'C'` gelince TYPE_CAL (×1, ×8, V), `'N'` gelince TYPE_NORMAL (`firmware/smartplug_firmware/Core/Inc/protocol.h`: `PKT_CMD_CAL`, `PKT_CMD_NORMAL`). PC tarafı hazır: `python -m src.calibrate --port COMx` (T-06); firmware desteklemese de yedek yolla çalışır.
- [x] Kalibrasyon değerlerinin PC'de dosyada saklanması: `kalibrasyon/kal_<tarih>.json`; `live` ve `collect` `--kalibrasyon` ile okur.
- [ ] Kalibrasyon için: multimetrenin AC gerilim doğruluğunu kılavuzundan oku (güç doğruluğumuz bununla sınırlı, T-06); kettle'ın direncini fişi çekiliyken ölç.
- [ ] Wattmetrenin (GeSi PM-145) doğruluğunu kılavuzundan oku; D-14'te ±%1 varsayıldı.
- [ ] Kart gelince bölüm laboratuvarında sinyal jeneratörüyle birkaç frekansta (50, 250, 750 Hz) kanallar arası fazı doğrudan ölç; a/h + b + c·h modelini sına.
- [ ] D: V-I öznitelikleri.

**BLOND-50 (7 Aralık): 50 Hz'de tek laptop sorununa çözüm**
- [x] Veri seti seçildi: BLOND-50 (Almanya, 230 V / 50 Hz, ofis; soket başına 6.4 kHz dalga şekli). fariddinar/nilm-dataset ve k-nut listesi uygun değil (dalga şekli yok ya da yalnızca bütün evin toplamı).
- [x] `scripts/blond_indir.py` (yalnızca gereken ünite ve saatler) ve `loader.iter_blond` (sürekli kayıttan açılışları D-12 olay tespitiyle keser). Taban gürültüsü ~0.04 A.
- [x] `plan1`, `plan2`, `plan3` indirildi (441 dosya, 14 GB).
- [x] D-15: 11 hiç görülmemiş Alman laptopunun hepsi RF tarafından laptop olarak tanındı; eğitime eklenince F1 0.900 → 0.905 (gürültü içinde), 50 Hz'deki laptop cihazı 1 → 8. Monitör ve PC çoğunlukla "laptop" sanılıyor (aynı SMPS fiziği). O gün kettle ve vantilatör kullanılmamış.
- [ ] Demo ekranında laptop sınıfını "laptop (adaptörlü cihaz)" olarak yaz (D-15).

**Gerilim karışıklığı (D-16, 7 Aralık)**
- [x] Yalnız 230 V kayıtlarda makro F1 0.843 (bütün veride 0.900). Raporda iki sayı birlikte verilecek.
- [x] Şebekenin izi şekil özniteliklerinde de var (sınıf içinde 0.90); g = P/V² işe yaramadı. Ana model değişmedi.
- [ ] Kayıt günleri için **farklı** kettle ve saç kurutmalar topla (her biri ayrı cihaz sayılır; hedef 4–5'er). Demoda kullanılacak ikisi kesin.
- [ ] Kendi kayıtlarımız gelince `yalniz_p` setini (mutlaklardan yalnız p) yeniden sına: kettle F1 230 V'ta +0.035 ± 0.029 (9/10 seed) iyileşme adayıydı.
- [ ] İsteğe bağlı: TDHA25 (220 V / 50 Hz, 1 kettle, 1 saç kurutma, 1 vantilatör) dış sınav olarak.
- [ ] Kendi kartımızda: sıfır yük kaydından sonra olay dedektörünün "kapalı" seviyesini ölçülen gürültüye göre ayarla (D-15 dersi: 0.03 A sabit eşik BLOND'da açılışları kaçırdı).

**D-13'ten çıkan görevler:**
- [ ] Kart gelince ilk ölçüm: sıfır yükte 10 s kayıt, ×1 ve ×8'de gürültü (LSB rms). D-13 tablosunun hangi sütununda olduğumuzu bu söyler.
- [ ] STM32G474 veri sayfasından ADC ENOB'unu ve OPAMP PGA kazanç hatasını doğrula (benzetimde 10.8 bit ve hatasız ×8 varsayıldı).

Sıra: A önce, çünkü B, C, D, E'nin sonucunu ölçen araç o. 21–27 Aralık donanım haftası (Hafta 4): teori ilk kez gerçek veriyle sınanıyor.

Aşağıdaki haftalık liste (Bölüm 3) ayrıntı ve geçmiş için duruyor. Çakışırsa bu bölüm geçerli.

---

## 1. Elimizde olanlar

### Donanım kararları (kesinleşti)
| Konu | Karar |
| --- | --- |
| Ana kart | STM32G474RE |
| Örnekleme | 12.8 kHz, 50 Hz'de periyot başına 256 örnek |
| Akım sensörü | Akım trafosu (AC1020 / SCT-013) |
| Gerilim sensörü | ZMPT101B tabanlı gerilim modülü (izolasyonlu küçük gerilim trafosu ve kart üstü op-amp) |
| Akım aralığı | 0.1–12 A rms, OPAMP ile çift kazanç (×1 ve ×8) |
| Kanal senkronu | Çift ADC ile eşzamanlı örnekleme |
| Anti-aliasing | Her iki kanalda eşleşmiş RC filtre, kesim yaklaşık 2.3 kHz. ZMPT modülünün kendi op-amp katı var, iki kanalın eşleşmesi ölçülerek doğrulanacak. |
| Kullanılmayacak | STM32F303K8 |

### Yöntem kararları
- Ana sınıflandırıcılar Random Forest ve XGBoost, karşılaştırmalı olarak.
- Öznitelikleri elle çıkaracağız: güç büyüklükleri, harmonikler, V-I yörüngesi.
- Güç ve enerji hesabı MCU'da yapılacak. Fatura/maliyet hesabı arayüzde, elektrik birim fiyatı düzenlenebilir olacak.
- Açık veri setlerine eğitimden önce donanımdaki RC filtrenin sayısal karşılığı uygulanacak.
- Değerlendirmede ev veya cihaz bazlı ayrım kullanılacak (LOHO / GroupKFold). Rastgele bölme kullanılmayacak.

### Kaynaklar ve dokümanlar
- [x] Sinyal İşleme Yol Haritası (Claude Doc, 8 aşamalı)
- [x] Literatür taraması dokümanı (Claude Doc): V-I özellikleri, harmonikler, Gao vd. 2015 karşılaştırması
- [x] Görüşme hazırlığı PDF'i ve blok diyagramlar
- Veri setleri: **PLAID**, **WHITED**, **COOLL**
- Araçlar: Python, NumPy, SciPy, Matplotlib, scikit-learn, XGBoost. MCU tarafında CMSIS-DSP.
- [ ] **Temel makaleleri kendin aç (toplam 15–20 dk):** her birinin yalnız özet, giriş ve sonuç kısmı. Rapordaki kaynakları kendin okumuş olman için (`kavrama ve özümseme.md` Bölüm 7).
  - [ ] Hart (1992): NILM kavramı, P-Q düzleminde yük ayrımı. PDF: `kaynaklar/Nonintrusive_appliance_load_monitoring.pdf`
  - [ ] Gao vd. (2014) PLAID ve Gao vd. (2015) / Medico vd. (2020): PLAID veri seti, V-I yörüngesi ve harmonik öznitelikleri
  - [ ] Kahl vd. (2016): WHITED (50 Hz)
  - [ ] Picon vd. (2016): COOLL

---

## 2. Yapılanlar
- [x] Proje konusu ve danışman kesinleşti (Prof. Koray Kayabol)
- [x] Konu bildirim formu teslim edildi
- [x] Örnekleme hızı, sensörler, filtre ve kazanç yapısı belirlendi
- [x] Sınıflandırma yaklaşımı belirlendi (RF ve XGBoost)
- [x] Literatür taraması dokümanı hazırlandı
- [x] Malzeme siparişi verildi (Kasım'ın son haftası)
- [x] Think DSP ilk 3 bölüm okundu (pratik yapılmadı, FFT alıştırması Hafta 1'de birlikte yazılacak)

---

## 3. Yapılacaklar

### ⛔ Blokleyici (sinyal işleme dışı ama planı belirliyor)
- [x] Malzeme siparişi verildi (Kasım'ın son haftası): RCBO (A9D32616), NUCLEO-G474RE, ZMPT101B, SCT-013-020 (0–1 V çıkışlı), AC1020, ESP32-C3-MINI-1-N4
- [ ] Kettle ve saç kurutma makinesinin etiket güçlerine bak: ≤ 2.2 kW ise SCT-013'e 2 tur, değilse 1 tur (`sistem.md` 4.1). Enerji ölçümü de buna bağlı: 2 turda kırpılırsa güç %3.6'ya kadar eksik (T-07)
- [ ] Ek parçaları sipariş et: `donanim/Akilli_Priz_Alinacak_Malzemeler.pdf` (bitirme klasörü). v1'den farklar: CP2102 USB-UART (1 yedekli), 1N5819 (BAT85 tükendi), 8'li sigorta kutusu, tahta proje kutusu (DT2020 yerine), rakor, yüksük, distans (`sistem.md` 2.1)
- [ ] Firmware ilk testi: USART → CP2102 → USB izolatörü üzerinden 2 kanalı 1 Mbaud'da kayıpsız aktarabiliyor muyuz? (`sistem.md` Bölüm 6). Fiş prizden çekiliyken geliştirme için ST-LINK VCP de kullanılabilir.
- [ ] İlk açılışta NUCLEO'yu JP5 = E5V ile izolatör + CP2102 üzerinden besle, E5V gerilimini ölç (`sistem.md` Bölüm 6, Besleme)
- [ ] **Siparişler geldi mi?** Ekipten öğren. Gelmediyse tahmini teslim tarihini yaz: `____`
- [x] Prototipin minimum firmware'ini Ahmet yazacak. Kapsamı: 12.8 kHz ADC örnekleme ve USB ile PC'ye aktarım.

### Hafta 1 · 30 Kasım – 6 Aralık · Altyapı ve veri
- [x] Klasör yapısı (`data/`, `src/`, `scripts/`, `exercises/`, `results/`)
- [x] Git reposu (6 Aralık; `data/`, `.npz` ve önbellekler hariç)
- [x] `requirements.txt`
- [ ] `requirements.txt`'e sürüm sabitle: kodun çalıştığı ortamda `pip freeze > requirements.txt` (şu an sürümsüz, `__pycache__`'te hem Python 3.10 hem 3.11 izi var)
- [x] FFT alıştırması (`exercises/ex01_fft_harmonikler.py`): harmonikleri geri bulma, THD, spektral sızıntı
- [x] PLAID 2014'ü indir ve `data/` klasörüne koy
- [x] WHITED'ı indir
- [x] `loader.py`: PLAID zip'ini (iç içe zip yapısı dahil) doğrudan okur, .npz önbelleği tutar
- [x] `preprocess.py`:
  - [x] Gerilimin sıfır geçişine göre periyotlara böl (alt-örnek hassasiyetinde)
  - [x] Her periyodu 256 örneğe yeniden örnekle (kübik spline, 50/60 Hz farkını da giderir)
  - [x] Donanımdaki RC filtrenin sayısal karşılığını uygula (teorik kazançla doğrulandı)
  - [x] Kararlı durumdaki 10 periyodun ortalamasını al
- [x] `features.py` (ilk sürüm): harmonik spektrumu, THD, P, S, Q1, PF, crest factor
- [x] `scripts/01_onisleme.py`'yi gerçek PLAID verisiyle çalıştır (363 kayıt: Heater 35, Hairdryer 156, Laptop 172)
- [x] `teori.md`: şimdiye kadarki her adımın teorisi, hesapları ve kaynakları
- **Çıktı:** ✅ `results/01_*.png`. Temsilci periyotlar, V-I eğrileri, harmonikler, saç kurutma modları.

**Hafta 1'den çıkan bulgular (Hafta 2'de ele alınacak):**
- [ ] Saç kurutma kayıtlarını düşük/yüksek kademe olarak ayrı etiketle (34/156 kayıtta h2/h1 > 0.3)
- [x] ~~Rezistif sınıfı güçlendir: PLAID'deki akkor ampulü (114 kayıt) ekle.~~ **İptal (D-09):** Akkor ampul açılışta kararlı akımın ~3 katı tepe yapıyor, kettle ise hiç yapmıyor. Rezistif sınıfa eklenirse açılış özniteliği bozulur. Rezistif sınıfın az kaydı (35 / 7 ev) sorunu kendi kettle kayıtlarımızla çözülecek.
- [ ] Laptop'ta kararlı durum bloğu 93/172 kayıtta bulunuyor. %3 eşiğini ya da kararlılık ölçütünü gözden geçir.
- [x] Örtüşme deneyi (D-05): mevcut RC 2.3 kHz ve 12.8 kHz yeterli bulundu, 2. derece filtre eklenmeyecek
- [ ] Firmware: örnekleme hızını tek bir parametre yap (12.8 / 51.2 kHz) *(D-05 takibi)*
- [x] RC filtre benzetimini şebeke frekansına göre ölçekle (D-06). D-05 eşdeğer koşullarla tekrarlandı, karar değişmedi.

**60 Hz → 50 Hz aktarımı** (teori.md Bölüm 10.2):
- [x] WHITED indirildi. Ana kayıtlar `data/whited_ana_kayitlar.zip` olarak ayrıldı (1339 kayıt, 56 sınıf).
- [x] COOLL verisi indirildi (`data/COOLL Data/`).
- [x] COOLL şifresi geldi (Prof. sağladı), 1680 flac açıldı.
- [x] `loader.py`'ye WHITED (`iter_whited`) ve COOLL (`iter_cooll`) okuyucuları eklendi. COOLL ffmpeg ile okunuyor, soundfile bu dosyalarda hata veriyor (teori.md 10.5).
- [x] D-07: PLAID ↔ WHITED aktarım deneyi. Laptop sorunsuz aktarılıyor, asıl sorun kettle ile saç kurutma ayrımı.
- [x] Öznitelik seti ölçekten bağımsız (`SCALE_FREE`) ve mutlak (`ABSOLUTE`) olarak ayrıldı (`features.py`).
- [x] D-08: açılış öznitelikleri eklendi. Kettle ile saç kurutma ayrımı belirgin iyileşti (PLAID içi XGB F1 0.71 → 0.94).
- [x] D-09: COOLL ile 50 Hz doğrulaması. Hat 840 kaydın hepsinde çalıştı. PLAID + WHITED modeli COOLL saç kurutmalarını kararlı durumdan %92.5 doğru tanıyor, ama açılış özniteliği eklenince %75'e düşüyor: D-08'in iyileşmesi kırılgan.

**D-08'den çıkan görevler:**
- [x] Açılış için kenar atmayan ayrı bir bölütleme yaz. Şu an ilk 3 periyot atıldığı için WHITED'da açılışın bir kısmı kayboluyor. → `events.py` (D-12): olay anından oturmaya kadar.
- [ ] Kendi veri toplama protokolüne ekle: **kayıt, cihaz prize takılmadan önce başlamalı**, açılış anı mutlaka kaydedilmeli.
- [ ] Sonuçların oynaklığını ölç: farklı seed'lerle tekrarla, ortalama ± std raporla.

**D-09'dan çıkan görevler:**
- [ ] Kettle/saç kurutma ayrımını kendi kayıtlarımızla sına: ikisi de en az 20 kez, gerilim periyodunun farklı anlarında açılsın (COOLL protokolü). `acilis_tepe` dağılımları ayrışıyor mu?
- [ ] Akkor ampul kararı: ayrı bir sınıf mı olacak, yalnızca ilk güvenli test yükü mü?
- [ ] Kararlı durumda kettle ile saç kurutmayı ayırabilecek başka bir şey ara (ör. fan motorunun küçük harmonik izi, açılıştan sonraki 1–2 saniyedeki yavaş RMS değişimi).

### Hafta 2 · 7 – 13 Aralık · Öznitelik ve sınıflandırma
- [ ] `features.py`:
  - [ ] I_rms, V_rms, P, S, Q, PF
  - [ ] FFT ile 1.–15. harmoniklerin genliği (temel harmoniğe göre normalize) ve THD
  - [ ] Crest factor, form factor
  - [ ] V-I yörüngesi: alan, asimetri, tepeden tepeye akım
- [ ] Öznitelik dağılım grafikleri: hangi öznitelik hangi cihazı ayırıyor?
- [ ] `train.py`: RF ve XGBoost, GroupKFold ile cihaz bazlı çapraz doğrulama
- [ ] Karışıklık matrisi, sınıf bazlı F1, öznitelik önem grafiği
- [ ] Kısa ablation: yalnız P/Q/PF, yalnız harmonikler, yalnız V-I, hepsi
- **Çıktı:** RF ve XGBoost karşılaştırma tablosu ve grafikler. Sunumun ilk yarısı bu.

### Hafta 3 · 14 – 20 Aralık · Canlı akış ve olay tespiti
- [x] MCU→PC veri paketi formatı (6 Aralık): `src/protocol.py` ve C karşılığı `firmware/smartplug_firmware/Core/Inc/protocol.h` (sistem.md 6.1). Firmware bunu birebir göndermeli.
- [x] `receiver.py`: USB/seri porttan paketleri oku, kayıp paket kontrolü yap (6 Aralık; `python -m src.receiver test | izle | kaydet | oku`)
- [x] `simulator.py`: veri setinden aynı formatta, gerçek zamanlı sahte akış üret (7 Aralık, T-03; `python -m src.simulator test`)
- [x] `events.py`: RMS veya P serisinde CUSUM ile açma/kapama tespiti (D-12)
- [x] Uçtan uca canlı akış: simülatör → alıcı → olay tespiti → öznitelik → sınıflandırma → ekrana sonuç (7 Aralık, T-04; `python -m src.live sim`)
- **Çıktı:** Donanımsız çalışan canlı demo. Aynı zamanda B planı.

### Hafta 4 · 21 – 27 Aralık · Donanım entegrasyonu *(donanım gelmiş olmalı)*
- [ ] ZMPT modülü kontrolü: kartın üzerindeki op-amp'i kontrol et (LM358 mi?). 5 V ile besle, 10k/20k bölücü sonrası çıkışın 0–3.3 V'ta kaldığını osiloskopla doğrula. Kazanç potunu ayarla ve sonra sabitle (teori.md Bölüm 2.7).
- [ ] Filtre parçaları: akım kanalı 910 Ω + 68 nF, gerilim kanalı 10k/20k + 10 nF. %1 direnç, film kondansatör, akım girişine 2 × 1N5819 Schottky diyot (gerilim kanalında diyot yok, teori.md 2.7). 20 kΩ = 2 × 10 kΩ seri. Kesin değerler belli olunca `config.AAF_CUTOFF_HZ`'yi güncelle.
- [ ] Kalibrasyon: `python -m src.calibrate --port COMx` (T-06). Üç kayıt: sıfır yük, akkor lamba (40–200 W), kettle + multimetre (V ve fişi çekiliyken R).
- [ ] RMS ve güç ölçümünü ticari bir priz tipi enerji ölçerle karşılaştır
- [ ] Laptop adaptörünü 12.8 ve 51.2 kHz'de kaydet, D-05 karşılaştırmasını gerçek veriyle tekrarla. Fark anlamlıysa aşırı örneklemeye geç.
- [ ] Kendi veri toplama: her cihaz ve her mod için en az 20 açma-kapama kaydı. Saç kurutma makinesinin her kademesini ayrı kaydet. Açılış anları periyodun farklı noktalarına yayılsın (D-09). Araç hazır: `python -m src.collect` (T-05). Plan:
  - Sıfır yük: `--cihaz bos --sinif bos --tekrar 3 --once 10 --acik 0 --sonra 0` (gürültü tabanı; kalibrasyonun 1. adımı da bu)
  - Kettle: `--sinif rezistif --tekrar 20 --acik 10`, ayrıca 5 uzun kayıt `--acik 60` (D-18: zamanla değişim)
  - Saç kurutma: her kademe ayrı `--kademe dusuk / yuksek`, 20'şer, `--acik 10`; ayrıca 5 uzun `--acik 30`
  - Laptop: `--sinif laptop --tekrar 20` (şarj dolu ve boş durumda yarı yarıya, `--not` ile yaz)
  - Varsa: akkor ampul (10)
  - **Farklı büyüklükte vantilatörler** (her biri 10): masa vantilatörü ve özellikle büyük ayaklı/yer vantilatörü. T-09'da 280 W'lık Cyclone3000 her seferinde "tanımadım" aldı; eğitimdeki 230 V vantilatörlerin hepsi küçük (jüri soruları 7.6).
  - **Isıtıcı güvenliği için uzun kayıtlar (T-08):** ütü 15 dk (fişte bırak, termostat döngüleri; `--acik 900`) ve bir kez kısa kullanım; kettle dolu su ile kaynayana kadar (2 kez); oda ısıtıcısı bulunursa 20 dk. Bunlardan termostatın açık/kapalı süreleri ölçülüp `alerts.Rules` ve `simulator.THERMO` güncellenecek.
  - **Adaptörlü cihaz örnekleri** (laptop ailesine, ayrı sınıf değil): 3–4 farklı laptop adaptörü ve hızlı telefon şarjı (≥ 20 W, telefon takılı ve şarj olurken). Telefon şarjı yavaş şarjda (5–10 W) kartın ölçebileceği sınırın altında kalabilir.
  - **Farklı kettle ve saç kurutmalar** (D-16): ödünç alınabilen her ek cihaz ayrı cihaz sayılır; hedef 4–5'er.
- [ ] İlk kendi kayıtlarda kontrol: tanıdık cihazlara "tanımadım" deniyor mu? (T-09: 230 V'luk görülmemiş cihazlarda "tanımadım" %16, T-04'te %4; en çok süpürge ve ampulde.) Türkiye şebekesinin gerilim bozulması eğitim verisindekinden farklı olabilir (D-16); öyleyse kapının eşiği kendi kayıtlarla yeniden ayarlanacak.
  - Kayıtları her gün yedekle (`kayitlar/` klasörü; `.npz` dosyaları git'e girmiyor)
- [ ] Modeli kendi verinle yeniden eğit ve test et
- [ ] Canlı demoyu simülatör yerine gerçek kartla çalıştır
- **Çıktı:** Gerçek cihazla canlı tanıma.

### Hafta 5 · 28 – 31 Aralık · Sunum
- [ ] Demo senaryosu: 3 cihaz sırayla takılıp çıkarılacak
- [ ] Slaytlar: sinyal zinciri, öznitelikler, sonuç tabloları, canlı demo
- [ ] En az 2 prova. B planı videosu ya da simülatör hazır olsun.
- [ ] **31 Aralık sunumu**

---

## 4. B planı (donanım gecikirse)
Hafta 3'teki simülatörlü canlı demo ve veri setleri üzerindeki sonuçlar sunulur. Donanım kısmında devre, filtre tasarımı ve sipariş durumu anlatılır.

## 5. Bahara kalanlar
- [ ] Sınıflandırıcıyı MCU'ya taşımak (emlearn / m2cgen / Cube.AI)
- [ ] Kettle, ütü ve oda ısıtıcısının zaman davranışıyla (döngü süresi, açık/kapalı oranı) ayrı ayrı tanınması, cihaz bazlı ölçümle (T-08'in devamı)
- [ ] Uyarıların telefona gönderilmesi (ESP32-C3, Wi-Fi)
- [ ] Mikser/blender gibi fiziği farklı yeni bir sınıf (fırçalı motor)
- [ ] CNN (V-I görüntüsü) ile karşılaştırma
- [ ] Daha fazla cihaz sınıfı
- [ ] Gürbüzlük analizi: gürültü, frekans kayması, kuantalama

---

## Durum notu
| Tarih | Not |
| --- | --- |
| 29 Kas 2026 | TODO oluşturuldu. Gerilim sensörü ZMPT101B modülü olarak güncellendi. Sipariş geçen hafta verildi, teslim durumu bilinmiyor. |
| 29 Kas 2026 | FFT alıştırması yapıldı. `src/` altında loader, preprocess, features yazıldı ve sentetik veriyle test edildi. |
| 29 Kas 2026 | PLAID 2014 ile ön işleme çalıştı. `teori.md` yazıldı. Hafta 1'in kod kısmı tamam, yalnızca git reposu kaldı. |
| 29 Kas 2026 | Örtüşme deneyi (D-05) yapıldı, mevcut filtre korunuyor. `teori.md`'ye deney ve karar günlüğü eklendi: her deneme oraya yazılacak. |
| 29 Kas 2026 | Filtre benzetimi şebeke frekansına göre ölçeklendi (D-06). 60→50 Hz stratejisi belirlendi: WHITED ve COOLL eklenecek, aktarım D-07 ile ölçülecek. |
| 29 Kas 2026 | WHITED eklendi. D-07: 60→50 Hz aktarımı laptop için sorunsuz, asıl sorun kettle ile saç kurutma. D-08: açılış öznitelikleri bu ayrımı belirgin iyileştirdi. |
| 29 Kas 2026 | Anti-aliasing filtre devresi ZMPT101B'ye göre yeniden tasarlandı (teori.md Bölüm 2.7). ZMPT'yi 3.3 V ile besleme önerisi düzeltildi: 5 V + bölücü. |
| 29 Kas 2026 | `sistem.md` oluşturuldu: prototip kutusunun tamamı (RCBO, sensörler, sinyal kartı, STM32, PC). Akım sensörü SCT-013-000, 2 tur. |
| 29 Kas 2026 | Sipariş listesi linklerle doğrulandı: akım sensörü SCT-013-020 (gerilim çıkışlı), kart NUCLEO-G474RE. Filtre ve veri aktarımı (ST-LINK VCP) buna göre güncellendi. |
| 29 Kas 2026 | COOLL eklendi (D-09). 50 Hz / 230 V verisinde hat sorunsuz. Açılış özniteliği fazdan bağımsız ama kettle/saç kurutma ayrımında kırılgan çıktı; karar kendi kayıtlarımıza kaldı. Akkor ampul rezistif sınıfa eklenmeyecek. |
| 29 Kas 2026 | Alınacaklar listesi v2: STLINK-V3 yalnızca High-Speed, ADuM3160 Full-Speed olduğu için veri yolu USART → CP2102 → izolatör oldu, ST-LINK yalnızca fiş prizden çekiliyken programlama için. 1N5819 → BAT85, sigorta kutusu 8'li, proje kutusu DT2020. Rakor, yüksük, 100 nF ve distans eklendi. |
| 2 Ara 2026 | Sonradan başka bir oturumun (COOLL / D-09 çalışması) eski bir kopyadan yazdığı sürüm todo/teori/recommendations'taki v2 uyum düzeltmelerini geri almıştı, yeniden uygulandı. Alınacaklar listesi `Akilli_Priz_Alinacak_Malzemeler.pdf` adıyla tek dosya oldu (v1 kaldırıldı). CP2102 1 yedekli alınacak. |
| 2 Ara 2026 | Proje kutusu DT2020 (~500 TL) yerine tahta kutu ya da plastik saklama kabı: yalıtkan, iç ölçü ≥ ~15 × 17 × 5–6 cm, kapaklı ve delinebilir olması yeterli. 230 V'luk sigorta kutusu aynı kalıyor. |
| 5 Ara 2026 | Bölüm 0 eklendi: kalan işler öğrettikleri teoriyle birlikte yeniden sıralandı (A–I). `iz_surme.ipynb` (hattı tek kayıtla izleme) eklendi. teori.md 1.3 veri hızı güncel tasarıma (2 kanal, CP2102, 1 Mbaud) çekildi; 2.7'ye AAF_CUTOFF_HZ neden 2300'de kaldı notu eklendi. 2.6'ya not: 51.2 kHz seçeneğinde ham veri 1 Mbaud UART'a sığmıyor (~205 kB/s), indirme MCU'da yapılmalı. Proje (claude.ai) kopyaları 29 Kasım'da kalmıştı, yerel sürümlerle eşitlendi. |
| 6 Ara 2026 | Siparişteki değişiklikler belgelere işlendi: diyot BAT85 yerine 1N5819 ve yalnız akım kanalında, gerilim kanalında diyot yok. 20 kΩ = 2 × 10 kΩ seri. Cat6 yerine hazır jumper seti, plaket 12 × 12. |
| 6 Ara 2026 | Klasör düzenlendi: kökte `resmi/`, `sunum/`, `kaynaklar/`, `donanim/`, `tubitak/` alt klasörleri; eski sürümler `_arsiv/`'e; kullanılmayan `WhiteD.zip` (2 GB) `_arsiv/disari_tasinacak/`'ta. `sinyal işleme` git ile sürüm kontrolüne alındı (`data/` hariç). Makale listesi resimden metne çevrildi (Bölüm 1, Kaynaklar). |
| 6 Ara 2026 | `iz_surme.ipynb` Durak 7 tamam (tahmin + Kontrol). Sıradaki iş A: `train.py`. |
| 6 Ara 2026 | A tamam: 6 sınıflı tablo (teori.md 10.6) ve `train.py` ile temel çizgi (T-01): cihaz bazlı makro F1 0.900 ± 0.018. Sıradaki iş I ve B (D-10). |
| 6 Ara 2026 | Durak 5 tamam (D-10): kademe etiketi etkisiz, rezistif artık ikilide 0.84 (hiyerarşik çıktı bandı). PLAID/WHITED'da ~4° ölçüm faz hatası bulundu. Sıradaki durak 6: E ("tanımadım"). |
| 6 Ara 2026 | Durak 6 tamam (D-11): "tanımadım" kapısı yabancıların ~%40'ını yakalıyor (≤ 5 puan kayıpla), hiyerarşik çıktı yanlış ismi %14.6'dan %5'e indiriyor. Ana bulgu: öznitelikler yük fiziğini tanımlıyor; demo çıktısı "yük tipi · muhtemelen cihaz" olacak. Demo paketi `OpenSetClassifier`. Sıradaki durak 7: F (CUSUM olay tespiti). |
| 6 Ara 2026 | Durak 7 tamam (D-12): olay tespiti. Proje sınıflarında takma anı %99, aynı periyotta; oturma çoğunlukla < 1 s. CUSUM basit eşikten iyi çıkmadı (olaylar çok büyük); demo basit eşikle. Sıradaki durak 8: donanıma hazırlık (C kuantalama, H kalibrasyon, D V-I). Canlı hat (uçtan uca) görevi eklendi. |
| 6 Ara 2026 | Durak 8'in ilk işi (C) tamam (D-13): kartımızın benzetimi. Kart darboğaz değil (F1 aynı); ölçülebilir alt sınır gürültüye bağlı, varsayılanla ~50–100 mA. Sıradaki: H (kalibrasyon). |
| 6 Ara 2026 | H tamam (D-14): kalibrasyon yazılımı, sanal kusurlu kartlarda P hatası %0.6 (medyan), "≤ %3" tutuyor; sınır wattmetre. Düzeltme gerilime uygulanmalı (ilk deneme yanlıştı). Durak 8'de kalan: D (V-I öznitelikleri). |
| 6 Ara 2026 | Paket formatı (sürüm 1) ve `receiver.py` yazıldı; C tarafı `firmware/smartplug_firmware/Core/Inc/protocol.h` Python ile bayt bayt aynı. Firmware ilk çalıştığında `python -m src.receiver izle --port COMx` ile denetlenecek. Sunum 28 Aralık'a alındı. |
| 7 Ara 2026 | BLOND-50 seçildi ve okuyucusu yazıldı (indirme evden). `simulator.py` tamam (T-03): senaryo → kartın paketleri; %1 kayıp ve bozulmayla olaylar doğru bulunuyor, öznitelikler tablodakiyle aynı. Canlı hat için kural: pencere açılıştan ≥ 10 periyot önce başlamalı. Sıradaki: canlı hat. |
| 7 Ara 2026 | Canlı hat tamam (T-04): simülatör → olay → öznitelik → "tanımadım" kapılı sınıflandırıcı → ekran. Görülmemiş cihazlarda doğru isim 0.82, hiyerarşik dahil 0.94, gecikme 1.2 s. Proje kayıt defteri (`kayit-defteri.md`) başladı. Sıradaki: kalibrasyon aracı ve kayıt aracı (kart haftası için), demo ekranı. |
| 7 Ara 2026 | Veri toplama aracı (`collect.py`, T-05) hazır: TAK/ÇIKAR, otomatik kontrol, `kayitlar.csv`. Kayıt planı Hafta 4'e yazıldı. |
| 7 Ara 2026 | D-15 (BLOND): 50 Hz'de 11 hiç görülmemiş laptopun hepsi tanındı, "tek laptop" endişesi kapandı. Monitör/PC "laptop" sanılıyor (aynı fizik). GitHub'a yedek (private repo) bağlandı. |
| 7 Ara 2026 | Kalibrasyon aracı (`calibrate.py`, T-06): sanal kartlarda referansı birebir tutturuyor, güç doğruluğu multimetreyle sınırlı. Canlı hatta eksik olan faz düzeltmesi eklendi. Firmware'e `'C'`/`'N'` komutu eklenmeli. |
| 7 Ara 2026 | Kontrol paneli (`panel.py`, Streamlit): eğitim/değerlendirme, tek kayıt, canlı demo, testler ve kayıtlar tarayıcıdan. Proje durum sayfası (claude.ai artifact) da hazır. |
