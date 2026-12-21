# Kodlar nasıl çalışıyor?

Bu belge `sinyal işleme` klasöründeki her kod dosyasının ne işe yaradığını, içinde ne olduğunu ve birbirine nasıl bağlandığını anlatır. Teorinin ayrıntısı `teori.md`'de, sistem kararları `sistem.md`'de. Burada "hangi dosya ne yapıyor, nasıl çalıştırılır, çıktısı ne" sorularına cevap var.

---

## 1. Büyük resim

Bütün kodun yaptığı iş tek cümleyle şu: **bir cihazın prizden çektiği akımı ve gerilimi alıp, onu birkaç düzine sayıya (öznitelik) indirmek ve bu sayılardan cihazın ne olduğunu tahmin etmek.**

Bunu bir parmak izi okuyucusuna benzetebilirsin. Ham kayıt, parmağın yüksek çözünürlüklü fotoğrafı gibi: milyonlarca piksel, çoğu gereksiz. Ön işleme fotoğrafı düzeltip ortalıyor, öznitelik çıkarımı ise "şu noktada çatallanma var, şu noktada çizgi bitiyor" gibi az sayıda ayırt edici özelliği not ediyor. Sınıflandırıcı da bu notlara bakıp "bu kişi kim" diyor.

```
Veri seti (PLAID / WHITED / COOLL)
        │
        ▼
 src/loader.py        → ham v(t), i(t) + etiket + grup bilgisi  (Record)
        │
        ▼
 src/preprocess.py    → RC filtre benzetimi → sıfır geçişler → periyotları 256 örneğe getir
                        → kararlı blok seç → 10 periyot ortalaması = TEMSİLCİ PERİYOT
        │
        ▼
 src/features.py      → harmonik oranları, THD, PF, crest, faz, açılış öznitelikleri…
        │
        ▼
 scripts/0X_*.py      → deneyler: görselleştirme, katlanma testi, aktarım testi, COOLL testi
        │
        ▼
 results/             → .png grafikler, .csv tablolar, log
```

### Klasör yapısı

| Klasör / dosya | Ne var |
|---|---|
| `src/` | Ortak kütüphane. Her deney buradaki fonksiyonları kullanır. Kendi başına çalıştırılmaz. |
| `scripts/` | Numaralı deneyler. Her biri `python scripts/0X_...py <veri yolu>` ile çalışır. |
| `exercises/` | Öğrenme alıştırmaları. Gerçek veri kullanmaz, sentetik sinyal üretir. |
| `results/` | Tüm grafik, tablo ve log çıktıları. |
| `data/` | Veri setleri (PLAID zip, WHITED zip, COOLL klasörü). |
| `requirements.txt` | Gerekli Python paketleri: numpy, scipy, pandas, matplotlib, scikit-learn, xgboost, soundfile. |

Okuma sırası önerisi: `config.py` → `ex01` → `preprocess.py` → `features.py` → `loader.py` → scriptler 01'den 04'e.

---

## 2. `src/config.py` — projenin sabitleri

Tek bir yerde tutulan sayılar. Donanım değişirse yalnızca burası güncellenir, geri kalan kod bu değerleri okur.

| Sabit | Değer | Anlamı |
|---|---|---|
| `FS_HW` | 12 800 Hz | STM32G474RE'deki ADC'nin örnekleme frekansı |
| `F_GRID` | 50 Hz | Türkiye şebekesi |
| `SAMPLES_PER_CYCLE` | 256 | 12 800 / 50. Bir periyotta 256 örnek |
| `AAF_CUTOFF_HZ` | 2 300 Hz | ADC'den önceki RC anti-aliasing filtresinin kesimi |
| `ADC_BITS` | 12 | ADC çözünürlüğü |
| `N_STEADY_CYCLES` | 10 | Kararlı durumdan alınan periyot sayısı (IEC 61000-4-7: 10 periyot = 200 ms) |
| `N_HARMONICS` | 15 | Öznitelik olarak kullanılan harmonik sayısı (50 Hz'de 750 Hz'e kadar) |

**Neden 256?** 256 = 2⁸. FFT ikinin kuvvetlerinde en hızlı çalışır ve bir periyot tam 256 örnek olunca FFT'nin 1. kutusu tam 50 Hz, 3. kutusu tam 150 Hz olur. Yani "k. kutu = k. harmonik". Bu, bütün projenin temel taşı.

---

## 3. `exercises/ex01_fft_harmonikler.py` — FFT alıştırması

**Ne işe yarar:** Gerçek veriye geçmeden önce FFT'nin nasıl çalıştığını ve neden periyot senkronizasyonuna ihtiyaç duyduğumuzu göstermek. Veri dosyası gerekmez.

**Çalıştırma:** `python exercises/ex01_fft_harmonikler.py`

**Adım adım ne yapıyor:**

1. **Sentetik akım üretiyor.** Laptop adaptörüne benzeyen bir akım: temel (1 A) + 3. harmonik (0.6 A) + 5. harmonik (0.3 A). Tüm fazlar 0, yani hepsi aynı anda tepe yapıyor ve gerilimin tepesinde sivri bir darbe çıkıyor. Adaptördeki köprü doğrultucu + kondansatör tam olarak böyle akım çeker.
2. **10 periyotluk pencere alıyor.** 256 × 10 = 2 560 örnek. Frekans çözünürlüğü = 12 800 / 2 560 = **5 Hz**. Yani 50 Hz 10. kutuya, 150 Hz 30. kutuya düşüyor.
3. **Genlik spektrumunu doğru ölçekliyor.** `rfft` çıktısının büyüklüğü (N/2)·genlik olduğu için `2/N` ile çarpılıyor, böylece doğrudan amper okunuyor. DC kutusu ikiye bölünüyor çünkü onun "eşi" yok.
4. **THD hesaplıyor.** THD = √(0.6² + 0.3²) / 1 = **%67**.
5. **Şebekeyi 49.8 Hz'e kaydırıyor.** Pencere hâlâ 2 560 örnek, ama artık tam 10 periyot değil (9.96 periyot). Pencerenin başı ile sonu birbirine uymuyor, enerji komşu kutulara sızıyor (**spektral sızıntı**). Pencere yokken ve Hann penceresiyle sonuç karşılaştırılıyor. 5. harmonikte ~%5 hata çıkıyor.

**Benzetme:** Sızıntı, bir şarkının bir ölçüsünü kesip döngüye almaya benzer. Tam ölçü başından kesersen döngü pürüzsüz çalar. Yarım vuruş eksik kesersen her döngüde bir "tık" duyarsın; o tık, spektrumda olmayan frekanslar olarak görünür.

**Çıktılar:** `results/ex01_zaman.png` (ilk 2 periyot ve bileşenleri), `ex01_spektrum.png` (senkron spektrum), `ex01_sizinti.png` (log ölçekte sızıntı karşılaştırması).

**Dersi:** Pencereyi gerilimin sıfır geçişinden kesip tam bir periyoda oturtursak sızıntı hiç oluşmaz. `preprocess.py` tam olarak bunu yapıyor.

---

## 4. `src/loader.py` — veri setlerini okumak

**Ne işe yarar:** Üç farklı veri setini, farklı dosya formatlarından okuyup hepsini aynı yapıya (`Record`) çevirmek. Böylece geri kalan kod verinin nereden geldiğini bilmek zorunda kalmıyor.

### `Record` yapısı

Her kayıt şu alanlara sahip:

| Alan | Örnek | Açıklama |
|---|---|---|
| `rid` | 137 | Kayıt numarası |
| `label` | `"Hairdryer"` | Cihaz tipi |
| `location` | `"house3"` / `"Kettle/Bosch"` / `"Drill_3"` | **Grup**. PLAID'de ev, WHITED ve COOLL'da cihaz kimliği |
| `fs` | 30 000 | Örnekleme frekansı [Hz] |
| `f_grid` | 60 | Şebeke frekansı [Hz] |
| `v`, `i` | dizi | Gerilim [V] ve akım [A] |

**`location` neden bu kadar önemli?** Aynı saç kurutma makinesinin 10 kaydı neredeyse birbirinin kopyası. Bunlardan 8'ini eğitime, 2'sini teste koyarsan model "saç kurutma makinesini" değil "o tek saç kurutma makinesini" ezberler ve %99 başarı gösterir. Gerçekte kullanıcının evindeki cihazı ilk kez görecek. Bu yüzden bölme hep gruba göre yapılıyor: bir evin/cihazın bütün kayıtları ya eğitimde ya testte. (COOLL sonuçlarında bunun etkisi çok net: rastgele bölmede %99.9, cihaz bazlı bölmede %59 doğruluk.)

### PLAID — `load_plaid(zip_path, labels)`

- ABD, 120 V / 60 Hz, 30 kHz örnekleme, kayıt başına ~2 s, açılışı içeriyor.
- Dosya: `data/6170897.zip`. İç içe zip: dıştaki zip'te `meta_2014.json` ve `2014.zip`, içteki zip'te `2014/<id>.csv`.
- Zip açılmadan doğrudan içinden okunuyor.
- **Sütun sırası doğrulaması:** CSV'de başlık yok. Hangi sütunun gerilim olduğu genliğe bakılarak anlaşılıyor: 120 V şebekede gerilimin tepesi ~170 V, cihaz akımı en fazla birkaç on amper. Standart sapması büyük olan gerilimdir.
- **Önbellek:** İlk okumadan sonra sonuç `.npz` dosyasına yazılıyor (örn. `6170897_Hairdryer_Heater_Laptop.npz`). İkinci çalıştırmada saniyeler içinde yükleniyor.
- `PROJECT_CLASSES`: projede kullanılan üç PLAID sınıfı → `Heater` (kettle benzeri rezistif yük), `Hairdryer`, `Laptop`.

### WHITED — `iter_whited(zip_path, labels)`

- Ağırlıklı olarak Avrupa (Almanya, Avusturya), bir kısmı Endonezya ve Kanada. 44.1 kHz, kayıt başına ~5 s.
- Dosyalar **FLAC ses dosyası**: kanal 0 gerilim, kanal 1 akım, [-1, 1] aralığına normalize. Gerçek değer = örnek × ölçüm kitinin katsayısı (`WHITED_FACTORS`: MK1, MK2, MK3).
- Dosya adından bilgi çıkarılıyor (`parse_whited_name`): `<Sınıf>_<Model>_<bölge>_<kit>_<zaman>.flac`.
- **Şebeke frekansı tespiti** (`estimate_grid_freq`): Kanada kayıtları 60 Hz. Gerilimin 1 saniyelik spektrumunda 30–80 Hz arasındaki en büyük tepeye bakılıyor; 50'ye mi 60'a mı yakın, ona göre karar veriliyor.
- **Neden üreteç (generator)?** Bütün WHITED'ı belleğe almak 2 GB'ı aşıyor. `yield` ile kayıtlar tek tek veriliyor; biri işlenip öznitelikleri çıkarıldıktan sonra bellekten atılıyor.
- Yazım farkı düzeltmesi: `Hairdryer` → `HairDryer`.

### COOLL — `iter_cooll(root, labels, trim)`

- Fransa, 230 V / 50 Hz, 100 kHz, kayıt başına 6 s. 42 cihaz × 20 kayıt = 840 kayıt.
- Özel olan şu: her cihaz 20 kez açılmış ve açılış anı **0, 1, 2, …, 19 ms** kaydırılmış. 50 Hz'de bir periyot 20 ms olduğu için açılışlar gerilim dalgasının bütün fazlarına eşit yayılıyor. Bu, "fişi rastgele bir anda takınca öznitelikler değişiyor mu" sorusunu test etmeye imkân veriyor.
- `cooll_metadata`: `appliances_and_action_delays.txt`'den tip, cihaz kimliği ve gecikmeyi; `scaleFactors.txt`'den ölçek katsayılarını okuyor.
- `read_flac_ffmpeg`: `soundfile` bu dosyalarda ilk 100 000 örnekten sonra "lost sync" hatası veriyor. ffmpeg dosyanın tamamını sorunsuz çözüyor, o yüzden okuma ffmpeg ile (D-09). **ffmpeg'in sistemde kurulu olması gerekiyor.**
- `trim_after_off`: COOLL kayıtlarında cihaz ~5. saniyede kapanıyor ve son saniye boyunca akım ≈ 0. Bu sıfır bölüm de "sabit" göründüğü için kararlı blok yanlışlıkla oraya düşebilir. Fonksiyon her periyodun RMS'ini hesaplayıp cihazın son açık olduğu periyottan 2 periyot önce kaydı kesiyor.
- Yazım düzeltmeleri: `Hair_drayer` → `HairDryer` vb.
- **Klasörleri otomatik bulma (`find_cooll_dirs`):** COOLL'un zip'leri açılırken klasör adları ortama göre değişebiliyor. İlk ortamda düzen `data/cooll/raw/scenarioC1_1.flac` idi; senin bilgisayarında `data/COOLL Data/COOLL Data/scenarioC1_1.flac`. Bu yüzden klasör adları kodda sabit değil. Fonksiyon önce verilen klasörün içinde ya da altındaki klasörlerde `appliances_and_action_delays.txt` dosyasını arıyor (metadata klasörü). Sonra varsa `raw/` klasörünü, yoksa `scenarioC1_1.flac` dosyasını içeren ilk alt klasörü kullanıyor (FLAC klasörü). Böylece `iter_cooll("data")`, `iter_cooll("data/COOLL Data")` ve eski `data/cooll` düzeni aynı şekilde çalışıyor. Hiçbiri bulunamazsa ne eksik olduğunu söyleyen bir `FileNotFoundError` atılıyor.

### `summary(records)`
Sınıf başına kayıt sayısı ve kaç farklı evden geldiği tablosu.

### Proje sınıfları — `PROJECT_CLASSES_6`, `project_label(dataset, label, device)`

Üç veri seti aynı cihaza farklı ad veriyor (PLAID "Heater", WHITED "Kettle"). Üç sözlük (`PLAID_TO_PROJECT`, `WHITED_TO_PROJECT`, `COOLL_TO_PROJECT`) her etiketi 6 ortak sınıftan birine çeviriyor: `rezistif`, `sac_kurutma`, `laptop`, `vantilator`, `akkor_ampul`, `supurge`. `project_label` proje dışı bir etiket için `None` döndürüyor; çağıran kod o kaydı atlıyor.

- COOLL'da eşleme cihaz bazında da yapılıyor: `Lamp_1` ve `Lamp_2` elektronik lamba (D-09), akkor değil. `COOLL_EXCLUDED_DEVICES` bu ikisini dışarıda tutuyor.
- WHITED'daki tek "Heater" (Heller) 03 deneyiyle tutarlı kalmak için kullanılmıyor.
- Sınıfların neden bu altısı olduğu: teori.md 10.6.

---

## 5. `src/preprocess.py` — ham kayıttan temsilci periyoda

**Ne işe yarar:** Birkaç saniyelik, 30–100 kHz'lik ham kaydı alıp **tek bir periyotluk, 256 örneklik, gerilime hizalanmış** akım ve gerilim çıkarmak. Bütün öznitelikler bu temsilci periyottan hesaplanıyor.

**Benzetme:** Bir koşu bandında koşan birinin adımını analiz etmek istiyorsun. 2 dakikalık videonun tamamına bakmak yerine: (1) her adımı ayağın yere değdiği andan kesersin, (2) her adımı aynı uzunluğa getirirsin, (3) ısınma bittikten sonraki 10 adımı seçersin, (4) bunların ortalamasını alırsın. Sonuç gürültüsüz, tek bir "tipik adım". Burada adım = şebeke periyodu, ayağın yere değmesi = gerilimin yükselen sıfır geçişi.

Boru hattı `process_record` fonksiyonunda, 5 adım:

### Adım 1 — Donanım filtresinin benzetimi: `simulate_rc_filter`

Bizim donanımda ADC'den önce 1. dereceden RC alçak geçiren filtre var (fc = 2.3 kHz). Veri setleri böyle bir filtreden geçmemiş. Model, kendi donanımımızın göreceği sinyalle eğitilsin diye aynı filtre veriye sayısal olarak uygulanıyor.

- Analog filtre: H(s) = 1 / (1 + s / (2π·fc)).
- Bilineer dönüşümle sayısala çevriliyor. Bu dönüşüm frekans eksenini biraz büktüğü için kesim frekansı önceden "prewarp" ediliyor (`bilinear_zpk` bunu fs verilince kendisi yapıyor).
- Filtre, verinin kendi yüksek fs'inde (30 kHz vb.) uygulanıyor. Bu doğru, çünkü gerçek RC filtre de ADC'den **önce**, sürekli zamanda çalışıyor.

**`hw_cutoff_for(f_grid)` — 60 Hz verisi için kesimi ölçeklemek (D-06):** Öznitelikler harmonik numarasıyla (3., 5., …), filtre ise Hz ile çalışıyor. 50 Hz'de 15. harmonik 750 Hz'de, 60 Hz'de 900 Hz'de. Kesimi aynı oranla büyütürsek (2.3 kHz × 60/50 = **2.76 kHz**) her harmonik, bizim donanımda göreceği zayıflamayı ve faz kaymasını birebir görüyor. Yani 60 Hz'lik PLAID verisi "periyot cinsinden" bizim donanımdan geçmiş gibi oluyor.

### Adım 2 — Gerilimin yükselen sıfır geçişleri: `rising_zero_crossings`

Gerilimin negatiften pozitife geçtiği anlar, **kesirli örnek indeksi** olarak (örn. 1234.37). Adımlar:

1. DC'yi çıkar.
2. Gerilimi temel frekans etrafında dar bantta süz (2. derece Butterworth, 25–75 Hz). Gürültü yüzünden sıfır civarında birden fazla geçiş görülmesin diye. `filtfilt` ileri-geri süzdüğü için **faz kaydırmıyor**; geçişlerin yeri değişmiyor.
3. İşaret değiştiren her (n, n+1) çiftinde doğrusal interpolasyonla tam geçiş anını bul: kesir = −v[n] / (v[n+1] − v[n]).
4. Birbirine yarım periyottan yakın geçişleri at.
5. Kaydın ilk ve son 3 periyodundaki geçişleri at. Dar bant filtrenin kenarlarda geçici bozulması var; ilk testte son periyotlarda ~%0.5 harmonik hatası çıkarmıştı (D-02, D-03).

**Sayıyla:** 30 kHz'de bir örnek 33 µs. Kesirli interpolasyon olmasaydı her periyodun başı 33 µs'ye kadar kayabilirdi; bu 60 Hz'de periyodun %0.2'si, yani 0.7°. Kesirli indeksle bu hata pratikte sıfıra iniyor.

### Adım 3 — Her periyodu 256 örneğe getirme: `extract_cycles`

Ardışık iki sıfır geçişi arası tam 256 eşit parçaya bölünüyor ve sinyalin o anlardaki değeri **kübik spline** ile hesaplanıyor. Çıktı: `V` ve `I`, her biri (periyot sayısı × 256) matris. Her satırın ilk örneği gerilimin yükselen sıfır geçişi.

- Şebeke 49.8 Hz de olsa, 60 Hz de olsa sonuç hep "bir periyot = 256 örnek". Böylece FFT'nin k. kutusu her zaman tam k. harmonik ve sızıntı yok (ex01'in dersi).
- 60 Hz PLAID ile 50 Hz kendi verimiz aynı forma giriyor.
- Kübik spline mı doğrusal mı? Teoride spline bant sınırlı sinyalde daha doğru; testte ölçülebilir fark çıkmadı. Zararsız olduğu için tutuldu.

### Adım 4 — Kararlı durumu bulmak: `steady_state_slice`

Kayıtlar açılışı içeriyor: başta ani akım (inrush), sonra oturma, sonda kararlı çalışma. Öznitelikler kararlı durumdan alınmalı.

- Her periyodun akım RMS'i hesaplanıyor (`cycle_rms`).
- **Kaydın sonundan geriye doğru** 10 periyotluk pencere kaydırılıyor. Penceredeki RMS'ler medyandan en fazla **%3** sapıyorsa o blok seçiliyor.
- Bulunamazsa son 10 periyot alınıyor ve `steady_ok = False` işaretleniyor.

### Adım 5 — Ortalama: temsilci periyot

Seçilen 10 periyodun örnek örnek ortalaması alınıyor. Rastgele gürültü √10 ≈ **3.2 kat** azalıyor; şebekeyle senkron olan dalga şekli ise aynen kalıyor.

### Çıktı: `Processed`

| Alan | Boyut | Ne |
|---|---|---|
| `v_cycle`, `i_cycle` | (256,) | Temsilci gerilim ve akım periyodu |
| `V`, `I` | (m, 256) | Tüm periyotlar (açılış öznitelikleri için gerekli) |
| `steady` | slice | Kararlı bloğun periyot indeksleri |
| `f_est` | sayı | Sıfır geçişlerden kestirilen şebeke frekansı (fs / ortalama periyot uzunluğu) |
| `zc` | dizi | Sıfır geçiş anları |
| `steady_ok` | bool | %3 içinde sabit bir blok bulundu mu? |

Yeterli periyot yoksa (11'den az sıfır geçişi) `ValueError` atılıyor; scriptler bu kayıtları atlıyor.

---

## 6. `src/features.py` — öznitelikler

**Ne işe yarar:** 256 örneklik temsilci periyodu ~30 sayıya indirmek.

### Temel fonksiyonlar

- **`harmonic_spectrum(x_cycle)`**: 256 örneklik periyodun FFT'si. Pencere tam bir periyot olduğu için k. kutu = k. harmonik, pencere fonksiyonuna gerek yok. 1.–15. harmoniğin tepe genliği (`2/N` ölçeklemesiyle) ve fazı döner.
- **`thd(h_amp)`**: THD = √(A₂² + A₃² + … + A₁₅²) / A₁.
- **`power_quantities(v, i)`**: Tek periyot üzerinden güç büyüklükleri:

| Büyüklük | Formül | PLAID medyanı (`01_ozet.csv`) |
|---|---|---|
| P (aktif güç) | ortalama(v·i) | Isıtıcı 1 189 W, saç kurutma 519 W, laptop 23 W |
| S (görünür güç) | Vrms · Irms | |
| PF (güç faktörü) | P / S | Isıtıcı 1.00, saç kurutma 0.99, laptop 0.52 |
| Q₁ (temel reaktif güç) | V₁·I₁·sin(φ₁) / 2 (IEEE 1459) | Motorlarda büyük |
| crest | Ipeak / Irms | Isıtıcı 1.40 (saf sinüs √2 = 1.41), laptop 3.56 |

THD de aynı tabloda: ısıtıcı %3, saç kurutma %4, laptop **%146** (harmonikler toplamı temel bileşenden büyük).

PF bozulmayı da içeriyor: laptop adaptöründe akım gerilimle aynı fazda olsa bile sivri darbe şeklinde olduğu için PF düşük çıkıyor.

### Öznitelik grupları

**`SCALE_FREE` (ölçekten bağımsız, 26 adet):** Gerilim seviyesinden (120 V / 230 V) ve cihazın gücünden bağımsız, yalnızca dalga şeklini anlatıyorlar. 60 Hz → 50 Hz aktarımında taşınmaları beklenenler bunlar.
- `h2_oran` … `h15_oran`: harmonik genliği / temel genlik
- `thd`, `pf`, `cos_phi1` (temel bileşenler arası faz farkının kosinüsü), `crest`, `form` (Irms / ortalama |i|; sinüste 1.11)
- `h3_faz_cos`, `h3_faz_sin`, `h5_…`, `h7_…`: göreli harmonik fazı

**`ABSOLUTE` (mutlak, 3 adet):** `irms`, `p`, `q1`. Ülkeye ve gerilim seviyesine bağlı. Aynı 2 000 W'lık kettle 120 V'ta 16.7 A, 230 V'ta 8.7 A çeker.

**`TRANSIENT` (açılış, 3 adet):** `acilis_tepe`, `oturma_s`, `kayma_25`.

### Göreli harmonik fazı neden φₕ − h·φ₁?

h. harmoniğin fazı tek başına anlamsız: periyodun nereden başladığına göre değişir. Ama temel bileşene göre göreli faz dalga şeklinin kendisini anlatır. Örnek (ex01'deki "kendin dene"): 3. harmonik temel bileşenle aynı fazdaysa dalganın tepesi **sivri** (adaptör), ters fazdaysa **basık** olur. Genlik oranı aynı (0.6), şekil tamamen farklı. Açı 359° ile 1° birbirine yakın olduğu halde sayı olarak uzak göründüğü için cos ve sin olarak ikiye bölünüyor.

### `transient_features(I, steady, f_grid)` — açılış öznitelikleri (D-08)

Her periyodun RMS'i kararlı RMS'e bölünüyor (yani kararlı durum = 1.0). Açılış anı = RMS'in ilk kez kararlı değerin %10'unu aştığı periyot.

| Öznitelik | Tanım | Örnek |
|---|---|---|
| `acilis_tepe` | Açılıştan sonraki ilk 10 periyottaki en büyük RMS / kararlı RMS | Kettle ~1.00, saç kurutma ~1.03, matkap ~9 |
| `oturma_s` | RMS'in kararlı değerin %5'i içine ilk girdiği an [s] | |
| `kayma_25` | 25 periyot sonra RMS / kararlı RMS − 1 | |

**Neden gerekli?** Kettle ile saç kurutma makinesi kararlı durumda neredeyse aynı: ikisi de rezistif ısıtıcı, PF ≈ 1, THD ≈ %2–3 (D-07). Fark açılışta: kettle anında oturuyor, saç kurutmanın motoru ve soğuk telin direnci yüzünden birkaç periyotluk küçük bir tepe var. Ama bu fark yalnızca **%1–5** (bkz. `04_acilis_tepe_karsilastirma.png`), yani hassas.

### `feature_vector(v_cycle, i_cycle)`
Yukarıdakileri tek sözlükte topluyor: SCALE_FREE + ABSOLUTE. Açılış öznitelikleri ayrı fonksiyondan geliyor çünkü temsilci periyot değil tüm periyotlar (`I`) gerekiyor.

### `resistive_residual(v_cycle, i_cycle)` — rezistif artık (D-10)

Akımın "gerilimle açıklanamayan" payını ölçüyor. İki model oturtuluyor:

1. **Saf direnç:** ĝ = Σv·i / Σv² (i'nin v üzerine izdüşümü), artık r₁ = i − ĝ·v.
2. **Direnç + doğrusal reaktif (faz dahil):** `np.linalg.lstsq` ile i ≈ a·v + b·v₉₀, artık r₂. `quadrature(v)`, v'nin 90° kaydırılmış hâlini FFT ile üretiyor: her harmoniğin katsayısı −j ile çarpılıp geri çevriliyor (Hilbert dönüşümü). sin → −cos olduğu kodda test edildi.

Önce iki sinyalin de ortalaması çıkarılıyor (DC). Dönüş: `artik_rho` (‖r₁‖/‖i‖), `artik_rho_lin` (‖r₂‖/‖i‖), `artik_faz` (atan2(b, a), derece; yalnızca tanı), r₂'nin 2., 3., 5. harmonikleri, çift harmonikleri ve 8–15. harmonikleri (hepsi akımın temel genliğine oranla). Liste `RESIDUAL` (artik_faz hariç 7 öznitelik).

**Sayıyla:** Saf dirençte 1° faz kayması `artik_rho`'yu 0.0175 yapıyor (= sin 1°), `artik_rho_lin` 0.0009'da kalıyor.

---

## 7. `scripts/01_onisleme.py` — ön işlemeyi görmek

**Soru:** Boru hattı PLAID'de doğru çalışıyor mu? Üç hedef sınıf birbirinden görsel olarak ayrılıyor mu?

**Çalıştırma:** `python scripts/01_onisleme.py data/6170897.zip`

**Ne yapıyor:**
1. PLAID'den Heater, Hairdryer, Laptop kayıtlarını yüklüyor.
2. Her kaydı `process_record`'dan geçiriyor; harmonikler, P, PF, THD, crest hesaplıyor.
3. Sınıf ortalamalarını ve kaç kayıtta kararlı blok bulunduğunu yazdırıyor.
4. Saç kurutmada 2. harmonik / temel > 0.3 olan kayıtları sayıyor (düşük kademe).

**Çıktılar:**

| Dosya | Ne gösteriyor |
|---|---|
| `01_ham_kayit.png` | Her sınıftan bir kayıt: ham akım (gri), periyot RMS'i, seçilen 10 periyotluk kararlı blok (gölgeli) |
| `01_temsilci_periyot.png` | Üst: sınıfların temsilci akım periyotları (normalize). Alt: V-I yörüngeleri. Isıtıcı düz çizgi (akım gerilimle orantılı), laptop sivri darbe |
| `01_harmonikler.png` | Sınıf başına harmonik oranları, ortalama ± std |
| `01_sac_kurutma_modlari.png` | Saç kurutmanın iki modu (aşağıda) |
| `01_ozet.csv` | Kayıt başına tüm sayılar |

**Saç kurutmanın iki modu:** Düşük kademede çoğu model ısıtıcıya seri bir **diyot** bağlıyor; akım yalnızca pozitif yarım periyotta akıyor. Pozitif ve negatif yarılar artık simetrik olmadığı için **çift harmonikler** (özellikle 2.) ortaya çıkıyor. Normal cihazlarda çift harmonik neredeyse hiç yoktur. Yani aynı cihaz iki farklı "parmak izi" bırakabiliyor.

---

## 8. `scripts/02_ortusme_deneyi.py` — örtüşme (aliasing) deneyi

**Soru:** 12.8 kHz ADC'nin önünde yalnızca 1. dereceden RC filtre var. Nyquist'te (6.4 kHz) bu filtre sadece **−9.4 dB** bastırıyor; yani 6.4 kHz'deki bir bileşenin genliğinin üçte biri geçiyor. Nyquist'in üstündeki içerik banda katlanıp harmonikleri bozuyor mu? Aşırı örnekleme + sayısal filtreye (Seçenek 2) geçmeye değer mi?

**Benzetme:** Araba tekerleğinin filmde geriye dönüyormuş gibi görünmesi. Kamera saniyede 24 kare çekiyor; tekerlek bundan hızlı dönünce yavaş, hatta ters dönüyor gibi görünüyor. ADC de aynı: 6.4 kHz'in üstündeki bir frekans, daha düşük bir frekansmış gibi görünüp gerçek harmoniklerin üstüne biniyor.

**Çalıştırma:**
```
python scripts/02_ortusme_deneyi.py data/6170897.zip              (eşdeğer mod, varsayılan)
python scripts/02_ortusme_deneyi.py data/6170897.zip --olceksiz   (ilk sürüm)
```

**Yöntem — dört ölçüm zinciri:** Her PLAID kaydı (30 kHz) dört farklı yoldan geçiriliyor, sonra hepsi aynı boru hattına giriyor:

| Zincir | Ne yapılıyor | Neyi temsil ediyor |
|---|---|---|
| **B** | RC → doğrudan ADC hızında örnekle | Mevcut tasarım |
| **A** | RC → keskin sayısal filtre (>80 dB) → örnekle | B'nin katlanmasız hali (Seçenek 2) |
| **D** | Filtresiz → doğrudan örnekle | En kötü durum |
| **A0** | Keskin sayısal filtre → örnekle (RC yok) | D'nin katlanmasız hali |

Karşılaştırmalar **B ↔ A** ve **D ↔ A0**. Her çiftte tek fark katlanmanın engellenip engellenmediği. (İlk sürümde D, A ile karşılaştırılmıştı; o zaman RC'nin harmonikleri normal olarak zayıflatması da hata gibi görünüyordu. A0 bu yüzden eklendi.)

**Önemli fonksiyonlar:**
- `ideal_lowpass`: Kaiser pencereli FIR, kesim Nyquist'in %90'ı, 80 dB bastırma, `filtfilt` ile sıfır fazlı.
- `point_sample`: ADC gibi, sinyalin tam t = n/fs anlarındaki değerini (spline ile) alıyor. Ortalama almıyor; katlanmayı olduğu gibi üretiyor.
- `feats(..., sl=...)`: Test zinciri, referansın seçtiği **aynı periyotlarla** değerlendiriliyor. Aksi halde laptop gibi periyottan periyoda değişen cihazlarda farklı periyot seçimi katlanma hatası gibi görünüyordu.
- `hf_fraction`: Akım gücünün Nyquist üstündeki payı, temel bileşene göre dB.

**Eşdeğer mod (D-06):** 60 Hz PLAID'de bizim donanımı periyot cinsinden taklit etmek için ADC 12.8 × 60/50 = **15.36 kHz** (yine 256 örnek/periyot), RC kesimi **2.76 kHz**. `--olceksiz` modunda 12.8 kHz / 2.3 kHz kullanılıyor; bu 60 Hz'de periyot başına 213 örnek demek, yani donanımımızdan daha zor bir test.

**Ölçülen hatalar (kayıt başına):** 2.–15. harmoniklerde en büyük fark (temel genliğin yüzde puanı), hem 10 periyot ortalamasında hem tek periyotta; THD, PF, crest ve P'deki bağıl farklar. Tek periyot ile ortalama karşılaştırması şunu gösteriyor: katlanan bileşenler şebekeyle senkron değilse fazları periyottan periyoda değişiyor ve ortalamada sönümleniyor.

**Kısıt:** PLAID'in kendi ölçüm sistemi ~15 kHz ile sınırlı; gerçek bir adaptörün onlarca kHz'deki anahtarlama gürültüsü veride yok. Sonuç "katlanma **en az** bu kadar" diye okunmalı.

**Çıktılar:** `02_ortusme_ozet[_olceksiz].csv`, `02_ortusme_hata[_olceksiz].png` (sınıf başına hata dağılımı, log ölçek), `02_ortusme_spektrum[_olceksiz].png` (en çok yüksek frekans içeren laptop kaydının spektrumu, RC eğrisi ve Nyquist sınırı).

---

## 9. `scripts/03_aktarim_deneyi.py` — PLAID ↔ WHITED aktarımı (Deney 07)

**Soru:** ABD'de (60 Hz) toplanmış PLAID ile eğitilen model, Avrupa'daki (50 Hz) WHITED cihazlarını tanıyabiliyor mu? Ölçekten bağımsız öznitelikler gerçekten daha iyi taşınıyor mu? PLAID'i eğitime eklemek 50 Hz'de faydalı mı zararlı mı?

**Benzetme:** İngilizce aksanla konuşanlarla eğitilmiş bir ses tanıma sistemini Amerikan aksanıyla test etmek. Kelimeler (dalga şekli) aynı, ama ses tonu (gerilim seviyesi, frekans) farklı. Soru, sistemin tona değil kelimelere bakmayı öğrenip öğrenmediği.

**Çalıştırma:** `python scripts/03_aktarim_deneyi.py data/6170897.zip data/whited_ana_kayitlar.zip`

**Ortak sınıflar:**

| Proje sınıfı | PLAID | WHITED |
|---|---|---|
| `rezistif` | Heater | Kettle |
| `sac_kurutma` | Hairdryer | HairDryer |
| `laptop` | Laptop | Laptop |

**1. Öznitelik tablosu (`build_table`):** Her kayıt için `feature_vector` + `transient_features`. Sonuç `results/03_oznitelikler.csv`'ye yazılıyor; **bu dosya varsa veri yeniden okunmuyor** (önbellek). Öznitelik kodunu değiştirirsen bu CSV'yi silmen gerekir.

**2. Senaryolar:**

| Senaryo | Eğitim | Test | Bölme |
|---|---|---|---|
| S1 PLAID içi | PLAID | PLAID | GroupKFold(5), grup = ev |
| S2 WHITED içi | WHITED | WHITED | Leave-one-device-out |
| S3 PLAID → WHITED | Tüm PLAID | Tüm WHITED | — |
| S4 WHITED → PLAID | Tüm WHITED | Tüm PLAID | — |
| S5 PLAID + WHITED → WHITED | PLAID + test cihazı hariç WHITED | O WHITED cihazı | Leave-one-device-out |

**Öznitelik setleri:** `olceksiz`, `olceksiz+mutlak`, `olceksiz+acilis`.

**Modeller:** Random Forest (300 ağaç, `class_weight="balanced"`) ve XGBoost (300 ağaç, derinlik 4, dengeli örnek ağırlıkları). `SEED = 0`, sonuçlar tekrarlanabilir. Toplam 3 set × 2 model × 5 senaryo = 30 sonuç.

**Metrikler:** doğruluk, makro F1 (üç sınıfın F1'inin düz ortalaması; az örnekli sınıfı da eşit sayar), sınıf başına duyarlılık.

**Çıktılar:**

| Dosya | Ne |
|---|---|
| `03_oznitelikler.csv` | Öznitelik tablosu (önbellek) |
| `03_aktarim_sonuclar.csv` | 30 satırlık sonuç tablosu |
| `03_aktarim_f1.png` | Senaryo × model × öznitelik seti makro F1 çubukları |
| `03_aktarim_karisiklik.png` | Üç karışıklık matrisi: S2 ölçeksiz, S2 ölçeksiz+açılış, S3 ölçeksiz+açılış |
| `03_oznitelik_uzayi.png` | THD–PF, h3–h5, P–crest düzlemlerinde iki veri seti (daire PLAID, üçgen WHITED). Aktarımın neden zorlaştığını gösteriyor |

---

## 10. `scripts/04_cooll_deneyi.py` — COOLL, gerçek 50 Hz testi (Deney 09)

**Sorular:**
- **A)** Boru hattı Fransa şebekesinden (230 V / 50 Hz, 100 kHz) gelen veride sorunsuz çalışıyor mu?
- **B)** Hiç görmediği bir cihazı ne kadar doğru tanıyor? Rastgele bölme ile cihaz bazlı bölme arasındaki fark ne?
- **C)** Açılış öznitelikleri açılış fazına ne kadar duyarlı? (Kullanıcı fişi rastgele bir anda takacak.)
- **D)** PLAID + WHITED ile eğitilen 3 sınıflı model, COOLL'daki saç kurutmaları tanıyor mu? (Üçüncü, bağımsız bir veri setinde aktarım testi.)

**Çalıştırma:** `python scripts/04_cooll_deneyi.py` (yol verilmezse `data/` altında COOLL klasörünü kendisi bulur; istersen `"data/COOLL Data"` gibi elle de verebilirsin, bkz. Bölüm 4). Çıktının tamamı `results/04_log.txt`'de.

### Öznitelik tablosu (`build_table`, `process_one`)
840 kayıt `multiprocessing.Pool(2)` ile iki çekirdekte paralel işleniyor (her 100 kayıtta ilerleme yazıyor). Önbellek: `04_cooll_oznitelikler.csv`. Her kayda normal özniteliklere ek olarak iki ölçüm daha ekleniyor (`turn_on_measures`):

- **`acilis_faz_derece`**: akımın ilk belirdiği an, gerilimin son yükselen sıfır geçişinden kaç derece sonra? 0° = sıfır geçiş, 90° = gerilim tepesi.
  - Kaba arama: periyot RMS'inin kararlı RMS'in %10'unu ilk aştığı periyot.
  - İnce arama: o periyottan bir önceki sıfır geçişten başlayıp |i|'nin kararlı tepenin %10'unu ilk aştığı **örnek**. (Tüm kayıtta eşik aramak, fan gibi küçük akımlı cihazlarda (~0.17 A) gürültü sıçramalarına takılıyordu, D-09.)
- **`anlik_tepe`**: ilk 10 periyottaki en büyük |i| / kararlı durumdaki tepe akım. `acilis_tepe` periyot RMS'ine bakıyor, bu tek bir örneğe bakıyor; yani daha keskin ama daha gürültüye açık.

### B) Sınıflandırma (`classification`)
Yalnızca tek cihazı olan tipler (PaintStripper, Planer, Router) çıkarılıyor; leave-one-appliance-out'ta test cihazı o tipin tek örneği olacağı için öğrenilemezler. Kalan 9 tip, 4 öznitelik seti (`olceksiz`, `+mutlak`, `+acilis`, `hepsi`) × 2 bölme (cihaz bazlı, rastgele 5-fold) ile RF'te test ediliyor.

Log'daki sonuç bunun neden önemli olduğunu gösteriyor:

| Öznitelik | Cihaz bazlı doğruluk | Rastgele doğruluk |
|---|---|---|
| ölçeksiz | 0.458 | 0.996 |
| hepsi | 0.590 | 0.999 |

Rastgele bölmede model aynı cihazın diğer 19 kaydını görüyor ve onu ezberliyor. Cihaz bazlı bölmede gerçek genelleme ölçülüyor.

### C) Açılış fazına duyarlılık (`phase_sensitivity`, `plot_phase`)
Her cihazın 20 kaydında öznitelik ne kadar değişiyor? Ölçü: **değişim katsayısı** CV = std / ortalama. CV = 0.01, değerin %1 oynadığı anlamına geliyor.

- Saç kurutmada `acilis_tepe` CV = **0.001**: açılış fazından neredeyse hiç etkilenmiyor. İyi haber, çünkü kettle'dan ayırmak için bu özniteliğe güveniyoruz.
- Lambada (dimmer'lı Lamp_1) `anlik_tepe` 0.26 ile 64.8 arasında oynuyor: gerilim tepesinde açılırsa kondansatör bir anda dolup dev bir darbe çekiyor.
- Bazı cihazlar (Drill_2, Lamp_1, Vacuum_cleaner_1/5) anahtar ne zaman kapanırsa kapansın akımı hep aynı fazda başlatıyor (faz yayılımı < 5°): içlerinde elektronik kontrol (yumuşak kalkış, dimmer) var.
- **Kontrol hesabı:** 50 Hz'de 1 ms = 18°. Gecikme açılış fazını belirliyorsa (ölçülen faz − 18° × gecikme) cihaz içinde sabit kalmalı. Dairesel std 28° çıkıyor; ölçülen fazlar 45°'lik dilimlere kabaca eşit dağılıyor (77–129 kayıt). Yani ölçüm mantıklı çalışıyor. Açılar dairesel olduğu için (359° ile 1° yakın) ortalama ve std karmaşık sayılarla hesaplanıyor.

### D) PLAID + WHITED → COOLL (`transfer`, `plot_transfer`)
`03_oznitelikler.csv`'deki (yalnızca `steady_ok` olan) kayıtlarla 3 sınıflı RF eğitiliyor, COOLL'daki HairDryer, Lamp ve PaintStripper cihazlarına uygulanıyor. Bu dosya yoksa bölüm atlanıyor; yani **önce 03 çalışmış olmalı**.

Log'dan: açılış öznitelikleriyle 4 saç kurutmadan 3'ü 20/20 doğru, Hair_drayer_1 ise 20/20 rezistif sanılıyor. `04_acilis_tepe_karsilastirma.png` nedenini gösteriyor: kettle'ı saç kurutmadan ayıran açılış tepesi farkı yalnızca %1–5 ve bazı saç kurutmalar bu aralığın kettle tarafına düşüyor.

**Çıktılar:**

| Dosya | Ne |
|---|---|
| `04_cooll_oznitelikler.csv` | 840 kaydın öznitelikleri (önbellek) |
| `04_cooll_siniflandirma.csv` | B bölümü sonuç tablosu |
| `04_cooll_karisiklik.png` | Cihaz bazlı, tüm öznitelikler karışıklık matrisi |
| `04_acilis_fazi_cihaz.csv` / `_ozet.csv` | C bölümü: cihaz ve tip bazında CV'ler |
| `04_acilis_fazi.png` | Dört cihazda açılış fazına göre anlık tepe ve acilis_tepe |
| `04_aktarim_cooll.csv` | D bölümü tahmin sayıları |
| `04_acilis_tepe_karsilastirma.png` | PLAID, WHITED ve COOLL saç kurutma/rezistif açılış tepeleri |
| `04_log.txt` | Konsol çıktısının tamamı |

---

## 11. `scripts/05_veri_tablosu.py` — 6 sınıflı ortak tablo (A, adım 1)

**Soru:** Üç veri setindeki 6 sınıfın kayıtlarını aynı hattan geçirip tek bir tabloya koymak. `train.py` ve bundan sonraki bütün deneyler bu tabloyu okuyor.

**Çalıştırma:** `python scripts/05_veri_tablosu.py` (önbellek varsa saniyeler sürer; `--yeniden` ile baştan hesaplar, ~3 dakika).

**Nasıl çalışıyor:**
1. `jobs()` bir üreteç: önce PLAID (iki grupta, çünkü PLAID önbelleği etiket kümesine göre ayrı dosyalarda tutuluyor ve eski 3 sınıflı önbellek yeniden kullanılsın istendi), sonra WHITED, sonra COOLL kayıtlarını `(veri seti, proje sınıfı, Record)` üçlüsü olarak veriyor. Proje dışı etiketler daha okunurken eleniyor.
2. `process_one(job)` bir kaydı `process_record` → `feature_vector` + `transient_features` ile tek satıra çeviriyor. Satırda öznitelikler dışında şunlar var: `dataset`, `label` (proje sınıfı), `orig_label` (veri setindeki ad), `group` (`"PLAID/house12"`, `"WHITED/Kettle/2000W"`, `"COOLL/Fan_1"`), `f_grid`, `region`, `steady_ok`, COOLL için `delay_ms`. İşlenemeyen kayıt `hata` sütunuyla yazılıyor ki sessizce kaybolmasın (1279 kayıtta 0).
3. `Pool(2)` ile iki çekirdekte paralel.
4. `class_summary` sınıf × veri seti tablosunu yazıyor. **Asıl sayı grup sayısı**, kayıt değil: cihaz bazlı değerlendirmede bir sınıfta 2 grup varsa, o sınıf test edilirken model yalnızca 1 gruptan öğrenmiş olur.
5. `plot_space`: iki öznitelik düzleminde 6 sınıf. Renk sınıf, işaret veri seti.

**Dikkat (grup):** PLAID'de grup = ev. Bir evde birden fazla sınıftan cihaz olabildiği için tablodaki "sınıf × grup" çiftleri 177, ama farklı grup sayısı 96. Cihaz bazlı bölmede bir ev bütünüyle ya eğitimde ya testte; bu da LOHO (leave-one-house-out) demek.

**Çıktılar:** `05_oznitelikler_6sinif.csv` (önbellek ve train.py'nin girdisi), `05_periyotlar.npz` (her satırın 256 noktalık temsilci gerilim ve akım periyodu; yeni bir öznitelik bütün hattı yeniden çalıştırmadan buradan hesaplanır, git'e girmez), `05_sinif_ozeti.csv`, `05_oznitelik_uzayi.png`, `05_log.txt`.

---

## 12. `src/train.py` — ölçüm aracı (A, adım 2; teori.md T-01)

**Bu bir script değil, bir modül:** Başka deneyler `from src.train import evaluate, summarize` ile kullanıyor. `python -m src.train` ile çalıştırınca 6 sınıflı temel çizgiyi (T-01) üretiyor.

**`evaluate(df, cols, model, split, seeds)`** — tek bir ayarı ölçer:
1. Sınıflar tam sayıya çevriliyor (`classes.index`), `X` = seçilen öznitelik sütunları, `groups` = `group` sütunu.
2. Her seed için bir bölücü kuruluyor (`make_splitter`):
   - `"cihaz"` → `StratifiedGroupKFold(5, shuffle=True, random_state=seed)`. **Group:** aynı grubun kayıtları hiçbir zaman ayrı katlara düşmez. **Stratified:** her katta sınıf oranları mümkün olduğunca korunur, yoksa bir katta hiç kettle olmayabilir. **shuffle + seed:** seed değişince hangi grubun hangi kata düştüğü değişir.
   - `"rastgele"` → `StratifiedKFold`; yalnızca karşılaştırma için.
3. 5 katın her birinde model eğitim kısmında eğitilip test kısmını tahmin ediyor. Katlar bitince her kaydın **tam bir** tahmini olmuş oluyor (`pred` dizisi).
4. Metrikler o seed için bütün tahminlerden hesaplanıyor: makro F1, doğruluk, yalnızca 50 Hz kayıtlarda doğruluk, sınıf bazlı F1, karışıklık matrisi (seed'ler boyunca toplanıyor).
5. Sonuç bir `Result` nesnesi: `per_seed` (seed başına satır), `per_class_f1`, `confusion`.

**`fit_predict`** — RF'te dengeli ağırlık modelin içinde (`class_weight="balanced"`); XGBoost'ta bu seçenek olmadığı için aynı şey `sample_weight` ile veriliyor.

**`summarize(result)`** — ortalama ± standart sapma ve **standart hata** (`std / √n_seed`). Std "tek bir çalıştırma ne kadar oynar", standart hata "ortalamaya ne kadar güvenebilirim". İki yöntemi karşılaştırırken ikincisi önemli (kural: fark > 2·√(sh₁² + sh₂²) ise gerçek).

**`main()`** — 4 öznitelik seti × 2 model × 2 bölme × 10 seed × 5 kat = 800 eğitim, ~7 dakika. Grafikleri çizip özet tabloyu yazıyor.

**Kodda doğrulanan bir şey:** Bölücünün gerçekten grupları ayırdığı test edildi (`set(train grupları) ∩ set(test grupları) = ∅`). Bunu kendin de yazmayı dene (`kavrama ve özümseme.md` Bölüm 4, madde 5).

**Çıktılar:** `06_temel_ozet.csv` (ayar başına ortalama/std/sınıf F1), `06_temel_seed.csv` (her seed'in ham sonucu), `06_temel_f1.png`, `06_temel_karisiklik.png`, `06_log.txt`.

**Sonradan eklenenler (D-10):**
- `load_table(with_cycles=False)`: 05'in tablosunu okur, hatalı satırları atar. `with_cycles=True` ile `(df, V, I)` döndürür; V ve I temsilci periyotlar (satır × 256), `05_periyotlar.npz`'den. npz'nin tabloyla aynı sırada olduğu (veri seti + rid) kontrol ediliyor; değilse hata veriyor.
- `add_fine_labels(df)`: `label_ince` sütunu. Şimdilik yalnızca saç kurutmanın düşük kademesi (h2/h1 > 0.3 → `sac_kurutma_dusuk`).
- `evaluate(..., fine=True)`: model ince etiketle eğitilir, tahminler `coarse_of` ile ana sınıfa çevrilip ana sınıflarla puanlanır. Sonuç `fine=False` ile birebir karşılaştırılabilir.

**Sonraki deneyler bunu nasıl kullanacak:** Yeni öznitelik tabloya sütun olarak eklenir, `evaluate(df, eski_sütunlar + yeni_sütunlar)` çağrılır, sonuç T-01'deki 0.900 ± 0.018 ile karşılaştırılır.

---

## 13. `scripts/07_rezistif_artik.py` — kettle ile saç kurutma (D-10)

**Soru:** Saç kurutmanın fan motoru, akımın gerilimle açıklanamayan kısmında (artık) görünüyor mu? Görünüyorsa kettle/saç kurutma ayrımı güçlenir mi?

**Çalıştırma:** `python scripts/07_rezistif_artik.py` (05'ten sonra, `05_periyotlar.npz` gerekli; ~5 dakika).

**Adımlar:**
1. `residual_table()`: `train.load_table(with_cycles=True)` ile tablo ve periyotlar, her satıra `resistive_residual`, sonra `add_fine_labels`. `07_artik_oznitelikler.csv`'ye yazılıyor.
2. `diagnose()`: rezistif kayıtlarda iki artığın medyanı ve eşdeğer faz kayması, veri seti bazında. Burada PLAID ve WHITED'ın ~4°'lik ölçüm faz hatası ortaya çıktı.
3. `plot_distributions()`: solda kettle ve yüksek kademe saç kurutmanın `artik_rho_lin` dağılımı (log), sağda rezistif yüklerin faz kayması.
4. `evaluate_sets()`: ikili problem (yalnız rezistif ve saç kurutma) ve 6 sınıf için `train.evaluate` ile öznitelik seti karşılaştırması, 10 seed.
5. `plot_pair()`: ikili sonuçlar, eylem-plani 3.5'teki karar kapısı bantlarıyla.

**Çıktılar:** `07_artik_oznitelikler.csv`, `07_sonuclar.csv`, `07_artik_dagilim.png`, `07_ikili_f1.png`, `07_log.txt`. Isınma işinin (ince etiket) sonucu: `07_ince_etiket.csv`.

## 13b. `src/openset.py` — "tanımadım" kapısı ve hiyerarşik çıktı (D-11)

Üç parça var. Hepsi eğitilmiş bir RF'nin **yanına** takılıyor, RF'nin kendisini değiştirmiyor.

**`GaussianGate(log_cols)`:** "Bu kayıt bilinen sınıfların bulutlarından birinin içinde mi?"
- `fit(X, y)`: Önce `log_cols` sütunlarına log1p (çarpık öznitelikleri yuvarlaklaştırmak için), sonra `StandardScaler` (her öznitelik ortalama 0, std 1). Her sınıf için ortalama `mu_` ve Ledoit–Wolf kovaryansının tersi `prec_` saklanıyor.
- `distances(X)`: her kayıt için her sınıfa Mahalanobis² mesafesi, (n, 6) matris. `einsum` tek satırda (x−μ)ᵀ P (x−μ)'yü bütün kayıtlar için hesaplıyor.
- `score(X)`: en yakın sınıfa olan mesafe. Büyükse yabancı.

**`decide(proba, classes, d2, d2_max, p_min, heater_p)`:** Olasılık ve mesafeden tek bir etiket üretiyor. Sıra önemli:
1. Mesafe eşiği aşılırsa → "tanımadım"
2. En yüksek olasılık `p_min`'in altındaysa → "tanımadım"
3. Kazanan kettle ya da saç kurutmaysa ve olasılığı `heater_p`'nin altındaysa → "rezistif ısıtıcı (muhtemelen X, %p)"
4. Değilse → sınıf adı

**`OpenSetClassifier`:** Demo için hazır paket. Dışarıdan eşik vermiyorsun, kendisi seçiyor.
- `fit(X, y_names, groups)`:
  1. Eğitim verisinde cihaz bazlı 5 katlı **iç** çapraz doğrulama. Her katta RF ve kapı eğitiliyor, dışarıda kalan cihazlar skorlanıyor ("oof" = out-of-fold: her kayıt, kendisini hiç görmemiş bir modelle skorlanmış).
  2. Bu oof skorlarından iki ölçünün ortalaması ve std'si (`norm_`). Birleşik skor = (−p_max standart) + (log d² standart).
  3. Eşik: bilinen kayıtlarda doğruluk taban − 5 puanın altına düşmeyecek **en küçük** eşik. Bilinmeyen veri hiç kullanılmıyor.
  4. RF ve kapı bütün eğitim verisiyle yeniden eğitiliyor.
- `predict(X)`: `decide` ile etiket, sonra birleşik skor eşiği aşanlar "tanımadım".
- `unknown_score(X)`: yalnızca birleşik skor (canlı demoda ekranda bir "yabancılık çubuğu" göstermek için).

---

## 13c. `scripts/08_tanimadim.py` — D-11

**Soru:** Model hiç görmediği bir cihazı fark edebilir mi? Kettle ↔ saç kurutma karışıklığı dürüst bir çıktıya çevrilebilir mi?

**Çalıştırma:** `python scripts/08_tanimadim.py` (05'ten sonra; ilk sefer yabancılar havuzunu da çıkardığı için ~15 dakika, sonra ~10 dakika). `--yeniden` havuzu baştan çıkarır, `--sadece-havuz` yalnızca havuzu çıkarıp durur.

**Adımlar:**
1. `build_pool()`: yabancılar havuzu. 05'in `jobs()` ve `process_one()` fonksiyonlarını kullanıyor (aynı ön işleme, aynı öznitelikler), yalnızca etiket listesi farklı. 05 bir modül değil script olduğu için `_load_05()` onu `importlib` ile yüklüyor. Paralel işçilerin onu bulabilmesi için `sys.modules`'e de kaydediyor (yoksa "Can't pickle" hatası). Her tipe `kind_of()` ile bir tür veriliyor: elektronik / motor / rezistif benzeri.
2. `scores()`: 10 seed × 5 kat. Her katta RF ve kapı eğitim cihazlarıyla eğitiliyor; test cihazları ve **bütün havuz** skorlanıyor. Havuz her katta skorlandığı için 5 katın ortalaması alınıyor (mesafe log ortamında).
3. `score_arrays(s, yöntem)`: üç skor: olasılık, mesafe, birleşik. `curve()` eşiği tarayıp eğriyi, `operating_point()` ≤ 5 puan kayıplı noktayı, `auroc()` AUROC'u veriyor.
4. Tip bazında yakalama oranları ve "yakalanamayan neye benzetildi" tablosu.
5. `leave_class_out()`: altı sınıftan biri eğitimden çıkarılıp yabancı yapılıyor (3 seed).
6. `hierarchical()`: `heater_p` 0.5 → 1 taranarak kettle ve saç kurutma kayıtlarının dört sonucu (emin-doğru, hiyerarşik, emin-yanlış, başka sınıf).
7. `demo_check()`: `OpenSetClassifier`'ın uçtan uca denemesi; eşiği kendisi seçtiğinde ne oluyor?

**Çıktılar:** `08_bilinmeyen_havuz.csv` (önbellek), `08_havuz_log.txt`, `08_calisma_noktasi.csv`, `08_tip_bazinda.csv`, `08_sinif_disarida.csv`, `08_hiyerarsik.csv`, `08_demo_paketi.csv`, `08_esik_egrisi.png`, `08_tip_bazinda.png`, `08_hiyerarsik.png`, `08_log.txt`.

## 13d. `src/events.py` — olay tespiti (D-12)

Canlı akışta "cihaz şimdi takıldı / çıkarıldı / kademesi değişti" diyen parça. Periyot periyot beslenir.

**Girdi hazırlığı:**
- `cycle_rms_blocks(i, fs, f_grid)`: akımı nominal periyot uzunluğunda bloklara bölüp her bloğun RMS'i. Sıfır geçişi gerekmiyor; MCU'da da en ucuz hesap bu.
- `to_log(rms)`: x = log(I_rms + I0), I0 = 10 mA. "İki katına çıktı" her seviyede aynı büyüklükte görünür.

**`CusumDetector`** (`update(x)` her periyotta bir kez çağrılır, `run(xs)` bütün diziyi verir):
1. İlk 5 periyottan taban μ.
2. Her periyotta iki kumbara: g⁺ = max(0, g⁺ + (x − μ) − ν), g⁻ = max(0, g⁻ − (x − μ) − ν). Kumbaraların en son boş olduğu periyot da tutuluyor.
3. Biri h'yi geçerse alarm. Olayın başlangıcı = o kumbaranın en son boş olduğu periyot + 1. Olay "bekleyen" listesine giriyor.
4. Bekleme: son 5 periyodun yayılımı ν/2'den küçük olunca (ya da 150 periyot geçince) oturdu. Yeni taban = bu 5 periyodun ortalaması.
5. Karar:
   - Son olaydan 150 periyot içindeyse ve kapama değilse → önceki olayla **birleştir** (iki kademeli açılış, yavaş hızlanan motor).
   - Yeni taban eskisine ν'den yakınsa → **sıçrama**, olay değil (laptopun kondansatör darbesi).
   - Değilse türünü `_classify` ile belirle: `acma`, `kapama`, `degisim`.
6. Değişim kanıtı yokken (iki kumbara da boş) taban yavaşça takip edilir (alpha = 0.02): ısınan rezistansın yavaş kayması alarm vermesin diye.

**`ThresholdDetector`**: CUSUM'un yerine tek kural: |x − μ| > h ise alarm. Oturma, birleştirme, sıçrama ve tür kuralları birebir aynı (CUSUM sınıfından miras). D-12'de demo için seçilen bu (h = 0.8).

**`Event`**: alarm, onset (başlangıç), settled (oturma; −1 = oturmadı), kind, before, after (log tabanlar). `delay` = alarm − onset.

**`oracle_events(rms)`**: değerlendirme için "doğru cevap"; kaydın tamamına bakar (canlıda kullanılamaz). Kurallar teori.md D-12'de.

---

## 13e. `scripts/09_olay_tespiti.py` — D-12

**Soru:** Olaylar ne kadar hızlı ve kaç yanlış alarmla yakalanıyor? CUSUM basit eşikten iyi mi?

**Çalıştırma:** `python scripts/09_olay_tespiti.py` (ilk sefer ham kayıtları okuduğu için ~5 dk, sonra önbellekten ~2 dk). `--yeniden` önbelleği baştan üretir.

**Adımlar:**
1. `build_cache()`: PLAID (11 sınıf), WHITED (hepsi) ve COOLL (hepsi, kapanış kesilmeden) kayıtlarının periyot RMS dizileri → `09_rms.npz`. Ham kayıtları `Pool(2)` ile paralel okur. Üst bilgiyi `gen_tee` ana süreçte toplar.
2. `oracle_events` ile her kaydın doğru olayları.
3. `evaluate(det, …)`: dedektörü her kayıtta çalıştırır, olayları eşleştirir (±3 periyot, en fazla 25 periyot gecikme). Eşleşmeyen alarmlar yanlış alarm.
4. `summarize`: yakalama, gecikme (ms), başlangıç hatası, tür doğruluğu, saatte yanlış alarm.
5. `sweep`: CUSUM (4 ν × 7 h) ve tek periyot eşiği (7 h).
6. Çalışma noktası seçimi, seçilenle sınıf bazında ve akım seviyesine göre tablolar.
7. Grafikler: `09_takas.png` (yakalama ve gecikme ↔ yanlış alarm), `09_ornekler.png` (kettle, laptop, süpürge, matkap üzerinde olaylar).

**Çıktılar:** `09_rms.npz` (önbellek), `09_kayitlar.csv`, `09_tarama.csv`, `09_calisma_noktasi.csv`, `09_sinif_bazinda.csv`, `09_seviye.csv`, `09_takas.png`, `09_ornekler.png`, `09_log.txt`.

## 13f. `src/hardware.py` — kartımızın benzetimi (D-13)

**`Board`** bir veri sınıfı: kartın bütün sayıları alan olarak duruyor (vref, bits, vbias, sens_per_turn, turns, gain_hi, v_center, v_scale, noise_lsb, extra_noise_lsb, margin, gain_err). Bir sayıyı değiştirip aynı deneyi yeniden çalıştırmak için `Board(turns=1)` gibi yazmak yeterli.

- `lsb`, `amps_per_lsb`, `full_scale_peak(gain)`: kağıt üstü hesaplar (bir basamak kaç mA, kanal kaç amperde taşar).
- `_adc(volts)`: gerilime gürültü ekle (LSB cinsinden), en yakın tam sayıya yuvarla (kuantalama), 0–4095'e kırp (taşma).
- `measure_current(i, n_per_cycle)`:
  1. Akımı iki kanalda koda çevir: ×1 = Vbias + i·s, ×8 = Vbias + i·s·8·(1 + gain_err).
  2. Kodları geri ampere çevir. ×8 için yazılım 8'e bölüyor; gerçek kazanç farklıysa (`gain_err`) hata buradan giriyor.
  3. Her periyot için: ×8'in kodları aralığın %95'inin içindeyse ×8, değilse ×1. MCU'nun yapacağı seçim bu.
- `measure_voltage(v)`: ZMPT + bölücü ölçeği, aynı ADC.
- `record(v, i, fs, f_grid)`: açık veri kaydını uçtan uca karttan geçirir: RC filtre (ADC'den önce, kaydın kendi hızında) → `resample_poly` ile periyot başına 256 örnek → ADC ve kanal seçimi. Dönen veri `process_record(..., apply_hw_filter=False)` ile işlenir (filtre zaten uygulandı).

---

## 13g. `scripts/10_donanim_benzetimi.py` — D-13

**Soru:** Kartımızın 12 bitlik ölçümü sınıflandırmayı bozar mı? Ne kadar küçük akımı ölçebiliriz?

**Çalıştırma:** `python scripts/10_donanim_benzetimi.py` (~7 dk; Bölüm B'nin tablosu önbellekten okunursa ~4 dk). `--yeniden` Bölüm B'yi baştan işler.

**Adımlar:**
1. Kartın sayıları ve sıfır yükte gürültü tabanı yazdırılır.
2. **Bölüm A** (`part_a`, `quantized_features`): 05'in temsilci periyotları 9 akım seviyesine ölçeklenir, 10 periyot tekrarlanıp karttan geçirilir, ortalanır, öznitelikler yeniden hesaplanır. Öznitelik hataları ve "temizle eğit, karttan geçmişle test et" makro F1'i (3 seed). Ek gürültüyle (+2, +5 LSB) tekrar.
3. `plot_levels`: hata ve F1'in akım seviyesine göre grafiği (`10_seviye.png`).
4. **Bölüm B** (`part_b`, `process_board`): 05'in `jobs()`'ı ile bütün ham kayıtlar `Board.record` üzerinden işlenir → `10_oznitelikler_kart.csv`. Sonra `train.evaluate` ile temiz ve kart tablosu karşılaştırılır (5 seed), kanal kullanımı yazılır.

**Çıktılar:** `10_seviye.csv`, `10_gurultu.csv`, `10_seviye.png`, `10_kanal.csv`, `10_kart_ozet.csv`, `10_oznitelikler_kart.csv` (önbellek), `10_log.txt`.

## 13h. `src/calibration.py` — kalibrasyon (D-14)

**`Calibration`**: kartın "kimlik kartı". Üç kanal merkezi (`i1_center`, `i8_center`, `v_center`, volt), iki ölçek (`k_i`, `k_v`), ×8'in gerçek kazancı (`gain8`) ve faz modeli (`phase` = (a, b, c), e(h) = a/h + b + c·h derece). `Calibration.nominal(board)` kalibrasyonsuz hali verir (tasarım değerleri).

**Ölçüm sırasında** (her kayıtta):
- `convert(c1, c8, cv, board, cal)`: ham kodlardan volt ve amper. Merkezler çıkarılır, ×8 `gain8`'e bölünür, periyot başına kanal seçilir (kart benzetimindeki kural), ölçekler uygulanır.
- `correct_phase(v_cycle, cal)`: 10 periyot ortalamasından sonra **gerilimin** 1–15. harmonikleri +e(h) döndürülür. Neden gerilim: D-14 üçüncü Sezgi kutusu.

**Kalibrasyon sırasında** (kart gelince bir kez):
1. `step_offsets(c1, c8, cv, …)`: sıfır yük kaydı. Kodların ortalaması → merkezler. Gerilimde tam periyot sayısı üzerinden ortalama alınır (yarım periyot kalırsa ortalama sıfır çıkmaz).
2. `step_gain8(c1, c8, …)`: lamba kaydı, iki kanal birlikte. ×8 kanalın (kazançla bölünmemiş) değerinin ×1'e oranı, tek parametreli en küçük kareler: Σxy / Σx² (D-10'daki ĝ'nin aynısı).
3. `step_kettle(v_cycle, i_cycle, ref_vrms, ref_irms, cal)`: kettle'ın temsilci periyodu ve wattmetrenin okumaları. Ölçekler = referans / ölçülen. Faz: gerilimde temelin %0.3'ünden büyük harmoniklerde ∠I_h − ∠V_h. Ağırlık (V_h/V_1)². 3 ya da daha fazla nokta varsa a/h + b + c·h uydurulur, yoksa yalnız b. İkinci dönen değer ölçülen noktalar (grafik için).

**`Board`'a eklenenler (`src/hardware.py`):** kusur alanları (`i1_offset_lsb`, `i8_offset_lsb`, `v_offset_lsb`, `sens_err`, `v_scale_err`, `resp_i`, `resp_v`) ve `codes(v, i, fs)`. Kusurlu kartın üç kanalının ham kodlarını verir. Frekans yanıtı sapmaları FFT ile uygulanıyor (`_apply_resp`; yanıt dizisi önbellekte tutuluyor, yoksa yavaş).

---

## 13i. `scripts/11_kalibrasyon.py` — D-14

**Soru:** Kusurlu bir kart üç kayıtla ne kadar iyi kalibre edilir? Güç hatası ≤ %3 olur mu?

**Çalıştırma:** `python scripts/11_kalibrasyon.py` (~10 dk). Önbellek yok.

**Adımlar:**
1. `make_board(rng, k)`: `KUSURLAR` aralıklarından rastgele kusurlu kart ve harmonik başına gerçek faz hatası (değerlendirme için).
2. `calibrate(board, v_ref, rng)`: üç kalibrasyon kaydını sanal olarak üretir. Gerilim gerçek bir COOLL dalgası; kettle akımı = gerilim / 30 Ω, lamba = gerilim / 575 Ω; wattmetre okumalarına ±%1 hata eklenir. Sonra `calibration` adımları çağrılır.
3. `measure(board, cal, v, i)`: bir periyodu 10 kez tekrarlar, karttan geçirir, çevirir, ortalar, gerilimin fazını düzeltir.
4. Her kart için 300 rastgele cihaz periyodu, kalibrasyonsuz ve kalibrasyonlu → `errors()`: I_rms, P (%), PF, temel faz, THD, h3/h7 faz hataları.
5. Kettle hedefi: kalibrasyonda kullanılmayan bir WHITED gerilimi ve 45 Ω ile `artik_faz`.
6. Sınıflandırma: 6 kart, 1279 periyodun hepsi; temiz veriyle eğitilmiş RF, karttan geçmişle test (faz öznitelikleri ile ve onlarsız).
7. Grafikler: `11_hatalar.png` (kutu grafikleri), `11_faz_ornek.png` (bir kartta gerçek faz hatası, model ve kettle'ın ölçtüğü noktalar).

**Çıktılar:** `11_kartlar.csv` (kart başına kusurlar ve kestirimler), `11_hatalar.csv`, `11_ozet.csv`, `11_siniflandirma.csv`, `11_hatalar.png`, `11_faz_ornek.png`, `11_log.txt`.

## 13j. `src/protocol.py`, `src/receiver.py`, `firmware/smartplug_firmware/Core/Inc/protocol.h` — kart ile bilgisayar (T-02)

**`protocol.py`: format.** Dosyanın başındaki tablo formatın kendisi.
- `encode(type, flags, sample_index, data)`: paket baytları (simülatör ve testler için; firmware'deki karşılığı `pkt_build_normal`).
- `choose_gain(x1, x8)`: MCU'nun yapacağı kanal seçimi, bir tampon için.
- `crc16`: tablolu, hızlı CRC; `crc16_ccitt` aynı hesabın okunması kolay hali.
- **`Parser.feed(chunk)`** (durum makinesi): gelen baytları tampona ekler, sonra döngüde:
  1. `A5 5A`'yı ara; öncesindeki baytları "atlanan" say.
  2. Başlık yeterince geldiyse oku. Tür ya da örnek sayısı anlamsızsa, bu yanlışlıkla sync'e benzeyen bir bayt çiftidir: 1 bayt ilerle.
  3. Paketin tamamı gelmediyse bekle (bir sonraki `feed`).
  4. CRC tutmazsa 1 bayt ilerle (bir sonraki sync'i aramak için).
  5. Tutarsa paketi çıkar; örnek indeksindeki boşluğu "kayıp örnek" olarak say.

**`receiver.py`: bilgisayar tarafı.**
- `to_physical(pkt, board, cal)`: kodları volta ve ampere çevirir. Paketin GAIN8 bitine göre ×1 ya da ×8 merkezini ve kazancını kullanır (`calibration.convert`'in paket başına karşılığı).
- `Stream`: paketleri sürekli akışa ekler, kopma yerlerini (`breaks`) tutar.
- `save_recording` / `load_recording`: ham paketleri `.npz`'ye yazar/okur (+ açıklama ve istatistik).
- `read_packets(port, seconds)`: pyserial ile okur.
- `synthetic_bytes` + `self_test`: kart olmadan kendini sınama (kayıp, bozuk bayt, çöp).
- Komut satırı: `test`, `izle`, `kaydet`, `oku`.

**`firmware/smartplug_firmware/Core/Inc/protocol.h`: C tarafı.** `pkt_crc16`, `pkt_choose_gain` ve `pkt_build_normal`; dosyanın başında DMA geri çağırmalarına nasıl bağlanacağı yazılı. Kalibrasyon paketi aynı mantıkla, örnek başına 3 kanal.

## 13k. `src/simulator.py` — kartın yerine geçen benzetici (T-03)

- `make_clip(record)`: ham kaydı RC filtreden geçirir, sıfır geçişlerinden 256 örneklik periyotlara böler (`V`, `I`). Kararlı bloktan sonrasını atar, cihazın gerçekten açıldığı periyodu (`onset`) bulur.
- `ClipPool`: 05 tablosundan sınıfa göre rastgele kayıt seçer. Veri seti ve grup filtresi alır (`groups` ya da `exclude_groups`; canlı demoda modelin görmediği cihazları seçmek için). Okunanları bellekte tutar.
- `parse_scenario("laptop:10,bos:3")` → `[("laptop", 10.0), ("bos", 3.0)]`
- `cycles(adımlar, havuz)` (üreteç): her adımı periyotlara çevirir. Cihaz adımında önce kaydın kendisi, sonra kararlı 10 periyot küçük oynamayla. `bos` adımında akım 0. `segments` listesine doğruluk tablosunu yazar.
- `packets(periyotlar, board)`: her periyodu `Board.codes` ile ADC kodlarına çevirir, `choose_gain` ile kanal seçer, `protocol.encode` ile paketler. `cal_mode=True` ise 3 kanallı kalibrasyon paketi.
- `stream_bytes(...)`: baytlar; `drop` ve `corrupt` ile kayıp ve bozulma eklenebilir.
- `SimSerial`: pyserial'in `read(n)` arayüzünü taklit eder. O ana kadar gönderilmiş olması gereken baytları verir (gerçek zamanlı ya da `speed` kat hızlı). Canlı hat port yerine bunu alacak.
- `simulate_to_file(yol, ...)`: alıcının kayıt biçiminde (`.npz`) yazar, doğruluk tablosu `meta["gercek"]`'te.
- `truth_events(segments)`: senaryodan beklenen olaylar (`acma`, `kapama`, `degisim`).
- `self_test()`: senaryo → bayt → `Parser` → `Stream` → olay tespiti → doğruluk tablosuyla karşılaştırma.

## 13l. `src/live.py` — canlı hat (T-04)

- `holdout_groups(df, per_class=2)`: her sınıftan rastgele 2 cihaz; dürüst demo için eğitime girmezler.
- `train_model(exclude_groups)`: 05 tablosuyla `OpenSetClassifier` eğitir (31 öznitelik). `results/canli_modeller/`'e önbelleğe alır; ilk seferde ~1 dk, sonra anında.
- `LivePipeline` (asıl iş burada):
  - `feed(paketler)` → mesaj listesi. Paket kaybını öncekinin kopyasıyla doldurur, geç ya da tekrar gelen paketi atar.
  - `_cycle(k, v, i)`: periyodu tampona (son 30 s) koyar, RMS'i dedektöre verir. "kapama" → `ÇIKARILDI` mesajı. "acma"/"degisim" → karar zamanını (`due`) bekleme listesine ekler.
  - `_classify(olay)`: pencere = açılıştan 10 periyot önce … şimdi. `process_record` → `feature_vector` + `transient_features` → `clf.predict`. Eksik (NaN) öznitelik eğitim medyanıyla doldurulur.
  - `_status`: son 1 s'nin I, V, P değeri (`--durum` ile).
- `run(kaynak, hat)`: `read(n)` yapan her şeyle çalışır (pyserial ya da `SimSerial`).
- `replay(paketler, hat)`: kayıtlı paketleri bekleme yapmadan oynatır.
- `evaluate(n_steps)`: dışarıda tutulan cihazlarla rastgele senaryo; olay bulma, doğruluk, gecikme.
- Komut satırı: `sim`, `port`, `dosya`, `degerlendir`.

## 13m. `src/collect.py` — veri toplama aracı (T-05)

- `main()`: her tekrar için Enter bekler, `record_once` ile kaydeder, `check` ile kontrol eder. Sorun varsa sorar, sonra `save_recording` + `append_index`.
- `record_once(kaynak, once, acik, sonra)`: süre boyunca baytları okuyup `Parser`'a verir. Zamanı gelince ekrana (bip sesiyle) "TAK" ve "ÇIKAR" yazar, alt satırda geri sayım gösterir.
- `check(paketler, istatistik, expect_on)`: `Stream` ile volta/ampere çevirir, periyot RMS'i → `ThresholdDetector`. Açılış ve kapanış anı, açıkken I ve P (açılıştan 25 periyot sonra, kapanıştan 5 periyot önce). Uyarılar: açılış/kapanış yok, birden fazla olay, veri kaybı, CLIP, OVERRUN. Sıfır yükte gürültü tabanı.
- `PortSource` (pyserial) ve `SimSource` (her tekrarda simülatörden "boş → cihaz → boş").
- `next_rep`: klasördeki son tekrar numarasından devam eder (araç kapanıp açılsa da numaralar çakışmaz).
- `iter_records(root)`: `kayitlar.csv`'deki sorunsuz kayıtları `Record` olarak verir (`dataset="KENDI"`, grup `KENDI/<cihaz>`). 05 tablosuna eklemek için.
- `python -m src.collect ozet`: sınıf, cihaz ve kademe başına kayıt sayısı, medyan I ve P.

## 13n. `scripts/12_blond.py` ve `loader.iter_blond` — BLOND-50 (D-15)

- `loader.blond_appliances(xlsx)`: cihaz listesini (hangi ünitenin hangi soketinde hangi tarihler arasında hangi cihaz) tabloya çevirir.
- `loader.iter_blond(kök, paths, apps)`: her 15 dakikalık dosyada her soketin akımını okur, ofseti çıkarır.
  - Hiç açılmayan soketi atlar (en büyük RMS < taban + 0.08 A).
  - "Kapalı" seviyesini soketin kendi tabanının 2.5 katı alır (D-15'teki düzeltme).
  - Her "açma" olayı için açılıştan 3 periyot önce başlayan 6 s'lik bir `Record` verir.
- `12_blond.py kes`: bütün dosyaları 3 işlemciyle tarar.
  - Açılış kesitleri `iter_blond`'dan gelir.
  - Kararlı kesitler `_steady` ile alınır: saatte bir, dosyanın ortasından 6 s, akım ≥ 0.1 A ve en büyük/en küçük RMS < 1.5.
  - Hepsi `results/12_blond_kesitler.npz`'ye yazılır. Yalnızca numpy, pandas, openpyxl ve h5py gerekir.
- `12_blond.py analiz`:
  - `features()` → `12_blond_oznitelikler.csv` (önbellek).
  - Cihaz başına en fazla 10 açılış.
  - Deney A: 05 ile eğitilmiş `OpenSetClassifier` → BLOND laptopları.
  - Deney B: 05 + BLOND ile `train.evaluate`.
  - Deney C: proje dışı cihazlar.
  - A2/C2: kararlı kesitler, `olceksiz+mutlak` ile.
  - Grafik `12_blond.png`.

## 13o. `src/calibrate.py` — kalibrasyon aracı (T-06)

- `run(kaynak, board, ref_v, ref_r, ref_i)`: üç adım.
  1. **Sıfır yük:** `CMD_CAL` gönderir, 3 s kaydeder. Kalibrasyon paketi geldiyse `step_offsets` ve gürültü (LSB). Gelmediyse yedek yol: ×8 ve V ofseti normal paketlerden.
  2. **Lamba:** yalnızca kalibrasyon modunda. `step_gain8`. ×8 taşıyorsa ya da akım çok küçükse uyarır.
  3. **Kettle:** `CMD_NORMAL` gönderir, kaydeder. Yedek yolda ×1 ofsetini buradan alır. Multimetre değerlerini sorar, `measure` ile temsilci periyotları çıkarır, `step_kettle` ile ölçekleri ve fazı hesaplar. Öncesi ve sonrası ölçümleri de raporlar.
- `measure(paketler, board, cal)`: `Stream` → `process_record` → `correct_phase` → V, I, P, PF.
- `report(rapor)`: kalibrasyonsuz ↔ kalibrasyonlu ↔ referans tablosu, faz modeli, uyarılar.
- Kaynaklar: `PortSource` (seri port, komut gönderir), `SimSource` (kusurları bilinen sanal kart; saf dirençli 2 kW kettle), `Replay` (daha önce kaydedilmiş `sifir/lamba/kettle.npz`).
- `main`: sonucu `kalibrasyon/kal_<tarih>.json`'a yazar (`calibration.save_json`). Ham kayıtlar `kalibrasyon/<tarih>/`'e gider; `--kayitlar` ile yeniden hesaplanabilir.

## 13p. `panel.py` — kontrol paneli (Streamlit)

Bütün araçları tarayıcıdan düğmeyle çalıştırmak için. Kendi hesabı yok; yalnızca `src/` içindeki fonksiyonları çağırıyor. Kurulum `pip install -r requirements.txt`, çalıştırma `python -m streamlit run panel.py`. Kullanım kılavuzu: `panel-kullanim.md`.

- **Eğitim ve değerlendirme:** `train.evaluate` + `summarize`. Model (RF/XGB), öznitelik seti, bölme (cihaz/rastgele) ve tohum sayısı seçilir. Makro F1'in altında T-01'in 0.900'ı hatırlatılır; sınıf F1'lerini ve karışıklık matrisini çizer.
- **Tek kayıt:** Kayıt seçilir, `simulator._records` ile ham kayıt okunur, `process_record` + öznitelikler çıkarılır. `live.train_model([o cihaz])` ile model o cihaz hariç eğitilir (dürüst). Açılış anı, temsilci periyot, V-I eğrisi, sınıf olasılıkları ve yabancılık skoru gösterilir.
- **Canlı demo:** `simulator` + `live.LivePipeline` + `replay`. Senaryo yazılır; akımın RMS'i, gerçekte takılı olduğu bantlar (mavi yazı) ve canlı hattın kararları (siyah yazı, `human`) tek grafikte, altında lejant. Mesajlar ham metin olarak değil, `Message` alanlarından (`kind`, `p_w`, `duration_s`, `energy_wh`, `latency_s`) kurulan bir tabloda: zaman, olay, cihaz, güç, açık kalma, enerji, tanıma süresi. Altında `pipe.sessions`'tan güç ve enerji tablosu ve aylık fatura hesabı (13q).
- **Testler:** `receiver.self_test`, `simulator.self_test`, `calibrate --sim`. Çıktıyı yakalayıp Geçti ya da Kaldı gösterir.
- **Kayıtlar:** `kayitlar/kayitlar.csv` özeti (T-05) ve `kalibrasyon/kal_*.json` dosyaları (T-06).
- **Görünüm (12 Aralık):** Ekranda belge kodu (T-xx, D-xx), emoji ve uzun açıklama yok; ayrıntılar `panel-kullanim.md`'de. `human(label)` modelin ham cevabını ekrana çevirir: `UNKNOWN` → "tanınmadı", "rezistif ısıtıcı (muhtemelen sac_kurutma, %54)" → "ısıtıcı (saç kurutma olabilir)". Grafiklerin ortak stili dosyanın başında tek `plt.rcParams.update` ile; renkler ve tema `.streamlit/config.toml`'da. Hesap çağrıları değişmedi.
- **Dil (12 Aralık):** Sağ üstte English (varsayılan) / Türkçe. Her metin `tx("türkçe", "english")` çiftiyle yazılı; sınıf adları `NAMES_TR` / `NAMES_EN`. `src/alerts.py`'den gelen Türkçe uyarı ve davranış metinleri `msg_en()` ile kalıp eşleştirerek çevriliyor (bilinmeyen biçim olduğu gibi kalır). Widget anahtarlarının sonunda dil eki var (`_en` / `_tr`): dil değişince seçim kutuları yeni dilde baştan kurulur, eski dilin etiketinde takılı kalmaz.
- **Düzen (12 Aralık, ikinci tur):** Başlık küçük bir satır; veri seti sayıları kutucuk (pill) olarak. Canlı demo ayarları `st.container(border=True)` içinde iki satır: (1) hazır senaryo, tohum, yatay uyarı süresi seçimi; (2) onay kutuları, `seq_html(scen)` ile renkli dizi önizlemesi ve sağda `▶ Play` (`wide_button`). Ham senaryo metni kartın altındaki kapalı "Edit raw sequence" bölümünde; önizleme metni `st.session_state[scen_key]`'den okuduğu için metin değişince hemen güncellenir. Kart ile sonuçlar arasında tek `st.divider()`. Aynı kart düzeni Eğitim ve Tek kayıt sekmelerinde de var: ayarlar ve sağda `wide_button` tek satırda, altında kısa bir not; eğitim sonuçlarının üstünde kullanılan ayarlar `pills()` ile kutucuk olarak. Pill stilleri dosyanın başındaki CSS bloğunda; tema `.streamlit/config.toml`'da değişmedi.
- Streamlit her tıklamada betiği baştan çalıştırır. Sonuçların kaybolmaması için seçimler `st.session_state`'te tutulur; ağır hesaplar `st.cache_data` / `st.cache_resource` ile önbellekte.

## 13q. `src/energy.py` ve canlı hattın enerji sayacı — güç, enerji, fatura (T-07)

- `energy.py` küçük ve bağımsız:
  - `cycle_power(v, i)`: bir periyodun aktif gücü, `mean(v·i)`.
  - `monthly(p_w, saat, tarife, gün)`: `(kWh, TL)`.
  - `TARIFE_TL_KWH = 3.24`, `GUNLUK_SAAT` (sınıf başına varsayılan günlük kullanım), `default_hours(label)`, `class_of(label)` ("rezistif ısıtıcı (muhtemelen sac_kurutma, %52)" → `sac_kurutma`).
  - `python -m src.energy`: kendini sınama (2300 W'lık direnç, saf bobinde 0 W, 30 kWh hesabı).
- `live.LivePipeline` içinde:
  - `_cycle`: her periyotta `total_j += p/50`; takılı bir cihaz varsa `sess["j"]`'ye de ekler (gerilimin karesini de toplar, ortalama gerilim için).
  - Açılma olayı gelince, oturum yoksa `_open_session(onset)`: açılıştan tespite kadar geçen periyotların enerjisini tampondan (`self.cyc`) ekleyerek sayacı başlatır. Kademe değişiminde (oturum varken) yeni oturum açılmaz.
  - Kapanma olayında `_close_session(off)`: kapanış anından sonra sayılmış periyotları çıkarır; süre, ortalama güç, Wh ve gerilimi `self.sessions`'a ekler ve ÇIKARILDI mesajına yazar.
  - `open_session()`: akış bittiğinde hâlâ takılı cihazın o ana kadarki değerleri (panel "hâlâ takılı" diye gösterir).
  - `_status` mesajına toplam Wh eklendi.
- Panelde fatura tablosu `st.data_editor`: güç ve günlük saat elle değiştirilebilir; kWh ve TL her değişiklikte yeniden hesaplanır. Aynı cihaz birden çok kez takıldıysa ortalama gücü alınır.

## 13r. `scripts/16_gerilim.py` — gerilim karışıklığı (D-16)

- `load()`: 05'in tablosu ve temsilci periyotları (`load_table(with_cycles=True)`). Gerilim, periyodun RMS'inden (`vrms`); 170 V'un altı "~120 V" bandı. Gerilimi kaydedilmemiş tek kayıt (COOLL/Fan_2, rid 141) 230 V sayılıyor. Yeni sütunlar: `g = p/V²`, `b = q1/V²`, `y = irms/V`.
- `exp_a`: sınıf × bant tablosu (kayıt ve cihaz sayısı).
- `exp_b` (sızıntı): her sınıfın **içinde**, iki bantta da ≥ 5 cihazı olan sınıflarda, öznitelik setinden şebekeyi tahmin eden RF; cihaz bazlı 5 kat, 3 seed, dengeli doğruluk. İlk sürüm bütün sınıfları birlikte kullanıyordu ve yanıltıcıydı: laptopların hepsi 120 V olduğu için model sınıfı tanıyıp şebekeyi "biliyordu".
- `exp_c`: `train.evaluate(..., keep_predictions=True)` ile 5 öznitelik seti; aynı tahminler hem bütün kayıtlarda hem yalnız 230 V kayıtlarda puanlanıyor. Seed'ler bütün setlerde aynı bölmeleri ürettiği için fark seed başına alınıyor (`16_fark.csv`).
- `python scripts/16_gerilim.py sekil`: deneyi tekrar çalıştırmadan şekli CSV'lerden çizer.

## 13s. `src/alerts.py` — ısıtıcı güvenliği (T-08)

- `Rules`: bütün eşikler tek yerde.
  - `gap_s` 180, `power_tol` 0.25, `cont_max_s` 600, `session_max_s` 1800, `min_cycles` 3, `repeat_s` 600.
  - Davranış eşikleri: `iron_on_max_s` 90, `kettle_on_max_s` 360.
  - Fizik kuralı: `res_pf_min` 0.97, `res_thd_max` 0.10, `res_p_min` 500.
  - `scaled(k)`: demo için uyarı sürelerini kısaltır; termostatın süreleri değişmez.
- `is_heater(label)` ve `looks_resistive(pf, thd, p, rules)`: ikisinden biri doğruysa ısıtıcı.
- `HeaterWatch`:
  - `on_message(m)`: TAKILDI, DEĞİŞTİ ve ÇIKARILDI mesajlarını izler.
    - Isıtıcı kapandıktan sonra ≤ `gap_s` içinde benzer güçte açılırsa `Episode.cycles += 1`. Yalnızca 2. döngüde ve `min_cycles`'ta bilgi mesajı yazar, ekran dolmasın diye.
    - Isıtıcı olmayan bir cihaz takılırsa oturum kapanır.
  - `tick(t)`: saniyede bir. R1 ve R2'yi kontrol eder; `gap_s` dolunca oturumu kapatır ve özet yazar.
  - `finish(t)`: akış bitince süren oturumun özeti.
  - `current(t)`: süren oturumun durumu.
- `behavior(ep, t, rules)`: kettle / ütü / oda ısıtıcısı / uzun kesintisiz / belirsiz.
- `python -m src.alerts`: sahte mesajlarla 5 kontrol (< 1 s, model gerekmez).
- **Canlı hatta (`live.py`):**
  - `LivePipeline(rules=…, alerts=True)`.
  - `_cycle` sonunda izleyiciye mesajları ve saniyede bir zamanı veriyor; dönen uyarılar `Message(kind="uyari"|"bilgi")` olarak akışa katılıyor.
  - `replay` sonunda `finish()`.
  - TAKILDI mesajı artık `pf` ve `thd` de taşıyor.
- **`live._follow_merge`:** dedektör bir açılışa ikinci adımı birleştirirse (`events.merge`, 3 s) sınıflandırmayı erteler ya da yeniden yapar (DEĞİŞTİ).
- **`preprocess.steady_state_slice(min_level_frac)`:** canlı hat 0.5 ile çağırıyor; blok, son 10 periyodun ortanca RMS'inin yarısından düşük olamaz (T-10; ilk sürümde referans en yüksek RMS'ti). 05 tablosu 0 ile (eski davranış).
- **`simulator.THERMO`:** senaryoda `utu:2400` ya da `isitici:2400`. Aynı rezistif klip, termostat desenine göre açılıp kapanır; `Segment.tag` döngülerin aynı cihaza ait olduğunu söyler.
- **`scripts/17_uyari.py`:** 7 senaryo × 3 tohum. Uyarı zamanları, döngü sayıları, davranış tahminleri (`17_uyari.csv`, `17_uyari.png`).

---

## 13t. `scripts/18_plaidsiz.py` — PLAID'siz eğitim (D-17)

- Tabloyu ve gerilim bandını `16_gerilim.load()`'dan alıyor (170 V altı "~120 V").
- Bölme yalnızca 230 V kayıtlar üzerinde yapılıyor (`StratifiedGroupKFold`, gruplar = cihaz). Her test katı için üç model eğitiliyor:
  - `hepsi`: 230 V eğitim katları + bütün 120 V kayıtlar,
  - `plaidsiz`: yalnızca 230 V eğitim katları,
  - `yalniz_120`: yalnızca 120 V kayıtlar.
- 120 V kayıtlar hiçbir zaman test katında olmadığı için eğitime hepsini eklemek sızıntı yaratmıyor: test cihazları başka veri setlerinden.
- Üç model aynı test katlarında ve aynı seed'le sınandığı için farklar seed başına eşleştirilerek veriliyor.
- `python scripts/18_plaidsiz.py sekil`: şekli CSV'den yeniden çizer.

## 13u. 230 V canlı demo ve BLOND laptopları (T-09)

- **`live.group_vrms()`:** 05'in temsilci periyotlarından her cihazın (grubun) ortanca şebeke gerilimi. `lru_cache` ile bir kez hesaplanıyor. Gerilimi kaydedilmemiş tek COOLL kaydı 230 V sayılıyor (D-16).
- **`live.holdout_groups(df, 2, seed, only_230=True)`:** her sınıfta yalnızca 170 V üstü cihazlardan 2 tane çekiyor. `simulator.BLOND_230`'daki sınıflar (laptop) atlanıyor; onlar BLOND'dan gelecek. `only_230=False` iken kod yolu eskisiyle birebir aynı, yani aynı tohum aynı cihazları seçiyor.
- **`live.demo_pool(hold, seed, only_230)`:** simülatörün havuzu. 230 V modunda `hold` (ya da hold boşsa bütün 230 V cihazlar) ve `blond_labels=BLOND_230`.
- **`simulator.ClipPool(blond_labels=("laptop",))`:**
  - `_blond_index` BLOND açılış kesitlerini (`results/12_blond_kesitler.npz`, `tur == "acilis"`) cihaz modeline göre grupluyor.
  - `pick("laptop")` önce cihazı, sonra o cihazın bir açılışını rastgele seçiyor.
  - `blond_clip(k)` kesiti `loader.Record`'a (6.4 kHz, 50 Hz) çevirip diğer veri setleriyle aynı `make_clip`'ten geçiriyor: RC filtre, sıfır geçişi, 256 örneğe yeniden örnekleme.
- **`live.evaluate(n, seed, only_230=True)`:** T-04 ölçümünün 230 V sürümü. Sınıf listesi tablo ve BLOND havuzunun birleşimi.
- **`LivePipeline`'da `"birlesim"`:** `_follow_merge` çoktan sınıflandırılmış bir olayı yeniden sıraya koyarken türünü `"birlesim"` yapıyor. Sınıflandırma aynı cevabı verirse mesaj akışa eklenmiyor.
- **`alerts.Rules.heater_p_min` (250 W):** sınıflandırıcı "ısıtıcı" dese bile bu gücün altındaki cihaz ısıtıcı sayılmıyor.

## 13v. Karar zamanlaması (T-10)

- `LivePipeline._cycle`: bekleyen bir olayın zamanı gelince `_classify(ev, k, k0, may_wait=k < ev.onset + MAX_WAIT)` çağrılıyor.
- `_classify`, `process_record`'un bulduğu kararlı blok pencerenin sonunda değilse (`p.steady.stop < len(p.I) - 1`) ve beklemeye izin varsa `None` döndürüyor. Olay `RECHECK` (5) periyot sonrasına yeniden sıraya konuyor. `MAX_WAIT` (200 periyot = 4 s) dolunca eldekiyle karar veriliyor.
- Kapanma olayı geldiğinde bekleyen olaylar atılmadan önce: en az `MIN_AFTER` (1.2 s) açık kaldıysa pencere kapanış anına kadar alınıp karar veriliyor (TAKILDI mesajı ÇIKARILDI'dan önce gelir).
- `preprocess.steady_state_slice(min_level_frac)`: alt sınırın referansı son `n_cycles` periyodun ortanca RMS'i.

## 14. Çalıştırma sırası ve bağımlılıklar

```
pip install -r requirements.txt       (+ COOLL için ffmpeg kurulu olmalı)

python exercises/ex01_fft_harmonikler.py                      # veri gerekmez
python scripts/01_onisleme.py        data/6170897.zip
python scripts/02_ortusme_deneyi.py  data/6170897.zip [--olceksiz]
python scripts/03_aktarim_deneyi.py  data/6170897.zip data/whited_ana_kayitlar.zip
python scripts/04_cooll_deneyi.py                                 # 03'ten sonra; COOLL'u data/ altında bulur
python scripts/05_veri_tablosu.py                                 # 6 sınıflı tablo (PLAID + WHITED + COOLL)
python -m src.train                                               # 05'ten sonra; temel çizgi (T-01)
python scripts/07_rezistif_artik.py                               # 05'ten sonra; D-10
python scripts/08_tanimadim.py                                    # 05'ten sonra; D-11 (tanımadım + hiyerarşik çıktı)
python scripts/09_olay_tespiti.py                                 # bağımsız (ham veriyi kendisi okur); D-12 olay tespiti
python scripts/10_donanim_benzetimi.py                            # 05'ten sonra; D-13 kart benzetimi
python scripts/11_kalibrasyon.py                                  # 05'ten sonra; D-14 kalibrasyon (sanal kusurlu kartlar)
python -m src.receiver test                                       # bağımsız; paket formatı ve alıcının kendini sınaması (T-02)
python -m src.simulator test                                      # 05'ten sonra; simülatör → alıcı → olay tespiti (T-03)
python -m src.live sim                                            # 05'ten sonra; canlı demo, simülatörle (T-04)
streamlit run panel.py                                            # 05'ten sonra; kontrol paneli (her şey tek yerden)
python -m src.live degerlendir --n 60                              # canlı hattın doğruluğu ve gecikmesi
python scripts/12_blond.py kes && python scripts/12_blond.py analiz  # BLOND indirildikten sonra; D-15
```

Komutlar `sinyal işleme` klasörünün içinden çalıştırılmalı. Scriptler `src`'yi bulmak için kendi konumlarından bir üst klasörü Python yoluna ekliyor.

**Önbellekler (bunları silersen ilgili adım baştan hesaplanır):**

| Önbellek | Oluşturan | Ne zaman silinmeli |
|---|---|---|
| `data/6170897_<sınıflar>.npz` | `loader.load_plaid` | PLAID okuma kodu değişirse |
| `results/03_oznitelikler.csv` | 03 | `preprocess.py` veya `features.py` değişirse |
| `results/04_cooll_oznitelikler.csv` | 04 | Aynı şekilde |
| `results/05_oznitelikler_6sinif.csv` | 05 | Aynı şekilde; ayrıca `loader.py`'deki sınıf eşlemesi değişirse |
| `results/05_periyotlar.npz` | 05 | Tabloyla birlikte; ikisi hep birlikte üretilir (`--yeniden`) |
| `results/10_oznitelikler_kart.csv` | 10 | `hardware.py`, `preprocess.py` ya da `features.py` değişirse (`--yeniden`) |
| `results/09_rms.npz` | 09 | `loader.py` değişirse ya da veri eklenirse (`--yeniden`); git'e girmez |
| `results/08_bilinmeyen_havuz.csv` | 08 | `preprocess.py`/`features.py` değişirse ya da havuzdaki etiket listesi değişirse (`--yeniden`) |

**Script ↔ modül bağımlılığı:**

| | config | loader | preprocess | features |
|---|:-:|:-:|:-:|:-:|
| ex01 | (kendi sabitleri) | | | |
| 01 | ✓ | PLAID | ✓ | ✓ |
| 02 | ✓ | PLAID | ✓ | ✓ |
| 03 | | PLAID + WHITED | ✓ | ✓ |
| 04 | | COOLL (+ 03'ün CSV'si) | ✓ | ✓ |
| 05 | | PLAID + WHITED + COOLL | ✓ | ✓ |
| `src.train` | | sınıf listesi | | öznitelik setleri (+ 05'in CSV'si) |
| 07 | | | | `resistive_residual` (+ 05'in CSV ve npz'si, `train`) |
| 08 | | PLAID + WHITED + COOLL (05'in `jobs`/`process_one`'ı ile) | ✓ | ✓ (+ `train`, `openset`) |
| 09 | | PLAID + WHITED + COOLL (ham) | | (yalnız `events`) |
| 10 | | 05 üzerinden | ✓ | ✓ (+ `hardware`, `train`) |
| 11 | | | | ✓ (+ `hardware`, `calibration`, `train`) |

---

## 15. Sözlük

| Terim | Anlamı |
|---|---|
| Temsilci periyot | Kararlı durumdaki 10 periyodun ortalaması, 256 örnek |
| Harmonik | Temel frekansın tam katı (50 Hz şebekede 3. harmonik = 150 Hz) |
| THD | Harmoniklerin toplam büyüklüğünün temel bileşene oranı |
| PF | Güç faktörü, P / S |
| Crest | Tepe / RMS. Sinüste 1.41 |
| Spektral sızıntı | Pencere tam periyot değilken enerjinin komşu FFT kutularına yayılması |
| Örtüşme (aliasing) | Nyquist üstündeki frekansın örneklemeden sonra düşük frekans gibi görünmesi |
| Kararlı durum | Açılış geçici olayları bittikten sonra akımın sabitlendiği bölüm |
| Grup / LOHO / LOAO | Aynı evin/cihazın kayıtlarını eğitim ve teste bölmemek. Leave-one-house-out / leave-one-appliance-out |
| Makro F1 | Her sınıfın F1'inin düz ortalaması |
| CV | Değişim katsayısı, std / ortalama |
| D-xx | `teori.md`'deki deney günlüğü maddeleri |
| T-xx | `teori.md`'deki ölçüm aracı ve temel çizgi kayıtları (T-01) |
| Seed | Rastgele sayı üretecinin başlangıç değeri. Aynı seed aynı karıştırmayı verir; farklı seed'ler aynı deneyin farklı "tekrarları" |
| Standart hata (sh) | Ortalamanın belirsizliği: std / √n. 10 seed'le std'nin ~üçte biri |
| StratifiedGroupKFold | Grupları bölmeden, sınıf oranlarını koruyarak 5 kat oluşturan bölücü |
| Temel çizgi | Sonraki deneylerin karşılaştırılacağı referans sonuç (T-01: 0.900 ± 0.018) |
| En küçük kareler | Bir modelin parametresini, artıkların kareleri toplamı en küçük olacak şekilde seçmek. Tek parametrede ĝ = Σvi / Σv²: i'nin v üzerine izdüşümü |
| Artık (residual) | Ölçülen − modelin açıkladığı. Rezistif artık: akımın gerilimle açıklanamayan kısmı |
| Hilbert / 90° kaydırma | Her harmoniği çeyrek periyot kaydırmak. v ile v₉₀ birlikte her faz kaymasını temsil edebilir |
| Açık küme (open-set) | Sınıflandırıcının eğitimde görmediği bir şeyle karşılaşabileceği durum. Karşılığı: "tanımadım" diyebilmek |
| Mahalanobis mesafesi | Bulutun şekline göre ölçeklenmiş mesafe: d² = (x−μ)ᵀ Σ⁻¹ (x−μ). Bulutun yayıldığı yönde uzak olmak az, yayılmadığı yönde uzak olmak çok sayılır |
| Ledoit–Wolf büzme | Az veriyle kovaryans tahminini kararlı kılmak için onu bir miktar "küreye" çekmek |
| AUROC | Rastgele bir yabancının skorunun rastgele bir bilinenden yüksek olma olasılığı. 0.5 yazı tura, 1 kusursuz |
| Çalışma noktası | Cihazın gerçekten kullanacağı tek eşik. Bizde: bilinen doğrulukta ≤ 5 puan kayıp |
| OOF (out-of-fold) | Her kaydın, kendisini eğitimde hiç görmemiş bir modelle skorlanması |
| Hiyerarşik çıktı | Emin olunmayan durumda önce üst grubu söylemek: "rezistif ısıtıcı (muhtemelen kettle, %62)" |
| Olay tespiti | Akım dizisinde "bir şey değişti" anını bulmak: cihaz takıldı, çıkarıldı, kademesi değişti |
| CUSUM | Kümülatif toplam: sapmaları biriktiren, ν kadarını her periyotta geri alan, h'yi geçince alarm veren test (Page, 1954) |
| ν, h | CUSUM'un toleransı (bundan küçük sapma birikmez) ve alarm eşiği |
| Değişim noktası | Değişimin başladığı an. CUSUM'da kumbaranın en son boş olduğu periyot |
| Oturma | Olaydan sonra akımın sabitlendiği an. Olay ile oturma arası açılış, sonrası kararlı durum |
| Yanlış alarm / saat | Olay yokken verilen alarm sayısının kayıt süresine oranı |
| LSB | ADC'nin bir basamağı: 3.3 V / 4096 = 0.806 mV. Bizim kartta ×1'de 8 mA, ×8'de 1 mA |
| Kuantalama | Sürekli bir değeri en yakın basamağa yuvarlamak. Hatası en fazla ±½ LSB, rms'i 1/√12 ≈ 0.29 LSB |
| ENOB | Etkin bit sayısı: gürültü ve bozulma hesaba katılınca ADC'nin "gerçekte" kaç bitlik olduğu |
| PGA | Programlanabilir kazançlı yükselteç; bizde STM32'nin dahili OPAMP'ı, ×8 |
| Kalibrasyon | Kartın kusurlarını (ofset, ölçek, kazanç, faz) bilinen bir referansla ölçüp yazılımda geri almak |
| Ofset | Sinyal sıfırken ADC'nin gösterdiği değerin tasarımdaki merkezden sapması |
| Faz öncülüğü | Trafonun çıkışının girişten biraz önce gelmesi; mıknatıslanma akımından, düşük frekansta büyük |
| Referans cihaz | Kalibrasyonda "doğru" kabul edilen ölçüm (bizde priz tipi wattmetre). Kalibrasyon ondan daha doğru olamaz |
| Sync | Paketin başını gösteren sabit bayt dizisi (bizde `A5 5A`); kaybolan hizayı yeniden bulmak için |
| CRC | Paketin baytlarından hesaplanan 16 bitlik sağlama; tek bir bayt bozulsa tutmaz |
| Örnek indeksi | Paketin ilk örneğinin açılıştan beri sırası; iki paket arasındaki boşluk = kaybolan örnek sayısı |
| Senaryo | Simülatörde cihazların sırası ve süreleri, örn. `laptop:10,bos:3,rezistif:8` |
| Doğruluk tablosu | Simülatörün yazdığı "gerçekte ne oldu" listesi; tespit edilen olaylar bununla karşılaştırılır |
