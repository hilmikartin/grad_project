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

Donanım gelince aynı zinciri bu kez ileri yönde, gerçek veriyle yürüyeceksin: sensör → kart → ... → ekran.
