"""
Alıştırma 4: Sıfır geçişini bulmak — üç yöntem yarışıyor
=========================================================

teori.md: Bölüm 5 (sıfır geçiş tespiti), D-03

Fikir:
  Gerilimin yükselen sıfır geçişlerini üç yöntemle buluyoruz ve gerçek
  geçiş anlarıyla karşılaştırıyoruz:

    A) Saf     : ham gerilimde işaret değişimi, en yakın örneğe yuvarla
    B) Kesirli : ham gerilimde işaret değişimi + doğrusal interpolasyon
    C) Proje   : src/preprocess.rising_zero_crossings
                 (dar bant filtre + filtfilt + interpolasyon + temizlik)

  Sentetik gerilim: 230 V RMS (tepe 325 V), frekansı F_REAL, üstünde
  istersen gürültü, harmonik bozulma ve DC kayma.

  "Gerçek" geçiş = TEMEL bileşenin (50 Hz'lik saf sinüsün) yükselen sıfır
  geçişi. Harmonik bozulma varsa ham gerilim sıfırı biraz farklı yerde
  keser; projenin yöntemi temel bileşene baktığı için onu bulur.

Çalıştırma:
  python exercises/ex04_sifir_gecis.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. Varsayılan ayarlarda (gürültü yok) A ile B'nin hatası kaç µs olur?
      İpucu: 12.8 kHz'de bir örnek kaç µs? Yuvarlama en fazla yarım örnek.
  S2. NOISE_V = 2 yap. Sahte (fazladan) geçiş çıkar mı? Gürültü kaç volt
      olunca çıkmaya başlar? (İpucu: sıfır civarında gerilim bir örnekte kaç
      volt değişiyor? eğim = 2π·f·325 V/s, bir örnek 1/12800 s)
  S3. NOISE_V = 20 yap. Proje yöntemi hâlâ doğru sayıda geçiş buluyor mu?
      Hatası kaç µs? Bu kaç dereceye karşılık gelir? (20 ms = 360°)
  S4. NOISE_V = 0, H5_PCT = 5, H5_PHASE_DEG = 90. Hangi yöntemler
      sistematik olarak kayar? Proje yöntemi neden kaymaz?
  S5. DC_V = 10 yap (sensörde ofset kalmış). Ham gerilimde sıfır geçişi
      yükselen kenarda erken mi geç mi olur? Proje yöntemi neden etkilenmez?
  S6. F_REAL = 49.5 yap. Frekans kestirimleri ne çıkıyor?
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import preprocess as pp      # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# PARAMETRELER
# ---------------------------------------------------------------------------
FS = 12_800          # örnekleme frekansı [Hz]
F_NOMINAL = 50.0     # yöntemin varsaydığı şebeke frekansı
F_REAL = 49.9        # gerçek şebeke frekansı
V_PEAK = 325.0       # 230 V RMS
NOISE_V = 0.0        # beyaz gürültünün standart sapması [V]
H5_PCT = 0.0         # 5. harmonik, temelin yüzdesi
H5_PHASE_DEG = 0.0   # 5. harmoniğin fazı [°]
DC_V = 0.0           # DC kayma [V]
DURATION = 1.0       # [s]
SEED = 0

# ---------------------------------------------------------------------------
# 1. Sinyal
# ---------------------------------------------------------------------------
rng = np.random.default_rng(SEED)
phi0 = 0.3                                    # başlangıç fazı [rad], geçişler örneklere denk gelmesin
n = int(FS * DURATION)
t = np.arange(n) / FS
w = 2 * np.pi * F_REAL
v = (V_PEAK * np.sin(w * t + phi0)
     + V_PEAK * H5_PCT / 100 * np.sin(5 * (w * t + phi0) + np.radians(H5_PHASE_DEG))
     + DC_V + NOISE_V * rng.standard_normal(n))

# Gerçek geçişler (örnek indeksi cinsinden): w·t + phi0 = 2πk
k = np.arange(1, int(F_REAL * DURATION) + 2)
true_zc = ((2 * np.pi * k - phi0) / w) * FS
true_zc = true_zc[true_zc < n - 1]


# ---------------------------------------------------------------------------
# 2. Yöntemler
# ---------------------------------------------------------------------------
def naive(v):
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    return idx + 1.0                          # ilk pozitif örnek


def interp(v):
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    return idx - v[idx] / (v[idx + 1] - v[idx])


methods = {
    "A saf": naive(v),
    "B kesirli": interp(v),
    "C proje": pp.rising_zero_crossings(v, FS, F_NOMINAL),
}


def score(zc):
    """Her bulunan geçişi en yakın gerçek geçişle eşleştir."""
    d = zc[:, None] - true_zc[None, :]
    j = np.argmin(np.abs(d), axis=1)
    err = d[np.arange(len(zc)), j]
    matched = np.abs(err) < 0.25 * FS / F_REAL       # çeyrek periyottan yakınsa eşleşmiş say
    spurious = len(zc) - len(np.unique(j[matched]))  # sahte ya da tekrar eden geçiş
    err_us = err[matched] / FS * 1e6
    f_est = FS / np.mean(np.diff(zc)) if len(zc) > 1 else np.nan
    return len(zc), spurious, err_us, f_est


print(f"Gerçek: {F_REAL} Hz, {len(true_zc)} geçiş (kaydın tamamında). "
      f"1 örnek = {1e6 / FS:.1f} µs. Gürültü {NOISE_V} V, 5. harmonik %{H5_PCT}, DC {DC_V} V\n")
print(f"{'yöntem':>10} | {'bulunan':>7} | {'sahte':>5} | {'ort. hata [µs]':>14} | "
      f"{'en büyük |hata| [µs]':>20} | {'f kestirimi [Hz]':>16}")
print("-" * 88)
for name, zc in methods.items():
    cnt, sp, e, f_est = score(zc)
    mean_e = e.mean() if len(e) else np.nan
    max_e = np.abs(e).max() if len(e) else np.nan
    print(f"{name:>10} | {cnt:>7} | {sp:>5} | {mean_e:>14.2f} | {max_e:>20.2f} | {f_est:>16.4f}")
print("\nNot: proje yöntemi kaydın ilk ve son 3 periyodundaki geçişleri bilerek atıyor (D-03),")
print("bu yüzden 'bulunan' sayısı 6 eksik çıkar. Bu bir hata değil.")

# ---------------------------------------------------------------------------
# 3. Grafik: ilk gerçek geçişin çevresine yakından bak
# ---------------------------------------------------------------------------
c = true_zc[len(true_zc) // 2]
lo, hi = int(c) - 6, int(c) + 7
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(np.arange(lo, hi), v[lo:hi], "o-", color="0.5", ms=4, label="örnekler")
ax.axhline(0, color="k", lw=0.6)
ax.axvline(c, color="g", lw=1.5, label="gerçek geçiş")
for (name, zc), col in zip(methods.items(), ["#d1495b", "#edae49", "#00798c"]):
    near = zc[(zc > lo) & (zc < hi)]
    for z in near:
        ax.axvline(z, color=col, ls="--", lw=1.2, label=name if z == near[0] else None)
ax.set(xlabel="örnek indeksi", ylabel="gerilim [V]",
       title="Bir sıfır geçişinin yakından görünümü")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(OUT / "ex04_sifir_gecis.png", dpi=130)
print(f"Grafik: {OUT / 'ex04_sifir_gecis.png'}")
