"""
train.py · Sınıflandırıcıyı ölçen araç (todo.md Bölüm 0, iş A)

Bütün deneylerin (D-10 rezistif artık, kuantalama, V-I, "tanımadım") sonucu bu
modüldeki evaluate() ile ölçülecek. Üç kural:

1. Cihaz bazlı bölme. Aynı cihazın (PLAID'de aynı evin) kayıtları hiçbir zaman
   hem eğitimde hem testte bulunmaz. StratifiedGroupKFold: gruplar bölünmez,
   sınıf oranları katlarda mümkün olduğunca korunur. (teori.md 10.3, D-09'daki
   %99.9 ↔ %59 farkı)
2. Birden fazla seed. Tek bir F1 değeri, bir kez ölçülmüş bir masa boyu gibi.
   Seed iki şeyi değiştirir: hangi cihazların teste düştüğünü (kat ataması) ve
   modelin kendi rastgeleliğini (RF'de ağaçların veri ve öznitelik seçimi).
   10 seed ile ortalama ± standart sapma raporlanır.
3. Makro F1. Her sınıfın F1'inin düz ortalaması: kayıt sayısı az olan bir sınıfın
   (35 kayıtlı ısıtıcı) başarısızlığı, kalabalık sınıfların başarısı arkasına
   gizlenemez. Sınıf dengesizliğine karşı modellerde dengeli ağırlık kullanılır.

Kullanım (modül olarak):
    from src.train import evaluate, summarize
    res = evaluate(df, cols, model="RF", split="cihaz")
    print(summarize(res))

Komut satırından (6 sınıflı temel çizgi, results/06_*):
    python -m src.train
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.utils.class_weight import compute_sample_weight

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402

N_SEEDS = 10
N_SPLITS = 5

FEATURE_SETS = {
    "olceksiz": ft.SCALE_FREE,
    "olceksiz+mutlak": ft.SCALE_FREE + ft.ABSOLUTE,
    "olceksiz+acilis": ft.SCALE_FREE + ft.TRANSIENT,
    "hepsi": ft.SCALE_FREE + ft.ABSOLUTE + ft.TRANSIENT,
}


# ---------------------------------------------------------------------------
# Tabloyu ve temsilci periyotları okumak (05_veri_tablosu.py yazar)
# ---------------------------------------------------------------------------
TABLE = ROOT / "results" / "05_oznitelikler_6sinif.csv"
CYCLES = ROOT / "results" / "05_periyotlar.npz"


def load_table(with_cycles: bool = False):
    """
    6 sınıflı tabloyu okur, işlenemeyen satırları (hata) atar.
    with_cycles=True: (df, V, I) döndürür; V ve I (satır sayısı × 256), df ile aynı
    sırada. npz'nin tabloyla birebir eşleştiği (veri seti + rid) kontrol edilir.
    """
    df = pd.read_csv(TABLE)
    keep = df["hata"].isna().to_numpy() if "hata" in df else np.ones(len(df), bool)
    if not with_cycles:
        return df[keep].reset_index(drop=True)
    z = np.load(CYCLES, allow_pickle=True)
    if not (np.array_equal(z["dataset"], df.dataset.to_numpy())
            and np.array_equal(z["rid"], df.rid.to_numpy())):
        raise ValueError("05_periyotlar.npz tabloyla eşleşmiyor; 05'i --yeniden ile çalıştır.")
    return df[keep].reset_index(drop=True), z["v"][keep], z["i"][keep]


# ---------------------------------------------------------------------------
# İnce etiketler (iş I): bir sınıfın içindeki farklı imzaları ayrı öğrenmek
# ---------------------------------------------------------------------------
H2_LOW_MODE = 0.3     # saç kurutma düşük kademe: 2. harmonik / temel > 0.3 (teori.md 4.4)


def add_fine_labels(df: pd.DataFrame) -> pd.DataFrame:
    """
    `label_ince` sütunu ekler. Şimdilik tek ayrım: saç kurutmanın düşük kademesi.
    Düşük kademede ısıtıcıya seri bir diyot akımı yalnızca yarım periyotta geçirir;
    yarım dalga simetrisi bozulur ve 2. harmonik çıkar (h2/h1 ≈ 0.45). Yüksek kademe
    neredeyse rezistif (h2/h1 ≈ 0.02). İki imza o kadar farklı ki tek sınıf olarak
    öğretmek, modelden iki ayrı şekli tek bir kalıba sokmasını istemek demek.
    """
    out = df.copy()
    low = (out.label == "sac_kurutma") & (out.h2_oran > H2_LOW_MODE)
    out["label_ince"] = np.where(low, "sac_kurutma_dusuk", out.label)
    return out


def coarse_of(fine: str) -> str:
    """İnce etiketin ana sınıfı: 'sac_kurutma_dusuk' → 'sac_kurutma'."""
    return "sac_kurutma" if fine.startswith("sac_kurutma") else fine


# ---------------------------------------------------------------------------
# Modeller
# ---------------------------------------------------------------------------
def make_model(name: str, seed: int):
    if name == "RF":
        return RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                      random_state=seed, n_jobs=2)
    if name == "XGB":
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.1,
                             subsample=0.9, colsample_bytree=0.9,
                             random_state=seed, n_jobs=2, verbosity=0)
    raise ValueError(name)


def fit_predict(name: str, seed: int, Xtr, ytr, Xte) -> np.ndarray:
    """ytr tam sayı sınıf indeksleri. XGBoost'ta dengeli ağırlık sample_weight ile verilir."""
    m = make_model(name, seed)
    if name == "XGB":
        m.fit(Xtr, ytr, sample_weight=compute_sample_weight("balanced", ytr))
    else:
        m.fit(Xtr, ytr)
    return m.predict(Xte)


# ---------------------------------------------------------------------------
# Değerlendirme
# ---------------------------------------------------------------------------
@dataclass
class Result:
    model: str
    feature_set: str
    split: str
    classes: list[str]
    per_seed: pd.DataFrame                     # seed başına: makro F1, doğruluk, 50 Hz doğruluk
    per_class_f1: pd.DataFrame                 # seed × sınıf
    confusion: np.ndarray                      # bütün seed'lerin toplamı (satır = gerçek)
    predictions: list[np.ndarray] = field(default_factory=list)


def make_splitter(split: str, seed: int):
    if split == "cihaz":
        return StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=seed)
    if split == "rastgele":                    # yalnızca karşılaştırma için
        return StratifiedKFold(n_splits=N_SPLITS, shuffle=True, random_state=seed)
    raise ValueError(split)


def evaluate(df: pd.DataFrame, cols: list[str], model: str = "RF", split: str = "cihaz",
             seeds=range(N_SEEDS), feature_set: str = "", classes: list[str] | None = None,
             keep_predictions: bool = False, fine: bool = False) -> Result:
    """
    Her seed için 5 katlı çapraz doğrulama: her kayıt tam bir kez testte. Seed başına
    metrikler bütün kayıtların test tahminlerinden (katlar birleştirilerek) hesaplanır.
    df'te gereken sütunlar: label, group, f_grid ve cols.

    fine=True: model `label_ince` ile eğitilir (bkz. add_fine_labels), tahminler ana
    sınıfa geri çevrilip ana sınıflarla puanlanır. Böylece sonuç fine=False ile
    birebir karşılaştırılabilir. Bölme yine ana sınıfa göre tabakalanır.
    """
    classes = classes or [c for c in loader.PROJECT_CLASSES_6 if c in set(df.label)]
    X = df[cols].to_numpy(dtype=float)
    y = np.array([classes.index(c) for c in df.label])
    if fine:
        if "label_ince" not in df:
            df = add_fine_labels(df)
        fine_classes = sorted(set(df.label_ince))
        y_train = np.array([fine_classes.index(c) for c in df.label_ince])
        back = np.array([classes.index(coarse_of(c)) for c in fine_classes])
    else:
        y_train, back = y, None
    groups = df["group"].to_numpy()
    is50 = (df["f_grid"] == 50).to_numpy()

    rows, f1_rows, preds = [], [], []
    cm = np.zeros((len(classes), len(classes)), dtype=int)
    for seed in seeds:
        pred = np.empty_like(y)
        splitter = make_splitter(split, seed)
        args = (X, y, groups) if split == "cihaz" else (X, y)
        for tr, te in splitter.split(*args):
            p = fit_predict(model, seed, X[tr], y_train[tr], X[te])
            pred[te] = back[p] if fine else p
        rows.append({"seed": seed,
                     "makro_f1": f1_score(y, pred, average="macro"),
                     "dogruluk": accuracy_score(y, pred),
                     "dogruluk_50hz": accuracy_score(y[is50], pred[is50]) if is50.any() else np.nan})
        f1_rows.append(f1_score(y, pred, average=None, labels=range(len(classes))))
        cm += confusion_matrix(y, pred, labels=range(len(classes)))
        if keep_predictions:
            preds.append(pred)
    return Result(model, feature_set, split, classes, pd.DataFrame(rows),
                  pd.DataFrame(f1_rows, columns=classes), cm, preds)


def summarize(r: Result) -> dict:
    """
    Ortalama ± standart sapma. std, tek bir çalıştırmanın ne kadar oynayabileceğini
    söyler. Ortalamanın kendi belirsizliği (standart hata) std/√n kadardır: 10 seed'le
    ~3 kat daha küçük. İki yöntemi karşılaştırırken bu ikincisi önemli.
    """
    n = len(r.per_seed)
    out = {"model": r.model, "oznitelik": r.feature_set, "bolme": r.split, "n_seed": n}
    for m in ["makro_f1", "dogruluk", "dogruluk_50hz"]:
        out[f"{m}_ort"] = r.per_seed[m].mean()
        out[f"{m}_std"] = r.per_seed[m].std(ddof=1)
    out["makro_f1_sh"] = out["makro_f1_std"] / np.sqrt(n)        # standart hata
    for c in r.classes:
        out[f"f1_{c}"] = r.per_class_f1[c].mean()
    return out


# ---------------------------------------------------------------------------
# Komut satırı: 6 sınıflı temel çizgi
# ---------------------------------------------------------------------------
def _plot_bars(summary: pd.DataFrame, path: Path):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.2))
    sets = list(FEATURE_SETS)
    width = 0.2
    styles = [("RF", "cihaz", "#30638e", None), ("XGB", "cihaz", "#d1495b", None),
              ("RF", "rastgele", "#30638e", "//"), ("XGB", "rastgele", "#d1495b", "//")]
    for k, (m, sp, col, hatch) in enumerate(styles):
        s = summary[(summary.model == m) & (summary.bolme == sp)].set_index("oznitelik").loc[sets]
        x = np.arange(len(sets)) + (k - 1.5) * width
        ax.bar(x, s.makro_f1_ort, width, yerr=s.makro_f1_std, capsize=3, color=col,
               alpha=0.35 if hatch else 0.9, hatch=hatch, edgecolor=col,
               label=f"{m}, {'cihaz bazlı' if sp == 'cihaz' else 'rastgele (karşılaştırma)'}")
    ax.set_xticks(np.arange(len(sets)), sets)
    ax.set_ylabel("Makro F1 (10 seed, ortalama ± std)")
    ax.set_ylim(0, 1.05)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title("6 sınıf, PLAID + WHITED + COOLL", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def _plot_confusion(r: Result, path: Path, title: str):
    import matplotlib.pyplot as plt
    cm = r.confusion
    cmn = cm / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for a in range(len(r.classes)):
        for b in range(len(r.classes)):
            if cmn[a, b] >= 0.005:
                ax.text(b, a, f"{100 * cmn[a, b]:.0f}", ha="center", va="center", fontsize=9,
                        color="white" if cmn[a, b] > 0.6 else "black")
    ax.set_xticks(range(len(r.classes)), r.classes, rotation=35, ha="right")
    ax.set_yticks(range(len(r.classes)), r.classes)
    ax.set_xlabel("Tahmin"), ax.set_ylabel("Gerçek")
    ax.set_title(title + "\n(satır yüzdesi, 10 seed toplamı)", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    out = ROOT / "results"
    if not TABLE.exists():
        sys.exit("Önce scripts/05_veri_tablosu.py çalıştırılmalı.")
    df = load_table()
    print(f"{len(df)} kayıt, {df.group.nunique()} grup, {df.label.nunique()} sınıf")

    results, summ, per_seed = {}, [], []
    t0 = time.time()
    for split in ["cihaz", "rastgele"]:
        for model in ["RF", "XGB"]:
            for name, cols in FEATURE_SETS.items():
                r = evaluate(df, cols, model=model, split=split, feature_set=name)
                results[(model, name, split)] = r
                s = summarize(r)
                summ.append(s)
                per_seed.append(r.per_seed.assign(model=model, oznitelik=name, bolme=split))
                print(f"  {split:8s} {model:3s} {name:16s} makro F1 {s['makro_f1_ort']:.3f} ± "
                      f"{s['makro_f1_std']:.3f}   ({time.time() - t0:.0f} s)", flush=True)

    summary = pd.DataFrame(summ)
    summary.to_csv(out / "06_temel_ozet.csv", index=False)
    pd.concat(per_seed).to_csv(out / "06_temel_seed.csv", index=False)

    cihaz = summary[summary.bolme == "cihaz"]
    best = cihaz.sort_values("makro_f1_ort", ascending=False).iloc[0]
    rb = results[(best.model, best.oznitelik, "cihaz")]
    _plot_bars(summary, out / "06_temel_f1.png")
    _plot_confusion(rb, out / "06_temel_karisiklik.png",
                    f"Cihaz bazlı, {best.model}, {best.oznitelik}")

    pd.set_option("display.width", 200)
    print("\nÖzet (makro F1, ortalama ± std; sh = standart hata = std/√10):")
    print(summary[["bolme", "model", "oznitelik", "makro_f1_ort", "makro_f1_std", "makro_f1_sh",
                   "dogruluk_ort", "dogruluk_50hz_ort"]].round(3).to_string(index=False))
    print(f"\nEn iyi cihaz bazlı: {best.model} / {best.oznitelik}. Sınıf bazlı F1:")
    print(rb.per_class_f1.agg(["mean", "std"]).T.round(3).to_string())


if __name__ == "__main__":
    main()
