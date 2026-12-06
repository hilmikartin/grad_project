"""
Deney 07: 60 Hz'lik PLAID'den 50 Hz verisine aktarım (PLAID ↔ WHITED)

Soru:
  PLAID'de (ABD, 120 V / 60 Hz) eğitilen bir model, Avrupa ağırlıklı WHITED'da
  (çoğunlukla 230 V / 50 Hz) ne kadar çalışıyor? Ölçekten bağımsız öznitelikler
  (teori.md Bölüm 10.2) gerçekten daha iyi mi aktarılıyor? PLAID'i eğitim
  verisine eklemek 50 Hz'de faydalı mı, zararlı mı?

Ortak sınıflar (projenin hedef cihazları):
    rezistif    : PLAID "Heater"     ↔ WHITED "Kettle"
    sac_kurutma : PLAID "Hairdryer"  ↔ WHITED "HairDryer"
    laptop      : PLAID "Laptop"     ↔ WHITED "Laptop"

Gruplar (aynı cihaz/ev hem eğitimde hem testte olmasın diye):
    PLAID : ev (location)
    WHITED: cihaz (Sınıf/Model). WHITED'da her cihazın ~10 kaydı var.

Senaryolar:
    S1  PLAID içi            : GroupKFold(5), grup = ev
    S2  WHITED içi           : leave-one-device-out
    S3  PLAID → WHITED       : tüm PLAID'de eğit, tüm WHITED'da test et
    S4  WHITED → PLAID       : tersi
    S5  PLAID + WHITED → WHITED : leave-one-device-out; test cihazı hariç
                               WHITED ve PLAID'in tamamı eğitimde

Öznitelik setleri:
    olceksiz        : harmonik oranları, THD, PF, cos φ1, crest, form, göreli harmonik fazları
    olceksiz+mutlak : yukarıdakiler + I_rms, P, Q1
    olceksiz+acilis : ölçekten bağımsızlar + açılış öznitelikleri (D-08)

Modeller: Random Forest ve XGBoost (sınıf ağırlıkları dengeli, sabit seed).

Çalıştırma:
    python scripts/03_aktarim_deneyi.py data/6170897.zip data/whited_ana_kayitlar.zip
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402
from src import preprocess as pp        # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
SEED = 0
CLASSES = ["rezistif", "sac_kurutma", "laptop"]
PLAID_MAP = {"Heater": "rezistif", "Hairdryer": "sac_kurutma", "Laptop": "laptop"}
WHITED_MAP = {"Kettle": "rezistif", "HairDryer": "sac_kurutma", "Laptop": "laptop"}
FEATURE_SETS = {
    "olceksiz": ft.SCALE_FREE,
    "olceksiz+mutlak": ft.SCALE_FREE + ft.ABSOLUTE,
    "olceksiz+acilis": ft.SCALE_FREE + ft.TRANSIENT,
}
COLORS = {"rezistif": "#d1495b", "sac_kurutma": "#edae49", "laptop": "#00798c"}


# ---------------------------------------------------------------------------
# 1. Öznitelik tablosu
# ---------------------------------------------------------------------------
def build_table(plaid_zip, whited_zip):
    cache = OUT / "03_oznitelikler.csv"
    if cache.exists():
        return pd.read_csv(cache)
    rows = []

    def add(r, dataset, label, group, region):
        try:
            p = pp.process_record(r.v, r.i, r.fs, r.f_grid)
        except ValueError:
            return
        rows.append({"dataset": dataset, "label": label, "orig_label": r.label,
                     "group": f"{dataset}/{group}", "rid": r.rid, "region": region,
                     "f_grid": r.f_grid, "steady_ok": p.steady_ok,
                     **ft.feature_vector(p.v_cycle, p.i_cycle),
                     **ft.transient_features(p.I, p.steady, p.f_est)})

    for r in loader.load_plaid(plaid_zip, labels=list(PLAID_MAP)):
        add(r, "PLAID", PLAID_MAP[r.label], r.location, "ABD")
    for r in loader.iter_whited(whited_zip, labels=list(WHITED_MAP)):
        add(r, "WHITED", WHITED_MAP[r.label], r.location, r.region)

    df = pd.DataFrame(rows)
    df.to_csv(cache, index=False)
    return df


# ---------------------------------------------------------------------------
# 2. Modeller ve değerlendirme
# ---------------------------------------------------------------------------
def make_model(name):
    if name == "RF":
        return RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                      random_state=SEED, n_jobs=-1)
    return XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.1,
                         subsample=0.9, colsample_bytree=0.9,
                         random_state=SEED, n_jobs=2, verbosity=0)


def fit_predict(model_name, Xtr, ytr, Xte):
    m = make_model(model_name)
    ytr_i = np.array([CLASSES.index(c) for c in ytr])
    if model_name == "RF":
        m.fit(Xtr, ytr_i)
    else:
        m.fit(Xtr, ytr_i, sample_weight=compute_sample_weight("balanced", ytr_i))
    return np.array([CLASSES[k] for k in m.predict(Xte)])


def run_scenarios(df):
    P, W = df[df.dataset == "PLAID"], df[df.dataset == "WHITED"]
    results, preds = [], {}
    for fs_name, cols in FEATURE_SETS.items():
        for model in ("RF", "XGB"):
            def rec(scn, y_true, y_pred):
                results.append({
                    "senaryo": scn, "oznitelik": fs_name, "model": model,
                    "dogruluk": accuracy_score(y_true, y_pred),
                    "makro_f1": f1_score(y_true, y_pred, average="macro",
                                         labels=CLASSES, zero_division=0),
                    **{f"duyarlilik_{c}": np.mean(np.asarray(y_pred)[np.asarray(y_true) == c] == c)
                       for c in CLASSES},
                })
                preds[(scn, fs_name, model)] = (np.asarray(y_true), np.asarray(y_pred))

            # S1: PLAID içi
            yp = np.empty(len(P), dtype=object)
            for tr, te in GroupKFold(5).split(P, groups=P.group):
                yp[te] = fit_predict(model, P.iloc[tr][cols], P.iloc[tr].label, P.iloc[te][cols])
            rec("S1 PLAID içi", P.label.values, yp)

            # S2: WHITED içi (leave-one-device-out)
            yp = np.empty(len(W), dtype=object)
            for tr, te in LeaveOneGroupOut().split(W, groups=W.group):
                yp[te] = fit_predict(model, W.iloc[tr][cols], W.iloc[tr].label, W.iloc[te][cols])
            rec("S2 WHITED içi", W.label.values, yp)

            # S3 / S4: veri setleri arası
            rec("S3 PLAID → WHITED", W.label.values,
                fit_predict(model, P[cols], P.label, W[cols]))
            rec("S4 WHITED → PLAID", P.label.values,
                fit_predict(model, W[cols], W.label, P[cols]))

            # S5: PLAID + diğer WHITED cihazları → WHITED cihazı
            yp = np.empty(len(W), dtype=object)
            for tr, te in LeaveOneGroupOut().split(W, groups=W.group):
                Xtr = pd.concat([P[cols], W.iloc[tr][cols]])
                ytr = pd.concat([P.label, W.iloc[tr].label])
                yp[te] = fit_predict(model, Xtr, ytr, W.iloc[te][cols])
            rec("S5 PLAID+WHITED → WHITED", W.label.values, yp)
    return pd.DataFrame(results), preds


# ---------------------------------------------------------------------------
# 3. Grafikler
# ---------------------------------------------------------------------------
def plot_f1(res):
    scns = list(dict.fromkeys(res.senaryo))
    combos = [(f, m) for f in FEATURE_SETS for m in ("RF", "XGB")]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    w = 0.84 / len(combos)
    shades = ["#2a6f97", "#61a5c2", "#c75146", "#ea8c55", "#2d6a4f", "#74c69d"]
    for k, (f, m) in enumerate(combos):
        vals = [res[(res.senaryo == s) & (res.oznitelik == f) & (res.model == m)].makro_f1.iloc[0]
                for s in scns]
        x = np.arange(len(scns)) + (k - (len(combos) - 1) / 2) * w
        bars = ax.bar(x, vals, w, color=shades[k], label=f"{m}, {f}",
                      hatch={"olceksiz": "", "olceksiz+mutlak": "//", "olceksiz+acilis": ".."}[f], edgecolor="white", linewidth=0.5)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", fontsize=6, rotation=90)
    ax.set_xticks(np.arange(len(scns)), scns, fontsize=9)
    ax.set(ylabel="makro F1", ylim=(0, 1.08),
           title="Sınıflandırma başarısı: veri seti içi ve veri setleri arası")
    ax.legend(fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.38))
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(OUT / "03_aktarim_f1.png", dpi=130)


def plot_confusions(preds):
    keys = [("S2 WHITED içi", "olceksiz", "RF"),
            ("S2 WHITED içi", "olceksiz+acilis", "RF"),
            ("S3 PLAID → WHITED", "olceksiz+acilis", "RF")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, key in zip(axes, keys):
        y, yp = preds[key]
        cm = confusion_matrix(y, yp, labels=CLASSES)
        ax.imshow(cm, cmap="Blues")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
        ax.set_xticks(range(3), CLASSES, fontsize=8)
        ax.set_yticks(range(3), CLASSES, fontsize=8)
        ax.set(xlabel="tahmin", ylabel="gerçek", title=f"{key[0]}\n{key[2]}, {key[1]}")
    fig.tight_layout()
    fig.savefig(OUT / "03_aktarim_karisiklik.png", dpi=130)


def plot_feature_space(df):
    """İki veri setinin öznitelik uzayında nerede durduğu: aktarımın neden zorlaştığını gösterir."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    pairs = [("thd", "pf"), ("h3_oran", "h5_oran"), ("p", "crest")]
    for ax, (a, b) in zip(axes, pairs):
        for c in CLASSES:
            for ds, mk in (("PLAID", "o"), ("WHITED", "^")):
                d = df[(df.label == c) & (df.dataset == ds)]
                ax.scatter(d[a], d[b], s=14, marker=mk, alpha=0.55, color=COLORS[c],
                           edgecolors="none", label=f"{c} ({ds})")
        ax.set(xlabel=a, ylabel=b)
        if a == "p":
            ax.set_xscale("log")
            ax.set_xlabel("p [W] (log)")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7, ncol=2)
    fig.suptitle("Öznitelik uzayı: daire = PLAID (60 Hz, ABD), üçgen = WHITED")
    fig.tight_layout()
    fig.savefig(OUT / "03_oznitelik_uzayi.png", dpi=130)


def main(plaid_zip, whited_zip):
    df = build_table(plaid_zip, whited_zip)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)
    print("Kayıt sayıları:")
    print(df.groupby(["dataset", "label"]).agg(kayit=("rid", "size"), grup=("group", "nunique"),
                                               f60=("f_grid", lambda x: int((x == 60).sum()))), "\n")
    print("Sınıf ortalamaları (ölçekten bağımsız ve mutlak birkaç öznitelik):")
    print(df.groupby(["label", "dataset"])[["thd", "pf", "crest", "h2_oran", "h3_oran", "p", "irms"]]
            .median().round(3), "\n")

    res, preds = run_scenarios(df)
    res.to_csv(OUT / "03_aktarim_sonuclar.csv", index=False)
    print(res.round(3).to_string(index=False))

    plot_f1(res)
    plot_confusions(preds)
    plot_feature_space(df)
    print(f"\nÇıktılar: {OUT}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Kullanım: python scripts/03_aktarim_deneyi.py data/<PLAID zip> data/<WHITED zip>")
    main(sys.argv[1], sys.argv[2])
