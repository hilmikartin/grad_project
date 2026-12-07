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
- Kodu değiştirdiysen (ya da ben değiştirdiysem) sayfanın sağ üstündeki **Rerun** düğmesine basmak yeterli. Paneli yeniden başlatmana gerek yok.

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
| Seed sayısı | Deneyin kaç kez farklı rastgele ayrımla tekrarlanacağı | 3 (hızlı), rapor için 10 |

**Eğit ve değerlendir**'e bastıktan sonra ekranda şunlar çıkar:
- **Makro F1:** Altındaki küçük sayı, T-01'deki 0.900'a göre fark.
- **± std:** Sonucun seed'den seed'e ne kadar oynadığı. Fark bundan küçükse gerçek bir iyileşme sayılmaz.
- **50 Hz doğruluğu:** Yalnızca 50 Hz'de (Avrupa şebekesinde) ölçülmüş kayıtlardaki başarı.
- **Sınıf bazında F1:** Turuncu çubuk = 0.8'in altında, yani zayıf sınıf. Bugün bu yalnızca kettle.
- **Karışıklık matrisi:** Satır gerçek sınıf, sütun modelin tahmini. Köşegen dışındaki her sayı bir karışıklık.

**Denemeye değer:**
- `Bölme: rastgele` seç ve sonucu `cihaz` ile karşılaştır. Neredeyse 1.0 çıkar, çünkü model aynı cihazın başka kayıtlarını eğitimde görmüş oluyor. Raporda neden cihaz bazlı bölme kullandığımızın kanıtı bu.
- `Öznitelik seti: olceksiz` ile `hepsi`'yi karşılaştır. Açılış özniteliklerinin katkısını görürsün (~0.80 → 0.90).

### 3.2 Tek kayıt

Bir kaydı seçip modelin o kayıt hakkında ne düşündüğünü gösterir.

1. **Veri seti**, **Sınıf** ve **Kayıt**'ı seç. Kayıt listesindeki ad, cihazın kimliği: `PLAID/house13` ya da `WHITED/Kettle/Clatronic` gibi.
2. **Kaydı aç ve modele sor**'a bas.

Ekranda şunlar çıkar:
- **Gerçek / Modelin cevabı:** Yeşil "doğru", kırmızı "yanlış". Kettle ve saç kurutmada "rezistif ısıtıcı (muhtemelen …)" cevabı doğru sayılır.
- **Yabancılık skoru:** Eşiği aşarsa cevap "tanımadım" olur (D-11).
- **Açılış anı:** Cihazın takıldığı ana yakın ham akım.
- **Temsilci periyot:** 10 periyodun ortalaması; gri gerilim, mavi akım.
- **V-I eğrisi:** Akımın gerilime göre çizimi. Bir direnç düz bir çizgi verir; laptop gibi cihazlar ince, keskin bir şekil.
- **Sınıf olasılıkları** ve **öznitelikler** tablosu.

**Önemli:** Model her seferinde **o cihaz hariç** eğitilir, yani o cihazı hiç görmemiş olur. İlk seçimde bu ~30–60 s sürer; aynı cihaz tekrar seçilince anında gelir.

**Denemeye değer:** Bir kettle ve bir saç kurutma aç. Temsilci periyotlarının ve V-I eğrilerinin ne kadar benzediğini gör. D-10'un "neden ayıramıyoruz?" sorusunun cevabı bu.

### 3.3 Canlı demo

Simülatör kartın yerine geçer; canlı hat sunumdaki gibi çalışır (T-03, T-04).

1. **Senaryo** kutusuna sırayla ne olacağını yaz: `sınıf:saniye`, virgülle ayrılmış. `bos` = priz boş.
   Örnek: `bos:2,laptop:6,bos:3,rezistif:6,bos:2`
   Sınıf adları: `rezistif` (kettle), `sac_kurutma`, `laptop`, `vantilator`, `akkor_ampul`, `supurge`.
2. **Tohum:** Aynı tohum her seferinde aynı kayıtları seçer; farklı tohum farklı cihazlar getirir.
3. **Görülmemiş cihazlar:** İşaretliyse her sınıftan 2 cihaz eğitimden çıkarılır ve simülatör yalnızca onları gösterir. Dürüst demo budur; işaretini kaldırırsan sonuç olduğundan iyi görünür.
4. **Oynat**'a bas.

Grafik şöyle okunur:
- **Siyah çizgi:** akımın RMS'i,
- **mavi bant:** cihazın gerçekte takılı olduğu süre,
- **mavi kesikli çizgi:** "takıldı" kararı,
- **turuncu kesikli çizgi:** "çıkarıldı" kararı.

Altındaki tabloda ekrana yazılan mesajlar ve gecikme var; **Gerçekte olan**'ı açınca simülatörün hangi kayıtları kullandığı görünüyor.

### 3.4 Testler

Kart gerektirmeyen üç kendini sınama testi. Her biri **GEÇTİ** ya da **KALDI** der; çıktısı altında.

| Test | Neyi sınar |
|---|---|
| Alıcı ve paket formatı (T-02) | Bozuk, kayıp ve çöp baytlar arasında paketler doğru çözülüyor mu? |
| Simülatör → alıcı → olay tespiti (T-03) | %1 kayıp ve bozulmayla bütün takma/çıkarma olayları doğru periyotta bulunuyor mu? |
| Kalibrasyon (T-06) | Kusurları bilinen sanal bir kart doğru kalibre ediliyor mu? |

Kodda bir şey değiştiğinde önce bu üçünü çalıştır. Üçü de GEÇTİ ise temel zincir sağlam demektir.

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
| **Tanımadım / yabancılık skoru** | Model bir kaydın eğitimde gördüklerine ne kadar benzemediğini ölçer. Eşiği aşarsa isim söylemek yerine "tanımadım" der (D-11). |
| **Rezistif ısıtıcı (muhtemelen …)** | Kettle ile saç kurutmayı emin ayıramadığında verilen dürüst cevap (D-10, D-11). |
| **Olay** | Akımda ani değişim: takıldı, çıkarıldı ya da kademe değişti (D-12). |
| **Gecikme** | Cihazın takılmasından karar yazılana kadar geçen süre. Bizde ~1.2 s. |
| **Görülmemiş cihaz** | Eğitimde hiç kaydı bulunmayan cihaz. Dürüst ölçüm yalnızca bunlarla yapılır. |
| **Simülatör** | Veri setlerindeki kayıtlardan, kartımızın göndereceği baytların aynısını üreten program (T-03). Kart yokken canlı demoyu mümkün kılar. |
| **Kalibrasyon** | Kartın ofset, ölçek ve faz hatalarını ölçüp düzeltme (D-14, T-06). |

Ayrıntılı açıklamalar: `teori.md` (kayıt numaralarıyla, ör. D-11), `kodlar nasıl çalışıyor.md` (13p: panelin kendisi).
