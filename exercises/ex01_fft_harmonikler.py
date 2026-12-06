"""
Alıştırma 1: FFT ile harmonikleri bulmak
=========================================

Amaç:
  1. 50 Hz'lik bir akım sinyali üret, üstüne 3. ve 5. harmoniği ekle.
  2. FFT ile bu harmonikleri geri bul ve genliklerini doğru ölçekle.
  3. THD (toplam harmonik bozulma) hesapla.
  4. Şebeke 50 Hz'den kayınca ne olduğunu (spektral sızıntı) gör.

Literatür bağlantısı:
  - Pencere uzunluğu (10 periyot = 200 ms) IEC 61000-4-7'den geliyor.
    Harmonik ölçüm cihazları için standart pencere bu.
  - Harmonik genlikleri ve THD, cihaz tanımada en eski öznitelik grubu
    (Srinivasan vd. 2006; Gao vd. 2015 bunları özellik kümesi olarak karşılaştırır).
  - Spektral sızıntı ve pencereleme: Harris (1978), "On the use of windows
    for harmonic analysis with the DFT", Proc. IEEE.

Çalıştırma:
  python ex01_fft_harmonikler.py
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "results"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Parametreler
# ---------------------------------------------------------------------------
FS = 12_800          # örnekleme frekansı [Hz]
F0 = 50.0            # şebeke frekansı [Hz]
N_CYCLES = 10        # IEC 61000-4-7: 50 Hz şebekede 10 periyotluk pencere
N = int(FS / F0 * N_CYCLES)   # 256 örnek/periyot x 10 = 2560 örnek

# Frekans çözünürlüğü: komşu iki FFT kutusu arasındaki fark
DF = FS / N          # 12800 / 2560 = 5 Hz
print(f"Örnek sayısı N = {N}, frekans çözünürlüğü = {DF} Hz")
print(f"h. harmonik, FFT'de {int(F0 / DF)}*h numaralı kutuya düşer\n")

# Adaptörlü (SMPS) bir cihaza benzeyen akım: temel + 3. + 5. harmonik.
# Genlikler tepe değeri [A], fazlar radyan.
# Tüm harmoniklerin fazı 0 olunca t=0'da hepsi aynı anda tepe yapar.
# Sonuç, gerilimin tepesinde sivri bir akım darbesi olur. Adaptördeki
# köprü doğrultucu ve kondansatör tam olarak böyle bir akım çeker.
# Kendin dene: 3. harmoniğin fazını np.pi yap, dalga şeklinin tepesi basıklaşır.
HARMONICS = {
    1: (1.00, 0.0),
    3: (0.60, 0.0),     # SMPS'lerde 3. harmonik çok güçlüdür
    5: (0.30, 0.0),
}


def make_current(f0, fs, n, harmonics):
    """Verilen harmonik listesinden akım sinyali üretir."""
    t = np.arange(n) / fs
    i = np.zeros(n)
    for h, (amp, phase) in harmonics.items():
        i += amp * np.cos(2 * np.pi * h * f0 * t + phase)
    return t, i


def amplitude_spectrum(x, fs, window=None):
    """
    Tek taraflı genlik spektrumu.

    Ölçekleme neden 2/N?
      - rfft çıktısının büyüklüğü N/2 * genlik olur (tepe genlik için).
      - Bu yüzden 2/N ile çarpınca doğrudan tepe genliği [A] okursun.
    Pencere kullanılırsa pencerenin ortalaması ("coherent gain") ile de bölmek gerekir.
    Hann penceresinde bu değer 0.5'tir.
    """
    n = len(x)
    w = np.ones(n) if window is None else window
    X = np.fft.rfft(x * w)
    amp = np.abs(X) * 2 / (n * w.mean())
    amp[0] /= 2          # DC bileşeni iki kat sayılmaz
    freqs = np.fft.rfftfreq(n, 1 / fs)
    return freqs, amp


def harmonic_amplitudes(freqs, amp, f0, h_max=15):
    """Her harmoniğin frekansına en yakın kutudaki genliği alır."""
    out = {}
    for h in range(1, h_max + 1):
        k = np.argmin(np.abs(freqs - h * f0))
        out[h] = amp[k]
    return out


def thd(h_amps):
    """THD = sqrt(A2^2 + A3^2 + ...) / A1"""
    a1 = h_amps[1]
    rest = np.sqrt(sum(a ** 2 for h, a in h_amps.items() if h >= 2))
    return rest / a1


# ---------------------------------------------------------------------------
# 2. Senkron durum: şebeke tam 50 Hz
# ---------------------------------------------------------------------------
t, i = make_current(F0, FS, N, HARMONICS)
freqs, amp = amplitude_spectrum(i, FS)
h_amps = harmonic_amplitudes(freqs, amp, F0)

print("=== Şebeke tam 50.0 Hz (pencere yok) ===")
for h in (1, 3, 5, 7):
    gercek = HARMONICS.get(h, (0.0, 0))[0]
    print(f"  {h}. harmonik: ölçülen {h_amps[h]:.4f} A, gerçek {gercek:.4f} A")
thd_true = np.sqrt(0.60 ** 2 + 0.30 ** 2) / 1.00
print(f"  THD: ölçülen %{100 * thd(h_amps):.2f}, gerçek %{100 * thd_true:.2f}\n")

# ---------------------------------------------------------------------------
# 3. Senkron olmayan durum: şebeke 49.8 Hz, pencere hâlâ 2560 örnek
# ---------------------------------------------------------------------------
F_REAL = 49.8
_, i_drift = make_current(F_REAL, FS, N, HARMONICS)

freqs_r, amp_rect = amplitude_spectrum(i_drift, FS)                   # pencere yok
freqs_h, amp_hann = amplitude_spectrum(i_drift, FS, np.hanning(N))    # Hann

h_rect = harmonic_amplitudes(freqs_r, amp_rect, F_REAL)
h_hann = harmonic_amplitudes(freqs_h, amp_hann, F_REAL)

print(f"=== Şebeke {F_REAL} Hz, pencere 50 Hz'e göre ayarlı ===")
print(f"  {'h':>2} | {'gerçek':>8} | {'pencere yok':>12} | {'Hann':>8}")
for h in (1, 3, 5, 7):
    gercek = HARMONICS.get(h, (0.0, 0))[0]
    print(f"  {h:>2} | {gercek:8.4f} | {h_rect[h]:12.4f} | {h_hann[h]:8.4f}")
print(f"  THD: gerçek %{100 * thd_true:.2f}, "
      f"pencere yok %{100 * thd(h_rect):.2f}, Hann %{100 * thd(h_hann):.2f}\n")

# ---------------------------------------------------------------------------
# 4. Grafikler
# ---------------------------------------------------------------------------
# 4a. Zaman domeni: ilk 2 periyot
fig, ax = plt.subplots(figsize=(9, 3.5))
n2 = int(2 * FS / F0)
ax.plot(t[:n2] * 1000, i[:n2], label="toplam akım")
for h, (a, p) in HARMONICS.items():
    ax.plot(t[:n2] * 1000, a * np.cos(2 * np.pi * h * F0 * t[:n2] + p),
            "--", lw=0.9, label=f"{h}. harmonik")
ax.set(xlabel="zaman [ms]", ylabel="akım [A]",
       title="Sentetik SMPS akımı: temel + 3. + 5. harmonik")
ax.legend(loc="upper right", fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "ex01_zaman.png", dpi=130)

# 4b. Spektrum (senkron)
fig, ax = plt.subplots(figsize=(9, 3.5))
mask = freqs <= 500
ax.stem(freqs[mask], amp[mask], basefmt=" ")
ax.set(xlabel="frekans [Hz]", ylabel="tepe genlik [A]",
       title="Genlik spektrumu (şebeke tam 50 Hz, 10 periyot)")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "ex01_spektrum.png", dpi=130)

# 4c. Sızıntı karşılaştırması (log ölçek)
fig, ax = plt.subplots(figsize=(9, 3.8))
mask = freqs_r <= 500
ax.semilogy(freqs[mask], amp[mask] + 1e-12, label="50.0 Hz (senkron)", lw=1.2)
ax.semilogy(freqs_r[mask], amp_rect[mask] + 1e-12, label="49.8 Hz, pencere yok", lw=1.0)
ax.semilogy(freqs_h[mask], amp_hann[mask] + 1e-12, label="49.8 Hz, Hann", lw=1.0)
ax.set(xlabel="frekans [Hz]", ylabel="tepe genlik [A] (log)", ylim=(1e-5, 2),
       title="Spektral sızıntı: frekans kayınca enerji komşu kutulara yayılıyor")
ax.legend(fontsize=8)
ax.grid(alpha=0.3, which="both")
fig.tight_layout()
fig.savefig(OUT / "ex01_sizinti.png", dpi=130)

print(f"Grafikler kaydedildi: {OUT}")
