"""
05 · Altı sınıflı öznitelik tablosu (todo.md Bölüm 0, iş A'nın ilk adımı)

Üç veri setindeki kayıtları ortak 6 proje sınıfına eşler, hepsini aynı ön işleme
hattından geçirir ve tek bir tablo yazar. train.py bu tabloyu okuyacak.

  rezistif     PLAID Heater · WHITED Kettle
  sac_kurutma  PLAID Hairdryer · WHITED HairDryer · COOLL Hair_drayer
  laptop       PLAID Laptop · WHITED Laptop
  vantilator   PLAID Fan · WHITED Fan · COOLL Fan
  akkor_ampul  PLAID Incandescent Light Bulb · WHITED LightBulb · COOLL Lamp_3, Lamp_4
  supurge      PLAID Vacuum · WHITED VacuumCleaner · COOLL Vacuum_cleaner

Eşleme ve dışarıda bırakılanların gerekçesi: src/loader.py → PROJECT_CLASSES_6.

Çıktılar:
  results/05_oznitelikler_6sinif.csv   kayıt başına bir satır (öznitelikler + grup bilgisi)
  results/05_sinif_ozeti.csv           sınıf × veri seti: cihaz/ev ve kayıt sayıları
  results/05_oznitelik_uzayi.png       iki öznitelik düzleminde 6 sınıf
  results/05_periyotlar.npz            her satırın temsilci periyodu (v, i; 256 örnek).
                                       Yeni bir öznitelik (rezistif artık, V-I) bütün
                                       hattı yeniden çalıştırmadan buradan hesaplanır.
                                       .npz git'e girmez; --yeniden ile üretilir.

Çalıştırma:
    python scripts/05_veri_tablosu.py            (data/ altındaki dosyaları kullanır)
    python scripts/05_veri_tablosu.py --yeniden  (önbelleği silip baştan hesaplar)
"""

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402
from src import preprocess as pp        # noqa: E402

DATA = ROOT / "data"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
TABLE = OUT / "05_oznitelikler_6sinif.csv"
CYCLES = OUT / "05_periyotlar.npz"

COLORS = {"rezistif": "#d1495b", "sac_kurutma": "#edae49", "laptop": "#00798c",
          "vantilator": "#30638e", "akkor_ampul": "#8f2d56", "supurge": "#5b8e7d"}
MARKERS = {"PLAID": "o", "WHITED": "s", "COOLL": "^"}


# ---------------------------------------------------------------------------
# 1. Bir kaydı işle
# ---------------------------------------------------------------------------
def process_one(job):
    """job = (veri seti, proje sınıfı, Record). (satır, v_cycle, i_cycle) döndürür."""
    dataset, label, r = job
    try:
        p = pp.process_record(r.v, r.i, r.fs, r.f_grid)
    except ValueError as e:                      # sıfır geçiş bulunamadı vb.
        nan = np.full(256, np.nan)
        return ({"dataset": dataset, "label": label, "orig_label": r.label,
                 "group": f"{dataset}/{r.location}", "rid": r.rid, "hata": str(e)}, nan, nan)
    return ({"dataset": dataset, "label": label, "orig_label": r.label,
            "group": f"{dataset}/{r.location}", "rid": r.rid,
            "region": getattr(r, "region", "ABD" if dataset == "PLAID" else "FR"),
            "f_grid": r.f_grid, "delay_ms": getattr(r, "delay_ms", np.nan),
            "steady_ok": p.steady_ok, "f_est": p.f_est,
            **ft.feature_vector(p.v_cycle, p.i_cycle),
            **ft.transient_features(p.I, p.steady, p.f_est)}, p.v_cycle, p.i_cycle)


def jobs():
    """Üç veri setinden (veri seti, proje sınıfı, kayıt) üçlüleri sırayla üretir."""
    plaid = DATA / "6170897.zip"
    # PLAID önbelleği etiket kümesine göre ayrı dosyalarda tutuluyor. Eski 3 sınıflı
    # önbellek yeniden kullanılsın diye iki grupta okunuyor.
    for group in (["Heater", "Hairdryer", "Laptop"], ["Fan", "Incandescent Light Bulb", "Vacuum"]):
        for r in loader.load_plaid(plaid, labels=group):
            yield "PLAID", loader.project_label("PLAID", r.label), r

    whited = DATA / "whited_ana_kayitlar.zip"
    for r in loader.iter_whited(whited, labels=list(loader.WHITED_TO_PROJECT)):
        yield "WHITED", loader.project_label("WHITED", r.label), r

    for r in loader.iter_cooll(DATA, labels=list(loader.COOLL_TO_PROJECT)):
        lab = loader.project_label("COOLL", r.label, r.location)
        if lab is not None:
            yield "COOLL", lab, r


def build_table(rebuild=False):
    if TABLE.exists() and CYCLES.exists() and not rebuild:
        return pd.read_csv(TABLE)
    rows, vs, is_ = [], [], []
    with Pool(2) as pool:
        for k, (row, vc, ic) in enumerate(pool.imap(process_one, jobs(), chunksize=2)):
            rows.append(row)
            vs.append(vc)
            is_.append(ic)
            if (k + 1) % 100 == 0:
                print(f"  {k + 1} kayıt işlendi", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(TABLE, index=False)
    np.savez_compressed(CYCLES, v=np.array(vs), i=np.array(is_),
                        dataset=df.dataset.to_numpy(), rid=df.rid.to_numpy())
    return df



# ---------------------------------------------------------------------------
# 2. Özet: her sınıfta kaç bağımsız cihaz var?
# ---------------------------------------------------------------------------
def class_summary(df):
    """
    Cihaz bazlı değerlendirmede asıl sayı kayıt değil, grup (cihaz ya da ev) sayısı.
    Bir sınıfta 2 cihaz varsa, model o sınıfı test ederken yalnızca 1 cihazla
    eğitilmiş olur.
    """
    d = df[df.get("hata").isna()] if "hata" in df else df
    tab = d.groupby(["label", "dataset"]).agg(grup=("group", "nunique"), kayit=("rid", "size"))
    wide = tab.unstack("dataset").fillna(0).astype(int)
    wide.columns = [f"{ds}_{c}" for c, ds in wide.columns]
    for c in ["grup", "kayit"]:
        wide[f"toplam_{c}"] = wide[[k for k in wide.columns if k.endswith(c)]].sum(axis=1)
    hz50 = d[d.f_grid == 50].groupby("label").agg(grup_50hz=("group", "nunique"))
    wide = wide.join(hz50).fillna(0).astype(int)
    wide["kararli_blok_yok"] = d.groupby("label").steady_ok.apply(lambda s: int((~s.astype(bool)).sum()))
    order = [c for c in loader.PROJECT_CLASSES_6 if c in wide.index]
    wide = wide.loc[order]
    wide.to_csv(OUT / "05_sinif_ozeti.csv")
    return wide


# ---------------------------------------------------------------------------
# 3. Öznitelik uzayı: altı sınıf nerede duruyor?
# ---------------------------------------------------------------------------
def plot_space(df, path):
    d = df[df.steady_ok.astype(bool)] if "steady_ok" in df else df
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    panels = [("thd", "pf", "THD (log)", "Güç faktörü (PF)", True, False),
              ("h3_oran", "acilis_tepe", "3. harmonik / temel (log)", "Açılış tepesi (log)", True, True)]
    for ax, (x, y, xl, yl, lx, ly) in zip(axes, panels):
        for lab in loader.PROJECT_CLASSES_6:
            for ds, mk in MARKERS.items():
                s = d[(d.label == lab) & (d.dataset == ds)]
                if len(s):
                    ax.scatter(s[x].clip(lower=1e-3), s[y].clip(lower=1e-2) if ly else s[y],
                               s=10, alpha=0.5, marker=mk, color=COLORS[lab],
                               label=lab if ds == "PLAID" else None)
        ax.set_xscale("log" if lx else "linear")
        ax.set_yscale("log" if ly else "linear")
        ax.set_xlabel(xl), ax.set_ylabel(yl)
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8, markerscale=2, loc="lower left")
    axes[1].text(0.99, 0.01, "○ PLAID   □ WHITED   △ COOLL", transform=axes[1].transAxes,
                 ha="right", va="bottom", fontsize=8)
    fig.suptitle("Altı sınıf, iki öznitelik düzleminde (her nokta bir kayıt)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yeniden", action="store_true", help="önbelleği yok say, baştan hesapla")
    args = ap.parse_args()

    df = build_table(rebuild=args.yeniden)
    n_err = int(df["hata"].notna().sum()) if "hata" in df else 0
    print(f"Toplam {len(df)} kayıt, işlenemeyen {n_err}")
    if n_err:
        print(df[df["hata"].notna()][["dataset", "orig_label", "group", "rid", "hata"]].to_string(index=False))

    print("\nSınıf özeti (grup = cihaz ya da ev):")
    print(class_summary(df).to_string())

    plot_space(df, OUT / "05_oznitelik_uzayi.png")
    print(f"\nYazıldı: {TABLE.name}, 05_sinif_ozeti.csv, 05_oznitelik_uzayi.png")


if __name__ == "__main__":
    main()
