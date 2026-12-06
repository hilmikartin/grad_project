"""
08 · D-11: "Tanımadım" (bilinmeyen cihaz) ve hiyerarşik çıktı

Sorular:
  1. Listede olmayan bir cihaz takılınca model bunu fark edebilir mi? Bilinen cihazlardaki
     doğruluktan ne kadar vazgeçmek gerekiyor?
  2. Olasılık eşiği mi, mesafe (Mahalanobis) eşiği mi daha iyi?
  3. Hangi tür bilinmeyenler yakalanıyor, hangileri yakalanamıyor? (rezistif benzeri /
     elektronik / motor)
  4. Bir sınıf tamamen eğitimden çıkarılırsa ona "tanımadım" deniyor mu?
  5. Hiyerarşik çıktı (D-10 kararı) kettle ve saç kurutmada yanlış isimleri ne kadar azaltıyor?

Veri:
  Bilinen: 05'in 6 sınıflı tablosu (cihaz bazlı, 10 seed; teste düşen cihazlar da modelin
           hiç görmediği cihazlar, ama sınıfını biliyor).
  Bilinmeyen havuz: üç veri setinde 6 sınıfın dışındaki her şey (results/08_bilinmeyen_havuz.csv).
     WHITED'ın tek "Heater"ı havuza alınmadı (fiziksel olarak rezistif sınıfımız).

Çalıştırma:
    python scripts/08_tanimadim.py               (havuz önbelleği varsa kullanır)
    python scripts/08_tanimadim.py --yeniden     (havuzu baştan hesaplar, ~8 dk)
"""

import argparse
import importlib.util
import sys
from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402
from src import openset as osm          # noqa: E402
from src.openset import HEATERS, UNKNOWN, OpenSetClassifier  # noqa: E402
from src import train as T              # noqa: E402

OUT = ROOT / "results"
DATA = ROOT / "data"
POOL = OUT / "08_bilinmeyen_havuz.csv"
COLS = T.FEATURE_SETS["hepsi"]
# Gauss kapısında log ile sıkıştırılan çarpık, pozitif öznitelikler
LOG_FEATS = ["thd", "crest", "irms", "acilis_tepe", "oturma_s"] + [f"h{h}_oran" for h in range(2, 16)]
LOG_IDX = [COLS.index(c) for c in LOG_FEATS if c in COLS]
MAX_LOSS = 0.05            # çalışma noktası: bilinen cihaz doğruluğunda en fazla 5 puan kayıp

# Bilinmeyen tiplerin fiziksel türü (sonuçları anlamlı gruplamak için)
REZISTIF_BENZERI = {"Iron", "Toaster", "WaterHeater", "CoffeeMachine", "RiceCooker", "ShoeWarmer",
                    "SolderingIron", "FlatIron", "DeepFryer", "Stove", "SandwichMaker", "Desoldering",
                    "Halogen", "HalogenFluter", "FanHeater", "PaintStripper", "MosquitoRepellent"}
ELEKTRONIK = {"LEDLight", "Charger", "GameConsole", "PowerSupply", "TV", "CFL", "Monitor", "CableModem",
              "CableReceiver", "DesktopPC", "HIFI", "LaserPrinter", "NetworkSwitch", "Projector",
              "GuitarAmp", "Microwave", "Compact Fluorescent Lamp", "Lamp"}
MOTOR = {"Mixer", "DrillingMachine", "Shredder", "AC", "AirPump", "BenchGrinder", "Fridge", "JigSaw",
         "JuiceMaker", "KitchenHood", "MultiTool", "SewingMachine", "Treadmill", "WashingMachine",
         "WaterPump", "Massage", "Air Conditioner", "Washing Machine", "Saw", "Drill", "HedgeTrimmer",
         "Sander", "Grinder", "Planer", "Router"}


def kind_of(label: str) -> str:
    if label in REZISTIF_BENZERI:
        return "rezistif benzeri"
    if label in ELEKTRONIK:
        return "elektronik"
    if label in MOTOR:
        return "motor"
    return "diğer"


# ---------------------------------------------------------------------------
# 1. Bilinmeyen havuz
# ---------------------------------------------------------------------------
def _load_05():
    spec = importlib.util.spec_from_file_location("veri_tablosu", ROOT / "scripts" / "05_veri_tablosu.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["veri_tablosu"] = mod        # alt süreçler process_one'ı bu adla bulabilsin
    spec.loader.exec_module(mod)
    return mod


def pool_jobs():
    plaid_other = [l for l in ["Air Conditioner", "Compact Fluorescent Lamp", "Fridge", "Microwave",
                               "Washing Machine"]]
    for r in loader.load_plaid(DATA / "6170897.zip", labels=plaid_other):
        yield "PLAID", "bilinmeyen", r
    for r in loader.iter_whited(DATA / "whited_ana_kayitlar.zip"):
        if r.label in loader.WHITED_TO_PROJECT or r.label == "Heater":
            continue
        yield "WHITED", "bilinmeyen", r
    for r in loader.iter_cooll(DATA):
        if loader.project_label("COOLL", r.label, r.location) is None:
            yield "COOLL", "bilinmeyen", r


def build_pool(rebuild=False):
    if POOL.exists() and not rebuild:
        return pd.read_csv(POOL)
    vt = _load_05()
    rows = []
    with Pool(2) as pool:
        for k, (row, _, _) in enumerate(pool.imap(vt.process_one, pool_jobs(), chunksize=2)):
            rows.append(row)
            if (k + 1) % 200 == 0:
                print(f"  havuz: {k + 1} kayıt", flush=True)
    df = pd.DataFrame(rows)
    df["tur"] = df.orig_label.map(kind_of)
    df.to_csv(POOL, index=False)
    return df


# ---------------------------------------------------------------------------
# 2. Cihaz bazlı skorlar: bilinen test kayıtları ve bilinmeyen havuz
# ---------------------------------------------------------------------------
def scores(known: pd.DataFrame, pool: pd.DataFrame, classes: list[str], seeds=range(T.N_SEEDS)):
    """
    Her seed için cihaz bazlı 5 kat. Her katın modeli (RF + Gauss kapısı) kendi test
    kayıtlarını ve bütün havuzu puanlıyor; havuzun puanları 5 katın ortalaması.
    Dönüş: seed başına sözlükler listesi.
    """
    X = known[COLS].to_numpy(float)
    y = np.array([classes.index(c) for c in known.label])
    g = known.group.to_numpy()
    Xp = pool[COLS].to_numpy(float)
    out = []
    for seed in seeds:
        P = np.zeros((len(y), len(classes)))
        D = np.zeros(len(y))
        Pp = np.zeros((len(Xp), len(classes)))
        Dp = np.zeros(len(Xp))
        n_fold = 0
        for tr, te in StratifiedGroupKFold(T.N_SPLITS, shuffle=True, random_state=seed).split(X, y, g):
            rf = T.make_model("RF", seed).fit(X[tr], y[tr])
            gate = osm.GaussianGate(LOG_IDX).fit(X[tr], y[tr])
            P[te] = rf.predict_proba(X[te])
            D[te] = gate.score(X[te])
            Pp += rf.predict_proba(Xp)
            Dp += np.log(gate.score(Xp))          # mesafeler log ölçekte ortalanıyor
            n_fold += 1
        out.append({"seed": seed, "y": y, "P": P, "D": D, "Pp": Pp / n_fold, "Dp": np.exp(Dp / n_fold)})
    return out


METHODS = {"olasilik": "olasılık eşiği", "mesafe": "Mahalanobis mesafesi", "birlesik": "birleşik"}


def score_arrays(s, method):
    """
    (bilinen, bilinmeyen) "tanımadık" skorları; büyük = daha yabancı.
      olasilik : −(en yüksek sınıf olasılığı)
      mesafe   : log Mahalanobis²
      birlesik : iki skorun, bilinen test kayıtlarındaki ortalama ve std'ye göre
                 standartlaştırılıp toplanması (z₁ + z₂). Normalizasyon yalnızca
                 bilinen kayıtlardan.
    """
    k1, u1 = -s["P"].max(1), -s["Pp"].max(1)
    k2, u2 = np.log(s["D"]), np.log(s["Dp"])
    if method == "olasilik":
        return k1, u1
    if method == "mesafe":
        return k2, u2
    z = lambda a, ref: (a - ref.mean()) / ref.std()
    return z(k1, k1) + z(k2, k2), z(u1, k1) + z(u2, k2)


def curve(s, method, n=200):
    """Eşik taranarak: (bilinmeyen yakalama oranı, bilinen doğru-ve-kabul oranı, eşik)."""
    correct = s["P"].argmax(1) == s["y"]
    k, u = score_arrays(s, method)
    ths = np.quantile(np.concatenate([k, u]), np.linspace(0, 1, n))
    acc = np.array([np.mean(correct & (k <= t)) for t in ths])
    rej = np.array([np.mean(u > t) for t in ths])
    return rej, acc, ths


def operating_point(s, method):
    """
    Bilinen doğrulukta en fazla MAX_LOSS kayıpla en çok bilinmeyen yakalayan eşik.
    Not: Eşik büyüdükçe hem kabul edilen bilinenler hem kaçan bilinmeyenler artıyor
    (ikisi de tekdüze). Bu yüzden "en çok yakalayan" eşik, bilinen doğruluk kuralını
    sağlayan en küçük eşik; yani eşik yalnızca bilinen kayıtlardan belirleniyor,
    havuz eşiği seçmiyor.
    """
    rej, acc, ths = curve(s, method, n=400)
    base = np.mean(s["P"].argmax(1) == s["y"])
    ok = acc >= base - MAX_LOSS
    i = np.argmax(np.where(ok, rej, -1))
    return {"esik": ths[i], "yakalama": rej[i], "bilinen_dogru": acc[i], "taban_dogruluk": base}


def auroc(s, method):
    k, u = score_arrays(s, method)
    return roc_auc_score(np.r_[np.zeros(len(k)), np.ones(len(u))], np.r_[k, u])


# ---------------------------------------------------------------------------
# 3. Sınıf dışarıda bırakma
# ---------------------------------------------------------------------------
def leave_class_out(known, seeds=range(3)):
    rows = []
    for c in loader.PROJECT_CLASSES_6:
        kn = known[known.label != c].reset_index(drop=True)
        un = known[known.label == c].reset_index(drop=True)
        cls = [k for k in loader.PROJECT_CLASSES_6 if k != c]
        for s in scores(kn, un, cls, seeds):
            for m in METHODS:
                op = operating_point(s, m)
                pred_as = pd.Series(np.array(cls)[s["Pp"].argmax(1)]).value_counts(normalize=True)
                rows.append({"disarida": c, "seed": s["seed"], "yontem": m, "yakalama": op["yakalama"],
                             "auroc": auroc(s, m), "en_cok_sanilan": pred_as.index[0],
                             "sanilma_orani": pred_as.iloc[0]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 4. Hiyerarşik çıktı
# ---------------------------------------------------------------------------
def hierarchical(sc, classes, grid=np.linspace(0.5, 1.0, 51)):
    """Gerçek sınıfı kettle ya da saç kurutma olan kayıtlarda, heater_p eşiğine göre çıktı türleri."""
    hi = [classes.index(c) for c in osm.HEATERS]
    rows = []
    for t in grid:
        acc = []
        for s in sc:
            y, P = s["y"], s["P"]
            m = np.isin(y, hi)
            top, p = P[m].argmax(1), P[m].max(1)
            in_group = np.isin(top, hi)
            hier = in_group & (p < t)
            conf = ~hier
            acc.append({"kesin_dogru": np.mean(conf & (top == y[m])),
                        "kesin_yanlis_isim": np.mean(conf & in_group & (top != y[m])),
                        "hiyerarsik": np.mean(hier),
                        "grup_disi_yanlis": np.mean(~in_group)})
        r = pd.DataFrame(acc).mean()
        r["esik"] = t
        rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 5. Grafikler
# ---------------------------------------------------------------------------
def plot_curves(sc, ops, path):
    fig, ax = plt.subplots(figsize=(7.2, 5))
    for m, col, lab in [("olasilik", "#30638e", "olasılık eşiği"), ("mesafe", "#d1495b", "Mahalanobis mesafesi"),
                        ("birlesik", "#0F6E56", "birleşik (z₁ + z₂)")]:
        rej, acc = [], []
        for s in sc:
            r, a, _ = curve(s, m)
            rej.append(r)
            acc.append(a)
        # seed'leri yakalama oranı ızgarasında ortala
        grid = np.linspace(0, 1, 101)
        A = np.array([np.interp(grid, r[np.argsort(r)], a[np.argsort(r)]) for r, a in zip(rej, acc)])
        ax.plot(grid, A.mean(0), color=col, lw=2, label=lab)
        ax.fill_between(grid, A.mean(0) - A.std(0), A.mean(0) + A.std(0), color=col, alpha=0.15)
        o = ops[ops.yontem == m]
        ax.scatter(o.yakalama.mean(), o.bilinen_dogru.mean(), color=col, s=60, zorder=5, edgecolor="k")
    base = ops.taban_dogruluk.mean()
    ax.axhline(base, color="#888", lw=0.8, ls=":")
    ax.axhline(base - MAX_LOSS, color="#888", lw=0.8, ls="--")
    ax.text(0.99, base - MAX_LOSS + 0.012, f"bilinen doğrulukta −{int(MAX_LOSS * 100)} puan (çalışma noktası sınırı)",
            fontsize=7.5, color="#555", va="bottom", ha="right")
    ax.set_xlabel("Bilinmeyen cihazlara \"tanımadım\" deme oranı")
    ax.set_ylabel("Bilinen cihazlarda doğru ve kabul edilen oranı")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower left")
    ax.set_title("Tanımadım: neyi kazanıp neyi kaybediyoruz? (10 seed, ± std)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_types(by_type, path):
    d = by_type.sort_values(["tur", "yakalama"])
    colors = {"rezistif benzeri": "#d1495b", "elektronik": "#00798c", "motor": "#30638e", "diğer": "#999"}
    fig, ax = plt.subplots(figsize=(8, max(4, 0.19 * len(d))))
    ax.barh(range(len(d)), d.yakalama, color=[colors[t] for t in d.tur])
    ax.set_yticks(range(len(d)), [f"{a} ({b})" for a, b in zip(d.orig_label, d.dataset)], fontsize=6.8)
    ax.set_xlim(0, 1)
    ax.set_xlabel("\"Tanımadım\" deme oranı (birleşik kapı, çalışma noktası)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=c, label=t) for t, c in colors.items() if t in set(d.tur)],
              fontsize=8, loc="lower right")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_hier(h, chosen, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    for c, col, lab in [("kesin_dogru", "#0F6E56", "emin ve doğru isim"),
                        ("hiyerarsik", "#D98C1F", "\"rezistif ısıtıcı (muhtemelen …)\""),
                        ("kesin_yanlis_isim", "#d1495b", "emin ama yanlış isim (kettle↔saç kurutma)"),
                        ("grup_disi_yanlis", "#888", "başka bir sınıf sanıldı")]:
        ax.plot(h.esik, h[c], color=col, lw=2, label=lab)
    ax.axvline(chosen, color="k", lw=0.8, ls="--")
    ax.set_xlabel("heater_p: en yüksek olasılık bunun altındaysa hiyerarşik çıktı")
    ax.set_ylabel("Kettle ve saç kurutma kayıtlarının oranı")
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title("Hiyerarşik çıktı: yanlış isim yerine \"ısıtıcı, muhtemelen …\"", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yeniden", action="store_true")
    ap.add_argument("--sadece-havuz", action="store_true")
    args = ap.parse_args()

    pool = build_pool(args.yeniden)
    if "hata" in pool:
        pool = pool[pool["hata"].isna()].reset_index(drop=True)
    print(f"Bilinmeyen havuz: {len(pool)} kayıt, {pool.orig_label.nunique()} tip")
    print(pool.groupby(["tur", "dataset"]).size().unstack(fill_value=0).to_string())
    if args.sadece_havuz:
        return

    known = T.load_table()
    classes = list(loader.PROJECT_CLASSES_6)
    sc = scores(known, pool, classes)

    # Çalışma noktaları ve AUROC
    ops = []
    for s in sc:
        for m in METHODS:
            ops.append({"seed": s["seed"], "yontem": m, "auroc": auroc(s, m), **operating_point(s, m)})
    ops = pd.DataFrame(ops)
    ops.to_csv(OUT / "08_calisma_noktasi.csv", index=False)
    pd.set_option("display.width", 200)
    print("\nÇalışma noktası (bilinen doğrulukta ≤ 5 puan kayıp), 10 seed ortalaması ± std:")
    print(ops.groupby("yontem")[["auroc", "yakalama", "bilinen_dogru", "taban_dogruluk", "esik"]]
          .agg(["mean", "std"]).round(3).to_string())
    plot_curves(sc, ops, OUT / "08_esik_egrisi.png")

    # Tip bazında yakalama (Mahalanobis, her seed'in kendi eşiği)
    rows = []
    for s in sc:
        flags = {}
        for m in METHODS:
            th = ops[(ops.seed == s["seed"]) & (ops.yontem == m)].esik.iloc[0]
            flags[m] = (score_arrays(s, m)[1] > th).astype(float)
        rows.append(pool[["dataset", "orig_label", "tur", "group"]].assign(
            **flags, sanilan=np.array(classes)[s["Pp"].argmax(1)]))
    r = pd.concat(rows)
    by_kind = r.groupby("tur")[list(METHODS)].mean()
    by_kind["kayit"] = pool.groupby("tur").size()
    print("\nTür bazında \"tanımadım\" oranı:")
    print(by_kind.round(3).to_string())
    by_type = (r.groupby(["dataset", "orig_label", "tur"]).agg(yakalama=("birlesik", "mean"),
               mesafe=("mesafe", "mean"), olasilik=("olasilik", "mean"),
               sanilan=("sanilan", lambda x: x.value_counts().index[0])).reset_index())
    by_type.to_csv(OUT / "08_tip_bazinda.csv", index=False)
    plot_types(by_type, OUT / "08_tip_bazinda.png")
    print("\nYakalanamayan (birleşik < %30) bilinmeyenler ve neye benzetildikleri:")
    print(by_type[by_type.yakalama < 0.3].sort_values("yakalama").to_string(index=False))

    # Sınıf dışarıda bırakma
    loco = leave_class_out(known)
    loco.to_csv(OUT / "08_sinif_disarida.csv", index=False)
    print("\nSınıf dışarıda bırakma (3 seed): yakalama oranı ve en çok neye benzetildiği")
    print(loco.groupby(["disarida", "yontem"]).agg(yakalama=("yakalama", "mean"), auroc=("auroc", "mean"),
          sanilan=("en_cok_sanilan", lambda x: x.value_counts().index[0]),
          sanilma=("sanilma_orani", "mean")).round(3).to_string())

    # Hiyerarşik çıktı
    h = hierarchical(sc, classes)
    h.to_csv(OUT / "08_hiyerarsik.csv", index=False)
    ok = h[h.kesin_yanlis_isim <= 0.05]
    chosen = float(ok.esik.min()) if len(ok) else 1.0
    print(f"\nHiyerarşik çıktı: emin-ama-yanlış-isim ≤ %5 olan en küçük heater_p = {chosen:.2f}")
    print(h[np.isclose(h.esik, 0.5) | np.isclose(h.esik, chosen) | np.isclose(h.esik, 1.0)].round(3).to_string(index=False))
    plot_hier(h, chosen, OUT / "08_hiyerarsik.png")
    demo_check(known, pool, classes, chosen)


def demo_check(known, pool, classes, heater_p, seed=0):
    """
    Demo paketinin (OpenSetClassifier) uçtan uca denemesi. Eşik sınıflandırıcının içinde,
    yalnızca eğitim cihazlarından seçiliyor; burada dış katlardaki cihazlar ve havuz ona
    hiç gösterilmeden soruluyor. Yukarıdaki ölçümlerden farkı: eşik önceden ölçülüp
    verilmiyor, sahadaki gibi eğitim verisinden kendisi belirliyor.
    """
    from sklearn.model_selection import StratifiedGroupKFold
    cols = list(COLS)
    log_idx = [cols.index(c) for c in LOG_FEATS if c in cols]
    X, yn, g = known[cols].values, known["label"].values, known["group"].values
    out_k, out_u = [], []
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(X, yn, g):
        clf = OpenSetClassifier(classes, log_idx, heater_p=heater_p, seed=seed).fit(X[tr], yn[tr], g[tr])
        out_k += [(p, t) for p, t in zip(clf.predict(X[te]), yn[te])]
        out_u.append(np.array(clf.predict(pool[cols].values)) == UNKNOWN)
    pk = pd.DataFrame(out_k, columns=["cikti", "gercek"])
    hier = pk.cikti.str.startswith("rezistif ısıtıcı")
    row = {"tam_dogru": np.mean(pk.cikti == pk.gercek),
           "hiyerarsik_dogru_grup": np.mean(hier & pk.gercek.isin(HEATERS)),
           "tanimadim_bilinen": np.mean(pk.cikti == UNKNOWN),
           "yanlis": np.mean(~(pk.cikti == pk.gercek) & ~hier & (pk.cikti != UNKNOWN)),
           "tanimadim_bilinmeyen": float(np.mean(out_u))}
    pd.DataFrame([row]).to_csv(OUT / "08_demo_paketi.csv", index=False)
    print("\nDemo paketi (OpenSetClassifier, eşiği kendisi seçiyor, seed 0, 5 kat):")
    for k, v in row.items():
        print(f"  {k:24s} {v:.3f}")


if __name__ == "__main__":
    main()
