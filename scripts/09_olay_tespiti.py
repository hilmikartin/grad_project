"""
D-12 · Olay tespiti: cihaz ne zaman takıldı, ne zaman çıkarıldı?

Soru: Canlı demoda sınıflandırıcıya "yeni cihaz geldi, şu periyotlara bak" diyecek
bir dedektör ne kadar hızlı ve ne kadar az yanlış alarmla çalışır? CUSUM, tek
periyotluk basit eşikten daha iyi mi?

Veri: üç veri setinin ham kayıtlarının periyot RMS dizileri.
  - Açma olayları: PLAID ve WHITED kayıtları cihaz kapalıyken başlıyor.
  - Kapama olayları: COOLL kayıtları cihaz açıkken bitiyor (trim=False).
  - Yanlış alarm: kaydın geri kalanı. Kayıt kapalı başlamıyorsa (PLAID laptopların
    bir kısmı) bütün kayıt "olay yok" bölgesi; orada her alarm yanlış alarm.
"Doğru cevap" (oracle_events) kaydın tamamına bakılarak geriye dönük bulunuyor.

Çalıştırma:  python scripts/09_olay_tespiti.py        (ilk sefer ~10 dk, sonra önbellekten ~1 dk)
             python scripts/09_olay_tespiti.py --yeniden

Çıktılar (results/): 09_rms.npz (önbellek, git'e girmez), 09_kayitlar.csv, 09_tarama.csv,
09_calisma_noktasi.csv, 09_sinif_bazinda.csv, 09_takas.png, 09_ornekler.png, 09_log.txt
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import events as E   # noqa: E402
from src import loader        # noqa: E402

DATA = ROOT / "data"
OUT = ROOT / "results"
CACHE = OUT / "09_rms.npz"
TOL = 3          # periyot; kestirilen başlangıç gerçek anın bu kadar yakınındaysa "doğru"
MAX_DELAY = 25   # periyot; daha geç alarm "kaçırıldı" sayılır (0.5 s)

PLAID_GROUPS = [["Heater", "Hairdryer", "Laptop"], ["Fan", "Incandescent Light Bulb", "Vacuum"],
                ["Air Conditioner", "Compact Fluorescent Lamp", "Fridge", "Microwave", "Washing Machine"]]


# ---------------------------------------------------------------------------
# 1. Periyot RMS dizileri
# ---------------------------------------------------------------------------
def _rms_job(r):
    return (r.label, r.location, r.f_grid, E.cycle_rms_blocks(r.i, r.fs, r.f_grid).astype(np.float32))


def _jobs():
    for g in PLAID_GROUPS:
        for r in loader.load_plaid(DATA / "6170897.zip", labels=g):
            yield "PLAID", r
    for r in loader.iter_whited(DATA / "whited_ana_kayitlar.zip"):
        yield "WHITED", r
    for r in loader.iter_cooll(DATA, trim=False):
        yield "COOLL", r


def build_cache(rebuild=False):
    if CACHE.exists() and not rebuild:
        z = np.load(CACHE, allow_pickle=True)
        return pd.DataFrame({"dataset": z["dataset"], "label": z["label"], "group": z["group"],
                             "f_grid": z["f_grid"]}), list(z["rms"])
    meta, series = [], []
    gen = ((ds, r) for ds, r in _jobs())
    with Pool(2) as pool:
        it = pool.imap(_rms_job, gen_tee(gen, meta), chunksize=4)
        for k, (lab, loc, fg, rms) in enumerate(it):
            series.append(rms)
            if (k + 1) % 500 == 0:
                print(f"  {k + 1} kayıt", flush=True)
    df = pd.DataFrame(meta)
    np.savez_compressed(CACHE, dataset=df.dataset.values, label=df.label.values, group=df.group.values,
                        f_grid=df.f_grid.values, rms=np.array(series, dtype=object))
    return df, series


def gen_tee(gen, meta):
    """İşçilere kaydı gönderirken üst bilgiyi ana süreçte topla."""
    for ds, r in gen:
        meta.append({"dataset": ds, "label": r.label, "group": f"{ds}/{r.location}", "f_grid": r.f_grid})
        yield r


# ---------------------------------------------------------------------------
# 2. Değerlendirme
# ---------------------------------------------------------------------------
def evaluate(det, df, series, truth):
    """
    Her kayıtta dedektörü çalıştır, gerçek olaylarla eşleştir.
    Eşleşme: kestirilen başlangıç gerçek anın ±TOL periyodu içinde ve alarm ≤ MAX_DELAY periyot sonra.
    Dönüş: kayıt bazında satırlar (olay başına).
    """
    hits, fas = [], []
    for k, rms in enumerate(series):
        evs = det.run(E.to_log(rms))
        used = set()
        for t, kind in truth[k]:
            best = None
            for j, e in enumerate(evs):
                if j in used:
                    continue
                if abs(e.onset - t) <= TOL and -TOL <= e.alarm - t <= MAX_DELAY:
                    best = j
                    break
            if best is None:
                hits.append({"rec": k, "kind": kind, "found": False})
            else:
                used.add(best)
                e = evs[best]
                hits.append({"rec": k, "kind": kind, "found": True, "delay": max(e.alarm - t, 0),
                             "onset_err": e.onset - t, "kind_ok": e.kind == kind,
                             "settle": (e.settled - t) if e.settled >= 0 else np.nan})
        for j, e in enumerate(evs):
            if j not in used:
                fas.append({"rec": k, "kind": e.kind, "alarm": e.alarm})
    return pd.DataFrame(hits), pd.DataFrame(fas, columns=["rec", "kind", "alarm"])


def summarize(h, fa, df, series):
    hours = sum(len(s) / df.f_grid.iat[k] for k, s in enumerate(series)) / 3600
    row = {}
    for kind in ["acma", "kapama"]:
        hk = h[h.kind == kind]
        row[f"yakalama_{kind}"] = hk.found.mean()
        row[f"gecikme_{kind}_ms"] = (hk.delay / df.f_grid.values[hk.rec]).mean() * 1000 if hk.found.any() else np.nan
    found = h[h.found]
    row["baslangic_hatasi_ort"] = found.onset_err.abs().mean()
    row["tur_dogru"] = found.kind_ok.mean()
    row["yanlis_alarm_saat"] = len(fa) / hours
    row["yanlis_acma_kapama_saat"] = fa.kind.isin(["acma", "kapama"]).sum() / hours if len(fa) else 0.0
    row["saat"] = hours
    return row


def sweep(df, series, truth):
    rows = []
    for nu in [0.05, 0.1, 0.2, 0.5]:
        for h in [0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 2.0]:
            hh, fa = evaluate(E.CusumDetector(nu=nu, h=h), df, series, truth)
            rows.append({"dedektor": "CUSUM", "nu": nu, "h": h, **summarize(hh, fa, df, series)})
        print(f"  CUSUM ν={nu} tamam", flush=True)
    for h in [0.1, 0.2, 0.3, 0.5, 0.8, 1.2, 2.0]:
        hh, fa = evaluate(E.ThresholdDetector(nu=0.1, h=h), df, series, truth)
        rows.append({"dedektor": "tek periyot eşiği", "nu": 0.1, "h": h, **summarize(hh, fa, df, series)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 3. Grafikler
# ---------------------------------------------------------------------------
def plot_tradeoff(sw, chosen, path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    styles = {("CUSUM", 0.05): ("#7FB3D5", "o"), ("CUSUM", 0.1): ("#1F618D", "o"),
              ("CUSUM", 0.2): ("#0B3C5D", "o"), ("CUSUM", 0.5): ("#0F6E56", "o"),
              ("tek periyot eşiği", 0.1): ("#d1495b", "s")}
    for (d, nu), g in sw.groupby(["dedektor", "nu"]):
        col, m = styles[(d, nu)]
        lab = f"{d}, ν={nu}" if d == "CUSUM" else d
        g = g.sort_values("h")
        axes[0].plot(g.yanlis_alarm_saat, g.yakalama_acma, marker=m, color=col, label=lab)
        axes[1].plot(g.yanlis_alarm_saat, g.gecikme_acma_ms, marker=m, color=col, label=lab)
        for _, r in g.iterrows():
            axes[0].annotate(f"{r.h:g}", (r.yanlis_alarm_saat, r.yakalama_acma), fontsize=6,
                             xytext=(3, 3), textcoords="offset points", color=col)
    c = chosen
    axes[0].scatter(c.yanlis_alarm_saat, c.yakalama_acma, s=160, facecolor="none", edgecolor="k", lw=1.5, zorder=5)
    axes[1].scatter(c.yanlis_alarm_saat, c.gecikme_acma_ms, s=160, facecolor="none", edgecolor="k", lw=1.5, zorder=5)
    for ax in axes:
        ax.set_xscale("symlog", linthresh=1)
        ax.set_xlabel("Yanlış alarm / saat (olay olmayan yerde verilen alarm)")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("Açma olaylarını yakalama oranı")
    axes[1].set_ylabel("Ortalama gecikme [ms]")
    axes[0].set_title("Yakalama ↔ yanlış alarm (sayılar: eşik h)", fontsize=10)
    axes[1].set_title("Gecikme ↔ yanlış alarm", fontsize=10)
    axes[0].legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_examples(df, series, det, picks, path):
    fig, axes = plt.subplots(len(picks), 1, figsize=(10, 2.1 * len(picks)), sharex=False)
    for ax, (k, title) in zip(axes, picks):
        rms = series[k]
        t = np.arange(len(rms)) / df.f_grid.iat[k]
        ax.plot(t, rms, color="#444", lw=1)
        for e in det.run(E.to_log(rms)):
            col = {"acma": "#0F6E56", "kapama": "#d1495b", "degisim": "#D98C1F"}[e.kind]
            ax.axvline(e.onset / df.f_grid.iat[k], color=col, lw=1.5)
            if e.settled >= 0:
                ax.axvspan(e.onset / df.f_grid.iat[k], e.settled / df.f_grid.iat[k], color=col, alpha=0.12)
            ax.text(e.onset / df.f_grid.iat[k], ax.get_ylim()[1] * 0.85 if ax.get_ylim()[1] > 0 else 0,
                    f" {e.kind}", color=col, fontsize=8)
        ax.set_ylabel("I_rms [A]")
        ax.set_title(title, fontsize=9, loc="left")
    axes[-1].set_xlabel("zaman [s]  (çizgi: olay anı, gölge: oturma süresi = açılış bölümü)")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yeniden", action="store_true")
    args = ap.parse_args()
    pd.set_option("display.width", 200)

    df, series = build_cache(args.yeniden)
    truth = [E.oracle_events(s.astype(float)) for s in series]
    df["olay_sayisi"] = [len(t) for t in truth]
    df["acma"] = [any(k == "acma" for _, k in t) for t in truth]
    df["kapama"] = [any(k == "kapama" for _, k in t) for t in truth]
    df["sure_s"] = [len(s) / df.f_grid.iat[k] for k, s in enumerate(series)]
    df.to_csv(OUT / "09_kayitlar.csv", index=False)
    print(f"{len(df)} kayıt, {df.sure_s.sum() / 3600:.2f} saat; açma olayı {df.acma.sum()}, "
          f"kapama olayı {df.kapama.sum()}; olaysız kayıt {(df.olay_sayisi == 0).sum()}")
    print(df.groupby("dataset")[["acma", "kapama"]].sum().to_string())

    sw = sweep(df, series, truth)
    sw.to_csv(OUT / "09_tarama.csv", index=False)
    print("\nTarama (açma yakalama, gecikme, yanlış alarm/saat):")
    print(sw[["dedektor", "nu", "h", "yakalama_acma", "yakalama_kapama", "gecikme_acma_ms",
              "yanlis_alarm_saat", "yanlis_acma_kapama_saat"]].round(3).to_string(index=False))

    # Çalışma noktası: açma yakalamada en iyiden en fazla 1 puan geride kalan ayarlar içinde
    # yanlış alarmı en az olan. (Yakalanamayan olayların çoğu ölçüm tabanının altındaki
    # küçük yükler ya da "doğru cevabın" belirsiz olduğu kayıtlar; bkz. log.)
    # İki dedektör de aynı kuralla: yakalamada en iyiden en fazla 1 puan geride, yanlış alarmı en az.
    best = sw.yakalama_acma.max()
    ok = sw[sw.yakalama_acma >= best - 0.01].sort_values(["yanlis_alarm_saat", "gecikme_acma_ms"])
    cus_best = ok[ok.dedektor == "CUSUM"].iloc[0]
    thr_best = ok[ok.dedektor != "CUSUM"].iloc[0]
    chosen = ok.iloc[0]
    pd.DataFrame([cus_best, thr_best]).to_csv(OUT / "09_calisma_noktasi.csv", index=False)
    print(f"\nEn iyi CUSUM: ν={cus_best.nu}, h={cus_best.h}")
    print(cus_best.to_string())
    print(f"\nEn iyi tek periyot eşiği: h={thr_best.h}")
    print(thr_best.to_string())
    print(f"\nSeçilen (demo): {chosen.dedektor}, h={chosen.h}")

    # Seçilen ayarla sınıf bazında
    det = (E.CusumDetector(nu=float(chosen.nu), h=float(chosen.h)) if chosen.dedektor == "CUSUM"
           else E.ThresholdDetector(h=float(chosen.h)))
    hh, fa = evaluate(det, df, series, truth)
    hh["label"] = df.label.values[hh.rec]
    hh["dataset"] = df.dataset.values[hh.rec]
    fa["label"] = df.label.values[fa.rec] if len(fa) else []
    fa["dataset"] = df.dataset.values[fa.rec] if len(fa) else []
    hrs = df.groupby(["dataset", "label"]).sure_s.sum() / 3600
    by = (hh.groupby(["dataset", "label"]).agg(olay=("found", "size"), yakalama=("found", "mean"),
                                                 oturma_periyot=("settle", "median"))
          .join(fa.groupby(["dataset", "label"]).size().rename("yanlis_alarm"), how="outer")
          .join(hrs.rename("saat"), how="outer").fillna({"yanlis_alarm": 0}))
    by["yanlis_alarm_saat"] = by.yanlis_alarm / by.saat
    by.to_csv(OUT / "09_sinif_bazinda.csv")
    print("\nEn çok yanlış alarm veren tipler (seçilen ayar):")
    print(by.sort_values("yanlis_alarm", ascending=False).head(12).round(2).to_string())
    print("\nKaçırılan olaylar:")
    print(hh[~hh.found].groupby(["dataset", "label", "kind"]).size().to_string())
    print("\nYanlış alarm türleri:", fa.kind.value_counts().to_dict() if len(fa) else {})

    # Akım seviyesine göre: sorun küçük yüklerde mi?
    level = np.array([np.median(np.sort(s)[len(s) // 2:]) for s in series])
    bins = [0, 0.05, 0.2, 1.0, np.inf]
    names = ["< 50 mA", "50–200 mA", "0.2–1 A", "> 1 A"]
    df["seviye"] = pd.cut(level, bins, labels=names)
    hh["seviye"] = df.seviye.values[hh.rec]
    fa["seviye"] = df.seviye.values[fa.rec] if len(fa) else []
    lv = (hh.groupby("seviye", observed=False).agg(olay=("found", "size"), yakalama=("found", "mean"))
          .join(fa.groupby("seviye", observed=False).size().rename("yanlis_alarm"))
          .join(fa[fa.kind != "degisim"].groupby("seviye", observed=False).size().rename("yanlis_acma_kapama"))
          .join((df.groupby("seviye", observed=False).sure_s.sum() / 3600).rename("saat")))
    lv["yanlis_alarm_saat"] = lv.yanlis_alarm / lv.saat
    lv["yanlis_acma_kapama_saat"] = lv.yanlis_acma_kapama / lv.saat
    lv["kayit"] = df.groupby("seviye", observed=False).size()
    lv.to_csv(OUT / "09_seviye.csv")
    print("\nAçık durumdaki akım seviyesine göre (seçilen ayar):")
    print(lv.round(3).to_string())
    proj = df.label.isin(list(loader.PLAID_TO_PROJECT) + list(loader.WHITED_TO_PROJECT)
                         + list(loader.COOLL_TO_PROJECT))
    hp, fp = hh[proj.values[hh.rec]], fa[proj.values[fa.rec]] if len(fa) else fa
    hrs_p = df[proj].sure_s.sum() / 3600
    print(f"\nYalnız proje sınıflarının kayıtları ({proj.sum()} kayıt, {hrs_p:.2f} saat): "
          f"açma yakalama {hp[hp.kind == 'acma'].found.mean():.3f}, kapama {hp[hp.kind == 'kapama'].found.mean():.3f}, "
          f"yanlış alarm/saat {len(fp) / hrs_p:.1f} (açma/kapama türünde {(fp.kind != 'degisim').sum() / hrs_p:.1f})")
    print(f"\nOturma süresi (açma, periyot): medyan {hh[(hh.kind == 'acma') & hh.found].settle.median():.0f}, "
          f"%90 {hh[(hh.kind == 'acma') & hh.found].settle.quantile(0.9):.0f}, "
          f"oturmayan {hh[(hh.kind == 'acma') & hh.found].settle.isna().mean():.3f}")

    plot_tradeoff(sw, chosen, OUT / "09_takas.png")
    picks = []
    for ds, lab in [("WHITED", "Kettle"), ("PLAID", "Laptop"), ("COOLL", "VacuumCleaner"), ("COOLL", "Drill")]:
        cand = df[(df.dataset == ds) & (df.label == lab) & (df.olay_sayisi > 0)]
        if len(cand):
            picks.append((int(cand.index[0]), f"{ds} · {lab}"))
    plot_examples(df, series, det, picks, OUT / "09_ornekler.png")


if __name__ == "__main__":
    main()
