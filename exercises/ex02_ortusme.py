"""
Alıştırma 2: Örtüşme (aliasing) — yüksek frekans nereye katlanıyor?
====================================================================

teori.md: Bölüm 1.1 (Nyquist), 2.1 (örtüşme), 2.2 (RC filtre)

Fikir:
  ADC saniyede FS kez örnek alıyor. FS/2'nin (Nyquist) üstündeki bir frekans
  kaybolmuyor, daha düşük bir frekansmış gibi görünüyor. Görünen frekans:

      f_görünen = | f − FS · round(f / FS) |

  Bu alıştırma, birkaç "test tonu" üretip onları ADC gibi örnekliyor ve
  FFT'de nerede göründüklerini gösteriyor. RC filtre açıksa her tonun
  genliği ADC'den önce |H(f)| ile çarpılıyor (filtre analog, ADC'den önce).

Çalıştırma:
  python exercises/ex02_ortusme.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. 7 000 Hz'lik ton 12.8 kHz'de nerede görünür? Kâğıtta hesapla.
  S2. 12 950 Hz'lik ton nerede görünür? Bu, kaçıncı harmoniğin üstüne biner?
      Bu neden özellikle tehlikeli? (İpucu: 12 800 = 256 × 50)
  S3. 65 123 Hz'lik ton (adaptörlerin anahtarlama frekansı bu civarda) nereye düşer?
      Bir harmoniğin üstüne mi biner, iki harmoniğin arasına mı?
  S4. USE_RC = False yap. Hangi tonların görünen genliği değişir, ne kadar?
  S5. FS = 51_200 yap (aşırı örnekleme). S1–S3'teki tonlar şimdi nerede?
  S6. FC = 1_000 yap. Katlanan tonlar ne kadar küçülür? Bunun bedeli ne?
      (İpucu: 15. harmoniğin, 750 Hz'in, ne kadar zayıfladığına bak.)
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent.parent / "results"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# PARAMETRELER — burayı değiştir
# ---------------------------------------------------------------------------
FS = 12_800          # ADC örnekleme frekansı [Hz]
FC = 2_300           # RC filtrenin kesim frekansı [Hz]
USE_RC = True        # ADC'den önce RC filtre var mı?
F0 = 50.0            # şebeke frekansı [Hz]
TONES = [150, 750, 5_800, 7_000, 12_200, 12_950, 65_123]   # test tonları [Hz]
DURATION = 1.0       # saniye. 1 s → FFT çözünürlüğü 1 Hz


def rc_gain(f, fc):
    """1. dereceden RC: |H| = 1 / sqrt(1 + (f/fc)^2)"""
    return 1 / np.sqrt(1 + (f / fc) ** 2)


def alias(f, fs):
    return abs(f - fs * round(f / fs))


# ---------------------------------------------------------------------------
# 1. Her tonu tek tek örnekle ve nerede göründüğünü ölç
# ---------------------------------------------------------------------------
n = int(FS * DURATION)
t = np.arange(n) / FS                     # ADC'nin örnek aldığı anlar
freqs = np.fft.rfftfreq(n, 1 / FS)

print(f"FS = {FS} Hz, Nyquist = {FS / 2:.0f} Hz, RC {'açık, fc = ' + str(FC) + ' Hz' if USE_RC else 'KAPALI'}\n")
print(f"{'ton [Hz]':>9} | {'hesap [Hz]':>10} | {'FFT tepe [Hz]':>13} | {'harmonik':>9} | {'görünen genlik':>14}")
print("-" * 68)
total = np.zeros(n)
for f in TONES:
    g = rc_gain(f, FC) if USE_RC else 1.0
    x = g * np.cos(2 * np.pi * f * t)     # genlik 1 olan ton, filtreden geçmiş
    total += x
    X = np.abs(np.fft.rfft(x)) * 2 / n
    peak = freqs[np.argmax(X)]
    h = peak / F0
    h_txt = f"{h:.0f}." if abs(h - round(h)) < 1e-6 else f"{h:.2f} (arada)"
    print(f"{f:>9} | {alias(f, FS):>10.0f} | {peak:>13.0f} | {h_txt:>9} | {X.max():>14.3f}")

# ---------------------------------------------------------------------------
# 2. Grafik: hepsi birlikte örneklenince spektrum
# ---------------------------------------------------------------------------
X = np.abs(np.fft.rfft(total)) * 2 / n
fig, ax = plt.subplots(figsize=(10, 3.8))
ax.semilogy(freqs, X + 1e-6, lw=0.8)
for f in TONES:
    a = alias(f, FS)
    ax.annotate(f"{f} Hz", (a, rc_gain(f, FC) if USE_RC else 1), fontsize=7,
                textcoords="offset points", xytext=(0, 6), ha="center")
for h in range(1, int(FS / 2 / F0) + 1, 5):
    ax.axvline(h * F0, color="0.85", lw=0.5, zorder=0)
ax.set(xlabel="görünen frekans [Hz]", ylabel="genlik (log)", ylim=(1e-3, 2),
       title=f"ADC {FS / 1000:.1f} kHz'de örnekleyince tonlar nerede görünüyor? "
             f"(RC {'açık' if USE_RC else 'kapalı'})")
ax.grid(alpha=0.3, which="both")
fig.tight_layout()
fig.savefig(OUT / "ex02_ortusme.png", dpi=130)
print(f"\nGrafik: {OUT / 'ex02_ortusme.png'}  (gri çizgiler: her 5. harmonik)")
