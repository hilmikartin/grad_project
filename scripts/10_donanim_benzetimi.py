"""
D-13 · Kendi kartımızın benzetimi: 12 bit ADC, ×1/×8 kanal, ölçülebilir en küçük akım

Sorular:
  A) Bir cihaz ne kadar küçük akım çekerse öznitelikleri (THD, PF, harmonikler) ve
     sınıflandırma bozulmaya başlar? (Risk R1: telefon şarjı ~20 mA, LED ~40 mA)
  B) Açık veri setlerini kartımızdan geçirip (RC → 12.8 kHz → 12 bit, ×1/×8) eğitip
     test edince T-01'deki başarı korunuyor mu?

Bölüm A, 05'in temsilci periyotlarını kullanır (hızlı). Bölüm B ham kayıtları yeniden
işler (~10 dk, sonuç results/10_oznitelikler_kart.csv'de önbelleklenir).

Çalıştırma:  python scripts/10_donanim_benzetimi.py [--yeniden]
Çıktılar: 10_seviye.csv, 10_seviye.png, 10_gurultu.csv, 10_kart_ozet.csv, 10_kanal.csv,
          10_oznitelikler_kart.csv (önbellek), 10_log.txt
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import features as ft        # noqa: E402
from src import preprocess as pp      # noqa: E402
from src import train as T            # noqa: E402
from src.hardware import Board        # noqa: E402

OUT = ROOT / "results"
KART = OUT / "10_oznitelikler_kart.csv"
LEVELS_MA = [5, 10, 20, 50, 100, 200, 500, 2000, 8000]
N_CYC = 10
KEY = ["thd", "pf", "h3_oran", "h5_oran", "crest", "cos_phi1"]


# ---------------------------------------------------------------------------
# Bölüm A: akım seviyesi taraması
# ---------------------------------------------------------------------------
def quantized_features(V, I, level_a, board):
    """Her temsilci periyodu level_a rms'e ölçekle, 10 periyot tekrarla, karttan geçir, ortala."""
    n = V.shape[1]
    rows, gains = [], []
    for v, i in zip(V, I):
        v = v * 325.0 / np.max(np.abs(v))                  # bizim şebeke: 230 V rms
        i = i * level_a / np.sqrt(np.mean(i ** 2))
        im, g = board.measure_current(np.tile(i, N_CYC), n)
        vm = board.measure_voltage(np.tile(v, N_CYC))
        rows.append(ft.feature_vector(vm.reshape(N_CYC, n).mean(0), im.reshape(N_CYC, n).mean(0)))
        gains.append(np.mean(g == 8))
    return pd.DataFrame(rows), np.array(gains)


def part_a(df, V, I, cols, extra_noise=0.0, seeds=(0, 1, 2)):
    """Seviye başına öznitelik hatası ve sınıflandırma (temiz verıyle eğit, karttan geçmişle test et)."""
    y = df.label.values
    g = df.group.values
    clean = df[cols].values
    feats = {}
    rows = []
    for lv in LEVELS_MA:
        board = Board(extra_noise_lsb=extra_noise, seed=lv)
        q, gains = quantized_features(V, I, lv / 1000, board)
        qX = df[cols].copy()
        for c in cols:
            if c in q:
                qX[c] = q[c].values                         # açılış öznitelikleri temiz kalıyor
        feats[lv] = qX.values
        err = {f"hata_{k}": float(np.median(np.abs(q[k].values - df[k].values))) for k in KEY}
        per_cls = {f"hata_thd_{c}": float(np.median(np.abs(q.thd.values - df.thd.values)[y == c]))
                   for c in ["laptop", "rezistif", "vantilator"]}
        rows.append({"seviye_mA": lv, "x8_orani": gains.mean(), **err, **per_cls})
    res = pd.DataFrame(rows)

    # sınıflandırma: aynı katlarda temiz ↔ karttan geçmiş test
    acc = {lv: [] for lv in LEVELS_MA}
    f1 = {lv: [] for lv in LEVELS_MA}
    f1_clean = []
    for s in seeds:
        pred = {lv: np.empty(len(y), object) for lv in LEVELS_MA}
        pc = np.empty(len(y), object)
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=s).split(clean, y, g):
            m = RandomForestClassifier(300, class_weight="balanced", random_state=s, n_jobs=2).fit(clean[tr], y[tr])
            pc[te] = m.predict(clean[te])
            for lv in LEVELS_MA:
                pred[lv][te] = m.predict(feats[lv][te])
        f1_clean.append(f1_score(y, pc, average="macro"))
        for lv in LEVELS_MA:
            f1[lv].append(f1_score(y, pred[lv], average="macro"))
            acc[lv].append(np.mean(pred[lv] == pc))
    res["makro_f1"] = [np.mean(f1[lv]) for lv in LEVELS_MA]
    res["makro_f1_std"] = [np.std(f1[lv]) for lv in LEVELS_MA]
    res["temizle_ayni_tahmin"] = [np.mean(acc[lv]) for lv in LEVELS_MA]
    res["makro_f1_temiz"] = np.mean(f1_clean)
    return res


def plot_levels(res, noise_res, path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    ax = axes[0]
    for k, col in [("hata_thd", "#d1495b"), ("hata_pf", "#30638e"), ("hata_h3_oran", "#0F6E56"),
                   ("hata_crest", "#D98C1F")]:
        ax.plot(res.seviye_mA, res[k], marker="o", color=col, label=k.replace("hata_", ""))
    ax.axhline(0.01, color="#888", ls=":", lw=0.8)
    ax.text(5, 0.011, "0.01", fontsize=7, color="#666")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Cihazın akımı [mA rms]")
    ax.set_ylabel("Öznitelik hatası (medyan, mutlak)")
    ax.set_title("Kartın kuantalama + gürültüsü öznitelikleri ne kadar bozuyor?", fontsize=9)
    ax.legend(fontsize=8, loc="lower left")
    ax.grid(alpha=0.3, which="both")
    for x, lab in [(20, "telefon\nşarjı"), (40, "LED"), (300, "laptop")]:
        ax.axvline(x, color="#bbb", lw=0.8)
        ax.text(x, 0.97, lab, fontsize=7, ha="center", va="top", color="#666",
                transform=ax.get_xaxis_transform())
    ax = axes[1]
    ax.plot(res.seviye_mA, res.makro_f1, marker="o", color="#1F618D", label="varsayılan gürültü (0.59 LSB)")
    for en, r in noise_res.items():
        ax.plot(r.seviye_mA, r.makro_f1, marker="s", ms=4, lw=1, label=f"+ {en:g} LSB ek gürültü")
    ax.axhline(res.makro_f1_temiz.iat[0], color="k", ls="--", lw=0.8)
    ax.text(5, res.makro_f1_temiz.iat[0] + 0.005, "temiz veri", fontsize=7)
    ax.set_xscale("log")
    ax.set_xlabel("Cihazın akımı [mA rms]")
    ax.set_ylabel("Makro F1 (temiz veriyle eğitilmiş model)")
    ax.set_title("Bütün cihazlar bu akımı çekseydi sınıflandırma", fontsize=9)
    ax.legend(fontsize=7, loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Bölüm B: ham kayıtlar karttan geçerek
# ---------------------------------------------------------------------------
def _load_05():
    spec = importlib.util.spec_from_file_location("veri_tablosu", ROOT / "scripts" / "05_veri_tablosu.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["veri_tablosu"] = mod
    spec.loader.exec_module(mod)
    return mod


def process_board(job):
    dataset, label, r = job
    board = Board(seed=int(abs(hash((dataset, r.rid))) % 2 ** 31))
    base = {"dataset": dataset, "label": label, "group": f"{dataset}/{r.location}", "rid": r.rid, "f_grid": r.f_grid}
    try:
        v, i, fs, gains = board.record(r.v, r.i, r.fs, r.f_grid)
        p = pp.process_record(v, i, fs, r.f_grid, apply_hw_filter=False)
    except ValueError as e:
        return {**base, "hata": str(e)}
    return {**base, "x8_orani": float(np.mean(gains == 8)), "kanal_degisimi": int(np.sum(np.diff(gains) != 0)),
            **ft.feature_vector(p.v_cycle, p.i_cycle), **ft.transient_features(p.I, p.steady, p.f_est)}


def part_b(rebuild=False):
    if KART.exists() and not rebuild:
        return pd.read_csv(KART)
    mod = _load_05()
    rows = []
    with Pool(2) as pool:
        for k, row in enumerate(pool.imap(process_board, mod.jobs(), chunksize=2)):
            rows.append(row)
            if (k + 1) % 200 == 0:
                print(f"  {k + 1} kayıt", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(KART, index=False)
    return df


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yeniden", action="store_true")
    args = ap.parse_args()
    pd.set_option("display.width", 220)

    b = Board()
    print("Kart: 1 LSB = %.3f mV; ×1: %.2f mA/LSB, tepe %.1f A; ×8: %.2f mA/LSB, tepe %.2f A"
          % (b.lsb * 1e3, b.amps_per_lsb[1] * 1e3, b.full_scale_peak(1), b.amps_per_lsb[8] * 1e3,
             b.full_scale_peak(8)))
    # sıfır yükte gürültü tabanı
    z, _ = b.measure_current(np.zeros(256 * 50), 256)
    print(f"Sıfır yükte akım gürültüsü (×8): {np.std(z) * 1e3:.2f} mA rms/örnek; "
          f"10 periyot ortalamasından sonra {np.std(z.reshape(50, 256)[:10].mean(0)) * 1e3:.2f} mA rms")

    # --- A
    df, V, I = T.load_table(with_cycles=True)
    ok = ~np.isnan(V).any(1)
    df, V, I = df[ok].reset_index(drop=True), V[ok], I[ok]
    cols = list(T.FEATURE_SETS["olceksiz+acilis"])
    print("\nBölüm A: seviye taraması (öznitelik seti: ölçeksiz + açılış, açılış temiz)")
    res = part_a(df, V, I, cols)
    noise_res = {}
    for en in [2.0, 5.0]:
        noise_res[en] = part_a(df, V, I, cols, extra_noise=en, seeds=(0,))
    res.to_csv(OUT / "10_seviye.csv", index=False)
    pd.concat([r.assign(ek_gurultu_lsb=en) for en, r in noise_res.items()]).to_csv(OUT / "10_gurultu.csv", index=False)
    print(res.round(4).to_string(index=False))
    for en, r in noise_res.items():
        print(f"\n+{en} LSB ek gürültü: makro F1", dict(zip(r.seviye_mA, r.makro_f1.round(3))))
    plot_levels(res, noise_res, OUT / "10_seviye.png")

    # --- B
    print("\nBölüm B: ham kayıtlar karttan geçerek")
    kart = part_b(args.yeniden)
    if "hata" in kart:
        print("hatalı:", kart.hata.notna().sum())
        kart = kart[kart.hata.isna()].reset_index(drop=True)
    temiz = T.load_table()
    key = ["dataset", "rid", "label"]
    m = temiz.merge(kart[key], on=key)
    kart = kart.merge(m[key], on=key).reset_index(drop=True)
    temiz = m.reset_index(drop=True)
    print(f"Ortak kayıt: {len(kart)}")
    ch = kart.groupby("label").agg(x8_orani=("x8_orani", "mean"), kanal_degisimi=("kanal_degisimi", "mean"))
    ch.to_csv(OUT / "10_kanal.csv")
    print("\nKanal kullanımı (×8'de geçen periyot oranı, kayıt başına kanal değişimi):")
    print(ch.round(3).to_string())
    rows = []
    for name, d in [("temiz (T-01 tablosu)", temiz), ("kart benzetimi", kart)]:
        for fs_name in ["olceksiz", "hepsi"]:
            r = T.evaluate(d, T.FEATURE_SETS[fs_name], model="RF", seeds=range(5), feature_set=fs_name)
            sm = T.summarize(r)
            rows.append({"veri": name, "oznitelik": fs_name, "makro_f1": sm["makro_f1_ort"],
                         "std": sm["makro_f1_std"], **{f"f1_{c}": sm.get(f"f1_{c}", np.nan)
                                                       for c in sorted(d.label.unique())}})
    # çapraz: temizle eğit, kartla test (aynı katlar)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "10_kart_ozet.csv", index=False)
    print("\nMakro F1 (cihaz bazlı, 5 seed):")
    print(out.round(3).to_string(index=False))
    d_thd = (kart.thd - temiz.thd).abs()
    print(f"\nTHD farkı kart ↔ temiz (medyan, sınıf): {d_thd.groupby(kart.label).median().round(4).to_dict()}")
    print(f"PF farkı (medyan): {(kart.pf - temiz.pf).abs().groupby(kart.label).median().round(4).to_dict()}")


if __name__ == "__main__":
    main()
