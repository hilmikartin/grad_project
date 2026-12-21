# Akıllı Priz – Prototip Sistem Tasarımı

**Son güncelleme:** 6 Aralık 2026
**Kapsam:** Bu dönemin (31 Aralık) prototipi. Bileşen listesi sipariş linklerine göre doğrulandı (29 Kasım). Kutu şeklinde, PC'ye USB ile bağlı, cihaz tanıma PC'de yapılıyor.

Bu dosya prototipin tamamını anlatır: şebekeden gelen kablodan PC'deki Python koduna kadar. Sinyal işlemenin ayrıntıları `teori.md`'de, yapılacaklar `todo.md`'de.

> **Önemli:** Bu kutunun içinde şebeke gerilimi (230 V) var. Montajı ve ilk enerjilendirmeyi bir laboratuvar sorumlusu ya da danışman hocanın gözetiminde yapın. Kutu kapalı ve RCBO'nun test butonu denenmeden enerji vermeyin.

---

## 1. Büyük resim

Aynı diyagramın çizilmiş hâli: `blok_diyagram.png` / `.svg` (Graphviz, kaynağı `blok_diyagram.dot`) ve draw.io'da açılıp düzenlenebilen `blok_diyagram.drawio`.

**Elektrikçi için bağlantı şeması (13 Aralık):** `baglanti_semasi.pdf` / `.png` / `.svg` (kaynağı `baglanti_semasi.py`). Kablo kablo: fişli kablo ve damar renkleri, M20 ve M12 rakorlar, WAGO'lar, 250 mA sigorta, SCT'nin geçtiği tel, iki kutu arasındaki düşük gerilim kabloları, NUCLEO ↔ kart ↔ CP2102 ↔ izolatör pinleri. Numaralı bağlantı listesi ve notlar aynı sayfada.

> **Sezgi:** Kutu, araya giren bir "uzatma kablosu" gibi düşünülebilir. Prizden gelen elektrik önce bir koruma şalterinden (RCBO) geçiyor, sonra kutunun üstündeki prize gidiyor. Ölçmek istediğimiz cihaz o prize takılıyor. Aradaki yolda iki sensör var: biri faz kablosundan geçen akımı "dinliyor" (akım trafosu), diğeri faz ile nötr arasındaki gerilimi ölçüyor (gerilim trafosu modülü). İkisi de şebekeye elektriksel olarak dokunmadan, manyetik yolla ölçüyor. Böylece düşük gerilim tarafı (mikrodenetleyici, PC) şebekeden yalıtılmış kalıyor. Sensörlerden çıkan küçük sinyaller bir ara kartta düzenlenip mikrodenetleyiciye, oradan da USB ile PC'ye gidiyor.

```
                         ┌──────────────────── KUTU ────────────────────────┐
                         │                                                   │
 Şebeke     L ───────────┼──[ RCBO ]──L──┬──(SCT-013-020)─────L──┐          │
 fişi       N ───────────┼──[16A 30mA]─N─┼───────────────────────N──┤ ÇIKIŞ    │
 (topraklı) PE ──────────┼───────────────┼───────────────────────PE─┤ PRİZİ ◄──┼── Ölçülen cihaz
                         │               │                          │          │
                         │   ┌───────────┴───┐                                 │
                         │   │ sigorta 250mA │                                 │
                         │   │  ZMPT101B     │       ŞEBEKE BÖLGESİ (230 V)    │
                         │ ══╪═══════════════╪═════════════════════════════════│
                         │   │  (izolasyon)  │       DÜŞÜK GERİLİM BÖLGESİ     │
                         │   └──────┬────────┘                                 │
                         │          │ gerilim sinyali      akım sinyali        │
                         │          ▼                         ▼                │
                         │   ┌─────────────────────────────────────┐           │
                         │   │  Sinyal koşullandırma kartı          │           │
                         │   │  yük direnci, ofset, RC filtre, diyot│           │
                         │   └──────────────────┬──────────────────┘           │
                         │                      ▼                              │
                         │   ┌─────────────────────────────────────┐           │
                         │   │  NUCLEO-G474RE (STM32G474RE)         │           │
                         │   │  ADC 12.8 kHz, OPAMP ×8, DMA, USART  │           │
                         │   └──────────────────┬──────────────────┘           │
                         └──────────────────────┼──────────────────────────────┘
                                                │ USART → CP2102 (USB-UART)
                                         [USB izolatörü]
                                                │
                                         PC (Python): ön işleme → öznitelik → sınıflandırma
```

---

## 2. Bileşen listesi

| Bileşen | Model | Durum | Prototipte görevi |
| --- | --- | --- | --- |
| Kaçak akım + aşırı akım şalteri (RCBO) | Schneider Acti9 iDPN N Vigi, A9D32616 (1P+N, 16 A, C eğrisi, 30 mA, A tipi) | ✅ Sipariş edildi | İnsanı ve devreyi koruma |
| Mikrodenetleyici kartı | NUCLEO-G474RE (STM32G474RET6, dahili STLINK-V3E) | ✅ Sipariş edildi | ADC, örnekleme, ×8 kazanç, PC'ye veri |
| Gerilim sensörü | ZMPT101B modülü | ✅ Sipariş edildi | Şebeke gerilimini yalıtarak ölçme |
| Akım sensörü | SCT-013-020 (20 A, **0–1 V gerilim çıkışlı**, yük direnci içinde, ayrılabilir çekirdek) | ✅ Sipariş edildi | Faz kablosundaki akımı ölçme |
| Akım sensörü (yedek) | Talema AC1020 (20 A, 1000:1, PCB'ye monte) | ✅ Sipariş edildi, **kullanılmayacak** | İleriki sürüm / yedek |
| Kablosuz modül | ESP32-C3-MINI-1-N4 | ✅ Sipariş edildi, **kullanılmayacak** | İleriki sürüm (Wi-Fi ile veri gönderme) |
| Kutular | 8 modüllük sıva üstü sigorta kutusu (230 V kısım) + tahta kutu ya da kapaklı plastik saklama kabı (düşük gerilim kısmı) | ⏳ Alınacak | Her şeyi kapalı ve güvenli tutmak, iki bölgeyi ayırmak |
| Çıkış prizi | Topraklı, 16 A, kutuya monte | ⏳ Alınacak | Ölçülen cihazın takıldığı yer |
| Giriş kablosu ve fiş | Topraklı fiş, 3 × 1.5 mm² (16 A için 3 × 2.5 mm² daha güvenli) | ⏳ Alınacak | Şebeke bağlantısı |
| Klemens ve rakor | Vidasız klemens (WAGO tipi), kablo rakoru | ⏳ Alınacak | Güvenli bağlantı, kablonun çekilip çıkmaması |
| ZMPT sigortası | 250 mA yavaş atan cam sigorta + yuva | ⏳ Alınacak | ZMPT girişini koruma |
| USB izolatörü | ADuM3160 tabanlı, kutulu (Full-Speed, izole taraf 1 W ≈ 200 mA) | ⏳ Alınacak | PC'yi şebeke tarafından yalıtma |
| USB-UART modülü | CP2102 (HW-598, USB-A uçlu) | ⏳ Alınacak | Ölçüm verisini STM32'nin USART'ından izolatöre taşımak, NUCLEO'yu E5V'den beslemek (Bölüm 6) |
| 3.5 mm dişi jak | Panel ya da PCB tipi | ⏳ Alınacak | SCT-013-020'nin fişini sinyal kartına bağlamak |
| Sinyal kartı parçaları | %1 dirençler, film (polyester) kondansatörler, 1N5819 Schottky diyotlar (yalnız akım kanalında), delikli pertinaks | ⏳ Alınacak | Bölüm 5 |

---

### 2.1 Alınacaklar: nereden, ne kadar

Güncel ve tek geçerli liste: **`donanim/Akilli_Priz_Alinacak_Malzemeler.pdf`** (bitirme klasörü, v2; son güncelleme 2 Aralık 2026: CP2102 yedeği, proje kutusu tahta kutu). Her parçanın linki, adedi ve neden gerektiği orada. Buradaki özet onunla aynı. Fiyatlar 29 Kasım 2026'da sitelerde görülenler, değişebilir.

| Grup | Parçalar |
| --- | --- |
| Elektrik (230 V) | 8 modüllük sıva üstü sigorta kutusu · ray tipi Schuko priz (Schneider A9A15310, toprak yanlarda kıskaçlı olmalı) · H05VV-F 3G1,5 topraklı fişli kablo · WAGO 221-413 ×10 · M20 rakor ×1 (giriş) · M12 rakor ya da lastik geçiş ×2 (kutular arası) · 1.5 mm² izoleli kablo yüksüğü · 1.5 mm² tek damarlı kablo (kahverengi, mavi, sarı-yeşil, ~1'er m) |
| Sinyal kartı | proje kutusu: tahta kutu ya da kapaklı plastik saklama kabı (yalıtkan, metal değil; iç ölçü ≥ ~15 × 17 cm, 5–6 cm yükseklik; kapağı açılıp kapanan, delinebilen) · 3.5 mm stereo dişi jak, şase tip ×2 · delikli plaket 12 × 12 cm (kesilerek ~6 × 7 cm) · 68 nF film ×3 · 10 nF film ×3 · 10 µF elektrolitik ×2 · 100 nF seramik ×5 · %1 metal film 910 Ω, 10 kΩ (20 kΩ = 2 × 10 kΩ seri) · 1N5819 Schottky ×6 |
| Güvenlik ve PC bağlantısı | 250 mA 5×20 cam sigorta ×3 + kablolu yuva · ADuM3160 USB izolatörü (kutulu) · CP2102 USB-UART modülü (HW-598, USB-A uçlu) ×2 (1 yedek) · USB uzatma A erkek–A dişi 1.5 m |
| Sarf | 140 parça hazır kesilmiş jumper kablo seti (tek damarlı, uçları soyulmuş) · 40'lı dişi-dişi jumper · pin header 1×40 erkek (2.54 mm) · M3 plastik distans HTP312 (12 mm dişi-dişi; HTP310 tükendi) ×10 (ZMPT modülü de sabitlenecekse 14) + üst vida: 5 mm plastik M3 vida-somun takımı ×10 + alt vida: metal M3 YSB, boy = taban kalınlığı + 4…8 mm (20'li paket) · kablo bağı |
| Evde/laboratuvarda | Micro-USB kablo (programlama) · test cihazları + akkor ampul · tırnak cilası (pot sabitleme) · havya, multimetre, kablo soyucu, yüksük pensesi, matkap (20 ve 12 mm), osiloskop |
| Opsiyonel | priz tipi wattmetre (GeSi PM-145, ~1.450 TL) |

**v1 listesinden farklar ve nedenleri:**
- **CP2102 eklendi, veri yolu değişti:** NUCLEO'daki STLINK-V3E yalnızca High-Speed USB'de çalışıyor (ST forumunda ST çalışanı doğruluyor). ADuM3160 ise yalnızca Low/Full-Speed. İkisi birlikte çalışmıyor. Ayrıntı Bölüm 6.
- **Koruma diyotları:** Önce 1N5819 yerine BAT85 seçildi, çünkü 1N5819'un kapasitesi gerilim kanalının filtresini bozuyordu. BAT85 4 Aralık'ta tükendi. Tekrar bakınca gerilim kanalının diyota hiç ihtiyacı olmadığı görüldü, akım kanalında ise 1N5819'un kapasitesi önemsiz. Son durum: yalnız akım kanalında 2 × 1N5819. `teori.md` Bölüm 2.7.
- **Sigorta kutusu 6'lı → 8'li:** RCBO 2 modül (36 mm), A9A15310 2.5 modül. Ayrıca SCT-013, ZMPT, sigorta yuvası ve WAGO'lar yer istiyor.
- **Proje kutusu büyüdü:** İzolatör ve CP2102 de içeride dursun, dışarı tek USB kablosu çıksın. HH8282 bunlara yetmiyordu. Önce hazır plastik DT2020 (~500 TL) seçilmişti, 2 Aralık'ta yerine tahta kutu ya da plastik saklama kabı geçti: özel bir kutu olması gerekmiyor, yalıtkan ve yeterince büyük olması yeterli.
- **Rakor artık opsiyonel değil.** Yüksük (çok telli fişli kablo, vidalı klemens), 100 nF (Vbias'ta elektrolitiğe paralel), M3 distans ve kablo bağı eklendi.
- **Montaj teli:** 24 AWG makara yerine önce 1 m Cat6 düşünüldü. Kablo soyucu olmadığı için 4 Aralık'ta yerine uçları hazır soyulmuş 140 parçalık jumper seti alındı.

**4 Aralık siparişinde listeden farklar:**
- **20 kΩ direnc.net'te yok** (1/4W metal film listesinde 18K ve 22K var). ZMPT bölücüsünün 20 kΩ'u iki 10 kΩ'un seri bağlanmasıyla yapılıyor. Oran (2/3) ve Thevenin direnci (6.67 kΩ) değişmiyor. 10 kΩ ×50, 910 Ω ×50 alındı.
- **Diyot:** BAT85 yerine 1N5819 ×6 (yukarıda).
- **Plaket:** 10 × 10 tükendi, 12 × 12 alındı.
- **Montaj teli:** Cat6 yerine 140 parçalık jumper seti + 40'lı dişi-dişi jumper.
- **USB izolatörü:** Kartal Otomasyon (Gebze), elden alınacak. ADuM3160 + B0505S 1 W izole DC-DC dahil.

**Notlar:**
- Film kondansatörlerin toleransı %5–10. C0G kadar hassas değil, ama iki kanal arasındaki küçük fark kettle kalibrasyonuyla düzeltiliyor.
- Fişli kablonun kılıfında "3G1,5" yazmalı. Hazır power kablolarının ve eski uzatmaların çoğu 3G0,75.

## 3. Şebeke tarafı

> **Sezgi:** RCBO iki işi birden yapan bir şalter. Birincisi **aşırı akım koruması**: kısa devre olursa ya da 16 A'den fazla akım çekilirse devreyi keser (sigortanın yaptığı iş). İkincisi **kaçak akım koruması**: faz kablosundan giden akımla nötrden dönen akımı sürekli karşılaştırıyor. Aradaki fark 30 mA'i geçerse, yani akımın bir kısmı başka bir yoldan, örneğin bir insanın vücudundan toprağa akıyorsa, devreyi milisaniyeler içinde açıyor. 30 mA, insan için tehlikeli sınırın altında seçilmiş bir değer.

**RCBO'nun A tipi olması neden önemli?** Laptop adaptörü gibi doğrultuculu cihazlarda kaçak akım tam bir sinüs değil, darbeli DC biçiminde olabilir. AC tipi koruma bunu kaçırabilir, A tipi ise hem sinüs biçimli hem darbeli DC kaçak akımlarda açar.

**Şebekeye nasıl bağlanıyor?** Duvar prizine dokunulmuyor. Kutunun bir **topraklı fişli kablosu** var (uzatma kablosu gibi). Fiş duvardaki prize takılıyor, kablonun öbür ucu rakordan kutuya giriyor. Kablonun içindeki üç damar: L ve N RCBO'nun giriş klemenslerine, sarı-yeşil PE ise doğrudan çıkış prizinin toprak klemensine gidiyor. Kablo hazır alınabilir ya da eski bir uzatmanın fişli ucu kesilip kullanılabilir.

**Schuko fiş ters takılabilir.** Türkiye'deki fiş iki yönde de prize girdiği için hangi damarın faz olduğu fişin takılış yönüne göre değişir. Kahverengi damar her zaman faz değildir. Bu durum sistemi bozmuyor:
- RCBO 1P+N, yani iki kutbu da açıp kapatıyor. Kaçak akım koruması iki yönde de aynı çalışıyor. Normal yükte iki damardan aynı akım geçtiği için aşırı akım koruması da çalışıyor.
- Fiş ters takılınca SCT'nin gördüğü akımın işareti de, ZMPT'nin gördüğü gerilimin işareti de değişir. İkisi birlikte döndüğü için P = v·i, PF ve harmoniklerin gerilime göre fazları aynı kalır. Tanıma sonucu değişmez.
- Kutunun içindeki bağlantıları yaparken, ölçerken ya da bir şeye dokunurken "kahverengi = faz" diye varsayma. Fiş prizdeyken iki damarı da tehlikeli kabul et.

**Bağlantı kuralları:**
- Faz (L) ve nötr (N) RCBO'dan geçer. Koruma toprağı (PE) RCBO'ya girmez, doğrudan girişten çıkış prizine gider.
- Kablo kesiti: 16 A için en az 1.5 mm², tercihen 2.5 mm².
- Giriş kablosu kutuya rakorla girmeli. Kablo çekildiğinde klemensler zorlanmamalı.
- Şebeke bölgesi ile düşük gerilim bölgesi kutu içinde fiziksel olarak ayrı durmalı. Arada boşluk ya da plastik bir bölme olmalı.

---

## 4. Sensörler

### 4.1 Akım: SCT-013-020

> **Sezgi:** Akım trafosu, içinden geçen kablonun etrafında oluşan manyetik alanı ölçüyor. Kabloya hiç dokunmuyor, sadece etrafını sarıyor. Kablodan geçen akımın küçük bir kopyası trafonun kendi sargısından akıyor. Bu küçük akım bir dirençten (yük direnci) geçince ölçebileceğimiz bir gerilim oluşuyor. Bizim aldığımız SCT-013-020'de bu direnç sensörün içinde, yani sensör doğrudan gerilim veriyor: 20 A'de 1 V rms, yani **amper başına 50 mV**.

**Sinyal seviyeleri (tek tur):**

| Akım | Sensör çıkışı (rms) | ×8 kanalda |
| --- | --- | --- |
| 12 A (en üst) | 0.6 V (tepe ±0.85 V) | doyumda, ×1 kullanılır |
| 1 A | 50 mV | 0.4 V |
| 0.3 A (laptop) | 15 mV | 120 mV |
| 0.1 A (en alt) | 5 mV | 40 mV |

**Bağlantı kuralları:**
- **Sadece faz kablosunu** sensörün içinden geçir. Faz ve nötr birlikte geçerse, biri gidip diğeri döndüğü için manyetik alanları birbirini yok eder ve sensör sıfır gösterir.
- Sensörün 3.5 mm fişi sinyal kartındaki dişi jaka takılır. Uçlardan biri Vbias'a (1.65 V), diğeri filtreye gider. Harici yük direnci **konmaz**, çünkü zaten sensörün içinde.
- Sensörün yönü (oklu yüz) akımın işaretini belirler. Ters takılırsa akım ters fazlı görünür ve P negatif çıkar. Yazılımda tek satırla düzeltilir, ama baştan doğru takmak daha iyi.

**Kaç tur?** Kabloyu çekirdekten iki kez geçirmek sensörü iki kat hassas yapar (100 mV/A). Bu, laptop gibi küçük akımlarda sinyali iki katına çıkarır. Bedeli ölçülebilir en büyük akımın yarıya inmesi: 0–3.3 V aralığına sığan en büyük sinüs akım 11.7 A rms, yani 230 V'ta ~2.7 kW. Açılıştaki küçük tepe (D-08, %3–13) hesaba katılınca:

| Cihaz gücü | Tepe (2 tur) | Açılışta tepe ×1.13 | Sığıyor mu? (sınır 1.65 V) |
| --- | --- | --- | --- |
| 2000 W | 1.23 V | 1.39 V | ✅ |
| 2200 W | 1.35 V | 1.53 V | ✅ |
| 2400 W | 1.48 V | 1.67 V | ⚠️ açılışta sınırda |

**Karar kuralı:** Kullanacağın kettle ve saç kurutma makinesinin etiketindeki güce bak. İkisi de 2.2 kW ve altındaysa **2 tur**, değilse **1 tur**.

**Enerji ölçümüyle doğrulandı (T-07):** Tepe aralığı aşınca güç eksik ölçülüyor. Simülasyonda 2 turla kırpılan oturumlarda enerji %3.6'ya kadar eksik çıktı; 1 turla en büyük hata %0.44 (yalnızca süpürgenin açılış tepesi). **Tur sayısı değişirse yazılıma da söylenmeli** (`Board(turns=1)` / kalibrasyon); söylenmezse bütün akımlar yarısı okunur.

**Neden AC1020 değil?** AC1020'de kablonun sensörün deliğinden geçmesi için devreyi kesip yeniden bağlamak gerekiyor. SCT-013'ün çekirdeği açılıp kapanıyor, kabloya dokunmadan takılıyor. Prototipte bu hem kolaylık hem güvenlik sağlıyor.

**Bilinmeyen:** İçerideki yük direncinin tam değeri. SCT-013 ailesinin sarım oranı büyük ihtimalle 2000:1. 20 A'de 10 mA ve 1 V verdiğine göre iç direnç ~100 Ω civarında olmalı, ama üretici her sensörde bu direnci test ederek seçiyor olabilir. Bu değer filtrenin R'sine ekleniyor (Bölüm 5).

### 4.2 Gerilim: ZMPT101B

> **Sezgi:** ZMPT101B küçük bir gerilim trafosu. Şebeke gerilimini manyetik yolla yalıtılmış bir tarafa aktarıyor. Modülün üzerindeki op-amp bu sinyali yükseltip 2.5 V'un etrafında salınan bir gerilime çeviriyor. Mikrodenetleyici şebekeye hiç dokunmadan gerilimin şeklini görüyor.

- Modülün giriş tarafı (L ve N) **250 mA'lik sigortadan** geçerek RCBO'nun çıkışına bağlanıyor.
- Modül **5 V ile** beslenmeli (LM358'in çıkış sınırı yüzünden, `teori.md` Bölüm 2.7). Kartındaki op-amp'i kontrol et.
- Kazanç potu ayarlanıp sabitlenmeli (`recommendations.md` madde 3b).
- Modüllerde şebeke tarafının vida klemensleri ve lehim noktaları açıkta. Kutunun şebeke bölgesinde durmalı.

---

## 5. Sinyal koşullandırma kartı

> **Sezgi:** Sensörlerden gelen sinyaller mikrodenetleyicinin anlayacağı biçimde değil. Akım trafosunun sinyali eksiye de gidiyor ama ADC eksi gerilim ölçemiyor. Bu kart üç iş yapıyor: (1) sinyali 1.65 V'un etrafına taşıyıp hep pozitif tutuyor, (2) RC filtreyle hızlı titreşimleri bastırıyor, (3) diyotlarla ani sıçramalarda ADC pinlerini koruyor.

Şemalar ve hesaplar `teori.md` Bölüm 2.7'de. Özet:

| Kanal | Ofset | Filtre | Koruma | ADC'ye giden |
| --- | --- | --- | --- | --- |
| Akım | Vbias = 1.65 V (10k/10k bölücü + 10 µF) | 910 Ω (+ sensörün iç direnci ~100 Ω) + 68 nF, τ ≈ 68.7 µs | 2 × 1N5819 | ×1 doğrudan, ×8 OPAMP PGA üzerinden |
| Gerilim | ZMPT çıkışı 2.5 V → 10k/20k bölücü → 1.67 V | Bölücü (6.67 kΩ) + 10 nF, τ = 66.7 µs | Yok: LM358 çıkışı ve bölücü sinyali 0–3.33 V'ta tutuyor (`teori.md` 2.7) | Doğrudan |

- Vbias bölücüsü 3.3 V'tan beslenir, çıkışına 10 µF kondansatör konur ki ofset gürültüsüz ve sabit olsun.
- İki kanalın τ'ları arasındaki fark ~%3. Kanallar arası faz farkı 50 Hz'de 0.04°, 1 kHz'de 0.6°. Sensörün iç direnci bilinmediği için bu küçük fark kettle kalibrasyonuyla ölçülüp yazılımda düzeltilecek.
- Kart delikli pertinaks üzerinde kurulabilir. Akım ve gerilim kanallarının izleri birbirine paralel ve kısa olsun.

---

## 6. Mikrodenetleyici: NUCLEO-G474RE

> **Sezgi:** Mikrodenetleyici bir kayıt cihazı gibi çalışıyor. Bir zamanlayıcı saniyede 12.800 kez "şimdi ölç" diyor. İki ayrı ADC aynı anda akımı ve gerilimi ölçüyor, böylece ikisi arasında zaman kayması olmuyor. Ölçümler DMA ile, işlemciyi meşgul etmeden belleğe yazılıyor. Belli bir miktar dolunca USB'den PC'ye gönderiliyor.

| Görev | Nasıl | Not |
| --- | --- | --- |
| Örnekleme zamanlaması | Timer, TRGO ile ADC'yi tetikler | Frekans tek bir `#define` olsun: 12.8 / 51.2 kHz (D-05 takibi) |
| Eşzamanlı ölçüm | ADC1 ve ADC2 dual (simultaneous) modda | Akım ve gerilim aynı anda örneklenir |
| ×8 kazanç | Dahili OPAMP, PGA modu | Kazanç ağının alt ucu Vbias'a bağlanmalı. Yoksa 1.65 V ofset de 8 ile çarpılır ve çıkış doyuma girer. RM0440'ta doğrula. |
| Belleğe yazma | DMA, çift tampon (ping-pong) | Bir yarı dolarken diğeri gönderilir |
| PC'ye aktarım | USART (CubeMX'te ADC/OPAMP pinleriyle çakışmayan boş bir USART) → CP2102 → USB izolatörü → PC | Bkz. aşağıdaki not |
| Kayıt modu | Kayıt cihaz takılmadan önce başlar | Açılış anı kaçmasın (D-08) |

**PC'ye veri aktarımı (önemli):** NUCLEO-G474RE'nin üzerindeki tek USB konektörü ST-LINK'e (STLINK-V3E) ait. İlk plan, veriyi ST-LINK'in sanal seri portundan (VCP) göndermekti. Ama STLINK-V3 yalnızca **High-Speed** USB'de çalışıyor, ADuM3160 izolatörü ise yalnızca **Full-Speed** (12 Mbit/s). ST'nin forumunda bir ST çalışanı STLINK-V3'ün komutları yalnızca High-Speed arayüzde uyguladığını ve Full-Speed bir izolatörün arkasında çalışmayacağını doğruluyor. İzolatörü kaldırmak seçenek değil, bu yüzden veri yolu şöyle:

- **Ölçüm verisi:** STM32'nin bir USART'ı → CP2102 USB-UART modülü → ADuM3160 → PC. CP2102 Full-Speed bir USB cihazı, izolatörle çalışıyor ve 1 Mbaud'u destekliyor. PC'de yine bir sanal COM portu olarak görünüyor, `receiver.py` için fark yok. Gereken hız aynı: 2 kanal × 12.8 kHz × 2 bayt ≈ 51 kB/s, en az ~512 kbaud. Hedef 1 Mbaud.
- **Programlama:** ST-LINK'in Micro-USB'si doğrudan PC'ye takılarak, **yalnızca kutunun fişi prizden çekiliyken**. Geliştirme sırasında (şebeke yokken) ST-LINK VCP'si de veri için kullanılabilir.
- **Gönderilecek kanallar:** Yalnızca 2 kanal: o an seçilen akım kanalı (×1 ya da ×8) ve gerilim. Pakete başlık, kanal seçim biti ve sayaç (`recommendations.md` madde 2).
- **Alternatifler (gerekirse):** (1) STM32G474'ün kendi USB'si (PA11/PA12, Full-Speed) bir USB breakout'la dışarı alınıp USB CDC ile kullanılır. Bu yol da ADuM3160 ile çalışır ama daha çok firmware işi demek. (2) High-Speed destekli bir USB izolatörü (ADuM3165 tabanlı): ST-LINK'i olduğu gibi kullanırdı ama pahalı ve bulunması zor.

**Paket formatı (sürüm 1, 6 Aralık):** Ayrıntı `src/protocol.py`'nin başında, C karşılığı `firmware/smartplug_firmware/Core/Inc/protocol.h`'de (ikisi bayt bayt aynı; bir C testiyle doğrulandı).
- Bir paket = bir DMA yarım tamponu = 256 örnek (20 ms). Başlık: `A5 5A` sync, tür (0 normal, 1 kalibrasyon), bayraklar (GAIN8, OVERRUN, CLIP), örnek sayısı, ilk örneğin indeksi (uint32). Sonra örnek başına uint16 kodlar (normal: akım, gerilim; kalibrasyon: ×1, ×8, gerilim). Sonda CRC-16/CCITT-FALSE.
- Normal mod 51.8 kB/s (1 Mbaud'un ~%52'si), kalibrasyon modu 77.4 kB/s (~%77, yalnızca birkaç saniye).
- Kanal seçimi paket başına MCU'da: ×8'in bütün kodları 102–3993 arasındaysa ×8, değilse ×1 (`pkt_choose_gain`).
- Bilgisayardan karta tek baytlık komutlar (T-06): `'C'` kalibrasyon modu (×1, ×8, V birlikte), `'N'` normal mod. CP2102'nin TXD'si STM32'nin USART RX'ine bağlanmalı.
- Bilgisayar tarafı: `python -m src.receiver izle --port COMx` (canlı denetim: 50 paket/s, CRC hatası ve kayıp 0 olmalı), `kaydet` (ham kodları dosyaya), `test` (kart olmadan kendini sınar).

**Besleme:** NUCLEO'nun JP5 jumper'ı kalıcı olarak **[5-6] E5V** konumunda. Kart, CP2102'nin 5 V pininden, yani izolatörün izole 5 V'undan (E5V pini) besleniyor. ZMPT'nin 5 V'u kartın 5 V pininden alınıyor. İzolatörün izole tarafı 1 W'lık bir DC-DC çeviriciden geliyor (~200 mA). NUCLEO + ZMPT + CP2102 bunu zorlayabilir. İlk açılışta E5V'deki gerilim ölçülecek. Yetmezse NUCLEO E5V'den ayrı bir telefon şarj adaptörüyle beslenir ve CP2102'nin 5 V teli çıkarılır, izolatör yalnızca veri taşır.

**İki çalışma modu:**

| Mod | Kutunun fişi | ST-LINK Micro-USB | Veri / besleme |
| --- | --- | --- | --- |
| Programlama | Prizden **çekili** | PC'ye takılı | CubeIDE ile yükleme |
| Ölçüm | Prize takılı | **Takılı değil** | USART → CP2102 → izolatör → PC, besleme E5V'den |

Kural: Fiş prizdeyken ST-LINK'in USB'si asla takılı olmaz. Takılırsa izolatörün etrafından dolaşan yalıtımsız bir yol oluşur.

Pin seçimi CubeMX'te yapılacak. ADC kanalları, OPAMP girişleri ve CP2102'ye giden USART pinlerinin çakışmadığını orada kontrol et.

---

## 7. PC tarafı

```
USB (sanal seri port) → receiver.py → [ham v, i] → preprocess → features → sınıflandırıcı → ekran
```

- `receiver.py` paketleri okuyor, CRC ile bozukları atıyor, kayıp örnekleri sayıyor ve ham kodları kaydediyor (6 Aralık, Bölüm 6'daki paket formatı).
- Ön işleme, öznitelik ve sınıflandırma kodu PLAID/WHITED için yazılanların aynısı (`src/`). Sadece veri kaynağı değişecek.
- PC, USB izolatörü üzerinden bağlanmalı. Sensörler zaten yalıtım sağlıyor, ama prototipte yapılacak bir bağlantı hatası PC'ye ve kullanıcıya zarar verebilir.

---

## 8. Güvenlik kontrol listesi

- [ ] İlk enerjilendirme gözetim altında, önce yükü olmayan bir hatla
- [ ] RCBO'nun test butonu çalışıyor mu? (Basınca şalter atmalı)
- [ ] Şebeke ve düşük gerilim bölgeleri kutuda fiziksel olarak ayrı
- [ ] Hiçbir şebeke iletkeni açıkta değil, klemens vidaları sıkı
- [ ] PE kesintisiz olarak girişten çıkış prizine bağlı
- [ ] ZMPT girişinde sigorta var
- [ ] PC yalnızca CP2102 + USB izolatörü üzerinden bağlı, ST-LINK'in Micro-USB'si takılı değil (fiş prizdeyken asla takılmaz)
- [ ] Kutu kapalıyken çalıştırılıyor, enerji varken kapak açılmıyor
- [ ] İlk ölçümler önce düşük güçlü, basit bir yükle (akkor ampul) yapılıyor

### 8.1 İlk şebeke testi, adım adım (izolasyon trafosu olmadan)

> **Sezgi:** Tasarımın kendisi yalıtılmış: akım trafosu kabloya dokunmuyor, ZMPT bir trafo, bilgisayar tarafında ADuM izolatörü var. İzolasyon trafosu yalnızca "ilk açılışta bir şey yanlış bağlandıysa" diye ek bir emniyetti. Yoksa aşağıdaki sıra o emniyetin yerini tutuyor: hatayı fişe takmadan önce multimetreyle yakala, takarken de kaçak akım koruması ve ikinci bir kişi olsun.

1. **Fişe takmadan önce, multimetreyle (direnç kademesi):**
   - [ ] Faz–kart GND, nötr–kart GND, toprak–kart GND: üçü de açık devre (MΩ ya da OL). Biri düşük çıkarsa şebeke tarafı ile düşük gerilim tarafı arasında bir bağlantı var: **enerji verme**, kabloyu bul.
   - [ ] Faz–nötr arasında kısa devre yok (çıkış prizi boşken).
   - [ ] Toprak, giriş fişinden çıkış prizinin toprak ucuna kadar kesintisiz (~0 Ω).
2. **Kutu:**
   - [ ] ZMPT'nin şebeke tarafındaki vida klemensleri ve lehim noktaları kutunun içinde, elle erişilemez.
   - [ ] ZMPT girişinde 250 mA sigorta takılı.
   - [ ] Kablolar rakorla sabit (çekince klemensten çıkmıyor), uçlarda yüksük var.
   - [ ] Kapak kapalı.
3. **Priz ve enerji:**
   - [ ] Kaçak akım rölesi olan bir priz ve anahtarlı bir uzatma. Anahtar bir kişinin elinde, kutu ondan uzakta değil.
   - [ ] Kutudaki RCBO'nun test butonu denendi: basınca atıyor.
   - [ ] Enerji verirken kimsenin eli kutuda değil.
4. **Bilgisayar:**
   - [ ] Laptop **bataryada**, şarj aletine takılı değil. Böylece izolatör arıza yapsa bile laptopun şebekeyle bağı yok.
   - [ ] Veri yalnızca CP2102 + ADuM üzerinden; ST-LINK'in Micro-USB'si takılı değil.
5. **Adım adım yük:**
   - [ ] Yüksüz: gerilim kanalı 50 Hz sinüs gösteriyor mu, akım kanalı ~0 mı? Burada 10 s kayıt al: sıfır yük kalibrasyonu ve gürültü ölçümü (D-13, D-14) bu kayıttan.
   - [ ] Lamba (~0.4 A): akım ×8 kanalında, gerilimle aynı fazda mı?
   - [ ] Kettle: akım ×1 kanalında, sığıyor mu (taşma yok)?
6. **Kişiler:**
   - [ ] Yanında en az bir kişi, tercihen montajı yapan donanım sorumlusu. Bağlantıları enerji vermeden önce o da kontrol etti.
   - [ ] Bir sorun olursa ilk hareket: uzatmanın anahtarını kapatmak. Kutuya dokunmak değil.

---

## 9. Kullanılmayan bileşenler ve ileriki sürüm

- **ESP32-C3-MINI-1-N4:** Kablosuz bir sürümde verinin Wi-Fi ile gönderilmesi için kullanılabilir. Ölçüm için STM32 tercih edildi, çünkü ADC'si daha doğru ve iki kanalı eşzamanlı ölçebiliyor.
- **AC1020:** Kalıcı, PCB'ye monte edilen bir sürümde SCT-013'ün yerine kullanılabilir. Oranı 1000:1. Harici yük direnci (75 Ω) gerektirir ve filtre tasarımı `teori.md` Bölüm 2.7'deki ilk sürüme döner.

---

## 10. Açık sorular

- [x] ~~STM32 geliştirme kartı mı?~~ NUCLEO-G474RE.
- [ ] CP2102 üzerinden 2 kanal 1 Mbaud'da kayıpsız gidiyor mu? İlk firmware testi.
- [ ] NUCLEO, JP5 = E5V ile izolatörün izole 5 V'undan beslenince ST-LINK USB'si takılı değilken düzgün açılıyor mu? E5V'deki gerilim yük altında UM2505'teki aralıkta mı (~4.75–5.25 V)?
- [ ] USB izolatörünün izole tarafı, NUCLEO kartını ve ZMPT'yi besleyecek akımı verebiliyor mu?
- [ ] Kettle ve saç kurutma makinesinin etiket güçleri: 2 tur mu 1 tur mu? (Bölüm 4.1)
- [ ] SCT-013-020'nin iç yük direnci (kalibrasyonla dolaylı olarak ölçülecek)
- [x] ~~Kutu modeli ve boyutu~~ 8'li sigorta kutusu + tahta (ya da plastik saklama) proje kutusu (alınacaklar listesi v2, 2 Aralık).
