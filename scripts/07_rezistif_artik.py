"""
07 · D-10: Rezistif artık — kettle ile saç kurutmayı ayırabilir miyiz?

Soru:
  Kettle saf bir direnç: akımı gerilimin ölçeklenmiş kopyası. Saç kurutma makinesinde
  ısıtıcıya ek olarak küçük bir fan motoru var. Akımın "gerilimle açıklanamayan" kısmı
  (artık) bu motorun izini taşıyor mu? Taşıyorsa T-01'deki en zayıf halka (rezistif
  F1 0.69) güçlenir mi?

Yöntem (teori.md D-10):
  1. Her kaydın temsilci periyodundan features.resistive_residual() ile artık öznitelikleri.
  2. Tanı: rezistif kayıtlarda iki modelin artığı (faz düzeltmesiz / faz düzeltmeli) ve
     eşdeğer faz kayması. Veri setlerinin kendi ölçüm faz hatası ne kadar?
  3. Dağılımlar: kettle ile yüksek kademe saç kurutma, veri seti bazında.
  4. İkili problem (rezistif ↔ saç kurutma), cihaz bazlı, 10 seed: öznitelik setleri
     karşılaştırması. 6 sınıfta da T-01 temel çizgisine karşı.
  5. Karar kapısı (eylem-plani 3.5): ikili makro F1 ≥ 0.90 / 0.75–0.90 / < 0.75.

Çalıştırma:
    python scripts/07_rezistif_artik.py        (05_veri_tablosu.py'den sonra)
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import train as T              # noqa: E402

OUT = ROOT / "results"
SEED = 0
PAIR = ["rezistif", "sac_kurutma"]


def residual_table():
    df, V, I = T.load_table(with_cycles=True)
    res = pd.DataFrame([ft.resistive_residual(v, i) for v, i in zip(V, I)])
    d = pd.concat([df, res], axis=1)
    d = T.add_fine_labels(d)
    d[["dataset", "rid", "group", "label", "label_ince"] + ["artik_faz"] + ft.RESIDUAL].to_csv(
        OUT / "07_artik_oznitelikler.csv", index=False)
    return d


def diagnose(d):
    """Rezistif yüklerde faz düzeltmesi ne kadar artık siliyor? Veri setinin faz hatası ne?"""
    r = d[d.label == "rezistif"]
    tab = r.groupby("dataset").agg(
        kayit=("rid", "size"),
        rho_faz_duzeltmesiz=("artik_rho", "median"),
        rho_faz_duzeltmeli=("artik_rho_lin", "median"),
        faz_medyan=("artik_faz", "median"),
        faz_min=("artik_faz", "min"), faz_max=("artik_faz", "max"))
    return tab


def plot_distributions(d, path):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.25, 1]})
    rng = np.random.default_rng(SEED)

    groups = []
    for ds in ["PLAID", "WHITED", "COOLL"]:
        for lab, name, col in [("rezistif", "kettle/ısıtıcı", "#d1495b"),
                               ("sac_kurutma", "saç kurutma (yüksek k.)", "#edae49")]:
            s = d[(d.dataset == ds) & (d.label_ince == lab)]
            if len(s):
                groups.append((f"{ds} {name}", s, col))
    ax = axes[0]
    for k, (name, s, col) in enumerate(groups):
        for x, ls, mk in [("artik_rho", 0.0, "x"), ("artik_rho_lin", 0.0, "o")]:
            pass
        ax.scatter(s.artik_rho_lin.clip(lower=1e-4), k + rng.uniform(-0.18, 0.18, len(s)),
                   s=10, color=col, alpha=0.6)
        ax.plot([s.artik_rho_lin.median()] * 2, [k - 0.3, k + 0.3], color="k", lw=1.5)
    ax.set_yticks(range(len(groups)), [g[0] for g in groups], fontsize=8.5)
    ax.set_xscale("log")
    ax.set_xlabel("ρ_lin = ‖akım − (a·v + b·v₉₀)‖ / ‖akım‖   (log)")
    ax.set_title("Gerilimle açıklanamayan akım payı (faz düzeltmeli artık)", fontsize=10)
    ax.grid(axis="x", alpha=0.3)

    ax = axes[1]
    r = d[d.label == "rezistif"]
    for k, ds in enumerate(["PLAID", "WHITED"]):
        s = r[r.dataset == ds]
        ax.scatter(s.artik_faz, k + rng.uniform(-0.18, 0.18, len(s)), s=10, color="#d1495b", alpha=0.6)
        ax.plot([s.artik_faz.median()] * 2, [k - 0.3, k + 0.3], color="k", lw=1.5)
    ax.axvline(0, color="#888", lw=0.8)
    ax.set_yticks([0, 1], ["PLAID ısıtıcı", "WHITED kettle"])
    ax.set_xlabel("Eşdeğer faz kayması [derece]  (saf dirençte 0 olmalı)")
    ax.set_title("Veri setlerinin ölçüm faz hatası", fontsize=10)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def evaluate_sets(d, sets, classes, label):
    rows = []
    for name, cols in sets.items():
        r = T.evaluate(d, cols, model="RF", split="cihaz", feature_set=name, classes=classes)
        s = T.summarize(r)
        s["problem"] = label
        rows.append(s)
        f1s = "  ".join(f"{c} {s[f'f1_{c}']:.3f}" for c in classes)
        print(f"  {label:7s} {name:28s} makro F1 {s['makro_f1_ort']:.3f} ± {s['makro_f1_std']:.3f}   {f1s}",
              flush=True)
    return pd.DataFrame(rows)


def plot_pair(res, path):
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    x = np.arange(len(res))
    ax.bar(x, res.makro_f1_ort, yerr=res.makro_f1_std, capsize=3, color="#30638e", alpha=0.85)
    for xi, v, e in zip(x, res.makro_f1_ort, res.makro_f1_std):
        ax.text(xi, v + e + 0.012, f"{v:.2f}", ha="center", fontsize=9)
    ax.axhspan(0.90, 1.0, color="#0F6E56", alpha=0.08)
    ax.axhspan(0.75, 0.90, color="#D98C1F", alpha=0.08)
    ax.text(-0.45, 0.975, "≥ 0.90: ayrı sınıf", ha="left", va="center", fontsize=8, color="#0F6E56")
    ax.text(-0.45, 0.885, "0.75–0.90: hiyerarşik çıktı", ha="left", va="top", fontsize=8, color="#D98C1F")
    ax.set_xticks(x, res.oznitelik, rotation=12, fontsize=8.5)
    ax.set_ylim(0.4, 1.02)
    ax.set_ylabel("Makro F1 (10 seed)")
    ax.set_title("Kettle ↔ saç kurutma, cihaz bazlı (karar kapısı bantları: eylem-plani 3.5)", fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    d = residual_table()
    pd.set_option("display.width", 200)

    print("Tanı: rezistif yüklerde artık (medyan) ve eşdeğer faz kayması [derece]:")
    print(diagnose(d).round(4).to_string())

    print("\nArtık özniteliklerinin sınıf medyanları:")
    print(d.groupby("label_ince")[ft.RESIDUAL].median().round(4).to_string())

    plot_distributions(d, OUT / "07_artik_dagilim.png")

    pair = d[d.label.isin(PAIR)].reset_index(drop=True)
    sets_pair = {
        "olceksiz": ft.SCALE_FREE,
        "olceksiz+acilis": ft.SCALE_FREE + ft.TRANSIENT,
        "olceksiz+artik": ft.SCALE_FREE + ft.RESIDUAL,
        "olceksiz+acilis+artik": ft.SCALE_FREE + ft.TRANSIENT + ft.RESIDUAL,
        "yalniz artik": ft.RESIDUAL,
    }
    print(f"\nİkili problem: {len(pair)} kayıt, {pair.group.nunique()} grup")
    res_pair = evaluate_sets(pair, sets_pair, PAIR, "ikili")
    plot_pair(res_pair, OUT / "07_ikili_f1.png")

    sets_6 = {"hepsi (T-01)": T.FEATURE_SETS["hepsi"], "hepsi+artik": T.FEATURE_SETS["hepsi"] + ft.RESIDUAL}
    print("\n6 sınıf:")
    res_6 = evaluate_sets(d, sets_6, [c for c in T.loader.PROJECT_CLASSES_6], "6 sinif")

    pd.concat([res_pair, res_6]).to_csv(OUT / "07_sonuclar.csv", index=False)
    print("\nYazıldı: 07_artik_oznitelikler.csv, 07_sonuclar.csv, 07_artik_dagilim.png, 07_ikili_f1.png")


if __name__ == "__main__":
    main()
