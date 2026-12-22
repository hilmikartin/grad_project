# Demo modu (B planı): yalnız NUCLEO ile canlı tanıma

**Ne yapıyor:** Kart, kayıtlı bir cihazın gerilim ve akım dalgasını kendi DAC'larından üretir. Jumper'lar bu sinyali kartın ADC girişlerine geri verir. Örnekleme, ×1/×8 seçimi, paket, UART, olay tespiti ve sınıflandırma asıl sistemin aynısıdır.

> **Sezgi:** Kart hem hoparlör hem mikrofon oluyor. Hoparlör laptopun "sesini" çalıyor, mikrofon bunu gerçekten dinliyor. Gerçek olmayan tek şey, sesin kayıttan gelmesi.

**Ne kanıtlar:** Örnekleme, kazanç seçimi, aktarım ve tanıma gerçek zamanlı çalışıyor.
**Ne kanıtlamaz:** Akım trafosu, ZMPT, sinyal kartı ve kalibrasyon. Jüriye "sinyal veri seti kaydından geliyor" diye açıkça söylenir.

## 1. Bağlantı (şebeke yok, sinyal kartı ve sensörler TAKILI DEĞİL)

| Nereden | Nereye | Ne |
| --- | --- | --- |
| PA4 (A2) | PA0 (A0) | gerilim |
| PA6 (D12) | PA1 (A1) ve PB0 (A3) | akım, ×1 ve ×8 girişi |
| 3V3 → 910 Ω → PB2 → 910 Ω → GND | PB2 (CN10 morpho) | Vbias |

**Bölücü 10k/10k olmasın.** ×8 yükseltecinin kazanç ağı PB2'ye çipin içindeki ~10 kΩ üzerinden bağlı. 10k/10k bölücünün 5 kΩ'luk iç direnci buna eklenir ve kazanç 8 yerine ~5.7 olur. 910 Ω'larla ~7.7.

**910 Ω yoksa 2 × 4.7 kΩ yeterli:** kazanç ~6.7, küçük akımlı cihazların gücü ~%15 düşük görünür (laptop 72 yerine ~62 W). Benzetimde altı cihazın cevabı değişmedi (30/30 olay). Her kola iki 4.7 kΩ paralel konursa kazanç ~7.3.

## 2. Yükleme

Ayrı bir CubeIDE projesi gerekmiyor:
1. `Core/Inc/demo.h` → `#define DEMO_DAC  1`
2. Project Explorer'da projeye **F5** (yeni dosyaları görsün), sonra **Build** ve **Run**.
3. LED: ~2 s hızlı yanıp söner (kendini ayarlıyor), sonra 1 s'lik yavaş yanıp sönmeye geçer = hazır. Hızlı yanıp sönme bitmiyorsa bir jumper yanlış.

**Gerçek ölçüme dönerken `DEMO_DAC 0` yapıp yeniden yükle.** Sinyal kartı takılıyken demo modu çalışmamalı: DAC ile kart aynı pinleri sürer.

## 3. Denetim ve demo

```
python scripts/20_demo_karti.py kontrol --port COMx
python -m src.live port --port COMx --demo
```
Panelde: Canlı demo → Gerçek kart → **Demo kartı** kutusunu işaretle → Başlat. İlk başlatmada model eğitilir (~1 dk); sunumdan önce bir kez çalıştır.

Mavi buton takar, tekrar basınca çıkarır. Her cihazı en az 5 s takılı, arada en az 3 s boş bırak. Reset (siyah buton) sırayı başa alır.

| Sıra | Cihaz | Benzetimde cevap (5 tekrar) |
| --- | --- | --- |
| 1 | Laptop (ASUS N750JV) | laptop 5/5 |
| 2 | Kettle (Alaska) | kettle 5/5 |
| 3 | Saç kurutma (Valera) | saç kurutma 4/5, rezistif ısıtıcı 1/5 |
| 4 | Süpürge (Maximus) | süpürge 5/5 |
| 5 | Vantilatör (Salco, 22 W) | vantilatör 5/5 |
| 6 | Vantilatör (Cyclone3000, 280 W) | **tanımadım 5/5** (bilerek) |

Kettle'da olasılık "rezistif ısıtıcı" sınırına (%67) yakın; "rezistif ısıtıcı (muhtemelen kettle)" cevabı da beklenir.

Bu cihazların hiçbiri modelin eğitiminde yok (`results/20_demo_cihazlar.json`). Ama gösteri için **seçildiler**; başarı oranı olarak bu tablo değil, T-04 ve T-09'daki ölçümler söylenir.

## 4. Neden bir vantilatör tanınıyor, öbürü tanınmıyor?

Eğitimdeki vantilatörler 13–136 W çekiyor. Cyclone 280 W: en büyüğünün iki katı. Kalkışı ve 5. harmoniği de farklı. Yabancılık skoru ~5, eşik 2.4. Sistem benzetemediği cihaza isim uydurmak yerine "tanımadım" diyor. Çözüm, farklı büyüklükte vantilatörleri kaydedip eğitime eklemek.

## 5. Durum

- **Dalga sürümü 2 (22 Aralık):** İlk sürüm her cihazın açılışından yalnız 0.8 s saklayıp kararlı kısma atlıyordu; laptopun ~1.7 s süren yükselişi grafikte dik basamak olmuştu. Açılış artık cihaza göre 0.8–2.2 s. Aşağıdaki kart denemeleri ilk sürümle yapıldı.
- Benzetim (gerçek `demo.c`, kartta ölçülen gürültü, hizasız çerçeve): 30/30 takma ve çıkarma bulundu.
- Derleme (arm-none-eabi-gcc 13.2, uyarısız): demo ~483 KB (belleğin %94'ü, hesap; ilk sürüm 341 KB), asıl mod 32 KB.
- **Kartta denendi (22 Aralık, ST-LINK VCP, bölücüde 4 × 4.7 kΩ):** 7 takmanın 7'si beklendiği gibi: laptop (2 kez, %85), kettle %74, saç kurutma %70, süpürge %97, vantilatör %90, Cyclone "tanımadım". Gerilim 223.6 V, ×8 kazancı 7.19. Güçler benzetimle ±%2 aynı.
- Bu denemede "ÇIKARILDI" mesajı ~3 s geç geliyordu; sonra düzeltildi (T-12). Panelde ikinci deneme (22 Aralık, 101 s): 7/7 takma yine beklendiği gibi, çıkarma mesajı gecikmiyor, CRC hatası 0, kayıp 0.

Cihaz listesini değiştirmek için `scripts/20_demo_karti.py` → `DEVICES`, sonra `uret` ve `test`.
