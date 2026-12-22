# Başla buradan: tersine öğrenme planı (tek sayfa)

**Kural:** Bu sayfa yeterli. Diğer belgeler sözlük gibi: takıldığında bak, baştan sona okuma.

**Fikir:** Sondan başla. Demoda ekranda "kettle" yazıyor. Her adımda tek bir soru soruyorsun: **"Bu nereden geldi?"** Böylece ekrandan sensöre kadar geriye yürüyorsun. Bir saati söküp her dişliye "sen neyi döndürüyorsun?" diye sormak gibi.

7 adım var. Her biri bir oturum (~1 saat), yani hafta sonu başına 2–3 adım.

---

## Her adımda aynı 3 hareket

1. **Tahmin et:** Kâğıda bir cümle yaz.
2. **Dene:** Tek bir şeyi değiştir ya da çalıştır, bir sayıya bak.
3. **Yaz:** "Bu adım olmasaydı ___ olurdu." Bir cümle yeter.

---

## 7 adım: ekrandan sensöre

| # | Soru | Nereye bak | Dene | Akılda kalacak sayı |
|---|---|---|---|---|
| 1 | "Kettle" kararını kim verdi? | `src/train.py`, `src/openset.py` | `evaluate`'i `seeds=[0]`, `[3]`, `[7]` ile çalıştır | Cihaz bazlı makro F1 **0.90 ± 0.018**. Rastgele bölme 0.997 veriyor ama bu sonuç yanıltıcı. |
| 2 | Model neye bakıyor? | `src/features.py` | Bir kettle ve bir laptop için THD, PF ve crest değerlerini yazdır | Laptopun 3. harmoniği temelin **%93**'ü, kettle'ınki **%1**. |
| 3 | O sayılar hangi sinyalden hesaplanıyor? | `preprocess.process_record` | `N_STEADY_CYCLES`'ı 10'dan 1'e indir | 10 periyot ortalaması gürültüyü **√10 ≈ 3.2 kat** azaltıyor. |
| 4 | Periyotları nereden kestik? | `rising_zero_crossings` | Gerilim (`v`) yerine akımı (`i`) ver | Kesim noktalarının titremesi **~80 kat** artıyor (0.04 → 3.2 örnek). |
| 5 | Sinyal karta girmeden önce ne oldu? | RC filtre, `simulate_rc_filter`, `ex03` | `apply_hw_filter=False` | Kesim frekansı 2.3 kHz. 15. harmonik (750 Hz) **%95** oranında geçiyor. |
| 6 | Kart sinyali nasıl sayıya çeviriyor? | `src/hardware.py`, `src/calibration.py` | `scripts/10` çıktısındaki en küçük akıma bak | **12.8 kHz = 50 Hz × 256.** 12 bit ADC, ×1 ve ×8 kanal. Ölçülebilen alt sınır ~100 mA. |
| 7 | Sensör akımı nasıl görüyor? | `sistem.md` Bölüm 4 | Laptopun sinyalini kâğıtta hesapla | SCT-013 amper başına **50 mV** veriyor. Laptop (0.3 A) 15 mV üretiyor, ×8 kanalda bu 120 mV oluyor. |

Adım 1–4'ün bir kısmını `iz_surme.ipynb`'de ileri yönde zaten gördün. Ters yönden geçmek hızlı olur ve bağları netleştirir.

---

## Bitti testi

Ekrandaki "kettle" yazısından sensöre kadar zinciri **2 dakikada, kâğıda bakmadan** anlatabiliyorsan bu plan bitmiştir. Bu anlatım aynı zamanda 28 Aralık sunumunun iskeleti.

**Kendini sınamak için:** `jüri soruları.md`. Soruyu oku, cevabı açmadan sesli anlat, sonra karşılaştır.

Donanım geldi: aynı zinciri bu kez ileri yönde, gerçek kartla yürü. Aşağıdaki bölüm.

---

## Kart tarafı: sensörden ekrana (ileri yön)

Firmware 22 Aralık'ta kartta sınandı. Aynı 3 hareketle (tahmin et, dene, yaz) ilerle. Yanında açık dursun: `firmware/README.md` (dosyalar, komutlar) ve `firmware/pin_semasi.pdf` (hangi pin nereye).

| # | Soru | Nereye bak | Dene | Akılda kalacak sayı |
|---|---|---|---|---|
| 8 | Örneklemeyi kim zamanlıyor? | `tim.c`, `sampling.c → sampling_start` | 160 MHz / 12 800 ve 170 MHz / 12 800'ü hesapla | **12 500 tik = 78,125 µs.** 170 MHz'de 13 281,25 çıkıyor, tam değil; bu yüzden saat 160 MHz. |
| 9 | Akım ve gerilim nasıl aynı anda ölçülüyor? | `adc.c` (dual simultaneous) | İki ADC'nin rank tablosunu kâğıda çiz | Tetik başına 2 çift: **(V, I×1)**, 1,5 µs sonra **(V, I×8)**. Bir dönüşüm 47,5 + 12,5 = 60 çevrim, 40 MHz'de 1,5 µs. |
| 10 | ×8 kanal ne işe yarıyor? | `opamp.c` | 0,4 A tepe akım ×1'de ve ×8'de kaç kod eder? | ×1: **8 mA/kod**, ~16 A'e kadar. ×8: **1 mA/kod**, ~2 A'de doyar. |
| 11 | Ölçümler belleğe nasıl gidiyor? | `sampling.c → unpack` | `adc_buf`'ın boyunu hesapla | 2 rank × 256 × 2 yarı = **1024 kelime**. Her 20 ms'de bir kesme. Kelimenin alt 16 biti V, üst 16 biti I. |
| 12 | Paket nasıl kuruluyor? | `link.c`, `Core/Inc/protocol.h` | Normal paket kaç bayt? Gönderimi ne kadar sürer? | 10 + 1024 + 2 = **1036 bayt**. 1 Mbaud'da 10,4 ms, yani 20 ms'nin **%52**'si. |
| 13 | PC paketi nasıl açıyor? | `src/protocol.py → Parser` | "kayıp örnek 17 408"i yorumla | 17 408 / 256 = **68 paket ≈ 1,4 s**. Sebep: terminalde metin seçmek alıcıyı dondurdu. |
| 14 | Kod nasıl volta dönüşüyor? | `receiver.to_physical`, `hardware.py` (`v_center`, `v_scale`) | Boş pinde görülen 900 V'u hesapla | ADC'de **1 V ≈ şebekede 540 V**. 1,66 V kayma × 540 ≈ **900 V**. |

### Bu bölümün sezgileri

**Zincir, bir paketin yolculuğu:** TIM6 metronom gibi her 78 µs'de "ölç" der. İki ADC aynı anda fotoğraf çeker. DMA (kurye) ölçümleri halka tampona yazar. Tampon yarılanınca kesme (postacı) zarfı açıp dört düzgün diziye (`i1`, `i8`, `v1`, `v8`) dizer. Ana döngü kanalı seçer, paketi kurar, iki porta birden verir. PC'de `Parser` zarfları açar, CRC ve sırayı denetler, `to_physical` kodları A ve V'a çevirir.

**×1 ve ×8, cetvel ve büyüteç:** ADC'nin cetvelinde 4096 çizgi var. ×1'de iki çizgi arası 8 mA. 0,3 A'lik bir şarj aletinin dalgası cetvelde yalnızca ±50 çizgi kıpırdar, şekli görünmez. ×8 dalgayı ADC'ye girmeden önce 8 kat büyütür, çizgi aralığı 1 mA'e iner. Bedeli: 2 A'i aşan dalga kadrajdan taşar. Kart her 20 ms'de karar verir: ×8 taşmadıysa ×8'i, taştıysa ×1'i gönderir.

**Neden donanımda büyütüyoruz:** Yazılımda 8 ile çarpmak çizgileri inceltmez; 8 mA'lik adımlar yine 8 mA kalır, yalnızca sayılar büyür. İnce çizgi ancak ADC'den **önce** yapılan büyütmeyle elde edilir. G474'ü seçmemizin bir sebebi, içindeki OPAMP'in bunu ek devre olmadan yapması.

**×8 neden 1,65 V'a dayanıyor:** Dalga ADC'ye 1,65 V'un etrafında gelir, çünkü ADC eksi gerilim ölçemez. Büyüteç 0 V'a dayansaydı 1,65 V'u da 8 ile çarpardı (13 V) ve çıkış 3,3 V'ta takılırdı. 1,65 V'a (PB2) dayayınca yalnızca salınım büyür: Vout = 1,65 + 8 × (Vin − 1,65).

**Ortalaması çıkarılmış RMS:** Ölçülen 4 değer 12, 8, 12, 8 olsun. Ortalama 10. Ortalamayı çıkarınca +2, −2, +2, −2 kalır: yalnızca salınım. Çıkarmazsan dalganın ne kadar **yukarıda durduğunu** ölçersin. Boş pinde bu farkı gördük: pin beklenen 1,67 V yerine ~0 V'ta duruyordu. Bu 1,66 V'luk kayma × 540 = **900 V** "sahte gerilim" gösterdi. Ortalamayı çıkarınca kayma atıldı, geriye pinin birkaç mV'luk gürültüsü kaldı: 5,5 mV × 540 ≈ **3 V**. Sensör bağlanınca pin 1,67 V'ta durup ±0,6 V salınacak, ekran ~230 V gösterecek.

**İki port neden var:** Kart aynı paketi iki yerden gönderir. ST-LINK portu (micro-USB) izolatörden geçmez, yalnızca şebekesiz sınama içindir. Ölçümde veri CP2102 → ADuM3160 izolatör → PC yolundan gelir. Kutu prizdeyken micro-USB asla takılı olmaz.

### Kartta ne kanıtlandı (22 Aralık)

| Sınama | Sonuç | Ne kanıtlıyor |
|---|---|---|
| LD2 1 s yanık / 1 s sönük | ✅ | Saatten ana döngüye kadar zincir çalışıyor (50 çerçeve/s) |
| 30 s kayıt | 1502 paket | Örnekleme tam 12,8 kHz |
| CRC / kayıp / overrun | 0 / 0 / 0 | 1 Mbaud'da aktarım temiz |
| Orta nokta: bütün girişler aynı 1,65 V'ta | ×8 **2059,5**, V **2060,0** kod | ×8 büyüteç 1,65 V'a doğru dayanıyor, ofset farkı < 0,5 kod |
| `'C'` / `'N'` komutları | Kip değişiminde kayıp 0 | Kalibrasyon kipi hazır |
| Panel, gerçek kart kaynağı | Saniyede bir yenileniyor, CRC 0 | Canlı demo karttan çalışabilir |

**Bitti testi (kart tarafı):** Sensörden ekrana zinciri 2 dakikada anlatabiliyorsan, ve "×8 neden var?", "900 V neredendi?" sorularına sayıyla cevap verebiliyorsan bu bölüm bitmiştir.
