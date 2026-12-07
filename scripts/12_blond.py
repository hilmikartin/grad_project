"""
D-15: BLOND-50 (Almanya, ofis, 230 V / 50 Hz) — 50 Hz'de tek laptop sorununa cevap.

İki adım:
  python scripts/12_blond.py kes      # data/blond → results/12_blond_kesitler.npz
                                       # (yalnızca numpy, pandas, openpyxl, h5py gerekir; veri nerede ise orada çalıştır)
  python scripts/12_blond.py analiz   # öznitelikler + üç deney → results/12_blond_*.csv/png

Sorular:
  A. 05 tablosuyla eğitilmiş model, hiç görmediği 14 Alman laptopunu tanıyor mu? (50 Hz'e aktarım)
  B. BLOND laptopları (ve kettle, vantilatör) eğitime eklenince cihaz bazlı F1 ve 50 Hz doğruluğu ne oluyor? (T-01'e karşı)
  C. BLOND'daki proje dışı ofis cihazları (monitör, PC, şarj aletleri…) "tanımadım" kapısına (D-11) ne yapıyor?
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import loader  # noqa: E402

DATA = ROOT / "data" / "blond"
RES = ROOT / "results"
CUTS = RES / "12_blond_kesitler.npz"
TABLE = RES / "12_blond_oznitelikler.csv"
MAX_PER_DEVICE = 10


# ---------------------------------------------------------------------------
# 1. Kes: sürekli kayıtlardan açılışlar
# ---------------------------------------------------------------------------
STEADY_EVERY = 4          # her ünite/soket için saatte bir kararlı kesit (15 dakikalık dosyaların her 4'ünde bir)
STEADY_MIN_A = 0.10       # kararlı kesit için en az bu kadar akım


def _steady(path, apps, k_file):
    """Cihaz açılmasa da çalışıyorsa: dosyanın ortasından 6 s'lik kararlı bir kesit (açılış öznitelikleri yok)."""
    import h5py
    from src import events as ev
    out = []
    if k_file % STEADY_EVERY:
        return out
    medal = path.parent.name.lower()
    try:
        f = h5py.File(path, "r")
    except OSError:
        return out
    with f:
        t0 = loader._blond_time(f.attrs)
        n = loader.BLOND_FS * 6
        a = len(f["voltage"]) // 2
        v = f["voltage"][a: a + n].astype(np.float64) * float(f["voltage"].attrs["calibration_factor"])
        for k in range(1, 7):
            app = loader.blond_socket_appliance(apps, medal, k, t0)
            if app is None:
                continue
            ds = f[f"current{k}"]
            try:
                full = ds[:].astype(np.float64) * float(ds.attrs["calibration_factor"])
            except OSError:
                continue
            i = full[a: a + n] - full.mean()
            rms = ev.cycle_rms_blocks(i, loader.BLOND_FS, 50.0)
            if np.median(rms) < STEADY_MIN_A or rms.max() > 1.5 * rms.min():
                continue
            out.append((v.astype(np.float32), i.astype(np.float32),
                        dict(rid=int(f.attrs["sequence"]) * 1000 + k * 100 + 99, cls=app.cls, model=app.model,
                             medal=medal, socket=k, t=str(t0), noise_a=np.nan, tur="kararli")))
    return out


def _cut_file(args):
    path, apps, k_file = args
    out = []
    for r in loader.iter_blond(DATA, paths=[path], apps=apps):
        out.append((r.v.astype(np.float32), r.i.astype(np.float32),
                    dict(rid=r.rid, cls=r.label, model=r.model, medal=r.medal, socket=r.socket,
                         t=str(r.t), noise_a=round(r.noise_a, 4), tur="acilis")))
    return out + _steady(path, apps, k_file)


def cut(workers=3):
    import time
    from multiprocessing import Pool
    t0 = time.time()
    apps = loader.blond_appliances(DATA / "appliance_log.xlsx")
    files = sorted(DATA.glob("*/medal-*/*.hdf5"))
    print(f"{len(files)} dosya taranıyor ({workers} işlemci)…", flush=True)
    V, I, rows = [], [], []
    with Pool(workers) as pool:
        for k, res in enumerate(pool.imap(_cut_file, [(f, apps, n) for n, f in enumerate(files)]), 1):
            for v, i, m in res:
                V.append(v)
                I.append(i)
                rows.append(m)
            if k % 20 == 0 or k == len(files):
                print(f"  {k}/{len(files)} dosya, {len(rows)} açılış ({time.time() - t0:.0f} s)", flush=True)
    meta = pd.DataFrame(rows)
    RES.mkdir(exist_ok=True)
    np.savez_compressed(CUTS, v=np.stack(V), i=np.stack(I), meta=meta.to_json(orient="records", force_ascii=False))
    print(f"\n{len(meta)} açılış → {CUTS} ({time.time() - t0:.0f} s)")
    print(meta.groupby(["tur", "cls"]).agg(kesit=("rid", "size"), cihaz=("model", "nunique")).to_string())


# ---------------------------------------------------------------------------
# 2. Analiz
# ---------------------------------------------------------------------------
def features() -> pd.DataFrame:
    from src import features as ft, preprocess as pp
    if TABLE.exists() and TABLE.stat().st_mtime > CUTS.stat().st_mtime:
        return pd.read_csv(TABLE)
    z = np.load(CUTS)
    meta = pd.DataFrame(json.loads(str(z["meta"])))
    rows = []
    for k, m in meta.iterrows():
        base = {"dataset": "BLOND", "orig_label": m.cls, "label": loader.project_label("BLOND", m.cls) or m.cls,
                "proje_sinifi": loader.project_label("BLOND", m.cls) is not None,
                "group": f"BLOND/{m.medal}/{m.model}", "rid": int(m.rid), "region": "DE", "f_grid": 50.0,
                "t": m.t, "noise_a": m.noise_a, "tur": m.tur}
        try:
            p = pp.process_record(z["v"][k].astype(float), z["i"][k].astype(float), loader.BLOND_FS, 50.0)
        except ValueError as e:
            rows.append({**base, "hata": str(e)})
            continue
        rows.append({**base, "steady_ok": p.steady_ok, "f_est": p.f_est,
                     **ft.feature_vector(p.v_cycle, p.i_cycle), **ft.transient_features(p.I, p.steady, p.f_est)})
    df = pd.DataFrame(rows)
    df.to_csv(TABLE, index=False)
    return df


def analyze():
    from src import train as T
    from src.openset import HEATERS, UNKNOWN, OpenSetClassifier
    cols = T.FEATURE_SETS["hepsi"]
    log_feats = ["thd", "crest", "irms", "acilis_tepe", "oturma_s"] + [f"h{h}_oran" for h in range(2, 16)]
    log_idx = [cols.index(c) for c in log_feats if c in cols]
    base = T.load_table()
    allbl = features()
    allbl = allbl[allbl.get("hata", pd.Series(np.nan, index=allbl.index)).isna()]
    # Açılışlar: bir laptop şarj durumuna göre yüzlerce kez "açılmış" görünebiliyor (Lenovo T420: 178).
    # Tek bir cihaz sonucu domine etmesin diye cihaz başına en fazla MAX_PER_DEVICE açılış (zamana yayılmış).
    ev = allbl[allbl.tur == "acilis"].dropna(subset=cols)
    keep = []
    for _, idx in ev.groupby("group").groups.items():
        idx = list(idx)
        keep += [idx[j] for j in np.linspace(0, len(idx) - 1, min(len(idx), MAX_PER_DEVICE)).astype(int)]
    ev = ev.loc[sorted(set(keep))]
    st = allbl[allbl.tur == "kararli"]
    bl = ev
    known = bl[bl.proje_sinifi.astype(bool)]
    other = bl[~bl.proje_sinifi.astype(bool)]
    log = []

    def say(*a):
        s = " ".join(str(x) for x in a)
        print(s)
        log.append(s)

    say("BLOND açılışları (öznitelik çıkarılan):")
    say(bl.groupby("orig_label").agg(acilis=("rid", "size"), cihaz=("group", "nunique"),
                                     irms_medyan=("irms", "median")).round(3).to_string())

    # --- A: 05 ile eğitilmiş model, BLOND'un proje sınıfları üzerinde ---
    classes = sorted(base.label.unique())
    clf = OpenSetClassifier(classes, log_idx, heater_p=0.67, seed=0).fit(base[cols].values, base.label.values,
                                                                         base.group.values)
    known = known.assign(cikti=clf.predict(known[cols].values),
                         rf=[classes[k] for k in clf.rf_.predict_proba(known[cols].values).argmax(1)])
    say("\nA. 05 ile eğitilmiş model → BLOND (hiç görmediği cihazlar)")
    a = known.groupby("label").apply(lambda g: pd.Series({
        "acilis": len(g), "cihaz": g.group.nunique(), "rf_dogru": (g.rf == g.name).mean(),
        "cikti_dogru": (g.cikti == g.name).mean(),
        "hiyerarsik": (g.cikti.str.startswith("rezistif ısıtıcı") & (g.name in HEATERS)).mean(),
        "tanimadim": (g.cikti == UNKNOWN).mean()}), include_groups=False).round(3)
    say(a.to_string())
    lap = known[known.label == "laptop"]
    per_dev = lap.groupby("group").apply(lambda g: pd.Series({"acilis": len(g), "rf_dogru": (g.rf == "laptop").mean(),
                                                               "cikti": g.cikti.value_counts().index[0]}),
                                         include_groups=False)
    say("\nLaptoplar cihaz cihaz:\n" + per_dev.to_string())
    yanlis = lap[lap.rf != "laptop"].rf.value_counts()
    if len(yanlis):
        say("Laptop yerine söylenen (RF):", yanlis.to_dict())

    # --- B: BLOND'un proje sınıfları eğitime eklenince ---
    say("\nB. Cihaz bazlı 5 kat × 10 seed (T-01 ile aynı ölçüm)")
    both = pd.concat([base, known[base.columns.intersection(known.columns)]], ignore_index=True)
    res = []
    for name, df in [("05 (T-01)", base), ("05 + BLOND", both)]:
        r = T.summarize(T.evaluate(df, cols, "RF", "cihaz", feature_set="hepsi"))
        r["veri"] = name
        r["laptop_cihaz"] = df[df.label == "laptop"].group.nunique()
        r["laptop_50hz_cihaz"] = df[(df.label == "laptop") & (df.f_grid == 50)].group.nunique()
        res.append(r)
    rb = pd.DataFrame(res).set_index("veri")
    show = ["makro_f1_ort", "makro_f1_std", "dogruluk_50hz_ort", "f1_laptop", "f1_rezistif", "f1_vantilator",
            "laptop_cihaz", "laptop_50hz_cihaz"]
    say(rb[show].round(3).to_string())
    rb.to_csv(RES / "12_blond_egitim.csv")

    # --- C: proje dışı ofis cihazları → "tanımadım" ---
    say("\nC. Proje dışı BLOND cihazları, 05 + BLOND ile eğitilmiş modelle")
    clf2 = OpenSetClassifier(classes, log_idx, heater_p=0.67, seed=0).fit(both[cols].values, both.label.values,
                                                                          both.group.values)
    other = other.assign(cikti=clf2.predict(other[cols].values))
    c = other.groupby("orig_label").apply(lambda g: pd.Series({
        "acilis": len(g), "cihaz": g.group.nunique(), "tanimadim": (g.cikti == UNKNOWN).mean(),
        "en_sik_yanlis": g.cikti[g.cikti != UNKNOWN].value_counts().index[0] if (g.cikti != UNKNOWN).any() else "-"}),
        include_groups=False).sort_values("tanimadim")
    say(c.round(2).to_string())
    say(f"Toplam: {len(other)} açılış, 'tanımadım' oranı {np.mean(other.cikti == UNKNOWN):.2f}")
    c.to_csv(RES / "12_blond_tanimadim.csv")

    # --- A2 ve C2: kararlı kesitler (açılışı olmayan cihazlar da dahil), açılış öznitelikleri olmadan ---
    say("\nA2/C2. Kararlı kesitler (her soket için saatte bir, açılış öznitelikleri yok: 'olceksiz+mutlak')")
    sc = T.FEATURE_SETS["olceksiz+mutlak"]
    s_idx = [sc.index(x) for x in log_feats if x in sc]
    st2 = st.dropna(subset=sc)
    clf3 = OpenSetClassifier(classes, s_idx, heater_p=0.67, seed=0).fit(base[sc].values, base.label.values,
                                                                        base.group.values)
    st2 = st2.assign(cikti=clf3.predict(st2[sc].values),
                     rf=[classes[k] for k in clf3.rf_.predict_proba(st2[sc].values).argmax(1)])
    lap2 = st2[st2.orig_label == "Laptop"]
    d2 = lap2.groupby("group").apply(lambda g: pd.Series({"kesit": len(g), "irms": g.irms.median(),
                                                          "rf_laptop": (g.rf == "laptop").mean(),
                                                          "cikti_laptop": (g.cikti == "laptop").mean(),
                                                          "tanimadim": (g.cikti == UNKNOWN).mean()}),
                                     include_groups=False).round(2)
    say("Laptoplar (kararlı durum, 05 ile eğitilmiş):\n" + d2.to_string())
    say(f"Laptop cihazı: {len(d2)}, RF 'laptop' oranı (kesit): {np.mean(lap2.rf == 'laptop'):.2f}, "
        f"demo çıktısı 'laptop': {np.mean(lap2.cikti == 'laptop'):.2f}, 'tanımadım': {np.mean(lap2.cikti == UNKNOWN):.2f}")
    oth2 = st2[~st2.proje_sinifi.astype(bool)]
    c2 = oth2.groupby("orig_label").apply(lambda g: pd.Series({
        "kesit": len(g), "cihaz": g.group.nunique(), "irms": g.irms.median(), "tanimadim": (g.cikti == UNKNOWN).mean(),
        "en_sik_yanlis": g.cikti[g.cikti != UNKNOWN].value_counts().index[0] if (g.cikti != UNKNOWN).any() else "-"}),
        include_groups=False).sort_values("tanimadim").round(2)
    say("Proje dışı cihazlar (kararlı durum):\n" + c2.to_string())
    say(f"Toplam: {len(oth2)} kesit, 'tanımadım' {np.mean(oth2.cikti == UNKNOWN):.2f}")
    d2.to_csv(RES / "12_blond_laptop_kararli.csv")
    c2.to_csv(RES / "12_blond_tanimadim_kararli.csv")
    ev_dev = known[known.label == "laptop"].groupby("group").apply(
        lambda g: (g.cikti == "laptop").mean(), include_groups=False)
    plot(ev_dev, d2, c2)
    known.to_csv(RES / "12_blond_aktarim.csv", index=False)
    (RES / "12_log.txt").write_text("\n".join(log), encoding="utf-8")


def plot(ev_dev, d2, c2):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    devs = sorted(set(ev_dev.index) | set(d2.index))
    short = [g.split("/", 2)[2] for g in devs]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.3, 1]})
    y = np.arange(len(devs))
    e = [ev_dev.get(g, np.nan) for g in devs]
    k = [d2.cikti_laptop.get(g, np.nan) if g in d2.index else np.nan for g in devs]
    ax[0].barh(y - 0.2, e, 0.4, label="açılıştan karar", color="#4C78A8")
    ax[0].barh(y + 0.2, k, 0.4, label="kararlı durumdan karar", color="#72B7B2")
    ax[0].set_yticks(y, short, fontsize=8)
    ax[0].set_xlim(0, 1.05)
    ax[0].invert_yaxis()
    ax[0].set_xlabel("")
    ax[0].set_title(f"A. Hiç görülmemiş {len(devs)} Alman laptopu: demo çıktısı 'laptop' oranı", fontsize=10)
    ax[0].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
    y2 = np.arange(len(c2))
    ax[1].barh(y2, c2.tanimadim, color="#E45756")
    ax[1].set_yticks(y2, [f"{i} ({int(r.cihaz)} cihaz, {int(r.kesit)} kesit)" for i, r in c2.iterrows()], fontsize=8)
    ax[1].set_xlim(0, 1)
    ax[1].set_xlabel("'tanımadım' oranı (geri kalanı çoğunlukla 'laptop')")
    ax[1].set_title("C. Proje dışı ofis cihazları")
    fig.tight_layout()
    fig.savefig(RES / "12_blond.png", dpi=130)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "kes":
        cut()
    elif cmd == "analiz":
        analyze()
    else:
        print(__doc__)
