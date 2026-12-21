# Firmware ilk test talimatı (prototip v1)

**Ne zaman:** Kart elde, Micro-USB **veri** kablosu var, **şebeke bağlı DEĞİL**.
**Süre:** ~20 dakika. Her adımın beklenen sonucu yazılı; tutmazsa dur ve gördüğünü not al (ekran görüntüsü + o anki satır).

> ⚠️ **Güvenlik kuralı:** Kutu prize takılıyken ST-LINK'in Micro-USB'si asla takılı olmaz (`sistem.md` Bölüm 6). Bu testin tamamı şebekesiz yapılıyor.

---

## 0. Hazırlık

- [ ] CubeIDE'de `smartplug_firmware` projesi açık, **Build** hatasız.
- [ ] Python ortamı: `sinyal işleme` klasöründe `pip install -r requirements.txt` (pyserial içinde).
- [ ] Kart olmadan alıcıyı sına: `python -m src.receiver test` → en altta **SONUÇ: GEÇTİ**.
- [ ] NUCLEO'nun **JP5** jumper'ı **[1-2] STLK** konumunda (USB'den beslensin). Ölçüm modunda E5V'ye alınacak; test bitince geri almayı unutma.

## 1. Yükleme ve kalp atışı

1. Micro-USB'yi NUCLEO'nun ST-LINK konektörüne tak. Kırmızı/yeşil COM LED'i yanmalı.
2. CubeIDE → **Run → Run** (yeşil ▶). ST-LINK firmware güncellemesi isterse kabul et, sonra tekrar Run.
3. **Beklenen:** Yeşil **LD2** 1 s yanık, 1 s sönük (2 s'de bir tam tur).

| Gözlem | Anlamı |
| --- | --- |
| 1 s / 1 s düzenli | Saat → TIM6 → ADC → DMA → kesme → ana döngü zinciri çalışıyor ✅ |
| Hiç yanmıyor | Büyük ihtimalle `Error_Handler`'a düştü (başlatma hatası). Debug ile (🐞) çalıştır, Pause'a bas, nerede durduğunu not al. |
| Farklı hızda | Saat ya da TIM6 ayarı yanlış. Kaç saniyede bir değiştiğini ölç, not al. |

## 2. COM portunu bul

- Windows → **Aygıt Yöneticisi → Bağlantı noktaları (COM ve LPT)** → "STMicroelectronics STLink Virtual COM Port (**COMx**)". x'i not al.

## 3. Canlı veri

```
python -m src.receiver izle --port COMx
```

Her saniye bir satır gelir. **Beklenen:**

| Alan | Beklenen | Değilse |
| --- | --- | --- |
| `paket/s` | **50** (49–51 arası normal) | 0 ise: baud sorunu olabilir, Bölüm 6 |
| `CRC hatası` | **0** ve artmıyor | Artıyorsa: baud/kablo, Bölüm 6 |
| `kayıp örnek` | **0** ve artmıyor | Artıyorsa: firmware paketi yetiştiremiyor, not al |
| `overrun` | **0** | Aynı |
| `I`, `V`, `×8` | **Bu adımda anlamsız**: analog pinler boşta (hiçbir şey bağlı değil), rastgele değerler normal | — |

~1 dakika izle, son satırı not al. **Ctrl+C** ile çık.

## 4. Orta nokta testi (ADC ve ×8 kazancın sağlaması)

İki eşit direnç (10 kΩ + 10 kΩ, ya da 4.7k + 4.7k) ile **3.3 V'un yarısını** üret: biri **3V3**'ten orta noktaya, öbürü orta noktadan **GND**'ye. Orta nokta ≈ 1.65 V.

Orta noktayı jumper kablolarla şu dört pine bağla (kart **USB'den çıkarılmışken** bağla, sonra tak):

| Pin | Nucleo'da | Ne ölçüyor |
| --- | --- | --- |
| PA0 | **A0** | Gerilim kanalı |
| PA1 | **A1** | Akım ×1 |
| PB0 | **A3** | Akım ×8 girişi (OPAMP3 +) |
| PB2 | CN10 morpho (pin şemasında "PB2") | Vbias (OPAMP3 kazanç ağının alt ucu) |

```
python -m src.receiver kaydet --port COMx --sure 5 --cikti kayitlar/test_orta_nokta.npz --not "orta nokta testi"
python -m src.receiver oku kayitlar/test_orta_nokta.npz
```

**Beklenen:**
- `paket` ≈ 250 (5 s × 50), `kopma` 0.
- `x8_orani` **1.0**: ×8 girişi ile Vbias aynı gerilimde, yani ×8 çıkışı da ~1.65 V'ta kalıyor ve kanal ×8 seçiliyor. **Bu, PGA'nın Vbias'a dayandığını kanıtlar.** 0 çıkarsa ×8 çıkışı doyuyor demektir: PB2 bağlantısını kontrol et.
- `I_rms_A` ve `V_rms_V` çok küçük (sabit gerilim, salınım yok; gürültü kadar).
- `clip` 0.

İsteğe bağlı: orta noktayı sökip A1'i doğrudan **GND**'ye bağla → `clip` artmalı (kod 0), ×8 oranı 0'a düşmeli.

## 5. Kalibrasyon modu komutu

`izle` açıkken ayrı bir terminalde Python ile:
```
python -c "import serial; s=serial.Serial('COMx',1000000); s.write(b'C')"
```
`izle` ekranında CRC hatası çıkmamalı. Paketler kalibrasyon türüne geçer (1548 bayt, 50/s). `b'N'` ile normal moda dön. (`izle` yalnızca normal paketleri özetler; kalibrasyon paketlerinde I/V satırı değişebilir, önemli olan CRC ve kayıp = 0.)

## 6. Sorun giderme

- **`paket/s` 0, port açılıyor:** ST-LINK'in sanal COM portu 1 Mbaud'u desteklemiyor olabilir. Firmware'de LPUART1 Baud Rate'i **921600** yap (CubeMX → LPUART1), build+yükle, alıcıyı `--baud 921600` ile çalıştır. 921600 yeterli (gereken ≥ 512 kbaud).
- **Port açılmıyor ("Access denied"):** Portu başka bir program (CubeIDE'nin seri konsolu, başka bir terminal) tutuyor; kapat.
- **LED yanıyor ama paket yok:** `Run` sonrası kartın **RESET** (siyah) butonuna bir kez bas.

## 7. Sonuç kaydı

Testten sonra `kayit-defteri.md`'ye bir satır: tarih, LED sonucu, `izle`'nin son satırı, orta nokta testi özeti, sorunlar.
