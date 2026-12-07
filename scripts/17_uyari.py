"""
T-08: Isıtıcı güvenliği uyarılarının simülatörde ölçülmesi.

Senaryolar (her biri 3 tohum, görülmemiş cihazlar):
  kettle_normal   iki kez kaynatma, aralarında 5 dk       → uyarı beklenmez, "kettle'a benziyor"
  sac_kurutma     7 dk kesintisiz                          → uyarı beklenmez
  utu_kisa        5 dk ütü (bir gömlek)                    → uyarı beklenmez, "ütüye benziyor"
  utu_unutulmus   40 dk ütü, termostat döngüleri           → R2 ~30. dakikada
  isitici         40 dk oda ısıtıcısı, uzun döngüler       → R2 ~30. dakikada, "oda ısıtıcısına benziyor"
  kesintisiz      15 dk hiç kapanmayan ısıtıcı             → R1 ~10. dakikada
  isitici_degil   laptop, vantilatör, süpürge (toplam 25 dk) → ısıtıcı uyarısı beklenmez

Not: Simülatörde "ütü" ve "ısıtıcı", veri setindeki bir rezistif kaydın termostat desenine göre
açılıp kapatılmasıyla taklit ediliyor (simulator.THERMO). Gerçek ütü ve ısıtıcı kayıtlarımız
gelince süreler ve eşikler onlarla güncellenecek.

Çalıştırma:  python scripts/17_uyari.py      (~6 dk)
Çıktılar:    results/17_uyari.csv, 17_uyari.png, 17_log.txt
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import simulator as S, train as T  # noqa: E402
from src.hardware import Board  # noqa: E402
from src.live import LivePipeline, holdout_groups, replay, train_model  # noqa: E402
from src.receiver import Stream  # noqa: E402

RES = ROOT / "results"
N, F = 256, 50
SCEN = {
    "kettle_normal": ("bos:5,rezistif:180,bos:300,rezistif:150,bos:5", None),
    "sac_kurutma": ("bos:5,sac_kurutma:420,bos:5", None),
    "utu_kisa": ("bos:5,utu:300,bos:5", None),
    "utu_unutulmus": ("bos:5,utu:2400,bos:5", "R2"),
    "isitici": ("bos:5,isitici:2400,bos:5", "R2"),
    "kesintisiz": ("bos:5,rezistif:900,bos:5", "R1"),
    "isitici_degil": ("bos:5,laptop:600,bos:5,vantilator:600,bos:5,supurge:300,bos:5", None),
}
SEEDS = range(3)
LOG: list[str] = []


def log(s=""):
    print(s)
    LOG.append(str(s))


def run_one(name, scen, clf, pool, seed, keep_rms=False):
    segs = []
    pk = [p for _, p in S.packets(S.cycles(S.parse_scenario(scen), pool, seed, segments=segs), Board(seed=seed))]
    pipe = LivePipeline(clf)
    msgs = replay(pk, pipe, printer=None)
    on = [s for s in segs if s.label != "bos"]
    warn = [m for m in msgs if m.kind == "uyari"]
    r1 = [m.t for m in warn if "hiç kapanmadan" in m.text]
    r2 = [m.t for m in warn if "termostatla" in m.text]
    eps = pipe.watch.episodes
    heat_on = [s for s in on if s.label in ("rezistif", "sac_kurutma")]
    row = {"senaryo": name, "seed": seed, "gercek_acilma": len(on), "gercek_isitici_acilma": len(heat_on),
           "oturum": len(eps), "dongu_toplam": sum(e.cycles for e in eps),
           "ilk_R1_dk": r1[0] / 60 if r1 else np.nan, "ilk_R2_dk": r2[0] / 60 if r2 else np.nan,
           "uyari_sayisi": len(warn),
           "davranis": " | ".join(m.text.split("· ")[-1] for m in msgs if m.text.startswith("Isıtıcı oturumu bitti")),
           "cihaz": ", ".join(sorted({s.group for s in on})),
           "cevaplar": ", ".join(sorted({m.label for m in msgs if m.kind == "takildi"}))}
    rms = None
    if keep_rms:
        st = Stream()
        for q in pk:
            st.add(q)
        ii, _, _ = st.arrays()
        k = len(ii) // N
        rms = (np.sqrt(np.mean(ii[: k * N].reshape(k, N) ** 2, 1)), msgs)
    return row, rms


def main():
    df = T.load_table()
    rows, keep = [], {}
    for seed in SEEDS:
        hold = holdout_groups(df, 2, seed)
        clf = train_model(hold, seed)
        pool = S.ClipPool(groups=hold, seed=seed)
        for name, (scen, _) in SCEN.items():
            t0 = time.time()
            row, rms = run_one(name, scen, clf, pool, seed, keep_rms=(seed == 0 and name in ("utu_unutulmus", "isitici")))
            rows.append(row)
            if rms is not None:
                keep[name] = rms
            print(f"  tohum {seed} {name}: {time.time() - t0:.0f} s")
    r = pd.DataFrame(rows)
    r.to_csv(RES / "17_uyari.csv", index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 90)
    log("Senaryo başına (3 tohum):")
    for name, (scen, beklenen) in SCEN.items():
        g = r[r.senaryo == name]
        log(f"\n== {name}  ({scen})  beklenen uyarı: {beklenen or 'yok'}")
        log(g[["seed", "gercek_isitici_acilma", "oturum", "dongu_toplam", "ilk_R1_dk", "ilk_R2_dk",
               "uyari_sayisi", "cevaplar"]].round(1).to_string(index=False))
        for d in g.davranis:
            log(f"   davranış: {d}")
    yanlis = r[r.senaryo.isin([k for k, (_, b) in SCEN.items() if b is None])].uyari_sayisi.sum()
    kacan = sum(1 for k, (_, b) in SCEN.items() if b for _, x in r[r.senaryo == k].iterrows()
                if np.isnan(x[f"ilk_{b}_dk"]))
    log(f"\nÖzet: uyarı beklenmeyen senaryolarda yanlış uyarı = {yanlis}; "
        f"uyarı beklenen {3 * sum(1 for _, b in SCEN.values() if b)} koşuda kaçan uyarı = {kacan}")
    (RES / "17_log.txt").write_text("\n".join(LOG), encoding="utf-8")

    fig, axes = plt.subplots(2, 1, figsize=(11, 5), sharex=True)
    for ax, name, title in zip(axes, ["utu_unutulmus", "isitici"],
                               ["Açık unutulmuş ütü (simülasyon: termostat 15–45 s açık, 20–60 s kapalı)",
                                "Oda ısıtıcısı (simülasyon: termostat 2–5 dk açık, 1–3 dk kapalı)"]):
        rms, msgs = keep[name]
        ax.plot(np.arange(len(rms)) / F / 60, rms, color="black", lw=0.6)
        for m in msgs:
            if m.kind == "uyari":
                ax.axvline(m.t / 60, color="#e8410a", lw=1.5)
                ax.text(m.t / 60 + 0.3, rms.max() * 0.85, "⚠ uyarı", color="#e8410a", fontsize=9)
        ax.axvline(30, color="#9aa3b8", ls="--", lw=1)
        ax.set_ylabel("akım RMS [A]")
        ax.set_title(title, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].set_xlabel("dakika (kesikli çizgi: 30 dk eşiği)")
    fig.tight_layout()
    fig.savefig(RES / "17_uyari.png", dpi=130)


if __name__ == "__main__":
    main()
