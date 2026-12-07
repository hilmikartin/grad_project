"""
Kalibrasyon (D-14): kusurlu bir kartın ham kodlarını doğru volt ve ampere çevirmek.

Kart gelince yapılacak üç kayıt, sırayla:
  1. Sıfır yük (cihaz yok, ~1 s): üç kanalın gerçek merkezi (ofset).
  2. ×8 aralığında bir yük (ör. 100 W akkor lamba, ~0.4 A), iki akım kanalı birlikte
     gönderilerek (firmware'de "kalibrasyon modu"): ×8'in gerçek kazancı = ×8 / ×1 oranı.
  3. Kettle, yanında priz tipi wattmetre: wattmetrenin V ve I okumasından gerilim ve akım
     ölçekleri; kettle saf direnç olduğu için akımın her harmoniği gerilimin aynı harmoniğiyle
     aynı fazda olmalı → kanallar arası faz hatası, harmonik başına.

Faz modeli (D-10'un "tek gecikme yetmiyor" bulgusundan): e(h) = a/h + b + c·h derece.
  a/h: trafoların (akım trafosu, ZMPT) mıknatıslanma kaynaklı faz öncülüğü, frekansla azalır
  b:   frekanstan bağımsız kısım
  c·h: zaman gecikmesi gibi davrananlar (RC eşleşmezliği, op-amp kutbu), frekansla artar
Kettle yalnızca şebeke geriliminin içinde olan harmoniklerde (1, 3, 5, 7, …) ölçüm verir;
model aradaki ve üstteki harmonikleri dolduruyor.

Kalibrasyonun düzeltemediği: akım zincirinin kendi faz dağılımı (harmonikler arası).
Kettle yalnızca V ile I arasındaki farkı gösterir. Bu, akımın harmonik faz özniteliklerini
(h3_faz_* vb.) etkiler; D-14'te etkisi ölçüldü.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from . import config


@dataclass
class Calibration:
    i1_center: float            # ×1 kanalın merkezi [V]
    i8_center: float            # ×8 kanalın merkezi [V]
    v_center: float             # gerilim kanalının merkezi [V]
    k_i: float = 1.0            # akım ölçek düzeltmesi
    k_v: float = 1.0            # gerilim ölçek düzeltmesi
    gain8: float = 8.0          # ×8'in yazılımda kullanılan kazancı
    phase: tuple = (0.0, 0.0, 0.0)   # e(h) = a/h + b + c·h [derece], akımın gerilime göre fazı
    h_max: int = config.N_HARMONICS  # faz düzeltmesi bu harmoniğe kadar

    @classmethod
    def nominal(cls, board) -> "Calibration":
        """Kartın tasarım değerleri: kalibrasyon yapılmamış hali."""
        return cls(board.vbias, board.vbias, board.v_center, gain8=board.gain_hi)

    def e_deg(self, h):
        a, b, c = self.phase
        h = np.asarray(h, float)
        return a / h + b + c * h


# ---------------------------------------------------------------------------
# Kodlardan fiziksel büyüklüklere
# ---------------------------------------------------------------------------
def convert(c1, c8, cv, board, cal: Calibration, n_per_cycle: int = config.SAMPLES_PER_CYCLE):
    """Ham kodları (×1, ×8, gerilim) kalibrasyonla volt ve ampere çevir; periyot başına kanal seç."""
    lsb, s = board.lsb, board.sens_per_turn * board.turns
    a1 = (c1 * lsb - cal.i1_center) / s
    a8 = (c8 * lsb - cal.i8_center) / (s * cal.gain8)
    lo, hi = (1 - board.margin) / 2 * 2 ** board.bits, (1 + board.margin) / 2 * 2 ** board.bits
    m = len(c1) // n_per_cycle
    i = a1.copy()
    gains = np.ones(m, int)
    for k in range(m):
        sl = slice(k * n_per_cycle, (k + 1) * n_per_cycle)
        if c8[sl].min() > lo and c8[sl].max() < hi:
            i[sl] = a8[sl]
            gains[k] = 8
    v = (cv * lsb - cal.v_center) / board.v_scale
    return v * cal.k_v, i * cal.k_i, gains


def correct_phase(v_cycle: np.ndarray, cal: Calibration) -> np.ndarray:
    """
    Gerilimin 1..h_max. harmoniklerini +e(h) kadar döndür: gerilimi akımın faz ölçeğine
    getir. Böylece V–I arasındaki faz farkı (P, PF, cos φ1, Q1) düzelir.

    Neden akımı değil de gerilimi döndürüyoruz? Kettle yalnızca iki zincirin FARKINI
    gösteriyor. Akımı döndürseydik, akıma gerilim zincirinin harmonikler arası faz
    dağılımını taşımış olurduk: akımın kendi harmonik faz öznitelikleri (h3_faz_* vb.)
    o zaman ZMPT'nin (daha büyük) kusurunu taşırdı. İlk denemede tam bu oldu (D-14).
    Gerilimi döndürünce akım öznitelikleri yalnızca akım trafosunun kendi (küçük) kusurunu
    taşıyor; o da kettle ile görülemiyor.
    """
    if cal.phase == (0.0, 0.0, 0.0):
        return v_cycle
    X = np.fft.rfft(v_cycle)
    h = np.arange(1, min(cal.h_max, len(X) - 1) + 1)
    X[h] *= np.exp(1j * np.deg2rad(cal.e_deg(h)))
    return np.fft.irfft(X, n=len(v_cycle))


# ---------------------------------------------------------------------------
# Kalibrasyon adımları
# ---------------------------------------------------------------------------
def step_offsets(c1, c8, cv, board, cal: Calibration, n_per_cycle=config.SAMPLES_PER_CYCLE) -> Calibration:
    """Adım 1, sıfır yük: kodların ortalaması kanalın merkezi. Gerilim tam periyot sayısı üzerinden ortalanır."""
    m = len(cv) // n_per_cycle * n_per_cycle
    return replace(cal, i1_center=float(np.mean(c1)) * board.lsb, i8_center=float(np.mean(c8)) * board.lsb,
                   v_center=float(np.mean(cv[:m])) * board.lsb)


def step_gain8(c1, c8, board, cal: Calibration) -> Calibration:
    """
    Adım 2, ×8 aralığında bir yük, iki kanal birlikte: ×8 kanalın ampere çevrilmemiş değeri
    ile ×1'in en küçük kareler oranı. (Tek parametreli izdüşüm, D-10'daki ĝ = Σxy/Σx².)
    """
    s = board.sens_per_turn * board.turns
    a1 = (c1 * board.lsb - cal.i1_center) / s
    raw8 = (c8 * board.lsb - cal.i8_center) / s
    return replace(cal, gain8=float(raw8 @ a1 / (a1 @ a1)))


def step_kettle(v_cycle, i_cycle, ref_vrms, ref_irms, cal: Calibration, min_rel=0.003) -> tuple[Calibration, dict]:
    """
    Adım 3, kettle + wattmetre. v_cycle, i_cycle: kalibrasyonun önceki adımlarıyla çevrilmiş,
    10 periyot ortalaması temsilci periyot (256 örnek).
      Ölçekler: wattmetrenin V ve I'sı / bizim V ve I'mız.
      Faz: e(h) = ∠I_h − ∠V_h, gerilimde temelin en az %0.3'ü kadar olan harmoniklerde;
           ağırlık (V_h / V_1)²; e(h) = a/h + b + c·h ağırlıklı en küçük kareler.
           Üç'ten az nokta varsa yalnızca b.
    """
    vrms = np.sqrt(np.mean(v_cycle ** 2))
    irms = np.sqrt(np.mean(i_cycle ** 2))
    k_v = cal.k_v * ref_vrms / vrms
    k_i = cal.k_i * ref_irms / irms
    V, I = np.fft.rfft(v_cycle), np.fft.rfft(i_cycle)
    hs = np.arange(1, cal.h_max + 1)
    rel = np.abs(V[hs]) / np.abs(V[1])
    use = hs[rel >= min_rel]
    e = np.rad2deg(np.angle(I[use] / V[use]))
    w = (np.abs(V[use]) / np.abs(V[1])) ** 2
    if len(use) >= 3:
        A = np.c_[1 / use, np.ones(len(use)), use]
        sw = np.sqrt(w)
        coef, *_ = np.linalg.lstsq(A * sw[:, None], e * sw, rcond=None)
        phase = tuple(float(c) for c in coef)
    else:
        phase = (0.0, float(np.average(e, weights=w)), 0.0)
    info = {"harmonikler": use.tolist(), "e_olculen": e.round(3).tolist()}
    return replace(cal, k_v=float(k_v), k_i=float(k_i), phase=phase), info


# ---------------------------------------------------------------------------
# Dosya: kalibrasyon sonucu JSON olarak saklanır (canlı hat, kayıt aracı ve alıcı okur)
# ---------------------------------------------------------------------------
def save_json(cal: Calibration, path, extra: dict | None = None):
    import json
    from dataclasses import asdict
    from pathlib import Path
    d = asdict(cal)
    d["phase"] = list(cal.phase)
    if extra:
        d["_bilgi"] = extra
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def load_json(path) -> Calibration:
    import json
    from pathlib import Path
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d["phase"] = tuple(d.get("phase", (0.0, 0.0, 0.0)))
    return Calibration(**{k: v for k, v in d.items() if k in Calibration.__dataclass_fields__})
