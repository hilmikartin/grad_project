"""
Deney 02: Örtüşme (aliasing) öznitelikleri ne kadar bozuyor?

Soru:
  12.8 kHz'de örnekleyen ADC'nin önünde yalnızca 1. dereceden RC filtre
  (fc = 2.3 kHz) var. Nyquist'te (6.4 kHz) bu filtre sadece -9.4 dB bastırıyor.
  Katlanan bileşenler harmonik özniteliklerini ne kadar bozuyor? Aşırı
  örnekleme ve sayısal filtreye (Seçenek 2) geçmeye değer mi?

Yöntem:
  PLAID 30 kHz'de kaydedildi ve 6.4–15 kHz arasında gerçek içerik barındırıyor.
  Her kayda üç farklı "ölçüm zinciri" uygulanıyor, sonra hepsi aynı boru
  hattından (preprocess -> features) geçiyor:

    B  "mevcut"     : RC 2.3 kHz -> doğrudan 12.8 kHz'de örnekle
    A  "referans B" : RC 2.3 kHz -> keskin sayısal alçak geçiren (5.8 kHz, >80 dB)
                      -> 12.8 kHz'de örnekle. Katlanma yok. Aşırı örnekleme +
                      sayısal filtre seçeneğinin (Seçenek 2) karşılığı.
    D  "filtresiz"  : 30 kHz sinyal -> doğrudan 12.8 kHz'de örnekle
    A0 "referans D" : keskin sayısal alçak geçiren -> 12.8 kHz'de örnekle (RC yok)

  "12.8 kHz'de örnekle" = sinyalin t = n/12800 anlarındaki değeri (ADC'nin
  yaptığı gibi), 30 kHz verinin kübik spline ile interpolasyonundan.

  Eşdeğer mod (varsayılan, D-06'dan sonra): 60 Hz'lik veride bizim donanımı
  periyot cinsinden taklit etmek için ADC 15.36 kHz (256 örnek/periyot), RC
  kesimi 2.76 kHz alınır. Yukarıdaki "2.3 kHz" ve "12.8 kHz" değerleri ölçeksiz
  mod (--olceksiz) içindir.

  Karşılaştırmalar: B ↔ A ve D ↔ A0. Her çiftte iki zincir arasındaki TEK fark
  katlanmanın engellenip engellenmemesi. (İlk sürümde D'yi A ile
  karşılaştırmıştım; o zaman RC'nin harmonikleri normal olarak zayıflatması da
  "hata" gibi görünüyordu. Bu yüzden A0 eklendi.)

  Öznitelikler iki şekilde hesaplanıyor:
    - 10 periyot ortalaması (boru hattının normal çıktısı)
    - tek periyot (kararlı bloğun son periyodu): ortalamanın katlanmayı ne
      kadar bastırdığını görmek için. Katlanan bileşenler şebekeyle senkron
      değilse periyottan periyoda fazları değişir ve ortalamada sönümlenir.

Kısıt (önemli):
  PLAID'in kendi ölçüm sisteminin bant genişliği ~15 kHz ile sınırlı. Gerçek
  bir adaptörün onlarca kHz'deki anahtarlama gürültüsü veride yok. Bu yüzden
  bu deney mevcut tasarımdaki katlanmayı OLDUĞUNDAN AZ gösterir. Sonuç
  "katlanma en az bu kadar" diye okunmalı.

Çalıştırma:
    python scripts/02_ortusme_deneyi.py data/6170897.zip              (eşdeğer mod)
    python scripts/02_ortusme_deneyi.py data/6170897.zip --olceksiz   (ilk sürüm)
Çıktılar (results/, ölçeksiz modda dosya adlarına "_olceksiz" eklenir):
    02_ortusme_ozet.csv   kayıt başına hatalar
    02_ortusme_hata.png   sınıf başına en büyük harmonik hatası dağılımı
    02_ortusme_spektrum.png  örnek bir laptop akımının spektrumu ve filtreler
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import signal
from scipy.interpolate import CubicSpline

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import config                  # noqa: E402
from src import features as ft          # noqa: E402
from src import loader                  # noqa: E402
from src import preprocess as pp        # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
# Varsayılan "eşdeğer" mod: 60 Hz'lik PLAID'de bizim 50 Hz donanımı periyot
# cinsinden birebir taklit eder. Örnekleme 12.8 kHz × 60/50 = 15.36 kHz
# (periyot başına 256 örnek), RC kesimi 2.3 kHz × 60/50 = 2.76 kHz (D-06).
# "--olceksiz" ile ilk sürümdeki gibi 12.8 kHz / 2.3 kHz kullanılır. Bu, 60 Hz
# veride periyot başına 213 örnek demek, yani donanımımızdan daha zor bir test.
FS_ADC = config.FS_HW
FC = config.AAF_CUTOFF_HZ
SUFFIX = ""
COLORS = {"Heater": "#d1495b", "Hairdryer": "#edae49", "Laptop": "#00798c"}


def ideal_lowpass(x, fs, atten_db=80):
    """
    Keskin, sıfır fazlı FIR alçak geçiren. Aşırı örnekleme seçeneğindeki
    sayısal filtrenin modeli. Kesim Nyquist'in %90'ı, geçiş bandı Nyquist'in
    %9'u (12.8 kHz için 5.76 kHz kesim, 600 Hz geçiş).
    """
    cutoff, transition = 0.45 * FS_ADC, 0.047 * FS_ADC
    numtaps, beta = signal.kaiserord(atten_db, transition / (fs / 2))
    numtaps |= 1                                   # tek sayıda katsayı
    h = signal.firwin(numtaps, cutoff, window=("kaiser", beta), fs=fs)
    return signal.filtfilt(h, [1.0], x)


def point_sample(x, fs_in, fs_out):
    """ADC gibi: sinyalin t = n/fs_out anlarındaki değerlerini alır."""
    t_in = np.arange(len(x)) / fs_in
    t_out = np.arange(int(len(x) / fs_in * fs_out)) / fs_out
    return CubicSpline(t_in, x)(t_out)


def chains(v, i, fs):
    rc_v, rc_i = pp.simulate_rc_filter(v, fs, FC), pp.simulate_rc_filter(i, fs, FC)
    s = lambda x: point_sample(x, fs, FS_ADC)            # noqa: E731
    return {
        "B": (s(rc_v), s(rc_i)),
        "A": (s(ideal_lowpass(rc_v, fs)), s(ideal_lowpass(rc_i, fs))),
        "D": (s(v), s(i)),
        "A0": (s(ideal_lowpass(v, fs)), s(ideal_lowpass(i, fs))),
    }


PAIRS = {"B": "A", "D": "A0"}     # test zinciri -> referansı


def feats(v, i, f_grid, sl=None):
    """
    sl verilirse kararlı blok olarak o periyotlar kullanılır. Test zinciri,
    referansın seçtiği periyotlarla değerlendirilir. Aksi hâlde (ilk sürümde
    olduğu gibi) iki zincir farklı periyotları seçebilir ve periyottan periyoda
    değişen cihazlarda (laptop) fark, katlanma hatası gibi görünür.
    """
    p = pp.process_record(v, i, FS_ADC, f_grid, apply_hw_filter=False)
    if sl is None:
        sl = p.steady
    sl = slice(sl.start, min(sl.stop, len(p.I)))
    v_c, i_c = p.V[sl].mean(axis=0), p.I[sl].mean(axis=0)
    amp, _ = ft.harmonic_spectrum(i_c)
    amp1, _ = ft.harmonic_spectrum(p.I[sl.stop - 1])           # tek periyot
    pq = ft.power_quantities(v_c, i_c)
    return {"ratio": amp / amp[0], "ratio1": amp1 / amp1[0], "thd": ft.thd(amp),
            "pf": pq["pf"], "crest": pq["crest"], "p": pq["p"], "sl": sl}


def hf_fraction(i, fs, f_lo=None):
    """Akım gücünün Nyquist üstündeki payı [dB, temel bileşene göre]."""
    f_lo = FS_ADC / 2 if f_lo is None else f_lo
    f, pxx = signal.welch(i - i.mean(), fs, nperseg=8192)
    fund = pxx[(f > 40) & (f < 80)].sum()
    hf = pxx[f > f_lo].sum()
    return 10 * np.log10(hf / fund + 1e-20)


def main(zip_path, olceksiz=False):
    global FS_ADC, FC, SUFFIX
    records = loader.load_plaid(zip_path, labels=list(loader.PROJECT_CLASSES))
    f_grid = records[0].f_grid
    if olceksiz:
        FS_ADC, FC, SUFFIX = config.FS_HW, config.AAF_CUTOFF_HZ, "_olceksiz"
    else:
        FS_ADC = config.FS_HW * f_grid / config.F_GRID
        FC = pp.hw_cutoff_for(f_grid)
    print(f"Mod: {'ölçeksiz' if olceksiz else 'eşdeğer'} | ADC {FS_ADC:.0f} Hz "
          f"({FS_ADC / f_grid:.0f} örnek/periyot), RC kesimi {FC:.0f} Hz\n")
    rows = []
    for r in records:
        try:
            ch = chains(r.v, r.i, r.fs)
            out = {}
            for k, ref_k in PAIRS.items():
                out[ref_k] = feats(*ch[ref_k], r.f_grid)
                out[k] = feats(*ch[k], r.f_grid, sl=out[ref_k]["sl"])
        except ValueError:
            continue
        row = {"rid": r.rid, "label": r.label, "hf_db": hf_fraction(r.i, r.fs)}
        for k, ref_k in PAIRS.items():
            e, ref = out[k], out[ref_k]
            # 2.–15. harmoniklerde temel genliğe göre en büyük mutlak fark [yüzde puan]
            row[f"{k}_harm_max_pp"] = 100 * np.max(np.abs(e["ratio"][1:] - ref["ratio"][1:]))
            row[f"{k}_harm1_max_pp"] = 100 * np.max(np.abs(e["ratio1"][1:] - ref["ratio1"][1:]))
            row[f"{k}_thd_rel_pct"] = 100 * abs(e["thd"] - ref["thd"]) / max(ref["thd"], 1e-3)
            row[f"{k}_pf_abs"] = abs(e["pf"] - ref["pf"])
            row[f"{k}_crest_rel_pct"] = 100 * abs(e["crest"] - ref["crest"]) / ref["crest"]
            row[f"{k}_p_rel_pct"] = 100 * abs(e["p"] - ref["p"]) / abs(ref["p"])
        rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"02_ortusme_ozet{SUFFIX}.csv", index=False)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)
    print(f"Akımın Nyquist ({FS_ADC / 2000:.2f} kHz) üstündeki gücü, temel bileşene göre [dB] (medyan):")
    print(df.groupby("label")["hf_db"].median().round(1), "\n")
    for k, name in (("B", "MEVCUT (RC + doğrudan örnekleme)"), ("D", "FİLTRESİZ")):
        cols = [f"{k}_harm_max_pp", f"{k}_harm1_max_pp", f"{k}_thd_rel_pct",
                f"{k}_pf_abs", f"{k}_crest_rel_pct", f"{k}_p_rel_pct"]
        print(f"=== {name}: katlanmanın engellendiği referansa göre hata ===")
        print("medyan:\n", df.groupby("label")[cols].median().round(3))
        print("%95'lik:\n", df.groupby("label")[cols].quantile(0.95).round(3))
        print("en kötü:\n", df.groupby("label")[cols].max().round(3), "\n")

    plot_errors(df)
    plot_spectrum(records)
    print(f"Çıktılar: {OUT}")


def plot_errors(df):
    labels = list(COLORS)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    for ax, suffix, title in ((axes[0], "harm1_max_pp", "Tek periyot"),
                              (axes[1], "harm_max_pp", "10 periyot ortalaması (boru hattı)")):
        data, pos, cols = [], [], []
        for k, lab in enumerate(labels):
            for j, chain in enumerate(("D", "B")):
                data.append(df.loc[df.label == lab, f"{chain}_{suffix}"].values)
                pos.append(k * 3 + j)
                cols.append(COLORS[lab])
        bp = ax.boxplot(data, positions=pos, widths=0.7, patch_artist=True)
        for patch, c, p in zip(bp["boxes"], cols, pos):
            patch.set_facecolor(c)
            patch.set_alpha(0.35 if p % 3 == 0 else 0.9)
        ax.set_xticks([k * 3 + 0.5 for k in range(len(labels))], labels)
        ax.set_yscale("log")
        ax.set_title(title)
        ax.grid(alpha=0.3, which="both", axis="y")
    axes[0].set_ylabel("katlanmanın yol açtığı en büyük\nharmonik hatası [temel genliğin %'si]")
    fig.suptitle(f"Katlanma hatası: açık kutu = filtresiz, koyu kutu = RC {FC / 1000:.2f} kHz (mevcut tasarım), "
                 f"ADC {FS_ADC / 1000:.2f} kHz")
    fig.tight_layout()
    fig.savefig(OUT / f"02_ortusme_hata{SUFFIX}.png", dpi=130)


def plot_spectrum(records):
    """En çok yüksek frekans içeriğine sahip laptop kaydının spektrumu."""
    laps = [r for r in records if r.label == "Laptop"]
    r = max(laps, key=lambda x: hf_fraction(x.i, x.fs))
    f, pxx = signal.welch(r.i - r.i.mean(), r.fs, nperseg=8192)
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.semilogy(f / 1000, pxx / pxx.max(), lw=0.8, color=COLORS["Laptop"], label=f"laptop akımı (kayıt #{r.rid})")
    fr = np.linspace(1, r.fs / 2, 2000)
    ax.semilogy(fr / 1000, 1 / (1 + (fr / FC) ** 2), "k--", lw=1,
                label=f"RC {FC / 1000:.2f} kHz güç kazancı |H|²")
    ax.axvline(FS_ADC / 2 / 1000, color="r", lw=1, label=f"Nyquist {FS_ADC / 2000:.2f} kHz")
    ax.axvspan(FS_ADC / 2 / 1000, r.fs / 2 / 1000, color="r", alpha=0.06)
    ax.set(xlabel="frekans [kHz]", ylabel="normalize güç", ylim=(1e-9, 2),
           title=f"Nyquist üstündeki içerik (kırmızı bölge) {FS_ADC / 1000:.2f} kHz'de banda katlanır")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(OUT / f"02_ortusme_spektrum{SUFFIX}.png", dpi=130)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Kullanım: python scripts/02_ortusme_deneyi.py data/<PLAID zip dosyası> [--olceksiz]")
    main(sys.argv[1], olceksiz="--olceksiz" in sys.argv)
