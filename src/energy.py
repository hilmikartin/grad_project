"""
Güç, enerji ve aylık fatura hesabı (T-07).

Fikir:
  - Her periyotta (20 ms) anlık güç p = ortalama(v · i), yani aktif güç [W].
  - Enerji = gücün zamanla toplamı: E [J] = Σ p · (1/50 s). 3600 J = 1 Wh, 1000 Wh = 1 kWh.
  - Aylık etki = güç × günlük kullanım saati × 30 gün → kWh, × birim fiyat → TL.

Canlı hat (live.py) bu modülü kullanır: cihaz takılınca enerji saymaya başlar, çıkarılınca
"açık kalma süresi, ortalama güç, harcanan enerji" mesajını yazar.
"""
from __future__ import annotations

import numpy as np

# Mesken, tek zamanlı, vergiler ve dağıtım bedeli dahil ortalama birim fiyat.
# EPDK 4 Nisan 2026 tarifesi: aylık 100 kWh kullanan mesken abonesi 323,8 TL öder → 3,24 TL/kWh.
# Tarife değişince yalnızca bu satır (ve panelde kutudaki değer) güncellenir.
TARIFE_TL_KWH = 3.24
TARIFE_KAYNAK = "EPDK, 4 Nisan 2026 tarifesi (100 kWh = 323,8 TL, vergiler dahil)"
GUN_AY = 30

# Varsayılan günlük kullanım [saat]. Kaba tahmin; panelde kullanıcı değiştirir.
GUNLUK_SAAT = {
    "laptop": 4.0,
    "rezistif": 0.25,          # kettle: günde ~5 kez × 3 dk
    "sac_kurutma": 0.15,       # ~10 dk
    "vantilator": 4.0,
    "akkor_ampul": 5.0,
    "supurge": 0.3,
}


def class_of(label: str) -> str:
    """Sınıflandırıcının çıktısını sınıf koduna çevirir ("rezistif ısıtıcı (muhtemelen …)" → rezistif)."""
    if label.startswith("rezistif ısıtıcı"):
        return "sac_kurutma" if ("sac_kurutma" in label or "saç" in label) else "rezistif"
    return label


def default_hours(label: str) -> float:
    return GUNLUK_SAAT.get(class_of(label), 1.0)


def cycle_power(v: np.ndarray, i: np.ndarray) -> float:
    """Bir periyodun aktif gücü [W]."""
    return float(np.mean(v * i))


def monthly(p_w: float, hours_per_day: float, tariff: float = TARIFE_TL_KWH, days: int = GUN_AY):
    """(aylık kWh, aylık TL)."""
    kwh = p_w * hours_per_day * days / 1000.0
    return kwh, kwh * tariff


def self_test() -> bool:
    ok = True
    # 1. 230 V, 10 A, saf direnç: 2300 W
    t = np.arange(256) / 256
    v = 230 * np.sqrt(2) * np.sin(2 * np.pi * t)
    p = cycle_power(v, v / 23.0)
    ok &= abs(p - 2300) < 1e-6
    # 2. 90° faz kayması (saf bobin): aktif güç 0
    ok &= abs(cycle_power(v, 10 * np.sqrt(2) * np.cos(2 * np.pi * t))) < 1e-6
    # 3. 1000 W, günde 1 saat, 30 gün = 30 kWh
    kwh, tl = monthly(1000, 1, 3.0)
    ok &= abs(kwh - 30) < 1e-9 and abs(tl - 90) < 1e-9
    ok &= class_of("rezistif ısıtıcı (muhtemelen kettle)") == "rezistif"
    ok &= class_of("rezistif ısıtıcı (muhtemelen sac_kurutma, %52)") == "sac_kurutma"
    print(f"energy self_test: {'GEÇTİ' if ok else 'KALDI'}")
    return bool(ok)


if __name__ == "__main__":
    raise SystemExit(0 if self_test() else 1)
