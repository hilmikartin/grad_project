"""
D-16: Model cihazı mı öğreniyor, şebekeyi mi? (gerilim karışıklığı)

Sorun: Eğitim verisinde sınıflar gerilime göre dengesiz dağılmış. Laptopların neredeyse
hepsi ABD'den (120 V), kettle'ların çoğu Avrupa'dan (230 V), saç kurutmaların çoğu ABD'den.
Model "120 V'ta ölçülmüş → laptop ya da saç kurutma olabilir" gibi bir kestirme
öğrenmiş olabilir. Gerçek prizde her şey 230 V olacağı için bu kestirme işe yaramaz.

Deneyler:
  A. Karışıklık tablosu: sınıf × gerilim bandı (kayıt ve cihaz sayısı).
  B. Sızıntı testi: öznitelikler kaydın hangi şebekede alındığını ele veriyor mu?
     (Gerilim bandını tahmin eden model, cihaz bazlı.)
  C. Sınıflandırma, üç öznitelik setiyle, 10 seed, cihaz bazlı:
       hepsi            T-01 temel çizgisi (irms, p, q1 gerilime bağlı)
       olceksiz+acilis  mutlak öznitelikler hiç yok
       hepsi_g          irms, p, q1 yerine gerilimden bağımsız: g = P/V², b = Q1/V², y = I/V
       guc              irms çıkarıldı, p ve q1 kaldı (cihazlar kendi şebekesine göre tasarlandığı
                        için ülkeler arasında benzer olan büyüklük güç; akım 120 V'ta ~2 kat)
       yalniz_p         mutlaklardan yalnızca p
     Ölçüt: hem bütün kayıtlarda hem YALNIZCA 230 V kayıtlarda (gerçek prizdeki durum).
     Karşılaştırma eşleştirilmiş: her seed'de bütün setler aynı bölmelerle sınanıyor; fark
     seed başına alınıp ortalaması ve std'si veriliyor.

Çalıştırma:  python scripts/16_gerilim.py         (~8 dk)
             python scripts/16_gerilim.py sekil   (yalnızca şekli sonuç dosyalarından yeniden çizer)
Çıktılar:    results/16_karisiklik.csv, 16_sizinti.csv, 16_siniflandirma.csv, 16_seed.csv,
             16_gerilim.png, 16_log.txt
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import features as ft, train as T  # noqa: E402

RES = ROOT / "results"
V_SPLIT = 170.0               # bu gerilimin altı "~120 V" bandı
V_MISSING = 230.0             # gerilimi kaydedilmemiş kayıt (COOLL/Fan_2 rid 141) için varsayılan
VOLT_FREE = ["g", "b", "y"]
SETS = {
    "hepsi": ft.SCALE_FREE + ft.ABSOLUTE + ft.TRANSIENT,
    "olceksiz+acilis": ft.SCALE_FREE + ft.TRANSIENT,
    "hepsi_g": ft.SCALE_FREE + VOLT_FREE + ft.TRANSIENT,
    "guc": ft.SCALE_FREE + ["p", "q1"] + ft.TRANSIENT,
    "yalniz_p": ft.SCALE_FREE + ["p"] + ft.TRANSIENT,
}
LEAK_SETS = {
    "olceksiz": ft.SCALE_FREE,
    "acilis": ft.TRANSIENT,
    "mutlak (irms, p, q1)": ft.ABSOLUTE,
    "gerilimden bağımsız (g, b, y)": VOLT_FREE,
    "hepsi": SETS["hepsi"],
    "hepsi_g": SETS["hepsi_g"],
    "guc (p, q1)": ["p", "q1"],
}
LOG: list[str] = []


def log(s=""):
    print(s)
    LOG.append(str(s))


def load():
    df, V, _ = T.load_table(with_cycles=True)
    v = np.sqrt((V ** 2).mean(1))
    missing = v < 50
    v = np.where(missing, V_MISSING, v)
    df = df.assign(vrms=v, bant=np.where(v < V_SPLIT, "~120 V", "~230 V"))
    df["g"] = df.p / v ** 2              # iletkenlik [S]: direnç için gerilimden bağımsız
    df["b"] = df.q1 / v ** 2             # temel bileşen süseptansı [S]
    df["y"] = df.irms / v                # admitans büyüklüğü [S]
    return df, int(missing.sum())


# ---------------------------------------------------------------------------
def exp_a(df):
    rec = pd.crosstab(df.label, df.bant)
    dev = df.groupby(["label", "bant"]).group.nunique().unstack(fill_value=0)
    out = pd.concat({"kayit": rec, "cihaz": dev}, axis=1)
    out.to_csv(RES / "16_karisiklik.csv")
    log("A. Sınıf × gerilim bandı (kayıt ve cihaz sayısı)")
    log(out.to_string())
    return out


def exp_b(df, seeds=range(3), min_dev=5):
    """
    Aynı türden cihazlar arasında: öznitelikler kaydın hangi şebekede alındığını ele veriyor mu?
    Sınıf içinde yapılıyor (ilk sürümde bütün sınıflar birlikteydi; laptopların hepsi 120 V
    olduğundan model "laptop → 120 V" diyerek şebekeyi bilebiliyordu, yani test sınıfı ölçüyordu).
    Her iki bantta da en az min_dev cihazı olan sınıflar; cihaz bazlı 5 kat; dengeli doğruluk.
    """
    from sklearn.metrics import balanced_accuracy_score
    usable = [c for c, g in df.groupby("label")
              if (g.groupby("bant").group.nunique().reindex(["~120 V", "~230 V"]).fillna(0) >= min_dev).all()]
    rows = []
    for name, cols in LEAK_SETS.items():
        accs = []
        for cls in usable:
            d = df[df.label == cls]
            X, y, groups = d[cols].to_numpy(float), (d.bant == "~230 V").to_numpy().astype(int), d.group.to_numpy()
            for seed in seeds:
                pred = np.empty_like(y)
                for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(X, y, groups):
                    m = RandomForestClassifier(300, random_state=seed, n_jobs=-1).fit(X[tr], y[tr])
                    pred[te] = m.predict(X[te])
                accs.append({"sinif": cls, "seed": seed, "acc": balanced_accuracy_score(y, pred)})
        a = pd.DataFrame(accs)
        per = a.groupby("sinif").acc.mean()
        rows.append({"oznitelik": name, "bant_dogrulugu_ort": per.mean(),
                     **{f"{c}": per[c] for c in usable}})
    out = pd.DataFrame(rows)
    out.to_csv(RES / "16_sizinti.csv", index=False)
    log(f"\nB. Sızıntı testi (sınıf içinde, dengeli doğruluk, şans = 0.50; sınıflar: {', '.join(usable)})")
    log(out.round(2).to_string(index=False))
    return out


def exp_c(df):
    is230 = (df.bant == "~230 V").to_numpy()
    rows, seed_rows = [], []
    cms = {}
    for name, cols in SETS.items():
        t0 = time.time()
        r = T.evaluate(df, cols, "RF", "cihaz", feature_set=name, keep_predictions=True)
        cls = r.classes
        y = np.array([cls.index(c) for c in df.label])
        ki, si = cls.index("rezistif"), cls.index("sac_kurutma")
        cm230 = np.zeros((len(cls), len(cls)), int)
        for seed, pred in zip(r.per_seed.seed, r.predictions):
            f_all = f1_score(y, pred, average=None, labels=range(len(cls)))
            f_230 = f1_score(y[is230], pred[is230], average=None, labels=range(len(cls)))
            cm230 += confusion_matrix(y[is230], pred[is230], labels=range(len(cls)))
            seed_rows.append({"set": name, "seed": seed,
                              "makro_f1": f_all.mean(), "makro_f1_230": f_230.mean(),
                              "f1_kettle_230": f_230[ki], "f1_sac_230": f_230[si],
                              "f1_kettle": f_all[ki], "f1_sac": f_all[si]})
        s = pd.DataFrame([x for x in seed_rows if x["set"] == name])
        row = {"set": name}
        for c in ["makro_f1", "makro_f1_230", "f1_kettle", "f1_sac", "f1_kettle_230", "f1_sac_230"]:
            row[c] = s[c].mean()
            row[c + "_std"] = s[c].std()
        n = len(r.predictions)
        row["230V_kettle→sac_kayit_basina"] = cm230[ki, si] / n
        row["230V_sac→kettle_kayit_basina"] = cm230[si, ki] / n
        rows.append(row)
        cms[name] = (cls, cm230 / n)
        log(f"   {name}: {time.time() - t0:.0f} s")
    out = pd.DataFrame(rows)
    out.to_csv(RES / "16_siniflandirma.csv", index=False)
    pd.DataFrame(seed_rows).to_csv(RES / "16_seed.csv", index=False)
    log("\nC. Sınıflandırma (RF, cihaz bazlı, 10 seed; ort ± std)")
    show = pd.DataFrame({
        "set": out.set,
        "makro F1 (hepsi)": [f"{a:.3f} ± {b:.3f}" for a, b in zip(out.makro_f1, out.makro_f1_std)],
        "makro F1 (230 V)": [f"{a:.3f} ± {b:.3f}" for a, b in zip(out.makro_f1_230, out.makro_f1_230_std)],
        "kettle F1 (230 V)": [f"{a:.3f} ± {b:.3f}" for a, b in zip(out.f1_kettle_230, out.f1_kettle_230_std)],
        "saç F1 (230 V)": [f"{a:.3f} ± {b:.3f}" for a, b in zip(out.f1_sac_230, out.f1_sac_230_std)],
        "230V k→s": out["230V_kettle→sac_kayit_basina"].round(1),
        "230V s→k": out["230V_sac→kettle_kayit_basina"].round(1),
    })
    log(show.to_string(index=False))
    log("   (k→s: 230 V'taki kettle kayıtlarından seed başına kaçı saç kurutma sanıldı; s→k tersi)")
    sd = pd.DataFrame(seed_rows)
    base = sd[sd.set == "hepsi"].set_index("seed")
    drows = []
    for name in SETS:
        if name == "hepsi":
            continue
        d = sd[sd.set == name].set_index("seed")[base.columns.drop("set")] - base[base.columns.drop("set")]
        drows.append({"set": name, **{f"{c}": f"{d[c].mean():+.3f} ± {d[c].std():.3f}"
                                     for c in ["makro_f1", "makro_f1_230", "f1_kettle_230", "f1_sac_230"]},
                      "kettle_230_iyilesen_seed": f"{int((d.f1_kettle_230 > 0).sum())}/{len(d)}"})
    dd = pd.DataFrame(drows)
    dd.to_csv(RES / "16_fark.csv", index=False)
    log("\n   Eşleştirilmiş fark (set − hepsi, aynı seed ve aynı bölmeler; ort ± seed std):")
    log(dd.to_string(index=False))
    return out, cms


def plot(out, leak):
    CO, OR, GR = "#1240e0", "#e8410a", "#9aa3b8"
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw={"width_ratios": [1.5, 1]})
    ax = axes[0]
    metrics = [("makro_f1", "makro F1\nbütün kayıtlar"), ("makro_f1_230", "makro F1\nyalnız 230 V"),
               ("f1_kettle_230", "kettle F1\nyalnız 230 V"), ("f1_sac_230", "saç kurutma F1\nyalnız 230 V")]
    cols = {"hepsi": GR, "olceksiz+acilis": OR, "hepsi_g": "#7a8ff0", "guc": CO, "yalniz_p": "#0a2a99"}
    w = 0.16
    for j, (_, r) in enumerate(out.iterrows()):
        xs = np.arange(len(metrics)) + (j - (len(out) - 1) / 2) * w
        vals = [r[m] for m, _ in metrics]
        errs = [r[m + "_std"] for m, _ in metrics]
        ax.bar(xs, vals, w, yerr=errs, color=cols[r.set], label=r.set, capsize=2)
        for x, v, e in zip(xs, vals, errs):
            ax.text(x, v + e + 0.012, f"{v:.2f}", ha="center", fontsize=6)
    ax.set_xticks(range(len(metrics)), [l for _, l in metrics], fontsize=8)
    ax.set_ylim(0, 1.08)
    ax.legend(fontsize=8, loc="lower left")
    ax.set_title("Sınıflandırma: hangi öznitelik seti gerçek prize (230 V) daha iyi genelleniyor?", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax = axes[1]
    ax.barh(leak.oznitelik[::-1], leak.bant_dogrulugu_ort[::-1], color=CO)
    ax.axvline(0.5, color=GR, ls="--", lw=1)
    for yy, v in enumerate(leak.bant_dogrulugu_ort[::-1]):
        ax.text(v, yy, f" {v:.2f}", va="center", fontsize=8)
    ax.set_xlim(0, 1.1)
    ax.set_xlabel("şebekeyi (120 / 230 V) bilme, aynı tür cihazlarda\n(dengeli doğruluk; kesikli çizgi = şans)")
    ax.set_title("Sızıntı: öznitelikler kaydın şebekesini ele veriyor mu?", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(RES / "16_gerilim.png", dpi=130)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "sekil":
        plot(pd.read_csv(RES / "16_siniflandirma.csv"), pd.read_csv(RES / "16_sizinti.csv"))
        return
    df, n_missing = load()
    log(f"Tablo: {len(df)} kayıt, {df.group.nunique()} cihaz. Gerilimi kaydedilmemiş kayıt: {n_missing} "
        f"(230 V sayıldı).")
    log(df.groupby("dataset").vrms.median().round(0).to_string())
    log()
    exp_a(df)
    leak = exp_b(df)
    out, _ = exp_c(df)
    plot(out, leak)
    (RES / "16_log.txt").write_text("\n".join(LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
