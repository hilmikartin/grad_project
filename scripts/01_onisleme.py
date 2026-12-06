"""
Adım 1: PLAID kayıtlarını ön işlemeden geçir ve sonuçları görselleştir.

Çalıştırma (sinyal işleme klasöründen):
    python scripts/01_onisleme.py data/<PLAID zip dosyası>

Üretilen grafikler (results/):
    01_ham_kayit.png       Her sınıftan bir kayıt: ham akım, periyot RMS'i, kararlı durum bloğu
    01_temsilci_periyot.png Her sınıfın temsilci akım periyodu ve V-I yörüngesi
    01_harmonikler.png     Sınıf başına normalize harmonik spektrumu (ortalama ± std)
    01_ozet.csv            Kayıt başına P, PF, THD, crest factor
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402
from src import preprocess as pp        # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
COLORS = {"Heater": "#d1495b", "Hairdryer": "#edae49", "Laptop": "#00798c"}


def main(zip_path: str) -> None:
    labels = list(loader.PROJECT_CLASSES)
    records = loader.load_plaid(zip_path, labels=labels)
    print("Yüklenen kayıtlar:\n", loader.summary(records), "\n")

    rows, processed, failed = [], {}, 0
    for r in records:
        try:
            p = pp.process_record(r.v, r.i, r.fs, r.f_grid)
        except ValueError:
            failed += 1
            continue
        amp, _ = ft.harmonic_spectrum(p.i_cycle)
        pq = ft.power_quantities(p.v_cycle, p.i_cycle)
        rows.append({"rid": r.rid, "label": r.label, "location": r.location,
                     "f_est": p.f_est, "steady_ok": p.steady_ok,
                     "h2_h1": amp[1] / amp[0], "thd": ft.thd(amp), **pq})
        processed[r.rid] = (r, p, amp)
    if failed:
        print(f"Uyarı: {failed} kayıt yeterli periyot içermediği için atlandı")

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "01_ozet.csv", index=False)
    print("Sınıf başına ortalamalar:")
    print(df.groupby("label")[["irms", "p", "pf", "thd", "crest", "f_est"]]
            .mean().round(3), "\n")
    print("Kararlı durum bulunan kayıt oranı:")
    print(df.groupby("label")["steady_ok"].agg(["sum", "size"]), "\n")
    hd = df[df.label == "Hairdryer"]
    print(f"Saç kurutma: 2. harmonik/temel > 0.3 olan kayıt: "
          f"{(hd.h2_h1 > 0.3).sum()} / {len(hd)} (düşük kademe, yarım dalga)\n")

    plot_raw(processed, labels)
    plot_cycles(processed, labels)
    plot_harmonics(processed, labels)
    plot_hairdryer_modes(processed)
    print(f"Grafikler: {OUT}")


def _first_of(processed, label):
    return next(v for v in processed.values() if v[0].label == label)


def plot_raw(processed, labels):
    fig, axes = plt.subplots(len(labels), 1, figsize=(10, 2.6 * len(labels)))
    for ax, lab in zip(axes, labels):
        r, p, _ = _first_of(processed, lab)
        t = np.arange(len(r.i)) / r.fs
        ax.plot(t, r.i, lw=0.4, color="0.6", label="ham akım")
        rms = pp.cycle_rms(p.I)
        tc = (p.zc[:-1] + p.zc[1:]) / 2 / r.fs        # her periyodun orta anı [s]
        ax.plot(tc, rms * np.sqrt(2), color=COLORS[lab], lw=1.5, label="periyot RMS × √2")
        s = p.steady
        ax.axvspan(p.zc[s.start] / r.fs, p.zc[s.stop] / r.fs, color=COLORS[lab], alpha=0.15,
                   label="kararlı durum (10 periyot)")
        ax.set(title=f"{lab} — kayıt #{r.rid}", ylabel="akım [A]")
        ax.legend(fontsize=7, loc="upper right")
        ax.grid(alpha=0.3)
    axes[-1].set_xlabel("zaman [s]")
    fig.tight_layout()
    fig.savefig(OUT / "01_ham_kayit.png", dpi=130)


def plot_cycles(processed, labels):
    fig, axes = plt.subplots(2, len(labels), figsize=(4 * len(labels), 6.5))
    phase = np.arange(256) / 256 * 360
    for k, lab in enumerate(labels):
        items = [v for v in processed.values() if v[0].label == lab]
        ax_t, ax_vi = axes[0, k], axes[1, k]
        for r, p, _ in items[:15]:   # okunabilirlik için en fazla 15 kayıt
            i_n = p.i_cycle / np.max(np.abs(p.i_cycle))
            v_n = p.v_cycle / np.max(np.abs(p.v_cycle))
            ax_t.plot(phase, i_n, color=COLORS[lab], alpha=0.35, lw=1)
            ax_vi.plot(v_n, i_n, color=COLORS[lab], alpha=0.35, lw=1)
        ax_t.plot(phase, np.sin(np.deg2rad(phase)), "k--", lw=0.8, label="gerilim (normalize)")
        ax_t.set(title=f"{lab}: temsilci akım periyodu", xlabel="faz [°]",
                 ylabel="akım (normalize)", xticks=[0, 90, 180, 270, 360])
        ax_t.legend(fontsize=7)
        ax_vi.set(title=f"{lab}: V-I yörüngesi", xlabel="gerilim (normalize)",
                  ylabel="akım (normalize)", aspect="equal", xlim=(-1.1, 1.1), ylim=(-1.1, 1.1))
        for ax in (ax_t, ax_vi):
            ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "01_temsilci_periyot.png", dpi=130)


def plot_harmonics(processed, labels):
    fig, ax = plt.subplots(figsize=(10, 3.8))
    h = np.arange(1, 16)
    width = 0.8 / len(labels)
    for k, lab in enumerate(labels):
        A = np.array([amp / amp[0] for r, _, amp in processed.values() if r.label == lab])
        ax.bar(h + (k - (len(labels) - 1) / 2) * width, A.mean(axis=0), width,
               yerr=A.std(axis=0), capsize=2, color=COLORS[lab], label=f"{lab} (n={len(A)})")
    ax.set(xlabel="harmonik derecesi", ylabel="genlik / temel genlik", xticks=h,
           title="Sınıf başına akım harmonikleri (ortalama ± std)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(OUT / "01_harmonikler.png", dpi=130)


def plot_hairdryer_modes(processed):
    """
    Saç kurutma makinesinin iki çalışma biçimi.
    Düşük kademede çoğu model ısıtıcıya seri bir diyot bağlar: akım yalnızca
    bir yarım periyotta akar. Yarım dalga simetrisi bozulduğu için çift
    harmonikler (özellikle 2.) ortaya çıkar.
    """
    items = [(r, p, amp) for r, p, amp in processed.values() if r.label == "Hairdryer"]
    low = [x for x in items if x[2][1] / x[2][0] > 0.3]
    high = [x for x in items if x[2][1] / x[2][0] <= 0.3]
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    phase = np.arange(256) / 256 * 360
    for group, name, ls in ((high, "yüksek kademe", "-"), (low, "düşük kademe (diyot)", "--")):
        for r, p, _ in group[:10]:
            axes[0].plot(phase, p.i_cycle / np.max(np.abs(p.i_cycle)), ls,
                         color=COLORS["Hairdryer"] if ls == "-" else "#6a4c93", alpha=0.4, lw=1)
        A = np.array([a / a[0] for _, _, a in group])
        axes[1].plot(np.arange(1, 16), A.mean(axis=0), "o" + ls, ms=4,
                     color=COLORS["Hairdryer"] if ls == "-" else "#6a4c93",
                     label=f"{name} (n={len(group)})")
    axes[0].set(title="Saç kurutma: temsilci akım periyotları", xlabel="faz [°]",
                ylabel="akım (normalize)", xticks=[0, 90, 180, 270, 360])
    axes[1].set(title="Ortalama harmonik oranları", xlabel="harmonik derecesi",
                ylabel="genlik / temel genlik", xticks=range(1, 16))
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "01_sac_kurutma_modlari.png", dpi=130)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Kullanım: python scripts/01_onisleme.py data/<PLAID zip dosyası>")
    main(sys.argv[1])
