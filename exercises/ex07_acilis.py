"""
Alıştırma 7: Açılış (geçici durum) ve açılış fazı
===================================================

teori.md: D-08 (açılış öznitelikleri), D-09 (COOLL, açılış fazı)
kod    : src/features.transient_features, scripts/04_cooll_deneyi.py

Fikir:
  Cihazı prize taktığın an, gerilim dalgasının herhangi bir noktasına denk
  gelebilir: sıfır geçişinde (0°), tepede (90°) ya da arada bir yerde.
  Bazı cihazların açılış akımı bu "açılış fazına" çok bağlı, bazılarınınki
  hiç bağlı değil. Bu alıştırma dört cihazı 0°'den 330°'ye kadar 12 farklı
  fazda açıyor ve iki açılış özniteliğini ölçüyor:

    acilis_tepe : ilk 10 periyottaki en büyük PERİYOT RMS'i / kararlı RMS
                  (projede kullanılan öznitelik)
    anlik_tepe  : ilk 10 periyottaki en büyük ANLIK |i| / kararlı tepe akım
                  (tek bir örneğe bakar, 04 deneyindeki gibi)

  Cihaz modelleri:
    kettle : direnç, açılır açılmaz kararlı
    ampul  : soğuk filamanın direnci sıcağın 1/K_LAMP'i; ısındıkça artar
    motor  : kalkışta yüksek akım (MOTOR_INRUSH kat), yavaşça söner; ayrıca
             endüktif yükü açınca oluşan DC bileşen
    smps   : boş kondansatör; prize takınca bir anda dolmaya çalışır

Çalıştırma:
  python exercises/ex07_acilis.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. Kettle'ın acilis_tepe değeri kaç çıkar? Açılış fazına bağlı mı?
  S2. smps'i 0°'de (sıfır geçişinde) ve 90°'de (tepede) açmak arasında
      anlik_tepe ne kadar fark eder? Neden? (İpucu: boş kondansatör bir
      an için kısa devre gibidir.)
  S3. Hangi öznitelik açılış fazına daha duyarlı: acilis_tepe mi
      anlik_tepe mi? Neden? (Bir periyodun RMS'i neyi "yumuşatıyor"?)
  S4. Motorun hangi fazda açılınca en büyük tepe yaptığını tahmin et.
      (İpucu: endüktif yükte akım gerilimden MOTOR_PHI_DEG geride; akımın
      "olması gereken" değeri açılış anında sıfırdan ne kadar uzaksa DC
      bileşen o kadar büyük olur.)
  S5. K_LAMP = 3 yap (soğuk direnç sıcağın üçte biri). acilis_tepe nasıl
      değişir? Bu sana kettle ile saç kurutmayı açılıştan ayırmanın neden
      zor olduğu hakkında ne söylüyor? (D-08: fark yalnızca %1–5)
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
T_ON = 0.5               # açılışın yaklaşık anı [s]
DURATION = 2.5
PHASES = list(range(0, 360, 30))    # açılış fazları [°]
K_LAMP = 10.0            # soğuk filaman direnci = sıcak direnç / K_LAMP
TAU_LAMP = 0.05          # filamanın ısınma zaman sabiti [s]
MOTOR_INRUSH = 5.0       # motor kalkış akımı / kararlı akım
TAU_MOTOR = 0.25         # motor kalkışının sönme zaman sabiti [s]
MOTOR_PHI_DEG = 40.0     # motor akımının gecikmesi [°]
TAU_DC = 0.03            # endüktif DC bileşenin sönme zaman sabiti [s]
C_UF = 150.0             # smps kondansatörü [µF]
R_SERIES = 2.0           # smps hat direnci [Ω]
R_LOAD = 1_800.0

n = int(FS * DURATION)
t = np.arange(n) / FS
w = 2 * np.pi * F0
v = V_PEAK * np.sin(w * t)


def on_index(theta_deg):
    """T_ON'dan sonraki ilk anı bul: gerilim fazı = theta."""
    k0 = int(round(T_ON * F0))                     # T_ON civarındaki periyot
    return int(round((k0 + theta_deg / 360) / F0 * FS))


# ---------------------------------------------------------------------------
# 1. Cihaz modelleri (k_on: açılış örneği)
# ---------------------------------------------------------------------------
def kettle(k_on):
    i = v / 26.0
    i[:k_on] = 0
    return i


def ampul(k_on):
    r_hot = 530.0
    tt = np.clip(t - t[k_on], 0, None)
    r = r_hot * (1 - (1 - 1 / K_LAMP) * np.exp(-tt / TAU_LAMP))
    i = v / r
    i[:k_on] = 0
    return i


def motor(k_on):
    phi = np.radians(MOTOR_PHI_DEG)
    tt = np.clip(t - t[k_on], 0, None)
    env = 3.0 * (1 + (MOTOR_INRUSH - 1) * np.exp(-tt / TAU_MOTOR))
    # Açılış anında akım sıfır olmalı: kararlı dalgayı sıfıra "çekmek" için DC bileşen
    theta = w * t[k_on]
    i = env * (np.sin(w * t - phi) - np.sin(theta - phi) * np.exp(-tt / TAU_DC))
    i[:k_on] = 0
    return i


def smps(k_on):
    dt, C = 1 / FS, C_UF * 1e-6
    vc, out = 0.0, np.zeros(n)
    for k in range(k_on, n):
        va = abs(v[k])
        ir = (va - vc) / R_SERIES if va > vc else 0.0
        vc += (ir - vc / R_LOAD) * dt / C
        out[k] = np.sign(v[k]) * ir
    return out


DEVICES = {"kettle": kettle, "ampul": ampul, "motor": motor, "smps": smps}

# ---------------------------------------------------------------------------
# 2. Her cihaz, her açılış fazı
# ---------------------------------------------------------------------------
res = {name: {"acilis_tepe": [], "anlik_tepe": []} for name in DEVICES}
nper = int(FS / F0)
for name, fn in DEVICES.items():
    for th in PHASES:
        k_on = on_index(th)
        i = fn(k_on)
        p = pp.process_record(v, i, FS, F0, apply_hw_filter=False)
        tf = ft.transient_features(p.I, p.steady, p.f_est)
        ss_peak = np.median(np.max(np.abs(p.I[p.steady]), axis=1))
        anlik = np.max(np.abs(i[k_on:k_on + 10 * nper])) / ss_peak
        res[name]["acilis_tepe"].append(tf["acilis_tepe"])
        res[name]["anlik_tepe"].append(anlik)

print(f"{'cihaz':>7} | {'öznitelik':>11} | " + " ".join(f"{th:>5}°" for th in PHASES) + " |    CV")
print("-" * (26 + 7 * len(PHASES) + 8))
for name in DEVICES:
    for feat in ("acilis_tepe", "anlik_tepe"):
        x = np.array(res[name][feat])
        cv = np.std(x) / np.mean(x)
        print(f"{name:>7} | {feat:>11} | " + " ".join(f"{a:>6.2f}" for a in x) + f" | {cv:>5.3f}")
print("\nCV = std / ortalama: açılış fazına ne kadar duyarlı? (0.01 = %1 oynuyor)")

# ---------------------------------------------------------------------------
# 3. Grafik: her cihazın 0° ve 90° açılışı
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(len(DEVICES), 1, figsize=(10, 2.2 * len(DEVICES)), sharex=True)
for ax, (name, fn) in zip(axes, DEVICES.items()):
    for th, col in ((0, "#00798c"), (90, "#d1495b")):
        k_on = on_index(th)
        i = fn(k_on)
        seg = slice(k_on - 2 * nper, k_on + 12 * nper)
        ax.plot((t[seg] - t[k_on]) * 1000, i[seg], color=col, lw=0.8, label=f"{th}°'de açıldı")
    ax.set(ylabel=f"{name}\n[A]")
    ax.grid(alpha=0.3)
axes[0].legend(fontsize=8, loc="upper right")
axes[-1].set_xlabel("açılıştan sonra geçen süre [ms]")
fig.tight_layout()
fig.savefig(OUT / "ex07_acilis.png", dpi=130)
print(f"Grafik: {OUT / 'ex07_acilis.png'}")
