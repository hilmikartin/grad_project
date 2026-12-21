# Kod haritası

Bu belge `bitirme` klasöründeki kod dosyalarının **birbirine nasıl bağlandığını** gösteriyor. Her dosyanın içinin ayrıntısı `kodlar nasıl çalışıyor.md`'de.

> **Tek cümle:** `loader` getirir, `preprocess` temizler, `features` ölçer, `scripts` soru sorar, `train` puan verir.

---

## 1. Mutfak benzetmesi

| Klasör | Mutfakta karşılığı | Ne var | Çalıştırılır mı? |
|---|---|---|---|
| `data/` | Malzeme deposu | Ham ölçüm kayıtları (PLAID, WHITED, COOLL, BLOND) | Hayır, okunur |
| `kalibrasyon/` | Terazinin ayar kâğıdı | Kalibrasyon sonuçları (`kal_<tarih>.json`) ve ham kayıtları | Hayır, okunur |
| `kayitlar/` | Kendi bahçemiz | Prototipten aldığımız kayıtlar (`collect.py`) ve özet tablosu | Hayır, okunur |
| `src/` | Mutfak aletleri | Ortak fonksiyonlar | **Hayır**, başka dosyalar kullanır |
| `scripts/` | Tarifler | Deneyler, her biri bir soruya cevap arar | **Evet** |
| `firmware/` | Mutfağın kapısı | Kartın C tarafının ortak parçası (`protocol.h`) | Hayır, firmware'e eklenir |
| `exercises/` | Aşçılık okulu | Sentetik sinyalle alıştırmalar | **Evet** |
| `results/` | Servis tabakları | Grafikler (.png) ve tablolar (.csv) | Hayır, açılıp bakılır |

Tarifi alete bağlayan şey `import` satırı. Bir dosyanın başında `from src import preprocess` yazıyorsa o dosya `preprocess.py`'deki fonksiyonları kullanıyor demek.

---

## 2. Ana harita: bir kaydın yolculuğu

```
                        ┌─────────────────────────────┐
                        │  config.py  (duvar panosu)   │
                        │  12 800 Hz · 50 Hz · 256     │
                        │  2.3 kHz · 10 periyot · 15   │
                        └──────────────┬──────────────┘
                                       │ herkes buradan okur
                                       ▼
 ┌──────────────┐    ┌────────────────────┐    ┌────────────────────┐    ┌──────────────────┐
 │    data/     │    │     loader.py      │    │   preprocess.py    │    │   features.py    │
 │              │───▶│  "depodan getir"   │───▶│  "yıka, doğra"     │───▶│  "ölç, tart"     │
 │ PLAID (zip)  │    │                    │    │                    │    │                  │
 │ WHITED (zip) │    │ CSV / FLAC aç      │    │ 1. RC filtre       │    │ FFT → harmonik   │
 │ COOLL (flac) │    │ → Record:          │    │ 2. sıfır geçişi    │    │ THD, PF, crest   │
 └──────────────┘    │   v, i, label,     │    │ 3. 256 örneğe getir│    │ göreli faz       │
                     │   fs, f_grid,      │    │ 4. kararlı blok    │    │ açılış tepesi    │
                     │   location         │    │ 5. 10 periyot ort. │    │                  │
                     └────────────────────┘    │ → temsilci periyot │    │ → ~30 sayı       │
                                               └────────────────────┘    └────────┬─────────┘
                                                                                  │
                                                                                  ▼
                                               ┌─────────────────────────────────────────────┐
                                               │  scripts/0X_*.py   "pişir, sun"              │
                                               │  modeli eğit · test et · grafik çiz          │
                                               └──────────────────────┬──────────────────────┘
                                                                      ▼
                                                              ┌──────────────┐
                                                              │   results/   │
                                                              │  .png  .csv  │
                                                              └──────────────┘
```

### Fiziksel sistemle eşleşme

Kod, kartının yaptığı işi bilgisayarda taklit ediyor:

| Kartında | Kodda |
|---|---|
| ADC, 12.8 kHz | `config.FS_HW` |
| RC anti-aliasing filtre, 2.3 kHz | `config.AAF_CUTOFF_HZ`, `preprocess.simulate_rc_filter` |
| Gerilim sensörünün sinüsü (zamanlama referansı) | `preprocess.rising_zero_crossings` |
| Akım sensörünün dalga şekli (cihazın parmak izi) | `preprocess.process_record` → `features.feature_vector` |
| 12 bit ADC çözünürlüğü | `config.ADC_BITS` |

---

## 3. Kim kimi kullanıyor? (`import` haritası)

```
 scripts/01_onisleme.py   ──▶         loader (PLAID),          preprocess, features
 scripts/02_ortusme.py    ──▶ config, loader (PLAID),          preprocess, features
 scripts/03_aktarim.py    ──▶         loader (PLAID + WHITED), preprocess, features
 scripts/04_cooll.py      ──▶         loader (COOLL),          preprocess, features
                              + results/03_oznitelikler.csv  (03'ün çıktısı)
 scripts/05_veri_tablosu  ──▶         loader (üçü + sınıf eşlemesi), preprocess, features
 src/train.py             ──▶         loader (sınıf listesi),  features (öznitelik setleri)
                              + results/05_oznitelikler_6sinif.csv, 05_periyotlar.npz  (05'in çıktıları)
 scripts/07_rezistif_artik ──▶ features (resistive_residual), train (load_table, evaluate)
 src/openset.py           ──▶ (yalnızca numpy + scikit-learn; src içinden kimseyi kullanmaz)
 scripts/08_tanimadim      ──▶ loader, features, train, openset
                              + 05'in jobs()/process_one()'ı (havuzu aynı ön işlemeyle çıkarmak için)
 src/events.py            ──▶ (yalnızca numpy; src içinden kimseyi kullanmaz)
 scripts/09_olay_tespiti   ──▶ loader (üçü, ham), events
 src/hardware.py          ──▶ config, preprocess (RC filtre)
 scripts/10_donanim        ──▶ hardware, preprocess, features, train + 05'in jobs()'ı
 src/calibration.py       ──▶ config
 scripts/11_kalibrasyon    ──▶ hardware, calibration, features, train
 src/protocol.py          ──▶ (yalnızca numpy; C karşılığı firmware/smartplug_firmware/Core/Inc/protocol.h)
 src/receiver.py          ──▶ config, protocol, calibration, hardware (+ pyserial)
 src/simulator.py         ──▶ config, loader, preprocess, protocol, hardware (+ 05'in tablosu)
 panel.py                 ──▶ train, live, simulator, receiver, calibrate, features, preprocess, energy, alerts (+ streamlit)
 scripts/12_blond         ──▶ loader (BLOND), preprocess, features, train, openset
 scripts/16_gerilim       ──▶ train (05'in tablosu ve periyotları), features
 scripts/17_uyari         ──▶ simulator, live, train, hardware, receiver
 scripts/18_plaidsiz      ──▶ train, features, scripts/16_gerilim (tablo ve gerilim bandı)
 src/calibrate.py         ──▶ calibration, preprocess, protocol, receiver, hardware (+ simulator, --sim için)
 src/collect.py           ──▶ config, events, protocol, receiver, calibration, hardware (+ simulator, --sim için)
 src/live.py              ──▶ alerts, config, energy, events, features, preprocess, protocol, train, openset, receiver,
                              calibration, hardware (+ simulator, sim ve degerlendir için)
 src/energy.py            ──▶ (yalnızca numpy)
 src/alerts.py            ──▶ config, energy, openset (UNKNOWN)
 (T-09) src/simulator.py  ──▶ results/12_blond_kesitler.npz (yalnız 230 V demoda laptoplar için)

 src/preprocess.py        ──▶ config
 src/features.py          ──▶ config
 src/loader.py            ──▶ events (yalnızca iter_blond, olay kesmek için) (+ h5py)

 exercises/ex01, ex02     ──▶ hiçbiri (kendi hesaplarını yapar)
 exercises/ex03, ex04     ──▶ preprocess
 exercises/ex05–ex07      ──▶ preprocess, features
 exercises/ex08           ──▶ hiçbiri (kendi sahte verisini üretir)
 exercises/ex09           ──▶ results/03_oznitelikler.csv

 ../sunum/akilli_priz_benzetim.py ──▶ hiçbiri (bağımsız, sunum grafikleri)
```

Hiçbir alıştırma `data/` klasörünü okumaz.

| Dosya | config | loader | preprocess | features | Başka |
|---|:-:|:-:|:-:|:-:|---|
| `01_onisleme.py` | | PLAID | ✓ | ✓ | |
| `02_ortusme_deneyi.py` | ✓ | PLAID | ✓ | ✓ | |
| `03_aktarim_deneyi.py` | | PLAID + WHITED | ✓ | ✓ | scikit-learn, xgboost |
| `04_cooll_deneyi.py` | | COOLL | ✓ | ✓ | 03'ün CSV'si, ffmpeg |
| `05_veri_tablosu.py` | | üçü | ✓ | ✓ | ffmpeg (COOLL için) |
| `src/train.py` | | sınıf listesi | | öznitelik setleri | 05'in CSV ve npz'si, scikit-learn, xgboost |
| `07_rezistif_artik.py` | | | | `resistive_residual` | `train` |
| `08_tanimadim.py` | | üçü (05 üzerinden) | ✓ | ✓ | `train`, `openset`, 05'in fonksiyonları |
| `09_olay_tespiti.py` | | üçü (ham) | | | `events` |
| `10_donanim_benzetimi.py` | | üçü (05 üzerinden) | ✓ | ✓ | `hardware`, `train` |
| `11_kalibrasyon.py` | | | | ✓ | `hardware`, `calibration`, `train` |
| `ex03`, `ex04` | | | ✓ | | |
| `ex05`–`ex07` | | | ✓ | ✓ | |
| `ex08` | | | | | scikit-learn |
| `ex09` | | | | | 03'ün CSV'si, scikit-learn |

---

## 4. Deneylerin sırası ve birbirine bağımlılığı

```
 01_onisleme ──▶ "aletler doğru çalışıyor mu?"            (PLAID)
      │
      ▼
 02_ortusme ──▶ "kartımızdaki filtre yeterli mi?"         (PLAID)
      │
      ▼
 03_aktarim ──▶ "Amerika'da eğitilen model Avrupa'da      (PLAID + WHITED)
      │          çalışır mı?"
      │          ↳ results/03_oznitelikler.csv  ◀── önbellek, sonrakiler kullanır
      ▼
 04_cooll   ──▶ "230 V / 50 Hz'de çalışıyor mu? açılış    (COOLL + 03'ün CSV'si)
      │          fazı önemli mi? hiç görülmemiş cihazda
      │          ne oluyor?"
      ▼
 05_veri_tablosu ──▶ "altı sınıfı tek tabloda topla"       (PLAID + WHITED + COOLL)
      │          ↳ results/05_oznitelikler_6sinif.csv
      ▼
 src/train.py ──▶ "hiç görülmemiş cihazda ne kadar        (05'in CSV'si)
                  başarılı, ne kadar oynuyor?" → T-01
                  Bundan sonraki her deney (D-10, D-11…)
                  sonucunu bununla ölçer.
      │
      ▼
 07_rezistif_artik ──▶ "kettle ile saç kurutmayı akımın      (05'in periyotları)
                   gerilimle açıklanamayan kısmı ayırır mı?" → D-10
      │
      ▼
 08_tanimadim ──▶ "hiç görmediği bir cihazı fark eder mi?   (05'in tablosu + yabancılar havuzu)
                  kettle/saç karışıklığını dürüst söyler mi?" → D-11
                  ↳ results/08_bilinmeyen_havuz.csv  ◀── önbellek

 09_olay_tespiti ──▶ "cihaz ne zaman takıldı/çıkarıldı?     (ham kayıtlar; diğer deneylerden bağımsız)
                     canlı hatta ne zaman sınıflandırılır?" → D-12
                     ↳ results/09_rms.npz  ◀── önbellek
      ▼
 10_donanim_benzetimi ──▶ "bizim 12 bitlik kartımız sonucu bozar mı? (05'in periyotları + ham kayıtlar)
                          en küçük ölçülebilir akım?" → D-13
                          ↳ results/10_oznitelikler_kart.csv  ◀── önbellek
      ▼
 11_kalibrasyon ──▶ "kusurlu kart üç kayıtla kalibre edilir mi?   (05'in periyotları)
                    güç hatası ≤ %3?" → D-14
```

**Kural:** 04'ü 03'ten önce çalıştırırsan son bölümü (saç kurutma aktarım testi) atlanır.

---

## 5. Dosya kartları

### `src/` — ortak aletler (çalıştırılmaz)

| Dosya | Ne yapar | Ana fonksiyonlar | Anahtar kelimeler |
|---|---|---|---|
| `config.py` | Projenin sabit sayıları. Kart değişirse sadece burası güncellenir. | — | sabitler, örnekleme frekansı, 256 örnek/periyot |
| `loader.py` | Dört veri setini okuyup hepsini aynı kalıba (`Record`) sokar. BLOND'da sürekli kayıttan açılışları `events` ile kesip çıkarır. | `load_plaid`, `iter_whited`, `iter_cooll`, `iter_blond`, `blond_appliances` | veri okuma, ortak format, grup bilgisi, önbellek |
| `preprocess.py` | Ham kaydı tek bir 256 örneklik temsilci periyoda indirir. | `process_record`, `simulate_rc_filter`, `rising_zero_crossings`, `extract_cycles`, `steady_state_slice` | RC filtre, sıfır geçişi, kararlı durum, ortalama |
| `features.py` | Temsilci periyodu ~30 sayıya çevirir. | `feature_vector`, `harmonic_spectrum`, `power_quantities`, `transient_features`, `resistive_residual` | FFT, harmonik, THD, PF, crest, açılış, rezistif artık (en küçük kareler) |
| `train.py` | Sınıflandırıcıyı ölçer: cihaz bazlı 5 kat, 10 seed, makro F1 ortalama ± std. Tabloyu ve temsilci periyotları da okur. Diğer deneyler `import` eder; `python -m src.train` temel çizgiyi üretir. | `evaluate`, `summarize`, `load_table`, `add_fine_labels` | grup bazlı çapraz doğrulama, seed, standart hata, makro F1, temel çizgi, ince etiket |
| `openset.py` | Eğitilmiş modelin yanına "tanımadım" kapısı ve "rezistif ısıtıcı (muhtemelen …)" çıktısı ekler. `OpenSetClassifier` demo için hazır paket: eşiğini kendisi seçer. | `GaussianGate`, `decide`, `OpenSetClassifier` | açık küme, Mahalanobis, Ledoit–Wolf, eşik, çalışma noktası, hiyerarşik çıktı |
| `protocol.py` | Kart ile bilgisayarın paket formatı: kodlama, kanal seçimi, CRC ve bayt akışından paket çıkaran `Parser`. C karşılığı `firmware/smartplug_firmware/Core/Inc/protocol.h`. | `encode`, `choose_gain`, `crc16`, `Parser` | sync, CRC, örnek indeksi, kayıp paket |
| `receiver.py` | Seri porttan paketleri okur, denetler, volta/ampere çevirir, kaydeder. `python -m src.receiver test / izle / kaydet / oku`. | `to_physical`, `Stream`, `save_recording`, `load_recording`, `read_packets` | seri port, canlı denetim, ham kayıt |
| `simulator.py` | Kartın yerine geçer: veri setindeki kayıtlardan bir senaryo ("laptop:10,bos:3,…") kurar, kartın göndereceği paketlerin aynısını üretir (dosyaya ya da gerçek zamanlı `SimSerial`). | `ClipPool`, `cycles`, `packets`, `SimSerial`, `simulate_to_file` | senaryo, doğruluk tablosu, B planı |
| `calibrate.py` | Kalibrasyon aracı: kartla üç kayıt (sıfır yük, lamba, kettle + multimetre), `calibration.py`'nin hesabı, sonuç `kalibrasyon/kal_<tarih>.json`. Kalibrasyon modu yoksa yedek yol. | `run`, `measure`, `report`, `SimSource`, `Replay` | ofset, ×8 kazancı, faz, referans hatası |
| `alerts.py` | Isıtıcı güvenliği: aynı cihazın termostat döngülerini birleştiren oturum, "10 dk kesintisiz" ve "30 dk termostatla açık" uyarıları, sınıflandırıcıdan bağımsız "direnç" kuralı, kettle/ütü/ısıtıcı davranış tahmini. Canlı hat kullanır (T-08). | `HeaterWatch`, `Rules`, `behavior`, `looks_resistive` | termostat, oturum, döngü, güvenlik uyarısı, davranış |
| `energy.py` | Güç, enerji ve aylık fatura: periyot gücü (ortalama v·i), kWh ve TL hesabı, tarife ve varsayılan günlük kullanım. Canlı hat ve panel kullanır. | `cycle_power`, `monthly`, `default_hours`, `TARIFE_TL_KWH` | aktif güç, enerji (Wh, kWh), birim fiyat, aylık etki, kırpılma |
| `collect.py` | Veri toplama: prototipten (ya da simülatörden) cihaz takma/çıkarma kayıtları; her tekrarda TAK/ÇIKAR, kontrol, düzenli dosya adı ve `kayitlar/kayitlar.csv`. | `record_once`, `check`, `iter_records`, `show_index` | kendi verimiz, sıfır yük, tekrar, uyarı |
| `live.py` | Canlı hat: paketlerden olay tespiti, öznitelik ve "tanımadım" kapılı sınıflandırmayla ekrana "TAKILDI → laptop" / "ÇIKARILDI"; çıkarılınca açık kalma süresi, ortalama güç ve harcanan enerji (T-07). Simülatörle, gerçek kartla ya da kayıttan çalışır. | `LivePipeline`, `train_model`, `holdout_groups`, `run`, `replay`, `evaluate` | canlı demo, gecikme, dürüst demo (görülmemiş cihaz) |
| `calibration.py` | Kartın ham kodlarını volt ve ampere çevirir; üç kalibrasyon kaydından (sıfır yük, lamba, kettle + wattmetre) ofset, ölçek, ×8 kazancı ve harmonik başına faz düzeltmesini çıkarır. | `Calibration`, `convert`, `correct_phase`, `step_offsets`, `step_gain8`, `step_kettle` | ofset, ölçek, PGA kazancı, faz öncülüğü, a/h + b + c·h |
| `hardware.py` | Kartımızın sayısal benzetimi: SCT-013 (2 tur), ×1/×8 kanal ve seçimi, ZMPT, 12 bit ADC ve gürültüsü. Açık veri kaydını "bizim kart ölçseydi" haline getirir. | `Board` (`record`, `measure_current`, `measure_voltage`) | kuantalama, LSB, ENOB, kazanç, kanal seçimi, taşma |
| `events.py` | Canlı akışta "cihaz takıldı / çıkarıldı / kademe değişti" anını ve akımın oturduğu anı bulur. Demoda `ThresholdDetector(h=0.8)`. | `CusumDetector`, `ThresholdDetector`, `cycle_rms_blocks`, `oracle_events` | olay tespiti, CUSUM, değişim noktası, oturma, yanlış alarm |
| `__init__.py` | Boş. `src`'yi Python paketi yapar, `import` için gerekli. | — | paket |

### `scripts/` — deneyler (çalıştırılır)

| Dosya | Sorduğu soru | Veri | Ana çıktı |
|---|---|---|---|
| `panel.py` (kökte) | Hepsini tarayıcıdan çalıştır: eğitim ve değerlendirme, tek kayıt, canlı demo, testler, kayıtlar. `streamlit run panel.py` | 05'in tablosu + ham kayıtlar | tarayıcıda panel |
| `01_onisleme.py` | Ön işleme doğru çalışıyor mu? | PLAID | `01_temsilci_periyot.png`, `01_ozet.csv` |
| `02_ortusme_deneyi.py` | RC filtre örtüşmeyi engellemeye yetiyor mu? | PLAID | `02_ortusme_hata.png`, `02_ortusme_ozet.csv` |
| `03_aktarim_deneyi.py` | 60 Hz'de eğitilen model 50 Hz'de çalışır mı? | PLAID + WHITED | `03_oznitelikler.csv`, `03_aktarim_sonuclar.csv` |
| `04_cooll_deneyi.py` | 230 V'ta çalışıyor mu? Açılış fazı önemli mi? | COOLL | `04_cooll_siniflandirma.csv`, `04_log.txt` |
| `05_veri_tablosu.py` | Altı sınıfın hepsi tek tabloda; her sınıfta kaç farklı cihaz var? | PLAID + WHITED + COOLL | `05_oznitelikler_6sinif.csv`, `05_periyotlar.npz`, `05_sinif_ozeti.csv`, `05_oznitelik_uzayi.png` |
| `07_rezistif_artik.py` | Kettle ile saç kurutma, akımın gerilimle açıklanamayan kısmından ayrılır mı? (D-10) | 05'in tablosu ve periyotları | `07_sonuclar.csv`, `07_artik_dagilim.png`, `07_ikili_f1.png` |
| `08_tanimadim.py` | Model hiç görmediği cihazı fark eder mi? Kettle/saç kurutmada yanlış isim yerine "ısıtıcı, muhtemelen …" (D-11) | 05'in tablosu + 60 tiplik yabancılar havuzu | `08_esik_egrisi.png`, `08_tip_bazinda.png`, `08_hiyerarsik.png`, `08_demo_paketi.csv` |
| `09_olay_tespiti.py` | Cihazın takıldığı/çıkarıldığı an ne kadar hızlı, kaç yanlış alarmla yakalanır? CUSUM basit eşikten iyi mi? (D-12) | Üç veri setinin ham kayıtları | `09_takas.png`, `09_ornekler.png`, `09_seviye.csv` |
| `10_donanim_benzetimi.py` | Kartımızın 12 bitlik ölçümü sınıflandırmayı bozar mı? Ne kadar küçük akım ölçülebilir? (D-13) | 05'in periyotları + ham kayıtlar | `10_seviye.png`, `10_kart_ozet.csv`, `10_kanal.csv` |
| `12_blond.py` | 14 Alman laptopu (50 Hz) model tarafından tanınıyor mu? Ofis cihazları "tanımadım"a ne yapıyor? (D-15) | BLOND-50 parçası | `12_blond.png`, `12_blond_egitim.csv`, `12_blond_tanimadim*.csv` |
| `16_gerilim.py` | Model cihazı mı öğreniyor, şebekeyi mi? Yalnız 230 V kayıtlarda puan, şebeke sızıntısı, gerilimden bağımsız öznitelikler (D-16). `sekil` yalnızca şekli yeniden çizer. | 05'in tablosu ve periyotları | `16_gerilim.png`, `16_siniflandirma.csv`, `16_fark.csv`, `16_sizinti.csv` |
| `18_plaidsiz.py` | PLAID'siz eğitim 230 V'ta daha mı iyi? Yalnız 230 V testte üç eğitim seti (D-17). `sekil` yalnızca şekli yeniden çizer. | 05'in tablosu | `18_plaidsiz.png`, `18_plaidsiz.csv`, `18_log.txt` |
| `17b_iki_kademe_sekil.py` | Rapor şekli: iki kademeli açılan ısıtıcıda canlı hattın eski ve yeni kararlı blok seçimi (T-08) | simülatör + canlı hat | `17_iki_kademe.png` |
| `17_uyari.py` | Isıtıcı uyarıları doğru zamanda geliyor mu, yanlış alarm var mı? Ütü/ısıtıcı/kettle davranışı tanınıyor mu? (T-08) | simülatör (termostatlı senaryolar) + canlı hat | `17_uyari.png`, `17_uyari.csv`, `17_log.txt` |
| `blond_indir.py` | BLOND-50'den yalnızca gereken ünite ve saatleri indirir (`deneme`, `liste`, `plan1–3`). | TUM sunucusu | `data/blond/` |
| `11_kalibrasyon.py` | Kusurlu bir kart üç kayıtla (sıfır yük, lamba, kettle + wattmetre) ne kadar iyi kalibre edilir? Güç hatası ≤ %3? (D-14) | 05'in periyotları + sanal kusurlu kartlar | `11_hatalar.png`, `11_faz_ornek.png`, `11_ozet.csv` |

### `exercises/` — alıştırmalar (çalıştırılır, gerçek veri gerekmez)

| Dosya | Konu | Bağlı olduğu proje parçası |
|---|---|---|
| `ex01_fft_harmonikler.py` | FFT, spektral sızıntı | `features.harmonic_spectrum` |
| `ex02_ortusme.py` | Yüksek frekans nereye katlanıyor | 02 deneyi, RC filtre |
| `ex03_rc_filtre.py` | Filtre harmoniklere ne yapıyor, kanal eşleşmesi | `simulate_rc_filter` |
| `ex04_sifir_gecis.py` | Sıfır geçişi bulma yarışı | `rising_zero_crossings` |
| `ex05_periyot_ortalama.py` | Senkron kesme ve ortalama | `extract_cycles`, ortalama |
| `ex06_cihaz_dalga_sekilleri.py` | Beş cihaz modeli ve öznitelikleri | `feature_vector` |
| `ex07_acilis.py` | Açılış akımı ve açılış fazı | `transient_features`, 04 deneyi |
| `ex08_degerlendirme_tuzagi.py` | Rastgele bölme neden yanıltır | 03, 04 deneyleri |
| `ex09_harmonik_sayisi.py` | Kaç harmonik yeterli | `config.N_HARMONICS` |

Rehber: `exercises/README.md`, cevaplar: `exercises/CEVAPLAR.md`.

### `bitirme/sunum/` — ana koddan bağımsız

| Dosya | Ne yapar | Ana kodla bağı |
|---|---|---|
| `akilli_priz_benzetim.py` | Öneri sunumu için su ısıtıcısı, adaptör ve vantilatörün akımını devre modelleriyle hesaplayıp grafik çizer. | Yok. ex06 aynı fikrin projeye bağlı hali. |

`requirements.txt` kod değil: gerekli Python paketlerinin listesi. `pip install -r requirements.txt` ile kurulur.

---

## 6. "Şunu değiştirirsem neresi etkilenir?"

| Değiştirdiğin | Etkilenen | Yapman gereken |
|---|---|---|
| `config.py` (örn. filtre, harmonik sayısı) | Her şey | 03, 04 ve 05'in CSV önbelleklerini sil, deneyleri yeniden çalıştır |
| `preprocess.py` | 01–04, ex03–ex07 | Aynı şekilde önbellekleri sil |
| `features.py` | 01–04, ex05–ex07 | Aynı şekilde önbellekleri sil |
| `loader.py` | Veri okuyan scriptler (01–05) | Önbelleğe gerek yok, ama PLAID okuma değiştiyse `data/6170897_*.npz`'yi, sınıf eşlemesi değiştiyse `results/05_oznitelikler_6sinif.csv`'yi sil |
| `protocol.py` | `receiver.py` ve **firmware** | `firmware/smartplug_firmware/Core/Inc/protocol.h`'yi de aynı şekilde değiştir; `python -m src.receiver test` ile sına |
| `simulator.py` | Canlı hat testleri | `python -m src.simulator test` |
| `live.py` | Canlı demo | `python -m src.live degerlendir`; model değiştiyse `results/canli_modeller/`'i sil |
| `openset.py`, `train.py`, `features.py` | Canlı demonun modeli de | `results/canli_modeller/`'i sil (yeniden eğitilir) |
| `calibration.py` | 11'in sonuçları | `python scripts/11_kalibrasyon.py` |
| `hardware.py` | 10 ve 11'in sonuçları | `python scripts/10_donanim_benzetimi.py --yeniden` |
| `events.py` | 09'un sonuçları | `python scripts/09_olay_tespiti.py` (RMS önbelleğine dokunma) |
| `openset.py` | 08'in sonuçları | `python scripts/08_tanimadim.py` (havuz önbelleğine dokunma) |
| `train.py` | Sonuç tabloları (06_*) | `python -m src.train` ile yeniden üret; öznitelik önbelleklerine dokunma |
| Bir script | Sadece kendisi | — |

**Önbellekler:**
- `results/03_oznitelikler.csv`: 03 oluşturur, 04 ve ex09 okur.
- `results/04_cooll_oznitelikler.csv`: 04 oluşturur.
- `results/05_oznitelikler_6sinif.csv` ve `results/05_periyotlar.npz`: 05 birlikte oluşturur, `train.py` okur. npz git'e girmez; `05_veri_tablosu.py --yeniden` ile üretilir.
- `results/10_oznitelikler_kart.csv`: 10 oluşturur (karttan geçmiş 6 sınıflı tablo).
- `results/09_rms.npz`: 09 oluşturur (3253 kaydın periyot RMS'i). git'e girmez; `--yeniden` ile üretilir.
- `results/08_bilinmeyen_havuz.csv`: 08 oluşturur (60 tip, 1964 kayıt). `preprocess`/`features` değişirse `--yeniden` ile baştan çıkar.
- `data/6170897_<sınıflar>.npz`: `loader.load_plaid` oluşturur.
- `results/12_blond_kesitler.npz` (git'e girmez) ve `12_blond_oznitelikler.csv`: 12 oluşturur; `kes` yeniden çalışınca öznitelikler kendiliğinden yenilenir.
- `results/canli_modeller/model_*.joblib`: `live.train_model` oluşturur (dışarıda tutulan cihaz seti başına bir model).

Bunlar varsa ilgili scriptler ham veriyi hiç okumuyor. Kodu değiştirip sonucun değişmediğini görüyorsan sebebi büyük ihtimalle bu.

---

## 7. Hangi belgede ne var?

| Sorun | Bakılacak belge |
|---|---|
| Hangi dosya kimi kullanıyor? | **bu belge** |
| Bir dosyanın içi nasıl çalışıyor? | `kodlar nasıl çalışıyor.md` |
| Neden böyle yapılmış? (teori, deney günlüğü D-01…, temel çizgi T-01) | `teori.md` |
| Donanım nasıl? | `sistem.md` |
| Sırada ne var? | `todo.md`, `eylem-plani.md` |
| Ne zaman ne yaptık, rapora ne girecek? | `kayit-defteri.md` |
| Kontrol paneli nasıl kullanılır? | `panel-kullanim.md` |
| Bunu nasıl öğrenirim? | `kavrama ve özümseme.md`, `exercises/README.md` |
