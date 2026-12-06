"""
Alıştırma 6: Cihazların akım dalga şekilleri ve öznitelikleri
==============================================================

teori.md: Bölüm 4 (harmonikler, 4.2 tek harmonikler, 4.4 saç kurutma), 8 (güç), 9 (V-I)

Fikir:
  Beş tipik yükü basit fizik modelleriyle üretiyoruz ve projenin öznitelik
  kodundan (src/features.py) geçiriyoruz:

    rezistif   : kettle, ısıtıcı. i = v / R
    yarim_dalga: düşük kademedeki saç kurutma. Isıtıcıya seri diyot,
                 akım sadece pozitif yarım periyotta akar.
    smps       : laptop adaptörü. Köprü doğrultucu + kondansatör + yük.
                 Kondansatör, gerilim tepesine yakın kısa sürede dolar.
    motor      : endüktif yük, akım gerilimden MOTOR_PHI_DEG kadar geride.
    dimmer     : triyak dimmer'lı lamba. Her yarım periyotta DIMMER_ALPHA_DEG
                 açısından sonra iletime geçer.

  Sonuçlar tablo halinde yazılır, dalga şekilleri ve V-I yörüngeleri çizilir.

Çalıştırma:
  python exercises/ex06_cihaz_dalga_sekilleri.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. Her cihaz için PF, THD ve crest değerlerini kaba olarak tahmin et
      (örn. "rezistif: PF 1, THD 0, crest 1.41"). Sonra tabloyla karşılaştır.
  S2. yarim_dalga'da hangi harmonikler ortaya çıkıyor? Diğer cihazlarda
      neden çift harmonik (2., 4.) yok? (teori.md 4.2: yarım dalga simetrisi)
  S3. smps'te PF düşük, ama cos φ1 neredeyse 1. Bu nasıl olabilir? PF'yi
      düşüren şey faz kayması mı, dalga şeklinin bozukluğu mu?
  S4. dimmer saf bir direnç (ampul) sürüyor. Buna rağmen cos φ1 neden 1
      değil? DIMMER_ALPHA_DEG = 30 ve 120 yap, karşılaştır.
  S5. R_SERIES = 1 ve 10 yap. Hat direnci küçüldükçe smps'in crest ve THD
      değerleri ne olur? Neden? (İpucu: kondansatör her periyotta aynı yükü
      geri almak zorunda. Direnç küçükse bu yükü daha kısa ve daha yüksek
      bir akım darbesiyle alır.)
      Serbest deneme: C_UF'yi 10 ile 470 arasında değiştir. Etki neden
      R_SERIES kadar düzgün değil? Grafiğe bakarak açıklamaya çalış.
  S6. motor ile dimmer'ın ikisinde de cos φ1 < 1. Öznitelik tablosunda
      bu ikisini birbirinden ne ayırıyor?
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import features as ft        # noqa: E402
from src import preprocess as pp      # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# PARAMETRELER
# ---------------------------------------------------------------------------
FS = 12_800
F0 = 50.0
V_PEAK = 325.0
R_HEATER = 26.0          # ~2 kW ısıtıcı (230² / 2000)
C_UF = 150.0             # SMPS giriş kondansatörü [µF]
R_LOAD = 1_800.0         # SMPS'in beslediği yük, DC taraftan görünen [Ω] (~55 W)
R_SERIES = 3.0           # doğrultucu + hat direnci [Ω]
MOTOR_PHI_DEG = 35.0     # motor akımının gecikmesi [°]
DIMMER_ALPHA_DEG = 90.0  # dimmer tetikleme açısı [°]
R_LAMP = 530.0           # 100 W ampul
N_CYCLES = 40

# ---------------------------------------------------------------------------
# 1. Cihaz modelleri
# ---------------------------------------------------------------------------
n = int(FS / F0 * N_CYCLES)
t = np.arange(n) / FS
w = 2 * np.pi * F0
v = V_PEAK * np.sin(w * t)


def rezistif():
    return v / R_HEATER


def yarim_dalga():
    return np.where(v > 0, v / R_HEATER, 0.0)


def smps():
    """Kondansatör girişli doğrultucu, zaman adımlı benzetim."""
    dt, C = 1 / FS, C_UF * 1e-6
    vc, out = 0.0, np.zeros(n)
    for k in range(n):
        va = abs(v[k])
        ir = (va - vc) / R_SERIES if va > vc else 0.0      # diyotlar iletimde mi?
        vc += (ir - vc / R_LOAD) * dt / C
        out[k] = np.sign(v[k]) * ir
    return out


def motor():
    phi = np.radians(MOTOR_PHI_DEG)
    return 4.0 * np.sin(w * t - phi) + 0.12 * np.sin(3 * (w * t - phi))


def dimmer():
    ang = np.degrees(w * t) % 180.0                       # yarım periyot içindeki açı
    return np.where(ang >= DIMMER_ALPHA_DEG, v / R_LAMP, 0.0)


DEVICES = {"rezistif": rezistif, "yarim_dalga": yarim_dalga, "smps": smps,
           "motor": motor, "dimmer": dimmer}

# ---------------------------------------------------------------------------
# 2. Boru hattı + öznitelikler
# ---------------------------------------------------------------------------
rows, cycles = [], {}
for name, fn in DEVICES.items():
    i = fn()
    p = pp.process_record(v, i, FS, F0, apply_hw_filter=False)
    f = ft.feature_vector(p.v_cycle, p.i_cycle)
    cycles[name] = (p.v_cycle, p.i_cycle)
    rows.append((name, f))

cols = ["p", "irms", "pf", "cos_phi1", "thd", "crest", "form", "h2_oran", "h3_oran", "h5_oran"]
print(f"{'cihaz':>12} | " + " | ".join(f"{c:>8}" for c in cols))
print("-" * (15 + 11 * len(cols)))
for name, f in rows:
    print(f"{name:>12} | " + " | ".join(f"{f[c]:>8.3f}" for c in cols))
print("\nSinüste: crest = 1.414, form = 1.111")

# ---------------------------------------------------------------------------
# 3. Grafik
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(2, len(DEVICES), figsize=(3.2 * len(DEVICES), 6))
phase = np.arange(256) / 256 * 360
for k, (name, (vc, ic)) in enumerate(cycles.items()):
    vn, inn = vc / np.max(np.abs(vc)), ic / np.max(np.abs(ic))
    axes[0, k].plot(phase, vn, "k--", lw=0.8)
    axes[0, k].plot(phase, inn, color="#00798c")
    axes[0, k].set(title=name, xlabel="faz [°]", xticks=[0, 90, 180, 270, 360])
    axes[1, k].plot(vn, inn, color="#d1495b")
    axes[1, k].set(xlabel="gerilim", aspect="equal", xlim=(-1.1, 1.1), ylim=(-1.1, 1.1))
    for ax in axes[:, k]:
        ax.grid(alpha=0.3)
axes[0, 0].set_ylabel("normalize (kesik: gerilim)")
axes[1, 0].set_ylabel("akım (V-I yörüngesi)")
fig.tight_layout()
fig.savefig(OUT / "ex06_cihazlar.png", dpi=130)
print(f"Grafik: {OUT / 'ex06_cihazlar.png'}")
