"""
D-17: PLAID'siz eğitim 230 V'ta daha mı iyi?

Soru: PLAID ABD'den (120 V, 60 Hz). Gerçek prizimiz 230 V / 50 Hz. Yalnızca WHITED + COOLL ile
(230 V) eğitmek daha doğru olmaz mı?

Deney: Test her zaman yalnızca 230 V kayıtlar (cihaz bazlı 5 kat, 10 seed). Aynı test bölmelerinde üç
farklı eğitim seti:
  A  hepsi       230 V eğitim katları + bütün 120 V kayıtlar (şu anki model)
  B  plaidsiz    yalnızca 230 V eğitim katları (WHITED + COOLL)
  C  yalniz_120  yalnızca 120 V kayıtlar (PLAID); 230 V hiç görülmüyor
Öznitelikler: hepsi (T-01). Model: RF.

Çalıştırma:  python scripts/18_plaidsiz.py         (~4 dk)
             python scripts/18_plaidsiz.py sekil   (yalnızca şekli sonuç dosyasından yeniden çizer)
Çıktılar:    results/18_plaidsiz.csv (seed × set × sınıf), 18_plaidsiz_ozet.csv, 18_plaidsiz.png, 18_log.txt
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from src import features as ft, train as T  # noqa: E402

G16 = importlib.import_module("16_gerilim")
RES = ROOT / "results"
COLS = ft.SCALE_FREE + ft.ABSOLUTE + ft.TRANSIENT
SEEDS = range(10)
LOG: list[str] = []


def log(s=""):
    print(s)
    LOG.append(str(s))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "sekil":
        plot(pd.read_csv(RES / "18_plaidsiz.csv"))
        return
    df, _ = G16.load()
    classes = sorted(df.label.unique())
    y_all = np.array([classes.index(c) for c in df.label])
    X_all = df[COLS].to_numpy(float)
    is230 = (df.bant == "~230 V").to_numpy()
    log("120 V bandındaki kayıtların veri seti: " + df[~is230].dataset.value_counts().to_dict().__repr__())
    log("230 V bandındaki kayıtların veri seti: " + df[is230].dataset.value_counts().to_dict().__repr__())
    idx230, idx120 = np.where(is230)[0], np.where(~is230)[0]
    g230 = df.group.to_numpy()[idx230]
    rows = []
    for seed in SEEDS:
        preds = {k: np.empty(len(idx230), int) for k in ("hepsi", "plaidsiz", "yalniz_120")}
        for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(idx230, y_all[idx230], g230):
            te_i = idx230[te]
            sets = {"hepsi": np.r_[idx230[tr], idx120], "plaidsiz": idx230[tr], "yalniz_120": idx120}
            for name, tr_i in sets.items():
                preds[name][te] = T.fit_predict("RF", seed, X_all[tr_i], y_all[tr_i], X_all[te_i])
        yt = y_all[idx230]
        for name, p in preds.items():
            f = f1_score(yt, p, average=None, labels=range(len(classes)), zero_division=0)
            rows.append({"seed": seed, "set": name, **dict(zip(classes, f)),
                         "makro_f1": f.mean(), "makro_f1_laptopsuz": np.delete(f, classes.index("laptop")).mean()})
        print(f"  seed {seed} bitti")
    r = pd.DataFrame(rows)
    r.to_csv(RES / "18_plaidsiz.csv", index=False)
    cols = ["makro_f1", "makro_f1_laptopsuz"] + classes
    mean, std = r.groupby("set")[cols].mean(), r.groupby("set")[cols].std()
    ozet = mean.round(3).astype(str) + " ± " + std.round(3).astype(str)
    ozet = ozet.loc[["hepsi", "plaidsiz", "yalniz_120"]]
    ozet.to_csv(RES / "18_plaidsiz_ozet.csv")
    pd.set_option("display.width", 250)
    log("\nTest: yalnız 230 V kayıtlar, cihaz bazlı 5 kat × 10 seed (F1, ort ± std)")
    log(ozet.T.to_string())
    base = r[r.set == "hepsi"].set_index("seed")[cols]
    for name in ("plaidsiz", "yalniz_120"):
        d = r[r.set == name].set_index("seed")[cols] - base
        log(f"\nEşleştirilmiş fark ({name} − hepsi; aynı seed, aynı test bölmeleri):")
        log((d.mean().round(3).astype(str) + " ± " + d.std().round(3).astype(str)
             + "  (" + (d > 0).sum().astype(str) + "/10 seed'de daha iyi)").to_string())
    (RES / "18_log.txt").write_text("\n".join(LOG), encoding="utf-8")
    plot(r)


NICE = {"akkor_ampul": "akkor ampul", "laptop": "laptop", "rezistif": "kettle (rezistif)",
        "sac_kurutma": "saç kurutma", "supurge": "süpürge", "vantilator": "vantilatör"}


def plot(r: pd.DataFrame):
    classes = [c for c in NICE if c in r.columns]
    cols = ["makro_f1", "makro_f1_laptopsuz"] + classes
    mean, std = r.groupby("set")[cols].mean(), r.groupby("set")[cols].std()
    fig, ax = plt.subplots(figsize=(11, 4.2))
    show = cols
    labels = ["makro F1", "makro F1\n(laptop hariç)"] + [NICE[c] for c in classes]
    colors = {"hepsi": "#1240e0", "plaidsiz": "#e8410a", "yalniz_120": "#9aa3b8"}
    names = {"hepsi": "A: hepsiyle eğit (şu anki)", "plaidsiz": "B: PLAID'siz (yalnız 230 V)",
             "yalniz_120": "C: yalnız PLAID (120 V)"}
    w = 0.27
    for j, name in enumerate(["hepsi", "plaidsiz", "yalniz_120"]):
        xs = np.arange(len(show)) + (j - 1) * w
        ax.bar(xs, mean.loc[name, show], w, yerr=std.loc[name, show], color=colors[name], label=names[name], capsize=2)
    ax.set_xticks(range(len(show)), labels, fontsize=8)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("F1 (yalnız 230 V test kayıtları)")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    ax.set_title("PLAID'li ve PLAID'siz eğitim: 230 V'ta hangisi daha iyi? (cihaz bazlı, 10 seed)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RES / "18_plaidsiz.png", dpi=130)


if __name__ == "__main__":
    main()
