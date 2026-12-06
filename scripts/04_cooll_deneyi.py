"""
Deney 09: COOLL – gerçek 50 Hz / 230 V verisinde boru hattı, sınıflandırma ve
açılış fazına duyarlılık

Sorular:
  A) Ön işleme + öznitelik hattı Fransa şebekesinden (230 V / 50 Hz, 100 kHz)
     gelen veride sorunsuz çalışıyor mu?
  B) Hiç görmediği bir cihazı (leave-one-appliance-out) ne kadar doğru tanıyor?
     Rastgele bölme ile cihaz bazlı bölme arasında ne kadar fark var?
  C) COOLL'da her cihaz 20 kez, gerilim periyodunun farklı anlarında (0–19 ms)
     açılmış. Açılış öznitelikleri (D-08) açılış fazına ne kadar duyarlı?
     Gerçek kullanımda kullanıcı fişi rastgele bir anda takacak.
  D) PLAID + WHITED ile eğitilen 3 sınıflı proje modeli (03 deneyi) COOLL'daki
     saç kurutma makinelerini tanıyor mu? (60 Hz → 50 Hz aktarımının üçüncü,
     bağımsız bir veri setinde testi.)

Çalıştırma:
    python scripts/04_cooll_deneyi.py                     (data/ altında otomatik arar)
    python scripts/04_cooll_deneyi.py "data/COOLL Data"   (klasörü elle vermek)
"""

import sys
from multiprocessing import Pool
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import LeaveOneGroupOut, StratifiedKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402
from src import preprocess as pp        # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
SEED = 0
FEATURE_SETS = {
    "olceksiz": ft.SCALE_FREE,
    "olceksiz+mutlak": ft.SCALE_FREE + ft.ABSOLUTE,
    "olceksiz+acilis": ft.SCALE_FREE + ft.TRANSIENT,
    "hepsi": ft.SCALE_FREE + ft.ABSOLUTE + ft.TRANSIENT,
}


# ---------------------------------------------------------------------------
# 1. Öznitelik tablosu
# ---------------------------------------------------------------------------
def turn_on_measures(v_raw, i_raw, fs, p):
    """
    Ölçülen açılış fazı ve anlık tepe oranı.

    acilis_faz_derece : akımın ilk belirdiği an, gerilimin son yükselen sıfır
                        geçişinden kaç derece sonra? (0° = sıfır geçiş,
                        90° = gerilim tepesi)
    anlik_tepe        : açılıştan sonraki ilk 10 periyottaki en büyük |i|,
                        kararlı durumdaki tepe akıma (√2·Irms değil, gerçek
                        tepe) oranı. acilis_tepe periyot RMS'i ile
                        hesaplanıyor; bu ise tek bir örneğe bakıyor.
    """
    n = int(round(fs / 50))
    a = np.abs(i_raw)
    ss_peak = np.median(np.max(np.abs(p.I[p.steady]), axis=1))
    # 1) Kaba: periyot RMS'inin kararlı RMS'in %10'unu ilk aştığı periyot
    #    (transient_features ile aynı tanım).
    # 2) İnce: o periyottan bir önceki sıfır geçişten başlayıp |i|'nin kararlı
    #    tepenin %10'unu ilk aştığı örnek. Tüm kayıtta eşik aramak küçük
    #    akımlı cihazlarda (fan ~0.17 A) gürültü sıçramalarına takılıyordu (D-09).
    rms = np.sqrt(np.mean(p.I ** 2, axis=1))
    ss = np.median(rms[p.steady])
    k = int(np.argmax(rms > 0.1 * ss))
    start = int(p.zc[max(k - 1, 0)])
    rel = np.argmax(a[start:] > 0.1 * ss_peak)
    onset = start + int(rel)
    prev = p.zc[p.zc <= onset]
    if len(prev) and ss_peak > 0:
        period = fs / p.f_est
        faz = float((onset - prev[-1]) / period * 360.0) % 360.0
    else:
        faz = np.nan
    win = a[onset:onset + 10 * n]
    return faz, float(win.max() / ss_peak) if ss_peak > 0 else np.nan


def process_one(rec):
    try:
        p = pp.process_record(rec.v, rec.i, rec.fs, rec.f_grid)
    except ValueError as e:
        return {"rid": rec.rid, "hata": str(e)}
    faz, anlik = turn_on_measures(rec.v, rec.i, rec.fs, p)
    return {"rid": rec.rid, "label": rec.label, "orig_label": rec.orig_label,
            "device": rec.location, "delay_ms": rec.delay_ms,
            "f_est": p.f_est, "steady_ok": p.steady_ok,
            "acilis_faz_derece": faz, "anlik_tepe": anlik,
            **ft.feature_vector(p.v_cycle, p.i_cycle),
            **ft.transient_features(p.I, p.steady, p.f_est)}


def build_table(root):
    cache = OUT / "04_cooll_oznitelikler.csv"
    if cache.exists():
        return pd.read_csv(cache)
    with Pool(2) as pool:
        rows = []
        for k, row in enumerate(pool.imap(process_one, loader.iter_cooll(root), chunksize=4)):
            rows.append(row)
            if (k + 1) % 100 == 0:
                print(f"  {k + 1}/840 kayıt işlendi", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(cache, index=False)
    return df


# ---------------------------------------------------------------------------
# 2. Sınıflandırma (B)
# ---------------------------------------------------------------------------
def rf():
    return RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                  random_state=SEED, n_jobs=2)


def evaluate(df, cols, splitter, groups=None):
    X, y = df[cols].to_numpy(), df["label"].to_numpy()
    pred = np.empty_like(y)
    for tr, te in splitter.split(X, y, groups):
        pred[te] = rf().fit(X[tr], y[tr]).predict(X[te])
    return pred


def classification(df):
    # Tek cihazı olan tipler (PaintStripper, Planer, Router) leave-one-appliance-out'ta
    # öğrenilemez: test edilen cihaz o tipin tek örneği. Bunlar bu bölümde dışarıda.
    n_dev = df.groupby("label").device.nunique()
    keep = n_dev[n_dev >= 2].index
    d = df[df.label.isin(keep)].reset_index(drop=True)
    rows, preds = [], {}
    for name, cols in FEATURE_SETS.items():
        for split, splitter, groups in [
            ("cihaz_bazli", LeaveOneGroupOut(), d["device"]),
            ("rastgele", StratifiedKFold(5, shuffle=True, random_state=SEED), None),
        ]:
            pred = evaluate(d, cols, splitter, groups)
            preds[(name, split)] = pred
            rows.append({"oznitelik": name, "bolme": split,
                         "dogruluk": accuracy_score(d.label, pred),
                         "makro_f1": f1_score(d.label, pred, average="macro")})
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "04_cooll_siniflandirma.csv", index=False)
    return d, res, preds


def plot_confusion(d, pred, title, path):
    labels = sorted(d.label.unique())
    cm = confusion_matrix(d.label, pred, labels=labels)
    cmn = cm / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    for a in range(len(labels)):
        for b in range(len(labels)):
            if cm[a, b]:
                ax.text(b, a, cm[a, b], ha="center", va="center", fontsize=8,
                        color="white" if cmn[a, b] > 0.6 else "black")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Tahmin"), ax.set_ylabel("Gerçek")
    ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 3. Açılış fazına duyarlılık (C)
# ---------------------------------------------------------------------------
def phase_sensitivity(df):
    """Her cihazın 20 kaydında öznitelik ne kadar değişiyor? (değişim katsayısı = std/ort)"""
    def cv(x):
        return float(np.std(x) / np.mean(np.abs(x))) if np.mean(np.abs(x)) > 0 else np.nan
    per_dev = df.groupby(["label", "device"]).agg(
        acilis_tepe_cv=("acilis_tepe", cv), anlik_tepe_cv=("anlik_tepe", cv),
        oturma_s_cv=("oturma_s", cv), thd_cv=("thd", cv),
        acilis_tepe_ort=("acilis_tepe", "mean"), anlik_tepe_ort=("anlik_tepe", "mean"),
        anlik_tepe_min=("anlik_tepe", "min"), anlik_tepe_max=("anlik_tepe", "max"),
    ).reset_index()
    per_type = per_dev.groupby("label")[["acilis_tepe_cv", "anlik_tepe_cv", "oturma_s_cv", "thd_cv"]].median()
    per_dev.to_csv(OUT / "04_acilis_fazi_cihaz.csv", index=False)
    per_type.to_csv(OUT / "04_acilis_fazi_ozet.csv")
    return per_dev, per_type


def plot_phase(df, path):
    # Elektronik kontrollü cihazlar (Lamp_1 dimmer, Vacuum_cleaner_1/5 ve Drill_2
    # yumuşak kalkış) anahtar ne zaman kapanırsa kapansın akımı hep aynı fazda
    # başlatıyor; grafikte faz etkisini görmek için elektroniksiz örnekler seçildi.
    show = {"Lamp_3": "#d1495b", "Hair_drayer_1": "#edae49",
            "Vacuum_cleaner_7": "#00798c", "Drill_1": "#30638e"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharex=True)
    for dev, col in show.items():
        s = df[df.device == dev].sort_values("acilis_faz_derece")
        axes[0].plot(s.acilis_faz_derece, s.anlik_tepe, "o-", color=col, label=dev, ms=4)
        axes[1].plot(s.acilis_faz_derece, s.acilis_tepe, "o-", color=col, label=dev, ms=4)
    axes[0].set_title("Anlık tepe: en büyük |i| / kararlı tepe")
    axes[1].set_title("acilis_tepe: en büyük periyot RMS'i / kararlı RMS")
    for ax in axes:
        ax.set_xlabel("Açılış fazı [derece]  (0 = gerilim sıfır geçişi, 90 = gerilim tepesi)")
        ax.set_xticks(range(0, 361, 45))
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("oran")
    axes[1].legend(fontsize=8)
    fig.suptitle("COOLL: aynı cihaz, gerilim periyodunun farklı anlarında açılınca", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------------------
# 4. PLAID + WHITED → COOLL (D)
# ---------------------------------------------------------------------------
def transfer(df):
    src = OUT / "03_oznitelikler.csv"
    if not src.exists():
        print("03_oznitelikler.csv yok, D bölümü atlandı")
        return None
    tr = pd.read_csv(src)
    tr = tr[tr.steady_ok]
    rows = []
    for name in ["olceksiz", "olceksiz+acilis"]:
        cols = FEATURE_SETS[name]
        t = tr.dropna(subset=cols)
        model = rf().fit(t[cols].to_numpy(), t["label"].to_numpy())
        for lab in ["HairDryer", "Lamp", "PaintStripper"]:
            for dev, g in df[df.label == lab].groupby("device"):
                pred = model.predict(g[cols].to_numpy())
                vc = pd.Series(pred).value_counts()
                rows.append({"oznitelik": name, "cooll_tip": lab, "cihaz": dev, "n": len(g),
                             "pf_ort": g.pf.mean(), "thd_ort": g.thd.mean(),
                             **{f"tahmin_{c}": int(vc.get(c, 0)) for c in ["rezistif", "sac_kurutma", "laptop"]}})
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "04_aktarim_cooll.csv", index=False)
    return res


def plot_transfer(df, path):
    """acilis_tepe: kettle (rezistif) ile saç kurutmayı ayıran fark birkaç yüzde."""
    src = OUT / "03_oznitelikler.csv"
    tr = pd.read_csv(src)
    tr = tr[tr.steady_ok]
    groups = [(f"{d} rezistif", tr[(tr.dataset == d) & (tr.label == "rezistif")].acilis_tepe, "#d1495b")
              for d in ["PLAID", "WHITED"]]
    groups += [(f"{d} saç kurutma", tr[(tr.dataset == d) & (tr.label == "sac_kurutma")].acilis_tepe, "#edae49")
               for d in ["PLAID", "WHITED"]]
    groups += [(f"COOLL {dev.replace('Hair_drayer', 'saç kurutma')}", g.acilis_tepe, "#b07d1a")
               for dev, g in df[df.label == "HairDryer"].groupby("device")]
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    rng = np.random.default_rng(SEED)
    for k, (name, vals, col) in enumerate(groups):
        ax.scatter(vals, k + rng.uniform(-0.18, 0.18, len(vals)), s=10, color=col, alpha=0.6)
        ax.plot([vals.median()] * 2, [k - 0.3, k + 0.3], color="k", lw=1.5)
    ax.set_yticks(range(len(groups)), [g[0] for g in groups])
    ax.set_xlim(0.98, 1.16)
    ax.axvspan(0.98, 1.02, color="#d1495b", alpha=0.08)
    ax.set_xlabel("acilis_tepe  (ilk 10 periyottaki en büyük RMS / kararlı RMS)")
    ax.set_title("Saç kurutmayı kettle'dan ayıran açılış tepesi: yalnızca %1–5", fontsize=10)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------------------
def main(root):
    df = build_table(root)
    bad = df[df.get("hata").notna()] if "hata" in df else pd.DataFrame()
    print(f"Kayıt: {len(df)}, işlenemeyen: {len(bad)}, kararlı blok bulunamayan: {(~df.steady_ok.astype(bool)).sum()}")
    print(f"Şebeke frekansı: {df.f_est.min():.2f}–{df.f_est.max():.2f} Hz")
    print(df.groupby("label").agg(cihaz=("device", "nunique"), kayit=("rid", "size"),
                                  irms=("irms", "median"), pf=("pf", "median"), thd=("thd", "median"),
                                  acilis_tepe=("acilis_tepe", "median")).round(3))

    print("\n--- B) Sınıflandırma (9 tip, en az 2 cihazı olanlar) ---")
    d, res, preds = classification(df)
    print(res.round(3).to_string(index=False))
    plot_confusion(d, preds[("hepsi", "cihaz_bazli")],
                   "COOLL, leave-one-appliance-out, tüm öznitelikler (RF)",
                   OUT / "04_cooll_karisiklik.png")

    print("\n--- C) Açılış fazına duyarlılık (cihaz içi değişim katsayısı, tip medyanı) ---")
    per_dev, per_type = phase_sensitivity(df)
    print(per_type.round(3))
    def cstd(x):
        z = np.exp(1j * np.deg2rad(x))
        return float(np.rad2deg(np.sqrt(-2 * np.log(max(abs(z.mean()), 1e-9)))))
    fixed = df.groupby("device").acilis_faz_derece.agg(cstd)
    print("Akımı hep aynı fazda başlatan (elektronik kontrollü) cihazlar, faz yayılımı < 5°:",
          fixed[fixed < 5].round(1).to_dict())
    print("\nAnlık tepe aralığı (cihaz başına min–max), seçme cihazlar:")
    print(per_dev[["device", "anlik_tepe_min", "anlik_tepe_max", "acilis_tepe_ort", "acilis_tepe_cv"]]
          .groupby(per_dev.label).head(1).round(2).to_string(index=False))
    plot_phase(df, OUT / "04_acilis_fazi.png")
    # 50 Hz'de 1 ms = 18°. Gecikme açılış fazını belirliyorsa (faz − 18·gecikme)
    # cihaz içinde sabit kalmalı. Dairesel ortalama ve yayılım (derece):
    res = np.deg2rad(df.acilis_faz_derece - 18 * df.delay_ms)
    ok = res.notna()
    z = np.exp(1j * res[ok])
    R = np.abs(z.mean())
    print(f"faz − 18°×gecikme: dairesel ortalama {np.rad2deg(np.angle(z.mean())) % 360:.0f}°, "
          f"dairesel std {np.rad2deg(np.sqrt(-2 * np.log(R))):.0f}°, ölçülemeyen {(~ok).sum()} kayıt")
    print("Ölçülen açılış fazının 45°'lik dilimlere dağılımı:",
          np.histogram(df.acilis_faz_derece.dropna(), bins=range(0, 361, 45))[0].tolist())

    print("\n--- D) PLAID + WHITED (3 sınıf) → COOLL ---")
    tres = transfer(df)
    if tres is not None:
        print(tres.round(3).to_string(index=False))
        plot_transfer(df, OUT / "04_acilis_tepe_karsilastirma.png")


if __name__ == "__main__":
    # Yol verilmezse data/ altında COOLL klasörü otomatik aranır (loader.find_cooll_dirs).
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data")
