"""
Alıştırma 5: Periyotları 256 örneğe getirmek ve ortalamak
==========================================================

teori.md: Bölüm 6 (yeniden örnekleme), 7.2 (neden ortalama), D-01

Fikir:
  Laptop adaptörüne benzeyen sentetik bir akım üretiyoruz (bilinen harmonikler),
  üstüne gürültü ve isteğe bağlı bir "ara harmonik" (interharmonic) ekliyoruz.
  Ara harmonik, şebekenin tam katı olmayan bir frekans: örneğin 175 Hz
  (3.5 × 50). Gerçekte motor fırçaları, anahtarlamalı güç kaynakları vb.
  böyle bileşenler üretir.

  Sonra iki yolu karşılaştırıyoruz:
    SENKRON  : projenin yolu. Sıfır geçişinden kes → 256 örneğe getir →
               N periyodu ortala → FFT
    SABİT    : sıfır geçişine bakmadan, kaydın ortasından N × 256 örneklik
               sabit bir pencere al → FFT

  Hata ölçütü: 3., 5., 7., 9. harmonik oranlarında (genlik / temel genlik)
  gerçek değerden en büyük sapma, temel genliğin yüzdesi olarak.

Çalıştırma:
  python exercises/ex05_periyot_ortalama.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. Varsayılan ayarlarda (F_REAL = 49.8 Hz) hangi yol daha doğru? N
      arttıkça SABİT yolun hatası düzelir mi?
  S2. F_REAL = 50.0 yap. SABİT yol şimdi ne durumda? Bu sana gerçek şebeke
      hakkında ne söylüyor?
  S3. NOISE = 0.05, INTER_AMP = 0 yap. SENKRON yolda N = 1'den N = 16'ya
      çıkınca hata kaç kat azalır? √N kuralıyla tahmin et.
  S4. NOISE = 0, INTER_AMP = 0.2, INTER_F = 175 yap. Tek bir periyotta (N = 1)
      harmonik hatası ne kadar? N = 2'de? N = 3'te? Neden çift N'de sıfıra
      yakın? (İpucu: 175 Hz'in fazı bir periyotta ne kadar ilerler?)
  S5. INTER_F = 160 yap. Ortalama hâlâ bu kadar iyi çalışıyor mu? Neden?
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import features as ft        # noqa: E402
from src import preprocess as pp      # noqa: E402

# ---------------------------------------------------------------------------
# PARAMETRELER
# ---------------------------------------------------------------------------
FS = 12_800
F_REAL = 49.8          # gerçek şebeke frekansı
NOISE = 0.0            # akımdaki beyaz gürültü (std), temel genlik 1 A
INTER_AMP = 0.0        # ara harmoniğin genliği [A]
INTER_F = 175.0        # ara harmoniğin frekansı [Hz]
N_LIST = [1, 2, 3, 4, 8, 10, 16]
SEED = 0
TRUE = {1: 1.0, 3: 0.80, 5: 0.55, 7: 0.30, 9: 0.12}   # laptop benzeri, tepe genlik [A]

# ---------------------------------------------------------------------------
# 1. Sinyal (3 s)
# ---------------------------------------------------------------------------
rng = np.random.default_rng(SEED)
n = int(FS * 3)
t = np.arange(n) / FS
w = 2 * np.pi * F_REAL
v = 325 * np.sin(w * t)
i = sum(a * np.sin(h * w * t) for h, a in TRUE.items())     # tüm fazlar 0: sivri darbe
i = i + INTER_AMP * np.sin(2 * np.pi * INTER_F * t + 0.7) + NOISE * rng.standard_normal(n)
true_ratio = np.array([TRUE.get(h, 0) for h in range(1, 16)]) / TRUE[1]


def err_pct(cycle):
    amp, _ = ft.harmonic_spectrum(cycle)
    r = amp / amp[0]
    return 100 * np.max(np.abs(r[[2, 4, 6, 8]] - true_ratio[[2, 4, 6, 8]]))   # 3., 5., 7., 9.


# ---------------------------------------------------------------------------
# 2. SENKRON yol (proje)
# ---------------------------------------------------------------------------
zc = pp.rising_zero_crossings(v, FS, 50.0)
V, I = pp.extract_cycles(v, i, zc)

# ---------------------------------------------------------------------------
# 3. SABİT pencere yolu: N periyot "varsayıp" N·256 örnek al, FFT'de h·N. kutuya bak
# ---------------------------------------------------------------------------
def fixed_window_err(N):
    L = 256 * N
    seg = i[n // 2: n // 2 + L]
    X = np.abs(np.fft.rfft(seg)) * 2 / L
    amp = np.array([X[h * N] for h in range(1, 16)])
    r = amp / amp[0]
    return 100 * np.max(np.abs(r[[2, 4, 6, 8]] - true_ratio[[2, 4, 6, 8]]))


print(f"Şebeke {F_REAL} Hz, gürültü {NOISE}, ara harmonik {INTER_AMP} A @ {INTER_F} Hz\n")
print(f"{'N periyot':>9} | {'SENKRON hata [%]':>16} | {'SABİT hata [%]':>14}")
print("-" * 46)
for N in N_LIST:
    # Kayıttaki tüm ardışık N'lik blokların hatalarının ortalaması: tek bir blok
    # şansa bağlı iyi ya da kötü çıkabilir, ortalama eğilimi daha net gösterir.
    blocks = [I[s: s + N].mean(axis=0) for s in range(0, len(I) - N + 1, N)]
    e = np.mean([err_pct(c) for c in blocks])
    print(f"{N:>9} | {e:>16.4f} | {fixed_window_err(N):>14.4f}")
print("\n(hata: 3., 5., 7., 9. harmonik oranlarındaki en büyük sapma, temel genliğin %'si;")
print(" SENKRON sütunu kayıttaki tüm N'lik blokların ortalaması)")
