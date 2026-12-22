# Firmware (NUCLEO-G474RE) — nasıl çalışıyor

Kart, akım ve gerilimi 12.8 kHz'de eşzamanlı örnekler; her 20 ms'de (256 örnek = 1 şebeke periyodu) bir paket kurup bilgisayara gönderir. Sınıflandırma, güç ve enerji hesabı bilgisayarda (`src/`).

## Veri yolu

```
TIM6 (12.8 kHz TRGO)
  → ADC1 + ADC2 eşzamanlı, tetik başına 2 çift:  (V, I×1)  ve 1.5 µs sonra  (V, I×8)
  → DMA, dairesel tampon (2 × 256 örnek)
  → yarım tampon kesmesi: kelimeler i1/i8/v1/v8 dizilerine açılır (çerçeve)
  → ana döngü: ×1/×8 seçimi, paket + CRC (protocol.h)
  → UART DMA, aynı paket iki porttan: LPUART1 (ST-LINK VCP) ve USART1 (CP2102)
```

## Dosyalar (`smartplug_firmware/Core/`)

| Dosya | Görev |
| --- | --- |
| `smartplug_firmware.ioc` | CubeMX ayarları: saat, pinler, çevre birimleri |
| `Src/main.c` | Başlatma sırası ve ana döngü (yalnızca `USER CODE` blokları elle yazıldı) |
| `Src/sampling.c`, `Inc/sampling.h` | Örnekleme zinciri: başlatma, DMA tamponu, kesmeler, çerçeveler |
| `Src/link.c`, `Inc/link.h` | Paket kurma ve gönderme, `'C'`/`'N'` komutları |
| `Inc/protocol.h` | Paket biçimi, CRC-16, kazanç seçimi. Python karşılığı `src/protocol.py`, bayt bayt aynı |
| `Src/demo.c`, `Src/demo_waves.c`, `Inc/demo.h` | Demo modu (B planı): sensörsüz canlı tanıma. `DEMO_DAC` 0 iken etkisiz. Ayrıntı: `demo-modu.md` |
| `Src/adc.c`, `tim.c`, `opamp.c`, `dma.c`, `usart.c`, `gpio.c` | CubeMX'in ürettiği başlatma kodu (elle değiştirme) |

## Ayarlar

| Konu | Değer |
| --- | --- |
| Saat | HSE 24 MHz → PLL → 160 MHz (170 MHz 12.8 kHz'e tam bölünmüyor) |
| Örnekleme | TIM6 ARR = 160 MHz / `FS_HZ` − 1 = 12499. Frekans `sampling.h` → `FS_HZ` |
| ADC | 12 bit, senkron saat /4 = 40 MHz, örnekleme süresi 47.5 çevrim, dual regular simultaneous |
| ×8 kazanç | OPAMP3 PGA, `IO0_BIAS` (kazanç ağının alt ucu PB2 = Vbias), çıkış dahili olarak ADC2'ye |
| UART | 1 Mbaud, 8N1, TX DMA. Normal paket 1036 B (~%52 doluluk), kalibrasyon 1548 B (~%77) |

Pinler ve bağlantılar: `pin_semasi.pdf`. Özet: PA0 V · PA1 I×1 · PB0 I×8 girişi (PA1 ile aynı düğüm) · PB2 Vbias · PA9/PA10 USART1 → CP2102.

## Derleme ve yükleme

CubeIDE → projeyi aç → **Build** (çekiç) → **Run** (▶). Yeni dosya eklendiyse önce Project Explorer'da **Refresh (F5)**.
CubeMX'te ayar değiştirince **Ctrl+S** kodu yeniden üretir; `USER CODE` blokları ve `sampling.c`, `link.c`, `protocol.h` korunur.

> ⚠️ Kutu prize takılıyken ST-LINK micro-USB'si asla takılı olmaz. ST-LINK portu yalnızca şebekesiz geliştirme ve sınama içindir; ölçümde veri CP2102 → ADuM3160 yolundan gelir.

## Terminal komutları (`sinyal işleme` klasöründen)

| Komut | Ne yapar |
| --- | --- |
| `python -m src.receiver test` | Kart olmadan alıcıyı sınar (sentetik paket, bozuk ve kayıp paket yakalama) |
| `python -m src.receiver izle --port COMx` | Canlı: saniyede bir satır (paket/s, I, V, ×8 oranı, CRC hatası, kayıp, overrun) |
| `python -m src.receiver kaydet --port COMx --sure 30 --cikti kayitlar/ad.npz --not "..."` | Ham paketleri dosyaya kaydeder |
| `python -m src.receiver oku kayitlar/ad.npz` | Kaydın özeti |
| `streamlit run panel.py` → Canlı demo → Kaynak: **Gerçek kart** | Karttan canlı tanıma, güç, fatura ve uyarılar arayüzde (panel-kullanim.md 3.3.1) |
| `python -m src.live port --port COMx --kalibrasyon kalibrasyon/x.json` | Aynı canlı hat, terminalde |
| `python scripts/19_kart_mod_testi.py --port COMx` | `'N'` → `'C'` → `'N'`: normal ve kalibrasyon kipini sınar |

COMx: Aygıt Yöneticisi → Bağlantı noktaları. ST-LINK için "STLink Virtual COM Port", CP2102 için "Silicon Labs CP210x".
`izle` çalışırken terminalde metin **seçme**: Windows programı dondurur, PC tarafında paket kaybolur (kartın `overrun` sayacı 0 kalır). Önce Ctrl+C, sonra kopyala.

## Yapılan sınamalar (22 Aralık 2026, şebekesiz, ST-LINK VCP)

| Sınama | Sonuç |
| --- | --- |
| LD2 kalp atışı (50 çerçevede bir değişir) | 1 s yanık / 1 s sönük ✅ |
| 30 s kayıt | 1502 paket (50.07/s), indeks adımı hep 256 ✅ |
| Aktarım | CRC 0, kayıp 0, overrun 0 ✅ (1 Mbaud VCP'de çalışıyor) |
| Orta nokta (10k/10k bölücü → A0, A1, A3, PB2) | ×8 seçimi %100; ×8 2059.5, V 2060.0 kod → PGA Vbias'a dayanıyor ✅ |
| Kalibrasyon kipi | I×1 2059.6, I×8 2059.7, V 2060.0 kod; kip değişiminde kayıp 0 ✅ |
| Gürültü (kondansatörsüz bölücü) | V 3.9, I×1 4.1 LSB rms; ×8 çıkışı 12.8 LSB rms (girişe göre ~1.6 LSB) |

Kayıtlar: `kayitlar/test_orta_nokta.npz`. Adım adım talimat: `test-talimati.md`.

## Açık işler

- CP2102 yolunun sınanması (donanım ekibi: D8 → RXD, D2 → TXD, GND)
- Sinyal kartıyla yüksüz gürültü kaydı (D-13), ardından kalibrasyon (`python -m src.calibrate`)
- Güç hesabının (Vrms, Irms, P, Q, PF, enerji) karta taşınması
- `Error_Handler`'da hata LED'i
