# Akıllı Priz – Yüksek Not İçin Eylem Planı

**Tarih:** 2 Aralık 2026 (5 Aralık: değerlendirme formuna göre önceliklendirildi, Bölüm 0)
**Hedef:** 31 Aralık 2026 dönem sonu sunumu ve Bitirme I raporu
**Dayandığı belgeler:** ELM-491 değerlendirme formu, konu bildirim formu (28.09.2026), öneri sunumu (`sunum/Bitirme_Sunumu_Akilli_Priz_v2.pptx`), `sistem.md`, `todo.md`, `recommendations.md`, `teori.md` (D-01…D-09), `results/04_log.txt`

> **Sezgi:** Komisyon dönem sonunda iki şeye bakacak: söz verdiğimiz şeyleri yaptık mı, yapmadıklarımızı neden değiştirdik? Proje önerideki plandan epey ayrıldı. Değişikliklerin çoğu projeyi daha iyi yapıyor (daha hızlı örnekleme, daha dürüst değerlendirme, daha güvenli kutu). Ama değişiklik gerekçesiz görünürse "plana uymadılar" diye okunur. Bu plan iki işi birlikte yapıyor: farkları gerekçeli bir hikâyeye çevirmek ve hâlâ açık olan zayıf noktaları kapatmak.

---

## 0. Değerlendirme formuna göre öncelikler

**Kaynak:** ELM-491 Bitirme Çalışması-I Değerlendirme Formu (5 Aralık'ta eklendi). Bu bölüm planın geri kalanından önce gelir: bir iş forma bir ölçütle bağlanmıyorsa öncelik sırasında aşağı iner.

> **Sezgi:** Notun yalnızca %35'i (Ölçüt 2) "teknik olarak ne yaptık" sorusu. Kalan %65'in büyük kısmı süreç ve belgeleme: plana uyduk mu, hocayla düzenli görüştük mü, maliyet ve risk gerçekçi mi, rapor bilimsel formatta mı? Teknik taraftaki ilerleme zaten iyi. Not kaybı en çok belgeleme tarafından gelir.

| Ölçüt | Ağırlık | Kim | Durum | Not getirecek işler |
| --- | --- | --- | --- | --- |
| **1. İlerleme** (iş-zaman çizelgesine uyum, danışman görüşmeleri) | %20 | **Yalnız danışman** | 🟡 Sinyal işleme (İP3) plandan önde. Danışmanla henüz görüşülmedi (5 Aralık). Önceki yıllarda görüşmeden yüksek not alanlar olmuş, yani hoca düzenli görüşme beklemiyor olabilir. | **Tek, hazırlıklı bir görüşme** (Bölüm 0.2): ekip durum özeti + değişikliklere onay + "ne sıklıkla bilgi verelim?". Sonrası hocanın cevabına göre. Gantt'a göre ilerleme tablosu (İP1–İP5 → % tamam). |
| **2. Literatür, yöntem, gerçekleştirme** | %35 | Jüri | ✅ Güçlü: 3 veri seti, karar günlüğü, cihaz bazlı değerlendirme. ⚠️ "Gerçekleştirme oranı" donanımın çalışmasına bağlı. | Prototip v1'in örnekleme yapıp PC'ye veri göndermesi (İP4). Kettle/saç kurutma ve bilinmeyen cihaz deneyleri ("karmaşık mühendislik problemi" kanıtı). **Gerçekçi kısıtlar** başlığı (güvenlik, maliyet, standartlar, ölçüm sınırı). |
| **3. Maliyet-zaman-risk** | %20 | Jüri | ⚠️ Öneri bütçesi (5.550 TL, F446, PCB) ve risk tablosu eskidi. | **Gerçekleşen maliyet tablosu** (sipariş edilen + alınacaklar listesi v2, öneriyle karşılaştırmalı). **Güncel Gantt** (sapmalarla). **Risk tablosu v2**: gerçekleşen riskler ve nasıl kapatıldıkları (ör. ST-LINK + izolatör uyumsuzluğu → CP2102). |
| **4. İlerleme raporu** | %15 | Jüri | ❌ Başlanmadı. Sunumdan (%10) daha ağır. | IEEE formatında, `teori.md` + `sistem.md` + karar günlüğünden derlenen rapor. Kaynakça ve atıf kontrolü. **Hafta 2'de başlar**, sona kalmaz. |
| **5. Sunum ve sözlü sınav** | %10 | Jüri | — | Süre provası. **Her ekip üyesi** kendi kısmını anlatıp sorulara cevap verebilmeli (sözlü sınav, notlar bireysel). |

**Bireysel not:** Formda grup içindeki öğrencilere farklı not verilebiliyor ve gerekçesi yazılıyor. Raporda ve sunumda **görev dağılımı tablosu** olsun: kim neyi yaptı. Bu tablonun kaynağı Bölüm 0.2'deki ekip durum özeti: her üye kendi kısmını yazar. 31 Aralık'a kadar kalan işlerden (ör. wattmetre doğrulaması, kutu montajı, maliyet/risk tabloları, firmware) her üyenin sahiplenip sözlü sınavda anlatabileceği en az bir iş olsun.

### 0.1 Gantt'a göre güz döneminde ne bekleniyor?

Öneri sunumundaki iş paketleri (slayt 7) jürinin "plana uydular mı?" sorusunun cetveli:

| İş paketi (güz) | Kilometre taşı | Bugünkü durum | Kapanması için |
| --- | --- | --- | --- |
| İP1 Literatür, gereksinim analizi | K1 Öneri sunumu | ✅ Tamam | — |
| İP2 Devre tasarımı, malzeme temini | — | ✅ Tasarım tamam (`sistem.md`, `teori.md` 2.7). 🟡 Malzemenin bir kısmı yolda. | Kalan siparişler bu hafta |
| İP3 Açık veriyle algoritma geliştirme | — | ✅ **Planın önünde:** 3 veri seti, D-01…D-09 | D-10, D-11, 6 sınıf |
| İP4 Prototip v1 ve örnekleme yazılımı | **K2 Prototip v1** | ❌ Donanım bekliyor | Firmware: 12.8 kHz, 2 kanal, CP2102 ile PC'ye. Kutu montajı. |
| İP5 İlk ölçüm doğrulama, dönem raporu | **K3 Bitirme I raporu** | ❌ | Wattmetre karşılaştırması + rapor |

**Bahara ait olanlar (Gantt'ta İP7–İP9):** kendi cihaz verisinin toplanması, sınıflandırıcının kendi veriyle eğitimi, **uyarı mantığı**, arayüz. Bunları güzde kısmen yapmak artı puan, ama yapmamak plana aykırı değil. Bu yüzden uyarı (Bölüm 4.4) "yapılırsa iyi" seviyesine indi.

### 0.2 Danışman görüşmesi: tek görüşme, gerisi hocanın cevabına göre

> **Sezgi:** Önceki yıllarda bu hocadan proje alıp görüşmeye gitmeden yüksek not alanlar olmuş. Yani hoca düzenli görüşme beklemiyor olabilir. Bu yüzden üç görüşme yerine **tek, hazırlıklı bir görüşme** yeterli. Amacı not değil, üç somut şey: (1) öneriden yapılan değişikliklere onay, (2) rapor ve sunumla ilgili bilinmeyenler, (3) hocanın bundan sonra ne beklediğini öğrenmek. Jüride "neden değiştirdiniz?" sorusuna "danışmanımızla konuştuk" demek en güçlü cevap.

**Görüşme (7–11 Aralık, üç kişi birlikte):**

| Getirilecek | Hocaya sorulacak |
| --- | --- |
| 1 sayfalık **ekip durum özeti** (aşağıda): her üyenin yaptığı iş, Gantt'a göre İP1–İP5 durumu, öneriden sapmalar, sipariş durumu | Değişikliklere onay: 12.8 kHz, G474, cihaz bazlı değerlendirme, cihaz listesi |
| %99.9 ↔ %59 grafiği (tek görsel) | Rapor teslim tarihi, formatı, şablonu. Sunum süresi. Disiplin içi/arası. |
| | **"Sizi ne sıklıkla bilgilendirmemizi istersiniz?"** |

**Cevaba göre:**
- *"Sunumda görürüm"* → başka görüşme yok. Yalnızca görüşmeden sonra kısa bir özet e-postası.
- *"Ara ara haber verin"* → 2 haftada bir 3–4 satırlık e-posta. Rapor taslağı hazır olunca (~20 Aralık) bir e-posta.
- *"Rapor taslağını görmek isterim"* ya da tekrar görüşme isterse → ona göre takvime eklenir.

- **Ders sonrası:** Hocanın istatistiksel sinyal işleme dersi en kolay temas noktası. Randevu orada ya da e-postayla istenir.
- **Görüşmeden sonra aynı gün kısa e-posta:** konuşulanlar, onaylanan değişiklikler, öğrenilen tarihler. Hem hocaya yazılı iz bırakır hem raporun kaynağı olur.
- **Görüşme günlüğü** (`danisman-gorusmeleri.md`): tarih · katılanlar · konu · kararlar. Yalnızca gerçekten yapılan görüşme ve yazışmalar girer.

#### Ekip durum özeti (1 sayfa): her üye kendi kısmını yazar

Sinyal işleme tarafı hazır. Ama proje yalnızca o değil ve notlar bireysel veriliyor. Bu yüzden diğer iki üyenin de yaptıklarını **kendi cümleleriyle** kısaca yazması gerekiyor. Görüşmeden en geç 1 gün önce toplanır.

Her üye için aynı şablon (3–5 satır):

```
Ad Soyad — Sorumlu olduğu kısım: ............
Yapılanlar:   (somut çıktılar: dosya, devre, sipariş, deney, belge)
Şu an:        (üzerinde çalışılan iş)
31 Aralık'a kadar: (tamamlanacak 1–2 iş)
Sorun / ihtiyaç:   (varsa: gecikme, eksik parça, hocaya soru)
```

Olası başlıklar (kim ne yaptıysa o yazılır, burada atanmış değil):
- **Sinyal işleme ve sınıflandırma:** ön işleme hattı, 3 veri seti, D-01…D-09, 60→50 Hz aktarımı, cihaz bazlı değerlendirme.
- **Donanım ve tedarik:** devre tasarımı, malzeme listesi ve siparişler, kutu, güvenlik (RCBO, izolasyon).
- **Firmware:** örnekleme, ADC/DMA, PC'ye veri aktarımı.
- **Proje yönetimi ve belgeler:** konu formu, öneri sunumu, maliyet, Gantt, TÜBİTAK 2209-B başvurusu.

Özetin sonuna Gantt satırları gelir: İP1–İP5, her biri için durum ve kimin işi olduğu.

> **Neden kendi cümleleriyle?** Hoca ya da jüri sözlü sınavda herkese kendi kısmını soracak. Kendi yaptığını yazan kişi, onu anlatmaya da hazır olur. Bir kişi herkesin adına yazarsa, notlar ayrışırken bu fark gerekçe olarak görünmez.

### 0.3 En çok not getirecek işler (sıralı)

| # | İş | Ölçüt | Ne zaman |
| --- | --- | --- | --- |
| 1 | **Prototip v1 çalışsın:** örnekleme + PC'ye aktarım + ilk ölçüm (K2) | 1, 2 | Hafta 3–4 |
| 2 | **İlerleme raporu** IEEE formatında, erken başla | 4 | Hafta 2–5 |
| 3 | **Danışmanla tek görüşme** + her üyenin kendi kısmını yazdığı ekip durum özeti | 1, 5 | Özet 6–8 Ara, görüşme 7–11 Ara |
| 4 | **Güncel maliyet, Gantt ve risk tabloları** (öneriyle karşılaştırmalı) | 3 | Hafta 2 |
| 5 | **Referans wattmetreyle** ölçüm doğrulaması (İP5, konu formunda zorunlu) | 2, 1 | Sipariş bu hafta, ölçüm Hafta 4 |
| 6 | Sınıf sayısını 3'ten **6'ya** çıkar (konu formu: 5–8 cihaz) | 2 | Hafta 2 |
| 7 | Kettle/saç kurutma: **rezistif artık** deneyi (D-10) | 2 | Hafta 1–2 |
| 8 | **"Tanımadım"** çıkışı ve ölçülmüş başarısı (D-11) | 2 | Hafta 2–3 |
| 9 | **"Plandan sapmalar"** slaytı/bölümü: rastgele %99.9 ↔ cihaz bazlı %59 | 2, 5 | Hafta 5 |
| 10 | Uyarı ve kWh/TL (Gantt'ta bahar) | — | Zaman kalırsa |

---

## 1. Öneri sunumu ile bugünkü tasarım arasındaki farklar

### 1.1 Karşılaştırma tablosu

| Konu | Konu formu / öneri sunumu | Bugün | Değerlendirme | Eylem |
| --- | --- | --- | --- | --- |
| **Cihaz kapsamı** | "Farklı yük türlerinden 5–8 ev aleti". Sunumda su ısıtıcısı, laptop adaptörü, **vantilatör** örnekleri. | 3 cihaz: kettle, saç kurutma, laptop. Vantilatör listeden düştü. | ⚠️ **Taahhüdün altında.** Ayrıca 3 cihazın ikisi aynı fiziksel tip (rezistif ısıtıcı), yani "farklı yük türü" sayısı aslında 2. | Bölüm 3.1: 6 sınıf |
| **Fonksiyon** | Ölç (W, kWh, TL) · Tanı · **Uyar** | Ölçme ve tanıma planda. Uyarı ve TL yok. | 🟡 Gantt'ta uyarı mantığı bahar (İP8), yani güzde eksik sayılmaz. Raporda "baharda" diye açıkça yazılmalı. | Bölüm 4.4 (zaman kalırsa) |
| **Örnekleme** | 6.4 kHz, periyot başına 128 örnek | 12.8 kHz, 256 örnek, iki ADC eşzamanlı | ✅ İyileşme, gerekçesi var (D-05: örtüşme deneyi; 15. harmoniğe kadar rahat pay). | Rapora D-05 grafiği |
| **Mikrodenetleyici** | STM32F446 (Nucleo-F446RE) | NUCLEO-G474RE: dahili OPAMP ile ×1/×8 çift kazanç | ✅ Düşük akımlı cihazlar için gerekli (risk R1'e doğrudan cevap). | Rapora "neden G474" paragrafı |
| **Akım sensörü** | SCT-013-000 + harici yük direnci | SCT-013-020 (dahili yük direnci), 2 tur | ✅ Daha az parça. İç direnç bilinmiyor, kalibrasyonla ölçülecek. | Kalibrasyon (Hafta 4) |
| **PC bağlantısı** | USB-UART | USART → CP2102 → ADuM3160 izolatör → PC | ✅ Güvenlik artışı. ST-LINK + izolatör uyumsuzluğu bulunup çözüldü: raporda "mühendislik problemi çözümü" olarak anlatılabilir. | — |
| **Prototip biçimi** | Breadboard prototip v1 | RCBO'lu (A tipi, 30 mA), iki bölmeli kutu | ✅ Güvenlik açısından çok daha iyi. | Rapora güvenlik bölümü |
| **Güvenlik sözü** | "İlk testler laboratuvarda **izolasyon trafosuyla**" (Risk R4) | `sistem.md`: gözetim altında ilk enerjilendirme. İzolasyon trafosu geçmiyor. | ⚠️ Sunumda verilen söz plandan düşmüş. | Bölüm 4.6 |
| **Sınıflandırıcı** | Sunum notu: "önce kNN ve RF, sonra V-I görüntüsü + **CNN** (De Baets) ana yaklaşım" | RF ve XGBoost, elle çıkarılmış öznitelikler. CNN bahara. | 🟡 Savunulabilir (az veri, yorumlanabilirlik), ama literatür tablosundaki ana kaynak kullanılmıyor. Gerekçe yazılmalı. | Bölüm 2, bahar maddesi |
| **Değerlendirme** | "k-katlı çapraz doğrulama, karışıklık matrisi" | Cihaz/ev bazlı ayrım (GroupKFold, LOHO) | ✅ **En güçlü değişiklik.** Rastgele k-kat bizim veride sonucu yapay olarak şişiriyor (COOLL: %99.9 → %59). | Bölüm 2, ana slayt |
| **Veri setleri** | PLAID + WHITED + kendi verimiz | + COOLL (Fransa, 50 Hz, açılış fazı kontrollü) | ✅ 60→50 Hz aktarımı üç bağımsız veri setinde sınandı. | — |
| **Hedefler** | ≥ %90 doğruluk, ≤ %3 güç hatası (v1 slaytı, v2'de konuşma notunda) | Tanımlı bir başarı ölçütü yok | ⚠️ "%90 hangi bölmeyle?" sorusu gelecek. | Bölüm 2.2 |
| **Takvim** | Güz sonunda: prototip v1 (K2) + **Bitirme I raporu** (K3) | `todo.md`'de rapor yazımı için bir görev yok | ⚠️ Rapor sona kalırsa sunumla çakışır. | Bölüm 5 |
| **Bütçe** | ~5.550 TL (F446, SCT-013-000, PCB) | Parçalar değişti (RCBO, G474, izolatör, kutular) | 🟡 Raporda güncel maliyet tablosu gerekecek. | Hafta 5, rapor |

### 1.2 Farkları anlatmanın kuralı

Her sapma için raporda ve sunumda aynı üç satır: **ne planlamıştık → ne değişti → hangi deney/veri bu kararı verdirdi.** Bu zaten `teori.md`'deki karar günlüğünün yapısı (soru → yöntem → sonuç → karar). Yani malzeme hazır, yalnızca bir tabloya toplanacak.

> **Sezgi:** "Planı değiştirdik" ile "deneyle planı düzelttik" arasındaki fark, notun farkıdır. İkincisi mühendislik sürecinin kendisidir.

---

## 2. Değerlendirme yöntemi: zayıf görünen yeri en güçlü slayta çevirmek

### 2.1 Neden önemli

Öneride "k-katlı çapraz doğrulama" yazıyor. Bugün kullandığımız cihaz bazlı ayrım daha zor ve daha düşük sayılar veriyor. Jüri yalnızca sayıyı görürse "önerideki %90'ın altında kaldılar" diye düşünebilir. Bu yüzden iki sayıyı yan yana göstermek şart:

| Aynı model, aynı veri (COOLL, 9 tip) | Doğruluk |
| --- | --- |
| Rastgele 5-katlı bölme (önerideki yöntem) | %99.9 |
| Cihaz bazlı bölme (hiç görmediği cihaz) | %59 |

> **Sezgi:** Rastgele bölmede model sınavdan önce soru kâğıdının bir kısmını görmüş öğrenci gibi. Aynı matkabın 20 kaydı birbirinin kopyası olduğu için model "matkapları" değil "o matkabı" ezberliyor. Gerçek kullanımda prize hep yeni bir cihaz takılacak.

### 2.2 Başarı ölçütlerini yeniden tanımla (yazılı olarak)

Önerideki hedefleri silmek yerine **hangi koşulda ölçüldüklerini** netleştir:

| Ölçüt | Tanım | Hedef (öneri) |
| --- | --- | --- |
| Tanıma | Makro F1, **cihaz bazlı** bölme, 6 sınıf, açık veri + kendi veri | ≥ 0.90 (kettle/saç kurutma ayrı raporlanır, Bölüm 3.2) |
| Bilinmeyen cihaz | Eğitimde olmayan tiplerin "tanımadım" denme oranı, bilinen sınıflarda doğruluk kaybı ≤ 5 puan iken | Ölçülüp raporlanır |
| Güç ölçümü | Referans wattmetreye göre P hatası, her cihaz için | ≤ %3 (≥ 0.3 A'de), düşük akımda ayrıca raporlanır |
| Güvenilirlik | Her sonuç 10 farklı seed ile, **ortalama ± std** | — |

### 2.3 Eylemler
- [ ] `train.py`'yi baştan çoklu seed (10) ve cihaz bazlı bölmeyle yaz, çıktı tablosuna ± std koy.
- [ ] Her deney tablosunda "rastgele bölme" satırını da tut (yalnızca karşılaştırma için).
- [ ] Raporda "Neden CNN değil (şimdilik)?" paragrafı: sınıf başına 4–9 cihaz varken derin model ezberlemeye çok yatkın; elle öznitelikler hangi fiziksel farkın tanımayı sağladığını gösteriyor (Bölüm 3.2'deki rezistif artık buna iyi örnek). CNN baharda aynı bölmeyle karşılaştırılacak.
- [ ] Danışman görüşmesinde (Bölüm 0.2) yeni değerlendirme yöntemini ve cihaz listesini anlat. Hocanın onayı, jürideki "neden değişti" sorusunun yarısını baştan cevaplar.

---

## 3. Zayıf nokta 1: kettle ile saç kurutma makinesi

### 3.1 Sorunun özeti (D-07, D-08, D-09)
- Kararlı durumda ikisi de neredeyse saf direnç: PF ≈ 0.994–0.997, THD 0.02–0.04. Tek periyotta birbirinden ayrılmıyorlar.
- Güç de ayırmıyor: ikisi de ~1.8–2.2 kW.
- Açılış tepesi (D-08) PLAID içinde F1'i 0.71 → 0.94 çıkardı, ama COOLL'da bir saç kurutmanın tepesi 1.015 (kettle aralığında) ve 20 kaydın hepsi kettle sanıldı (D-09). Yani %1–5'lik bir farka güveniyoruz ve o fark her makinede yok.

> **Sezgi:** İki cihaz da "suyu ya da havayı ısıtan bir tel". Aralarındaki tek gerçek fiziksel fark, saç kurutma makinesinde küçük bir **fan motoru** olması. Ayrımı motorun izini bulmak üzerine kurmalıyız, şans eseri bulunmuş bir açılış tepesine değil.

### 3.2 Yeni öznitelik: "rezistif artık" (D-10, donanım gerektirmez)

**Fikir:** Saf bir dirençte akım, gerilimin ölçeklenmiş bir kopyasıdır: i(t) = v(t) / R. Her periyot için akımı gerilime en küçük kareler ile oturt ve kalanı ölç:

$$\hat g = \frac{\sum v[n]\,i[n]}{\sum v[n]^2}, \qquad r[n] = i[n] - \hat g\, v[n], \qquad \rho = \frac{\lVert r \rVert}{\lVert i \rVert}$$

- **Kettle:** r yalnızca gürültü ve küçük faz hatası. ρ çok küçük olmalı.
- **Saç kurutma:** Fan motoru (çoğunlukla ısıtıcı telin bir kısmından, köprü diyotla beslenen küçük bir DC motor) doğrusal olmayan küçük bir akım çeker. Bu akım r'de kalır. 9 A'lik ısıtıcı akımının üstünde 0.1–0.3 A'lik bir motor akımı ρ ≈ %1–3 demek.
- **Bonus:** THD, şebeke geriliminin kendi bozulmasını da içerir (D-07: rezistif yükün THD'si PLAID'de 0.027, WHITED'da 0.016, fark şebekeden). ρ ise gerilimin şekline göre ölçüldüğü için şebeke bozulmasını otomatik olarak çıkarır. Yani hem daha hassas hem ülkeden bağımsız olmalı.
- Ek olarak r'nin kendi spektrumu (çift harmonikler, motor fırçalarından gelen 1–6 kHz'lik geniş bant) ayrı öznitelikler olabilir.

**Sayılarla:** 12 bit ADC, ×1 kanalda 1 LSB ≈ 0.8 mV, SCT-013-020 iki turda 100 mV/A → 1 LSB ≈ 8 mA. 0.1 A'lik motor akımı ~12 LSB. Tek periyotta gürültülü, ama 50 periyot (1 s) ortalanınca gürültü ~7 kat düşer. Ölçülebilir sınırda: önce açık veride test edilmeli.

**Deney planı (D-10):**
- [ ] `features.py` → `resistive_residual()`: ρ, r'nin 2./3./5. harmonik oranları, r'nin 1–6 kHz enerjisi.
- [ ] Önce **gerilim ile akım kanalı arasındaki faz farkını** düzelt (faz hatası da r'ye girer). Açık veride bu, en rezistif kayıtlarda ölçülen faz ile yapılabilir; donanımda kettle kalibrasyonu (recommendations madde 3).
- [ ] Üç veri setinde ρ dağılımları: PLAID Heater/Hairdryer, WHITED Kettle (9 cihaz)/HairDryer (6), COOLL Hair_drayer 1–4 ve Paint_stripper (ısıtıcı + fan: saç kurutmaya düşmeli).
- [ ] **Yalnız ikili problem** üzerinde cihaz bazlı F1: (a) eski ölçeksiz, (b) + açılış, (c) + rezistif artık, (d) hepsi. 10 seed.
- [ ] Sonucu olumlu ya da olumsuz D-10 olarak `teori.md`'ye yaz.

**Fiziksel hipotez doğrulanmadı.** Saç kurutma makinesinin motor devresi markaya göre değişiyor (bazı modellerde AC motor). Deney bunun için.

### 3.3 İkinci kanıt kaynağı: zaman ölçeği
Tek periyot ya da açılış yerine **ilk 5–30 saniye**:
- Kettle'ın teli suya gömülü, direnci neredeyse sabit; RMS düz kalır. Saç kurutmanın teli havada ısınır, RMS birkaç saniye boyunca düşer (`kayma_25` bunun kısa sürümüydü, pencereyi uzat).
- Kullanım davranışı: kettle 2–4 dakika sonra **kendiliğinden** ve keskin kapanır; saç kurutma kademe değiştirilir (çok adımlı olaylar). Bu, canlı demoda "ilk tahmin → güncellenmiş tahmin" olarak gösterilebilir.

### 3.4 Kendi verimiz: sayıdan önce **cihaz çeşitliliği**
`todo.md`'de "her cihaz için en az 20 kayıt" var. Ama 1 kettle ve 1 saç kurutmanın 20'şer kaydı cihaz bazlı değerlendirmede **tek bir grup** demek: hiç görülmemiş bir cihazda test edilemez.
- [ ] Hedef: sınıf başına **en az 3, tercihen 4–5 fiziksel cihaz.** Ekipte 3 kişi var: herkes evinden kendi kettle'ını, saç kurutmasını ve laptop şarj aletini getirsin; aile, yurt, arkadaşlardan 1–2 tane daha.
- [ ] Cihaz başına 10–20 açılış yeter (çeşitlilik > tekrar). Saç kurutmanın her kademesi ayrı etiket.
- [ ] Her cihazın etiketinin fotoğrafı (marka, model, güç) metadata CSV'sine.

### 3.5 Karar kapısı ve B planı
| Sonuç (D-10 + kendi verimiz, cihaz bazlı) | Yapılacak |
| --- | --- |
| İkili F1 ≥ 0.90 | Kettle ve saç kurutma ayrı sınıf. Sunumda rezistif artık "projenin özgün katkısı" olarak anlatılır. |
| 0.75–0.90 | **Hiyerarşik çıktı:** önce "rezistif ısıtıcı", sonra güven skoruyla alt tahmin ("muhtemelen kettle, %72"). |
| < 0.75 | Tek sınıf "rezistif ısıtıcı". Sınırlılık olarak dürüstçe raporlanır, D-07…D-10 kanıtıyla birlikte. Bahar için motor-izi ölçümüne yüksek örnekleme (51.2 kHz) önerilir. |

> Üçüncü satır bile kötü bir sonuç değil: "neden ayrılamadığını üç veri setinde fiziksel olarak gösterdik" bir bitirme raporu için güçlü bir bölüm.

**Açık verideki sonuç (D-10, 6 Aralık):** İkili makro F1 en iyi **0.839 ± 0.031** (ölçeksiz + açılış + artık), yani orta bant: **hiyerarşik çıktı.** Rezistif artığın motor izini yakalayacağı hipotezi doğrulanmadı: iz ~%1'lik ölçüm tabanının altında. Son karar kendi verimizle (sınıf başına ≥ 3 cihaz) verilecek. Yan bulgu: PLAID ve WHITED'da ~4°'lik ölçüm faz hatası; kalibrasyonun önemini sayıyla gösteriyor (teori.md D-10).

---

## 4. Zayıf nokta 2: listede olmayan cihazlar

### 4.1 Önce kapalı kümeyi genişlet: 3 → 6 sınıf

Hedef: her sınıf **fiziksel olarak farklı** bir yük tipi olsun ve 50 Hz açık veride en az 4 cihazı olsun. WHITED'ın 50 Hz kayıtlarında (Kanada hariç) cihaz sayıları (2 Aralık'ta `whited_ana_kayitlar.zip` sayıldı):

| Sınıf | Yük tipi | WHITED 50 Hz | Diğer | Akım (230 V) | Not |
| --- | --- | --- | --- | --- | --- |
| Kettle | Saf rezistif | 9 cihaz | PLAID Heater 7 ev | ~8–9 A | var |
| Saç kurutma | Rezistif + küçük motor | 6 | PLAID 32 ev, COOLL 4 | ~6–9 A | var |
| Laptop adaptörü | SMPS (kondansatör girişli) | **1** | PLAID 34 ev (60 Hz) | ~0.3 A | var; 50 Hz için kendi verimiz kritik |
| **Vantilatör** | Endüktif (kondansatörlü motor) | 6 | COOLL Fan 2 | ~0.2–0.4 A | **öneri sunumunda gösterilmişti** |
| **Akkor ampul** | Rezistif ama soğuk tel (×3 açılış) | 7 (LightBulb) | COOLL Lamp 3–4 | ~0.3–0.4 A | zaten ilk test yükü; D-09'daki "ayrı sınıf mı?" sorusu böylece kapanır |
| **Elektrikli süpürge** | Üniversal motor | 4 | COOLL 7 | ~4–6 A | açılışı ve harmonikleri ayırt edici |

Böylece formdaki "5–8 ev aleti, farklı yük türleri" maddesi karşılanıyor ve beş farklı fiziksel mekanizma var.

**Bilerek dışarıda bırakılanlar:** Ütü, tost makinesi (yine rezistif, kettle problemini büyütür); telefon şarjı ve LED lamba (Bölüm 4.5: ölçüm alt sınırının altında). Bunlar "bilinmeyen cihaz" testinde kullanılacak.

- [ ] `loader.py`: sınıf eşleme tablosu (WHITED `Fan`, `LightBulb`, `VacuumCleaner`; COOLL `Fan`, `Lamp_3/4`, `VacuumCleaner`).
- [ ] Ev için vantilatör ve süpürge bul (veri toplama için; demoda en az 4–5 cihaz takılabilsin).

### 4.2 "Tanımadım" diyebilen model (open-set)

> **Sezgi:** Şu anki model çoktan seçmeli sınavdaki öğrenci gibi: şıklarda doğru cevap yoksa bile bir şık işaretliyor. Ona "hiçbiri" şıkkını eklemek istiyoruz. Bunun için modelin yalnızca "hangisine en çok benziyor?" değil, "herhangi birine yeterince benziyor mu?" sorusunu da sorması gerekiyor.

**Yöntem (iki basit yol, ikisi de denenecek):**
1. **Olasılık eşiği:** RF/XGB'nin en yüksek sınıf olasılığı < τ ise "tanımadım". En ucuzu, ama ağaç modelleri hiç görmedikleri bölgelerde de emin olabiliyor.
2. **Mesafe eşiği:** Standartlaştırılmış öznitelik uzayında test örneğinin, eğitimdeki en yakın **cihazın** ortalamasına uzaklığı (ya da sınıf başına Mahalanobis uzaklığı) > d ise "tanımadım". Tahmin hâlâ RF/XGB'den gelir, mesafe yalnızca kapı bekçisi.

**Değerlendirme (bunu ölçmek, yöntemin kendisinden daha çok not getirir):**
- Bilinen sınıflar: cihaz bazlı bölmeyle test edilen 6 sınıf.
- Bilinmeyen havuz: WHITED'ın diğer sınıfları (Charger 7, LEDLight 9, Iron 5, Toaster 5, Mixer 4, TV 3, Microwave 2…) ve COOLL'daki el aletleri (matkap, testere, taşlama).
- Ayrıca **bir sınıfı dışarıda bırak** testi: 6 sınıftan birini eğitimden tamamen çıkar, ona "tanımadım" deniyor mu?
- Çıktı: τ (ya da d) değiştikçe "bilinen cihaz doğruluğu" ile "bilinmeyeni yakalama oranı" grafiği. Çalışma noktasını bu grafikten seç.
- [x] `openset.py` + D-11 olarak `teori.md`'ye (6 Aralık).

**Sonuç (D-11, 6 Aralık):** 60 tip, 1964 kayıtlık yabancı havuzu; bilinen doğrulukta ≤ 5 puan kayıpla:
- Olasılık eşiği %34, Mahalanobis %28, **birleşik skor %40** yakalıyor (AUROC sırasıyla 0.66 / 0.80 / 0.78). Demo paketi (`OpenSetClassifier`) eşiğini yalnızca bilinen cihazlardan kendisi seçince %35.
- Yakalanamayanlar fiziksel ikizler: monitör, modem, oyun konsolu → laptop; el aletleri → süpürge; ütü, ocak → rezistif. **Öznitelikler yük fiziğini tanımlıyor.** Demo çıktısı buna göre: "yük tipi · muhtemelen cihaz (%p)".
- Sınıf dışarıda bırakma: laptop ve süpürge %98–100 yakalanıyor (fiziksel olarak tekler); kettle çıkarılınca %98 saç kurutma sanılıyor, "tanımadım" %4.
- Hiyerarşik çıktı (`heater_p` = 0.67): kettle/saç kurutmada "emin ama yanlış isim" %14.6 → %5.

**Olay tespiti (D-12, 6 Aralık):** Canlı hattın "cihaz şimdi takıldı" parçası hazır: `src/events.py`. Proje sınıflarında takma anı %99, olayın ilk periyodunda yakalanıyor. Akım çoğunlukla 1 s içinde oturuyor, yani demoda cevap takmadan ~1 s sonra gelebilir. CUSUM ile basit eşik karşılaştırıldı; basit eşik seçildi (gerekçe teori.md D-12).

### 4.3 Demo senaryosu
1. Kettle, saç kurutma, laptop, vantilatör, akkor ampul sırayla → doğru isim + güç + TL.
2. Bir LED lamba → **"Tanımadım"**. Bunu jüri sormadan biz gösterelim. D-11'e göre LED lamba açık veride %88 yakalanıyor; telefon şarjı yalnızca %15 (laptop sanılıyor, ikisi de anahtarlamalı güç kaynağı) ve zaten ölçüm alt sınırına yakın (4.5). Demodan önce kendi LED lambamızla denenmeli.
3. Jüri kendi cihazını takarsa: tanırsa iyi; fiziksel olarak bilinmeyen bir yükse "tanımadım" der; fiziksel ikizse (ör. monitör) yük tipini doğru söyler: "anahtarlamalı güç kaynağı · muhtemelen laptop". D-11: bu üçüncü durumda isim yanlış olabilir ama yük tipi doğru; sunumda bunu önceden açıklamak gerekir.

### 4.4 Uyarı ve enerji/TL (önerinin "UYAR" ayağı) — *Gantt'ta bahar (İP8–İP9), zaman kalırsa*
Güzde zorunlu değil. Yapılırsa basit, açıklanabilir kurallar yeter:
- **Süre:** her sınıf için "olağan en uzun süre" (kettle > 10 dk, saç kurutma > 20 dk, akkor ampul yok) → uyarı.
- **Güç anomalisi:** ölçülen P, o sınıfın kendi kayıtlarımızdaki aralığının dışında (ör. ±%20) → "cihaz alışılmadık çalışıyor".
- **Bilinmeyen cihaz** de bir uyarı türü.
- Arayüzde anlık W, oturum kWh, TL (birim fiyat düzenlenebilir, `todo.md`'de zaten karar var).
- [x] `alerts.py` + arayüze bir kutu (8 Aralık, T-08): ısıtıcı ailesi için "10 dk kesintisiz" ve "30 dk termostatla açık" uyarıları, "tanımadım" bilgisi. kWh ve TL 7 Aralık'ta eklendi (T-07). Güç anomalisi kuralı kendi kayıtlarımızdan sonra.

### 4.5 Düşük güç alt sınırı
Telefon şarjı ~5 W ≈ 0.02 A, LED lamba ~9 W ≈ 0.04 A. Tasarımın alt sınırı 0.1 A. 2 tur ve ×8 ile 0.02 A → ~16 mV rms ≈ 20 LSB rms: güç ölçülebilir ama harmonik şekli gürültülü.
- [ ] Donanım gelince sıfır yükte gürültü tabanını ölç, gerçek alt sınırı sayıyla raporla.

**Benzetim sonucu (D-13, 6 Aralık):** Kartın sayısal modeliyle (12 bit, ×8, veri sayfası düzeyinde gürültü) ≥ 100 mA'de sınıflandırmada kayıp yok; 50 mA'de −2, 20 mA'de −3, 5 mA'de −8 puan (makro F1). Gerçek gürültü 5 LSB ise 20 mA'de −14 puan. Kanıt: `results/10_seviye.png`. Yani telefon şarjı "ölçülebilir ama güvenilmez"; asıl sayıyı sıfır yük ölçümü verecek.
- [ ] Bu cihazlar kapsam dışı ve "bilinmeyen" testinde kullanılır. Öneri sunumunun risk slaytında (R1) telefon şarjı zaten "en zor durum" diye geçiyordu; ölçülmüş bir sayıyla bu riske cevap vermiş oluruz.

### 4.6 Ölçüm doğrulama ve güvenlik sözleri
- [ ] **Priz tipi wattmetre (GeSi PM-145) bu hafta sipariş:** alınacaklar listesinde "opsiyonel", ama konu formunda zorunlu ve öneri bütçesinde var (850 TL). Biri olmadan "≤ %3" iddiası kurulamaz.
- **Kalibrasyon benzetimi (D-14, 6 Aralık):** Wattmetre yalnızca karşılaştırma için değil, kalibrasyonun referansı olarak da gerekli. 30 sanal kusurlu kartta kalibrasyondan sonra P hatası medyan %0.6, %95'i %1.6; kalan hatanın kaynağı wattmetrenin kendi hatası (±%1 varsayıldı). Kalibrasyonsuz kartta (ZMPT potu ±%20) %19'a kadar. "≤ %3" sözü kalibrasyonla tutuluyor.
- [ ] Karşılaştırma tablosu: 6 cihaz × (P, I_rms, PF) bizim ölçüm ↔ wattmetre, % hata. Ucuz wattmetrelerin kendi doğruluğu da sınırlı (kutusunda/kılavuzunda yazanı not et).
- [ ] İlk enerjilendirmeyi bölüm laboratuvarında **izolasyon trafosu** üzerinden yap (sunumda R4 için verilen söz). Fotoğrafını çek: rapora ve sunuma girer.
- [ ] `sistem.md` Bölüm 8 kontrol listesine "izolasyon trafosuyla ilk test" maddesini ekle.

---

## 5. Takvim: 2 – 31 Aralık

> **Sezgi:** Şu anki planda donanımla ilgili her şey (kalibrasyon, wattmetre, veri toplama, yeniden eğitim, canlı demo) 21–27 Aralık haftasına sıkışmış. Donanım bir hafta gecikirse hepsi birden düşer. Bu yüzden donanım gerektirmeyen her işi öne çekiyoruz ve donanım için bir **karar tarihi** koyuyoruz.

| Hafta | Tarih | Donanımsız işler | Donanım | Süreç / rapor / sunum (notun %65'i) |
| --- | --- | --- | --- | --- |
| **1** | 2–6 Ara | Git reposu. **D-10 rezistif artık deneyi.** Seed oynaklığı (D-08/D-09'u 10 seed'le tekrar). | Kalan sipariş + **wattmetre**. Teslim tarihlerini öğren. | Kayabol'a **görüşme isteği** (e-posta ya da ders sonrası). Ekip arkadaşlarından kendi kısımlarının özetini iste (Bölüm 0.2 şablonu). |
| **2** | 7–13 Ara | 6 sınıflı veri tablosu (PLAID + WHITED + COOLL). `train.py` (cihaz bazlı, 10 seed, ± std). **Open-set deneyi (D-11).** | Cihaz envanteri ve veri toplama protokolü (bahar İP7'ye hazırlık). | **Ekip durum özeti** birleştirilir → **danışman görüşmesi** (üç kişi). Aynı gün özet e-postası. **Maliyet tablosu v2, Gantt v2, risk tablosu v2.** Rapor iskeleti (IEEE şablonu) + giriş ve literatür bölümleri. |
| **3** | 14–20 Ara | Simülatör → alıcı → olay tespiti → öznitelik → sınıflandırma → ekran. "Tanımadım" ekranda. | Montaj, firmware: 12.8 kHz, 2 kanal, CP2102 (İP4). **15 Aralık karar kapısı:** donanım çalışmıyorsa B planı (simülatörlü demo) ve bu durum risk tablosuna "gerçekleşen risk" olarak yazılır. | Rapor: yöntem ve deney bölümleri (D-01…D-12). Hoca istediyse rapor taslağını e-postayla gönder. |
| **4** | 21–27 Ara | Elde kendi kayıt varsa modelle test (bahardaki İP7–İP8'e erken başlangıç). | İzolasyon trafolu ilk test → kalibrasyon → **wattmetre karşılaştırması (İP5)** → ilk kendi kayıtlar → canlı demo gerçek kartla. | Rapor: prototip ve ölçüm doğrulama bölümü, sonuç, bahar planı. Kaynakça kontrolü. |
| **5** | 28–31 Ara | — | Demo provası (2 kez), B planı videosu. | Slaytlar, **süre provası**, her üyenin sözlü sınav hazırlığı. Rapor son okuma. **31 Aralık.** |

**Veri toplamayı paralelleştir:** Firmware ve kalibrasyon bir kişide, veri toplama protokolü ve cihaz envanteri ikinci kişide, rapor iskeleti üçüncü kişide yürüyebilir. Hafta 4'te üç kişi birlikte veri toplar.

---

## 6. 31 Aralık sunumu için slayt iskeleti (öneri)

Her slaytın yanında hangi ölçüte cevap verdiği yazılı.

1. Problem, hedef, kapsam (öneriyle aynı: ölç, tanı, uyar) · *Ö5*
2. **Gantt: planlanan ↔ gerçekleşen**, İP1–İP5 yüzdeleri · *Ö1, Ö3*
3. **Plandan sapmalar ve gerekçeleri** (Bölüm 1.1'in kısaltılmışı) · *Ö2*
4. Donanım ve **gerçekçi kısıtlar**: kutu, sinyal zinciri, güvenlik (RCBO, izolasyon, izolasyon trafosu fotoğrafı), ölçüm alt sınırı · *Ö2*
5. Sinyal işleme hattı ve değerlendirme dürüstlüğü: %99.9 ↔ %59 · *Ö2*
6. Sonuçlar: 6 sınıf F1 ± std, kettle/saç kurutma (D-10), bilinmeyen cihaz (D-11) · *Ö2*
7. Ölçüm doğrulama: wattmetre tablosu, % hata · *Ö2 (İP5)*
8. Canlı demo (ya da B planı: simülatör) · *Ö2*
9. **Maliyet: öneri ↔ gerçekleşen** · *Ö3*
10. **Risk tablosu v2:** gerçekleşen riskler ve B planları · *Ö3*
11. Görev dağılımı ve bahar planı (PCB, veri toplama, uyarı, gömülü çıkarım, CNN) · *Ö1, Ö5*

---

## 7. Bahara bırakılanlar (öneriyle uyumlu)
- PCB'li sürüm (öneri İP6, K4)
- Sınıflandırıcının MCU'ya taşınması
- V-I görüntüsü + CNN, **aynı cihaz bazlı bölmeyle** (öneride ana yöntem olarak geçen De Baets vd. 2018'e geri dönüş)
- 51.2 kHz ile motor izi ve SMPS anahtarlama gürültüsü
- Gürbüzlük analizi (gürültü, frekans kayması, faz hatası)

---

## 8. Açık sorular
- [ ] Bitirme I raporunun teslim tarihi ve formatı? (31 Aralık'la aynı gün mü?)
- [x] ~~Değerlendirme ölçütleri?~~ ELM-491 değerlendirme formu (Bölüm 0).
- [ ] Dönem sonu sunumunun süresi? (Öneri sunumu 7–8 dk'ydı.)
- [ ] Rapor için bölümün bir şablonu var mı, yoksa IEEE mi?
- [ ] Tez kapsamı formda "disiplin içi / disiplinler arası" diye işaretleniyor. Elektronik + makine öğrenmesi + güç ölçümü: hocaya "disiplinler arası" sayılıp sayılmayacağını sor.
- [ ] Bölüm laboratuvarında izolasyon trafosu ve osiloskop hangi günler kullanılabilir?
- [ ] Ekipte vantilatör ve elektrikli süpürge kimde var?
- [ ] Siparişlerin teslim tarihleri?
