# Kontrol paneli: nasıl kullanılır

`panel.py`, projenin araçlarını tarayıcıdan düğmeyle çalıştırmak için yazılmış küçük bir uygulama. Kendi hesabı yok; `src/` içindeki kodu çağırıyor. Yani panelde gördüğün her sonuç, komut satırından alacağın sonucun aynısı.

---

## 1. Kurulum (bir kez)

Komut isteminde (Anaconda Prompt ya da terminal) **sinyal işleme klasörünün içindeyken**:

```
pip install -r requirements.txt
```

Bu komut projenin kullandığı bütün paketleri kurar: streamlit, xgboost, imageio-ffmpeg, pyserial, h5py ve diğerleri.

## 2. Açmak ve kapatmak

```
cd "C:\Users\hilmi\Desktop\bitirme\sinyal işleme"
python -m streamlit run panel.py
```

- Tarayıcıda kendiliğinden açılır (adres: `http://localhost:8501`). Açılmazsa bu adresi tarayıcıya yaz.
- İlk açılışta e-posta soran bir soru çıkarsa boş bırakıp Enter'a bas.
- Kapatmak için komut istemine dön ve **Ctrl+C**.
- Kodu değiştirdiysen (ya da ben değiştirdiysem) sağ üstteki ⋮ menüsünden **Rerun**'a bas (ya da klavyede **R**). Paneli yeniden başlatmana gerek yok.

**Dil:** Sağ üstteki kutudan **English** (varsayılan) ya da **Türkçe**. Hesaplar ve sonuçlar dilden bağımsız; değişen yalnızca ekrandaki yazılar. Dil değişince ayarlar varsayılana döner (senaryo, tohum vb.), yeniden **Play / Oynat**'a basmak gerekir. Bu belgedeki etiketler Türkçe ekrana göre; İngilizce karşılıkları:

| Türkçe | English |
|---|---|
| Eğitim ve değerlendirme · Tek kayıt · Canlı demo · Testler · Kayıtlar | Training and evaluation · Single recording · Live demo · Tests · Recordings |
| Tohum · Görülmemiş cihazlar · Yalnız 230 V cihazlar · Uyarı süreleri | Seed · Unseen devices · 230 V devices only · Warning times |
| ▶ Oynat · ▶ Kaydı aç ve sor · ▶ Eğit ve değerlendir | ▶ Play · ▶ Open and classify · ▶ Train and evaluate |
| Dizi · Ham diziyi düzenle · Boş | Sequence · Edit raw sequence · Idle |
| tanınmadı · ısıtıcı (X olabilir) · yabancılık skoru | not recognized · heater (possibly X) · novelty score |
| takıldı · çıkarıldı · uyarı · tanıma süresi | plugged in · unplugged · warning · time to identify |
| Güç ve enerji · Aylık fatura · Uyarılar · Isıtıcı oturumları | Power and energy · Monthly bill · Warnings · Heater sessions |

Testlerin konsol çıktısı (Çıktı / Output) iki dilde de Türkçe.

**Neden `python -m streamlit`?** Anaconda'daki eski `streamlit` başlatıcısı yeni sürümle uyumsuz. `python -m` başlatıcıyı atlayıp paketi doğrudan çalıştırır.

---

## 3. Sekmeler

### 3.1 Eğitim ve değerlendirme

Modeli eğitip "hiç görmediği cihazlarda ne kadar başarılı?" sorusunu ölçer (teori.md T-01).

| Ayar | Ne demek | Önerilen |
|---|---|---|
| Model | RF (Random Forest) ya da XGB (XGBoost) | RF (projenin ana modeli) |
| Öznitelik seti | Modele hangi sayıların verileceği | `hepsi` (demo bununla çalışıyor) |
| Bölme | Veri eğitim ve test diye nasıl ayrılacak | `cihaz` (dürüst olan) |
| Tohum sayısı | Deneyin kaç kez farklı rastgele ayrımla tekrarlanacağı | 3 (hızlı), rapor için 10 |

Ayarlar ve **▶ Eğit ve değerlendir** düğmesi üstteki çerçeveli kartta, tek satırda. Sonuçlar ayırıcı çizginin altında; en üstte hangi ayarlarla çalıştırıldığı kutucuklarla yazar (ör. `RF` `hepsi öznitelikler` `cihaz bölme` `3 tohum`).

**▶ Eğit ve değerlendir**'e bastıktan sonra ekranda şunlar çıkar:
- **Makro F1:** Altındaki satır, karşılaştırma için T-01'deki 0.900 ± 0.018'i hatırlatır.
- **Tohumlar arası std:** Sonucun tohumdan tohuma ne kadar oynadığı. Fark bundan küçükse gerçek bir iyileşme sayılmaz.
- **Doğruluk, 50 Hz kayıtlar:** Yalnızca 50 Hz'de (Avrupa şebekesinde) ölçülmüş kayıtlardaki başarı.
- **Sınıf F1:** Turuncu çubuk = 0.8'in altında, yani zayıf sınıf. Bugün bu yalnızca kettle.
- **Karışıklık matrisi:** Satır gerçek sınıf, sütun modelin tahmini. Köşegen dışındaki her sayı bir karışıklık.

**Denemeye değer:**
- `Bölme: rastgele` seç ve sonucu `cihaz` ile karşılaştır. Neredeyse 1.0 çıkar, çünkü model aynı cihazın başka kayıtlarını eğitimde görmüş oluyor. Raporda neden cihaz bazlı bölme kullandığımızın kanıtı bu.
- `Öznitelik seti: olceksiz` ile `hepsi`'yi karşılaştır. Açılış özniteliklerinin katkısını görürsün (~0.80 → 0.90).

### 3.2 Tek kayıt

Bir kaydı seçip modelin o kayıt hakkında ne düşündüğünü gösterir.

1. Üstteki kartta **Veri seti**, **Sınıf** ve **Kayıt**'ı seç. Kayıt listesindeki ad, cihazın kimliği: `PLAID/house13` ya da `WHITED/Kettle/Clatronic` gibi.
2. Kartın sağındaki **▶ Kaydı aç ve sor**'a bas.

Ekranda şunlar çıkar:
- **Gerçek / Model:** Modelin cevabının altında yeşil "doğru" ya da kırmızı "yanlış" yazar. Kettle ve saç kurutmada "ısıtıcı (… olabilir)" cevabı doğru sayılır.
- **Yabancılık skoru:** Altında eşik yazar. Skor eşiği aşarsa model isim vermez, "tanınmadı" der (D-11).
- **Güç satırı:** Cihazın gücü ve varsayılan günlük kullanımla aylık TL karşılığı.
- **Açılış anı:** Cihazın takıldığı ana yakın ham akım.
- **Bir periyot:** 10 periyodun ortalaması (temsilci periyot); gri gerilim, mavi akım.
- **V-I eğrisi:** Akımın gerilime göre çizimi. Bir direnç düz bir çizgi verir; laptop gibi cihazlar ince, keskin bir şekil.
- **Sınıf olasılıkları** ve **öznitelikler** tablosu. Öznitelikler Türkçe adları ve birimleriyle yazılı; `kodda` sütunu koddaki adı (`h3_oran` gibi).

**Önemli:** Model her seferinde **o cihaz hariç** eğitilir, yani o cihazı hiç görmemiş olur. İlk seçimde bu ~30–60 s sürer; aynı cihaz tekrar seçilince anında gelir.

**Denemeye değer:** Bir kettle ve bir saç kurutma aç. Temsilci periyotlarının ve V-I eğrilerinin ne kadar benzediğini gör. D-10'un "neden ayıramıyoruz?" sorusunun cevabı bu.

### 3.3 Canlı demo

Simülatör kartın yerine geçer; canlı hat sunumdaki gibi çalışır (T-03, T-04).

Sekmenin en üstünde **Kaynak** seçimi var: **Simülatör (veri setleri)** ya da **Gerçek kart (seri port)**. Aşağıdaki adımlar simülatör içindir; gerçek kart için Bölüm 3.3.1.

#### 3.3.1 Gerçek kart

**Demo kartı** kutusu: firmware `DEMO_DAC 1` ile yüklüyse işaretle. Kartın çaldığı cihazlar modelin eğitiminden çıkarılır (`firmware/demo-modu.md`).

1. **Seri port:** Ölçümde CP2102 ("Silicon Labs CP210x"). ST-LINK portu ("STLink Virtual COM Port") yalnızca şebekesiz sınamada. Kutu prizdeyken ST-LINK micro-USB'si takılı olmaz.
2. **Kalibrasyon:** `python -m src.calibrate --port COMx` ile üretilen `kalibrasyon/*.json`. Yoksa **(nominal)**.
3. **Uyarı süreleri:** gerçek ya da 10 kat kısa.
4. **▶ Başlat.** İlk seferde model hazırlanır (~1 dk). Ekran saniyede bir yenilenir: üstte anlık akım, gerilim, güç, geçen süre, CRC hatası ve kayıp örnek; altında simülatördeki gibi grafik, olay tablosu, güç ve enerji, aylık fatura, uyarılar. Grafikte "gerçekte takılı" bandı yoktur (onu yalnız simülatör bilir).
5. **■ Durdur** akışı keser, son durum ekranda kalır.

Kullanılan model bütün veriyle eğitilmiş modeldir. Hat, komut satırındaki `python -m src.live port --port COMx` ile aynıdır.

Bütün ayarlar üstteki çerçeveli kartta. İlk satır: **Hazır senaryo**, **Tohum**, **Uyarı süreleri**. İkinci satır: iki onay kutusu, senaryonun renkli kutucuklarla gösterimi (**Dizi**) ve sağda **▶ Oynat** düğmesi. Kutucukların renkleri yük türünü gösterir: gri boş priz, turuncu ısıtıcılar, mor laptop, yeşil motorlar, sarı ampul. Ham metin, kartın altındaki kapalı **Ham diziyi düzenle** bölümünde.

1. **Hazır senaryo** seç (diziyi doldurur):
   - **Dört cihaz:** laptop, kettle, saç kurutma, vantilatör.
   - **Altı sınıf:** altı sınıfın hepsi sırayla.
   - **Isıtıcı uyarıları (kısaltılmış süreler, ~6 dk):** ısıtıcı uyarılarını birkaç dakikada görmek için. Gerçek sürelerle denemek için senaryoya `utu:2400` ya da `isitici:2400` yaz (40 dakikalık akış ~1 dakikada işlenir).
2. Diziyi değiştirmek için **Ham diziyi düzenle**'yi aç ve metni değiştir: `sınıf:saniye`, virgülle ayrılmış. `bos` = priz boş. Enter'a basınca üstteki kutucuklar güncellenir. Metin okunamazsa kutucukların yerine kırmızı bir uyarı çıkar.
   Örnek: `bos:2,laptop:6,bos:3,rezistif:6,bos:2`
   Sınıf adları: `rezistif` (kettle), `sac_kurutma`, `laptop`, `vantilator`, `akkor_ampul`, `supurge`. Termostatlı ısıtıcılar: `utu`, `isitici` (bir kettle kaydı termostat desenine göre açılıp kapanır).
3. **Tohum:** Aynı tohum her seferinde aynı kayıtları seçer; farklı tohum farklı cihazlar getirir.
4. **Uyarı süreleri:** Gerçek (10 dk / 30 dk) ya da 10 kat kısa (1 dk / 3 dk).
5. **Yalnız 230 V cihazlar** (varsayılan açık): Simülatör yalnızca prizimiz gibi 230 V / 50 Hz'de kaydedilmiş cihazları kullanır: WHITED ve COOLL; laptoplar BLOND'daki Alman laptoplarından (T-09). Kapalıyken ABD (PLAID, 120 V) cihazları da seçilebilir ve seçimlerin çoğu onlardan gelir. Bu mod `results/12_blond_kesitler.npz` dosyasına ihtiyaç duyar.
6. **Görülmemiş cihazlar:** İşaretliyse her sınıftan 2 cihaz eğitimden çıkarılır ve simülatör yalnızca onları gösterir. Dürüst demo budur; işaretini kaldırırsan sonuç olduğundan iyi görünür.
7. **▶ Oynat**'a bas.

Grafik şöyle okunur (altında lejant da var):
- **Siyah çizgi:** akımın RMS'i,
- **mavi bant ve üstündeki mavi yazı:** gerçekte takılı olan cihaz ve süresi,
- **mavi kesikli çizgi ve yanındaki siyah yazı:** modelin "takıldı, bu X" kararı,
- **gri kesikli çizgi:** "çıkarıldı" kararı,
- **kırmızı çizgi:** güvenlik uyarısı.

**Sayfanın sırası:** grafik → mesajlar → güç ve enerji → aylık fatura → uyarılar.

**Uyarılar** (en altta, T-08): Kırmızı kutular güvenlik uyarıları. Tanınmayan cihazlar altında düz yazıyla listelenir. Uyarı yoksa yalnızca "Uyarı yok." yazar. Güvenlik uyarıları şimdilik ısıtıcılar için (en tehlikeli cihazlar): bir ısıtıcı 10 dakikadan uzun hiç kapanmadan çalışırsa ya da 30 dakikadır termostatla açılıp kapanıyorsa. Bir ısıtıcı takıldıysa altında kapalı bir **Isıtıcı oturumları** bölümü çıkar: kaç döngü yaptığı, ne kadar açık kaldığı, davranışının neye benzediği (kettle / ütü / oda ısıtıcısı). Uyarı varsa bu bölüm açık gelir. Ara bilgi mesajları "Diğer mesajlar" bölümünde. Diğer cihazlar için "normalden fazla çekiyor" türü uyarılar kendi kayıtlarımızdan sonra eklenecek.

Mavi yazı ile siyah yazıyı karşılaştırarak sistemin doğru bilip bilmediğini görürsün. "ısıtıcı (kettle olabilir)" gibi bir cevap, kettle ve saç kurutma için doğru sayılır.

Altındaki tabloda her olay bir satır: zaman, olay (takıldı / çıkarıldı / uyarı), cihaz, güç, açık kalma süresi, enerji ve tanıma süresi (takmadan karara geçen süre). **Gerçekte takılanlar**'ı açınca simülatörün hangi kayıtları kullandığı görünüyor.

**Güç ve enerji tablosu.** Her cihaz için açık kalma süresi, ortalama güç, gerilim ve harcadığı enerji (Wh). Gerilim sütununa dikkat: PLAID kayıtları ABD'de 120 V'ta alındı, bu yüzden oradaki güçler Türkiye'deki değerler değil. Gerçek prizde kart 230 V'ta ölçecek.

**Aylık fatura.**
1. **Birim fiyat** kutusunda 3.24 TL/kWh yazılı (mesken, vergiler dahil, EPDK Nisan 2026). Faturadaki fiyat farklıysa değiştir.
2. Tabloda her cihazın **gücü** (demodan ölçülen) ve **günde kaç saat kullanıldığı** (tahmin) var. İkisi de hücreye çift tıklanarak değiştirilebilir.
3. Altta cihaz başına aylık TL (parantezde kWh), sağda aylık toplam.

Hesap: güç [W] × günlük saat × gün ÷ 1000 = kWh, kWh × birim fiyat = TL.

**Denemeye değer:** Laptopun günlük kullanımını 4 saatten 8 saate çıkar. Laptop kettle'dan 30 kat az güç çekiyor ama aylık faturada kettle'a yaklaşıyor. Faturayı güç değil, güç × süre belirliyor.

### 3.4 Testler

Kart gerektirmeyen beş kendini sınama testi. Her biri **Geçti** ya da **Kaldı** der; çıktısı altında.

| Test | Neyi sınar |
|---|---|
| Alıcı ve paket formatı (T-02) | Bozuk, kayıp ve çöp baytlar arasında paketler doğru çözülüyor mu? |
| Simülatör, alıcı ve olay tespiti (T-03) | %1 kayıp ve bozulmayla bütün takma/çıkarma olayları doğru periyotta bulunuyor mu? |
| Kalibrasyon, kusurlu sanal kart (T-06) | Kusurları bilinen sanal bir kart doğru kalibre ediliyor mu? |
| Güç ve enerji hesabı (T-07) | Bir direncin gücü, bobinde sıfır güç, aylık kWh hesabı doğru mu? |
| Isıtıcı uyarı kuralları (T-08) | Kettle'da uyarı yok, 11 dk kesintisizde ve 40 dk ütüde uyarı zamanında, "tanımadım" denen dirençte de uyarı, laptopta uyarı yok |

Kodda bir şey değiştiğinde önce bunları çalıştır. Hepsi geçtiyse temel zincir sağlam demektir.

### 3.5 Kayıtlar

- **Prototip kayıtları:** Kart gelince `python -m src.collect` ile alınan kayıtların özeti: cihaz başına kaç kayıt, kaçı sorunsuz, ortalama akım ve güç (T-05).
- **Kalibrasyon dosyaları:** `python -m src.calibrate` ile üretilen `kal_<tarih>.json` dosyaları (T-06).

Kart gelmeden bu sekme boştur.

---

## 4. Sık karşılaşılan hatalar

| Hata | Sebep | Çözüm |
|---|---|---|
| `No module named 'streamlit.cli'` | Eski başlatıcı | `python -m streamlit run panel.py` |
| `No module named 'xgboost'` ya da başka bir paket | Paket kurulu değil | `pip install -r requirements.txt` |
| "COOLL dosyalarını okumak için ffmpeg gerekiyor" | ffmpeg yok | `pip install imageio-ffmpeg` |
| `panel.py` bulunamadı | Yanlış klasördesin | `cd "C:\Users\hilmi\Desktop\bitirme\sinyal işleme"` |
| Sayfa uzun süre "Running…" diyor | İlk model eğitimi | 1 dk bekle; sonra önbellekten hızlı gelir |

---

## 5. Terimler (kısa)

| Terim | Kısaca |
|---|---|
| **Sınıf** | Modelin ayırt etmeye çalıştığı cihaz türü (kettle, laptop, …). Projede 6 tane. |
| **Öznitelik** | Bir kayıttan çıkarılan sayı: harmonik oranları, güç faktörü, açılış tepesi gibi. Model kaydın kendisine değil bu sayılara bakar. Bizde 31 tane. |
| **Öznitelik seti** | Hangi özniteliklerin kullanılacağı. `olceksiz`: yalnızca şekil (ölçekten bağımsız). `+mutlak`: akım, güç gibi büyüklükler de. `+acilis`: açılış davranışı da. `hepsi`: üçü birden. |
| **RF (Random Forest)** | Yüzlerce karar ağacının oylamasıyla karar veren model. Projenin ana modeli. |
| **XGB (XGBoost)** | Ağaçları sırayla, bir öncekinin hatasını düzelterek kuran model. Karşılaştırma için. |
| **Bölme (cihaz / rastgele)** | Veriyi eğitim ve test diye ayırma biçimi. *Cihaz:* bir cihazın bütün kayıtları ya eğitimde ya testte, model test cihazını hiç görmez; gerçek hayata benzer. *Rastgele:* aynı cihazın kayıtları iki tarafa da düşebilir; sonuç yanıltıcı derecede iyi çıkar. |
| **Çapraz doğrulama (5 kat)** | Veri 5 parçaya bölünür; her parça bir kez test, diğer 4'ü eğitim olur. Her kayıt tam bir kez test edilmiş olur. |
| **Seed (tohum)** | Rastgeleliğin başlangıç sayısı. Aynı seed aynı sonucu verir; farklı seed'lerle tekrarlamak sonucun ne kadar oynadığını gösterir. |
| **F1** | Bir sınıf için hem "bulduklarının ne kadarı doğru" hem "doğruların ne kadarını buldu" sorularının ortak puanı. 1 mükemmel, 0 hiç. |
| **Makro F1** | Bütün sınıfların F1'inin ortalaması. Az kayıtlı sınıflar da eşit ağırlık alır. |
| **± std (standart sapma)** | Seed'ler arasındaki oynama. İki sonuç arasındaki fark bundan küçükse "fark yok" sayılır. |
| **Karışıklık matrisi** | Hangi sınıfın hangisiyle karıştırıldığını gösteren tablo. Köşegen doğrular. |
| **Temsilci periyot** | Cihaz oturduktan sonraki 10 periyodun (her biri 20 ms, 256 örnek) ortalaması. Öznitelikler bundan hesaplanır. |
| **V-I eğrisi** | Bir periyot boyunca akımın gerilime karşı çizimi. Yükün "imzası". |
| **RMS** | Bir dalganın etkin değeri. Ekrandaki "0.73 A" bu. |
| **Tanımadım / yabancılık skoru** | Model bir kaydın eğitimde gördüklerine ne kadar benzemediğini ölçer. Eşiği aşarsa isim söylemek yerine "tanımadım" der; panelde "tanınmadı" diye yazar (D-11). |
| **Rezistif ısıtıcı (muhtemelen …)** | Kettle ile saç kurutmayı emin ayıramadığında verilen dürüst cevap; panelde "ısıtıcı (… olabilir)" diye yazar (D-10, D-11). |
| **Olay** | Akımda ani değişim: takıldı, çıkarıldı ya da kademe değişti (D-12). |
| **Tanıma süresi (gecikme)** | Cihazın takılmasından karar yazılana kadar geçen süre. Çoğu cihazda ~1.2 s, motorlularda en fazla 4 s. |
| **Görülmemiş cihaz** | Eğitimde hiç kaydı bulunmayan cihaz. Dürüst ölçüm yalnızca bunlarla yapılır. |
| **Simülatör** | Veri setlerindeki kayıtlardan, kartımızın göndereceği baytların aynısını üreten program (T-03). Kart yokken canlı demoyu mümkün kılar. |
| **Kalibrasyon** | Kartın ofset, ölçek ve faz hatalarını ölçüp düzeltme (D-14, T-06). |
| **Aktif güç (W)** | Cihazın gerçekten harcadığı güç: bir periyotta gerilim × akımın ortalaması. Faturaya giren bu. |
| **Enerji (Wh, kWh)** | Güç × süre. 1000 W'lık cihaz 1 saatte 1 kWh harcar. Fatura kWh ile ödenir. |
| **Birim fiyat (TL/kWh)** | 1 kWh'in fiyatı, vergiler dahil. Mesken için ~3.24 TL (Nisan 2026). |
| **Güç faktörü (PF)** | Aktif gücün, gerilim × akıma oranı. Saf dirençte 1, laptop adaptöründe ~0.5. |
| **THD** | Akımın ne kadar "bozuk" olduğu: harmoniklerin temel bileşene oranı. Dirençte ~0, laptopta ~1.4. |
| **Termostat döngüsü** | Ütü ya da ısıtıcının sıcaklığı korumak için kendini açıp kapatması. Prizden bakınca "kapandı, yine açıldı" görünür. |
| **Oturum** | Bir ısıtıcının açıldığı andan son döngüsünün bitmesine kadar geçen süre (aradaki termostat kapanmaları dahil). |
| **Kırpılma** | Akım sensörün ölçebileceğinden büyük olunca tepesinin kesilmesi. Güç eksik ölçülür. Sensörden 1 tur geçirmek aralığı iki katına çıkarır (T-07). |

Ayrıntılı açıklamalar: `teori.md` (kayıt numaralarıyla, ör. D-11), `kodlar nasıl çalışıyor.md` (13p: panelin kendisi).

**Görünüm:** Renkler ve tema `.streamlit/config.toml` dosyasında. Panel bu klasörden açılınca okunur. Başlıktaki ve dizideki kutucukların stili `panel.py`'nin başındaki küçük CSS bloğunda.
