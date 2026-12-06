"""
D-14 · Kalibrasyon yazılımı: kart gelmeden, sanal "kusurlu kartlar" üzerinde

Soru: Ofset, ölçek, ×8 kazancı ve kanallar arası faz hatası olan bir kartı üç kayıtla
(sıfır yük, lamba, kettle + wattmetre) kalibre edince güç ve öznitelik hataları ne kadar
küçülür? Kettle'ın eşdeğer fazı 0° ± 0.3° hedefine ulaşılıyor mu? "≤ %3 güç hatası"
sözü tutulabilir mi?

Yöntem: Monte Carlo. Her biri farklı kusurlara sahip N_BOARDS sanal kart (aralıklar
KUSURLAR'da; hepsi varsayım, gerekçeleri teori.md D-14'te). Her kart için kalibrasyon
src/calibration.py ile yapılır, sonra 6 sınıfın temsilci periyotları (05) karttan
geçirilir: kalibrasyonsuz ve kalibrasyonlu öznitelikler gerçek değerle karşılaştırılır.

Çalıştırma:  python scripts/11_kalibrasyon.py      (~5 dk)
Çıktılar: 11_kartlar.csv, 11_hatalar.csv, 11_ozet.csv, 11_siniflandirma.csv, 11_hatalar.png,
          11_faz_ornek.png, 11_log.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import calibration as C     # noqa: E402
from src import features as ft       # noqa: E402
from src import train as T           # noqa: E402
from src.hardware import Board       # noqa: E402

OUT = ROOT / "results"
N = 256
N_BOARDS = 30
N_TEST = 300            # kart başına test periyodu (rastgele)
N_CLS_BOARDS = 6        # sınıflandırma için kart sayısı
REF_ERR = 0.01          # wattmetrenin V ve I okumasının bağıl hatası (±, düzgün dağılım)
F0 = 50.0

KUSURLAR = {
    "i1_offset_lsb": (-40, 40),     # Vbias bölücüsü %1 + ADC ofseti
    "i8_offset_lsb": (-30, 30),     # OPAMP ofseti ×8
    "v_offset_lsb": (-40, 40),
    "sens_err": (-0.03, 0.03),      # SCT-013 + iç direnç
    "v_scale_err": (-0.20, 0.20),   # ZMPT potu elle ayarlanıyor
    "gain_err": (-0.015, 0.015),    # PGA kazanç hatası
    "L_i": (0.3, 2.0),              # akım trafosunun 50 Hz'deki faz öncülüğü [°], ∝ 1/f
    "L_v": (0.5, 5.0),              # ZMPT'nin 50 Hz'deki faz öncülüğü [°], ∝ 1/f
    "fz": (5e3, 20e3),              # ZMPT modülündeki op-amp'ın kutbu [Hz]
    "rc_i": (-0.05, 0.05),          # akım RC kesiminin 2.3 kHz'den bağıl sapması
    "rc_v": (-0.05, 0.05),
}


def make_board(rng, k):
    p = {key: float(rng.uniform(*r)) for key, r in KUSURLAR.items()}
    fc0 = 2300.0
    fci, fcv = fc0 * (1 + p["rc_i"]), fc0 * (1 + p["rc_v"])

    def resp_i(f, L=p["L_i"]):
        return np.exp(1j * np.deg2rad(L * F0 / f)) * (1 + 1j * f / fc0) / (1 + 1j * f / fci)

    def resp_v(f, L=p["L_v"], fz=p["fz"]):
        return np.exp(1j * np.deg2rad(L * F0 / f)) * (1 + 1j * f / fc0) / (1 + 1j * f / fcv) / (1 + 1j * f / fz)

    b = Board(seed=1000 + k, i1_offset_lsb=p["i1_offset_lsb"], i8_offset_lsb=p["i8_offset_lsb"],
              v_offset_lsb=p["v_offset_lsb"], sens_err=p["sens_err"], v_scale_err=p["v_scale_err"],
              gain_err=p["gain_err"], resp_i=resp_i, resp_v=resp_v)
    # Gerçek faz hatası (akım − gerilim), harmonik başına: değerlendirme için
    p["e_true"] = [float(np.rad2deg(np.angle(resp_i(h * F0) / resp_v(h * F0)))) for h in range(1, 16)]
    return b, p


def measure(board, cal, v_cycle, i_cycle, n_cyc=10, correct=True):
    """Bir temsilci periyodu n_cyc kez tekrarla, karttan geçir, çevir, ortala, gerilimin fazını düzelt."""
    v, i = np.tile(v_cycle, n_cyc), np.tile(i_cycle, n_cyc)
    c1, c8, cv = board.codes(v, i, fs=F0 * N)
    vm, im, g = C.convert(c1, c8, cv, board, cal)
    vc, ic = vm.reshape(n_cyc, N).mean(0), im.reshape(n_cyc, N).mean(0)
    return (C.correct_phase(vc, cal) if correct else vc), ic, g


def calibrate(board, v_ref_cycle, rng):
    """Kart gelince yapılacak üç kayıt."""
    nom = C.Calibration.nominal(board)
    # 1) sıfır yük (gerilim var, akım yok), 50 periyot
    v0 = np.tile(v_ref_cycle, 50)
    c1, c8, cv = board.codes(v0, np.zeros_like(v0), fs=F0 * N)
    cal = C.step_offsets(c1, c8, cv, board, nom)
    # 2) ×8 aralığında lamba (~0.4 A), iki kanal birlikte
    il = np.tile(v_ref_cycle / 575.0, 20)
    c1, c8, _ = board.codes(np.tile(v_ref_cycle, 20), il, fs=F0 * N)
    cal = C.step_gain8(c1, c8, board, cal)
    # 3) kettle (30 Ω, ~1.75 kW) + wattmetre
    ik = v_ref_cycle / 30.0
    vc, ic, _ = measure(board, cal, v_ref_cycle, ik, correct=False)
    ref_v = np.sqrt(np.mean(v_ref_cycle ** 2)) * (1 + rng.uniform(-REF_ERR, REF_ERR))
    ref_i = np.sqrt(np.mean(ik ** 2)) * (1 + rng.uniform(-REF_ERR, REF_ERR))
    cal, info = C.step_kettle(vc, ic, ref_v, ref_i, cal)
    return nom, cal, info


def phase1(v, i):
    V1, I1 = np.fft.rfft(v)[1], np.fft.rfft(i)[1]
    return float(np.rad2deg(np.angle(I1 / V1)))


def errors(true_f, meas_f, vt, it, vm, im):
    return {"irms_%": 100 * (meas_f["irms"] / true_f["irms"] - 1),
            "p_%": 100 * (meas_f["p"] / true_f["p"] - 1),
            "pf": meas_f["pf"] - true_f["pf"],
            "faz1_der": phase1(vm, im) - phase1(vt, it),
            "thd": meas_f["thd"] - true_f["thd"],
            "h3_faz_cos": meas_f["h3_faz_cos"] - true_f["h3_faz_cos"],
            "h7_faz_cos": meas_f["h7_faz_cos"] - true_f["h7_faz_cos"]}


def main():
    pd.set_option("display.width", 200)
    rng = np.random.default_rng(14)
    df, V, I = T.load_table(with_cycles=True)
    ok = ~np.isnan(V).any(1)
    df, V, I = df[ok].reset_index(drop=True), V[ok], I[ok]
    # Bütün periyotları bizim şebekeye (325 V tepe) ölçekle; akım aynı oranda değil:
    # cihaz kendi akımını çekiyor, gerilim ölçeği yalnızca V kanalını etkiliyor.
    V = V * (325.0 / np.abs(V).max(1))[:, None]
    # Kalibrasyonun "şebekesi": bir COOLL kaydının gerilimi (gerçek harmonikleriyle)
    v_ref = V[np.where(df.dataset.values == "COOLL")[0][0]]
    rel = np.abs(np.fft.rfft(v_ref))[1:16] / np.abs(np.fft.rfft(v_ref))[1]
    print("Kalibrasyon gerilimindeki harmonikler (temelin %'si):",
          {h + 1: round(100 * r, 2) for h, r in enumerate(rel) if r > 0.002})

    rows, boards = [], []
    keep_example = None
    for k in range(N_BOARDS):
        b, p = make_board(rng, k)
        nom, cal, info = calibrate(b, v_ref, rng)
        e_fit = [float(cal.e_deg(h)) for h in range(1, 16)]
        boards.append({**{kk: vv for kk, vv in p.items() if kk != "e_true"}, "gain8_kestirim": cal.gain8,
                       "k_i": cal.k_i, "k_v": cal.k_v, "faz_a": cal.phase[0], "faz_b": cal.phase[1],
                       "faz_c": cal.phase[2], "e1_gercek": p["e_true"][0], "e1_kestirim": e_fit[0],
                       "e_hata_maks_h1_15": float(np.max(np.abs(np.array(e_fit) - p["e_true"])))})
        if k == 0:
            keep_example = (p["e_true"], e_fit, info)
        # Kettle hedefi: başka bir gerilim dalgasıyla, başka bir dirençte
        v_other = V[np.where(df.dataset.values == "WHITED")[0][3]]
        for name, c in [("kalibrasyonsuz", nom), ("kalibrasyonlu", cal)]:
            vc, ic, _ = measure(b, c, v_other, v_other / 45.0)
            boards[-1][f"kettle_faz_{name}"] = ft.resistive_residual(vc, ic)["artik_faz"]
        # Test periyotları
        idx = rng.choice(len(df), N_TEST, replace=False)
        for j in idx:
            vt, it = V[j], I[j]
            tf = ft.feature_vector(vt, it)
            for name, c in [("kalibrasyonsuz", nom), ("kalibrasyonlu", cal)]:
                vm, im, g = measure(b, c, vt, it)
                rows.append({"kart": k, "kayit": j, "label": df.label.iat[j], "durum": name,
                             "x8": float(np.mean(g == 8)),
                             **errors(tf, ft.feature_vector(vm, im), vt, it, vm, im)})
    bd = pd.DataFrame(boards)
    er = pd.DataFrame(rows)
    bd.to_csv(OUT / "11_kartlar.csv", index=False)
    er.to_csv(OUT / "11_hatalar.csv", index=False)

    cols = ["irms_%", "p_%", "pf", "faz1_der", "thd", "h3_faz_cos", "h7_faz_cos"]
    summ = er.groupby("durum")[cols].agg(lambda x: np.percentile(np.abs(x), 95)).T
    summ.columns = [f"{c} (|hata| %95)" for c in summ.columns]
    med = er.groupby("durum")[cols].agg(lambda x: np.median(np.abs(x))).T
    med.columns = [f"{c} (|hata| medyan)" for c in med.columns]
    summary = pd.concat([med, summ], axis=1)
    summary.to_csv(OUT / "11_ozet.csv")
    print(f"\n{N_BOARDS} kart × {N_TEST} periyot. Hatalar (mutlak):")
    print(summary.round(4).to_string())
    print("\nKalibrasyonlu, |P hatası| > %3 olan periyot oranı:",
          round(float((er[er.durum == "kalibrasyonlu"]["p_%"].abs() > 3).mean()), 4),
          "| kalibrasyonsuz:", round(float((er[er.durum == "kalibrasyonsuz"]["p_%"].abs() > 3).mean()), 4))
    print("\nKalibrasyonlu P hatası, sınıf bazında (|hata| %95):")
    print(er[er.durum == "kalibrasyonlu"].groupby("label")["p_%"].agg(lambda x: np.percentile(np.abs(x), 95)).round(2).to_string())
    print("\nKart parametreleri:")
    print(f"  ×8 kazanç kestirim hatası: medyan {np.median(np.abs(bd.gain8_kestirim / (8 * (1 + bd.gain_err)) - 1)) * 100:.3f}%")
    print(f"  Temel faz hatası: gerçek medyan |e1| {bd.e1_gercek.abs().median():.2f}°, "
          f"kestirim hatası medyan {np.median(np.abs(bd.e1_kestirim - bd.e1_gercek)):.3f}°")
    print(f"  h=1..15 faz modelinin en büyük hatası: medyan {bd.e_hata_maks_h1_15.median():.2f}°, "
          f"en kötü {bd.e_hata_maks_h1_15.max():.2f}°")
    print(f"  Kettle eşdeğer fazı (başka gerilim, başka direnç): kalibrasyonsuz medyan |·| "
          f"{bd.kettle_faz_kalibrasyonsuz.abs().median():.2f}°, kalibrasyonlu {bd.kettle_faz_kalibrasyonlu.abs().median():.3f}°, "
          f"en kötü {bd.kettle_faz_kalibrasyonlu.abs().max():.3f}°; hedef ±0.3° içinde: "
          f"{(bd.kettle_faz_kalibrasyonlu.abs() <= 0.3).mean():.2f}")

    # --- Sınıflandırma: temiz veriyle eğitilmiş model, kusurlu kartın ölçtüğüyle test
    sets = {"olceksiz+acilis": list(T.FEATURE_SETS["olceksiz+acilis"])}
    sets["faz öznitelikleri olmadan"] = [c for c in sets["olceksiz+acilis"] if "_faz_" not in c]
    y, g = df.label.values, df.group.values
    cls_rows = []
    feats = {}
    for k in range(N_CLS_BOARDS):
        b, _ = make_board(np.random.default_rng(500 + k), 500 + k)
        nom, cal, _ = calibrate(b, v_ref, np.random.default_rng(900 + k))
        for name, c in [("kalibrasyonsuz", nom), ("kalibrasyonlu", cal)]:
            fv = [ft.feature_vector(*measure(b, c, V[j], I[j])[:2]) for j in range(len(df))]
            q = pd.DataFrame(fv)
            feats[(k, name)] = q
    for set_name, cols_ in sets.items():
        clean = df[cols_].values
        pred = {key: np.empty(len(y), object) for key in feats}
        pc = np.empty(len(y), object)
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(clean, y, g):
            m = RandomForestClassifier(300, class_weight="balanced", random_state=0, n_jobs=2).fit(clean[tr], y[tr])
            pc[te] = m.predict(clean[te])
            for key, q in feats.items():
                X = df[cols_].copy()
                for c in cols_:
                    if c in q:
                        X[c] = q[c].values
                pred[key][te] = m.predict(X.values[te])
        for name in ["kalibrasyonsuz", "kalibrasyonlu"]:
            f = [f1_score(y, pred[(k, name)], average="macro") for k in range(N_CLS_BOARDS)]
            cls_rows.append({"oznitelik": set_name, "durum": name, "makro_f1": np.mean(f),
                             "en_kotu_kart": np.min(f), "temiz": f1_score(y, pc, average="macro")})
    cls = pd.DataFrame(cls_rows)
    cls.to_csv(OUT / "11_siniflandirma.csv", index=False)
    print(f"\nSınıflandırma (temiz veriyle eğitilmiş RF; {N_CLS_BOARDS} kusurlu kart, seed 0):")
    print(cls.round(3).to_string(index=False))

    plot_errors(er, OUT / "11_hatalar.png")
    plot_phase(keep_example, OUT / "11_faz_ornek.png")


def plot_errors(er, path):
    cols = [("p_%", "Gerçek güç hatası [%]"), ("pf", "PF hatası"), ("faz1_der", "Temel faz hatası [°]"),
            ("h7_faz_cos", "7. harmonik faz (cos) hatası")]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.4))
    for ax, (c, t) in zip(axes, cols):
        data = [er[er.durum == d][c].values for d in ["kalibrasyonsuz", "kalibrasyonlu"]]
        ax.boxplot(data, showfliers=False, widths=0.6, whis=(5, 95))
        ax.set_xticks([1, 2], ["kalibrasyonsuz", "kalibrasyonlu"], fontsize=8)
        ax.axhline(0, color="#888", lw=0.8)
        if c == "p_%":
            ax.axhspan(-3, 3, color="#0F6E56", alpha=0.08)
            ax.text(2.45, 2.6, "±%3", fontsize=7, color="#0F6E56", ha="right")
        ax.set_title(t, fontsize=9)
        ax.grid(alpha=0.3, axis="y")
    fig.suptitle(f"{N_BOARDS} sanal kusurlu kart, kart başına {N_TEST} cihaz periyodu (kutu: %25–75, bıyık: %5–95)",
                 fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_phase(ex, path):
    e_true, e_fit, info = ex
    h = np.arange(1, 16)
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.plot(h, e_true, "o-", color="#444", label="gerçek faz hatası (kartın kusuru)")
    ax.plot(h, e_fit, "s--", color="#d1495b", label="model: a/h + b + c·h")
    ax.scatter(info["harmonikler"], info["e_olculen"], s=90, facecolor="none", edgecolor="#0F6E56", lw=1.8,
               label="kettle'da ölçülen (gerilimde olan harmonikler)", zorder=5)
    ax.set_xlabel("harmonik h")
    ax.set_ylabel("akımın gerilime göre faz hatası [°]")
    ax.set_title("Harmonik başına faz kalibrasyonu (örnek kart)", fontsize=9)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
