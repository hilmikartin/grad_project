"""
Alıştırma 3: RC filtre — harmoniklere ne yapıyor, iki kanal eşleşmezse ne olur?
================================================================================

teori.md: Bölüm 2.2 (RC filtre), 2.3 (iki kanalda aynı filtre), 2.4 (benzetim), D-04

Fikir:
  1. dereceden RC alçak geçiren filtre:  H(f) = 1 / (1 + j·f/fc)
     genlik  |H| = 1 / sqrt(1 + (f/fc)^2)
     faz     ∠H  = −atan(f/fc)
  Bu alıştırma üç şey gösteriyor:
    A) Filtre her harmoniği ne kadar kısıyor ve kaydırıyor (tablo).
    B) Koddaki sayısal filtre (src/preprocess.simulate_rc_filter) analog
       filtreyi ne kadar doğru taklit ediyor? Sinüs gönderip ölçüyoruz.
    C) Akım kanalının τ'su gerilim kanalınınkinden farklıysa ölçülen faz,
       PF ve harmonik fazları ne kadar kayıyor?

Çalıştırma:
  python exercises/ex03_rc_filtre.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. fc = 2.3 kHz'de 3. harmonik (150 Hz) yüzde kaç geçer? 15. (750 Hz)?
      Formülle kâğıtta hesapla, sonra tabloyla karşılaştır.
  S2. Filtre 15. harmoniği 18° kaydırıyor. Akım ve gerilim AYNI filtreden
      geçtiğinde PF bundan etkilenir mi? Neden?
  S3. MISMATCH = 0.03 (akım kanalının τ'su %3 büyük). Temel bileşende faz
      hatası kaç derece olur? Saf rezistif yükte PF kaç ölçülür?
  S4. MISMATCH = 0.30 yap. PF hatası ne olur? Hangi öznitelik daha çok
      bozulur: PF mi, 15. harmoniğin göreli fazı mı? Neden?
  S5. FS_SIM = 12_800 yap (filtreyi ADC hızında benzet). Sayısal filtre ile
      analog filtre arasındaki fark büyür mü? Neden filtre veri setinin kendi
      yüksek örnekleme hızında uygulanıyor?
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import preprocess as pp      # noqa: E402

# ---------------------------------------------------------------------------
# PARAMETRELER
# ---------------------------------------------------------------------------
FC = 2_300            # gerilim kanalının kesim frekansı [Hz]
MISMATCH = 0.03       # akım kanalının τ'su gerilim kanalınınkinden ne kadar büyük (0.03 = %3)
FS_SIM = 100_000      # sayısal benzetimin örnekleme frekansı [Hz] (COOLL 100 kHz)
F0 = 50.0
HARMONICS = [1, 3, 5, 7, 11, 15, 25, 40]


def H(f, fc):
    return 1 / (1 + 1j * f / fc)


# ---------------------------------------------------------------------------
# A) Harmonik başına genlik ve faz
# ---------------------------------------------------------------------------
print(f"A) RC filtre, fc = {FC} Hz")
print(f"{'h':>3} | {'f [Hz]':>6} | {'|H|':>6} | {'dB':>6} | {'faz [°]':>8}")
for h in HARMONICS:
    f = h * F0
    g = H(f, FC)
    print(f"{h:>3} | {f:>6.0f} | {abs(g):>6.3f} | {20 * np.log10(abs(g)):>6.2f} | {np.degrees(np.angle(g)):>8.2f}")

# ---------------------------------------------------------------------------
# B) Sayısal benzetim analog filtreyi ne kadar doğru taklit ediyor?
# ---------------------------------------------------------------------------
print(f"\nB) simulate_rc_filter (fs = {FS_SIM} Hz) ile analog filtrenin karşılaştırması")
print(f"{'f [Hz]':>7} | {'analog |H|':>10} | {'sayısal |H|':>11} | {'faz farkı [°]':>13}")
n = int(FS_SIM * 1.0)
t = np.arange(n) / FS_SIM
for f in [50, 750, 2_300, 5_000]:
    x = np.sin(2 * np.pi * f * t)
    y = pp.simulate_rc_filter(x, FS_SIM, FC)
    seg = slice(n // 2, n)                       # filtre otursun diye ilk yarıyı at
    # tek frekansta genlik ve faz: sinüs ve kosinüse izdüşüm
    ref = np.exp(-2j * np.pi * f * t[seg])
    gx, gy = np.mean(x[seg] * ref), np.mean(y[seg] * ref)
    meas = gy / gx
    an = H(f, FC)
    print(f"{f:>7} | {abs(an):>10.4f} | {abs(meas):>11.4f} | "
          f"{np.degrees(np.angle(meas) - np.angle(an)):>13.3f}")

# ---------------------------------------------------------------------------
# C) Kanal eşleşmezliği
# ---------------------------------------------------------------------------
fc_i = FC / (1 + MISMATCH)          # τ büyükse fc küçük
print(f"\nC) Akım kanalı fc = {fc_i:.0f} Hz, gerilim kanalı fc = {FC} Hz (tau farkı %{100 * MISMATCH:.0f})")
print(f"{'h':>3} | {'akım-gerilim faz hatası [°]':>27}")
for h in HARMONICS[:6]:
    f = h * F0
    d = np.degrees(np.angle(H(f, fc_i)) - np.angle(H(f, FC)))
    print(f"{h:>3} | {d:>27.3f}")

# Saf rezistif yük: gerçekte PF = 1. Ölçülen PF = cos(faz hatası)
d1 = np.angle(H(F0, fc_i)) - np.angle(H(F0, FC))
print(f"\nSaf rezistif yük: gerçek PF = 1.0000, ölçülen PF = {np.cos(d1):.6f}")

# Göreli harmonik fazı φh − h·φ1 (features.py) YALNIZCA akım kanalından hesaplanıyor.
# Filtrenin kendisi bu fazı kaydırır: ∠H(h·f0) − h·∠H(f0). Eşleşmezlik bu kaymayı
# değiştirmez, sadece akım filtresinin fc'si farklı olduğu için biraz değiştirir.
def rel_shift(h, fc):
    return np.degrees(np.angle(H(h * F0, fc)) - h * np.angle(H(F0, fc)))


for h in (3, 15):
    print(f"h{h} göreli fazı, filtre yüzünden: {rel_shift(h, FC):+.2f}° (fc = {FC} Hz), "
          f"{rel_shift(h, fc_i):+.2f}° (fc = {fc_i:.0f} Hz) → eşleşmezliğin katkısı "
          f"{rel_shift(h, fc_i) - rel_shift(h, FC):+.3f}°")
