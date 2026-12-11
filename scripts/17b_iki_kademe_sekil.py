"""
T-08 rapor şekli: iki kademeli açılan ısıtıcıda canlı hattın eski ve yeni davranışı.
PLAID/house32 (ABD oda ısıtıcısı): fişe takılınca ~0.07 A bekleme akımı, ~0.8 s sonra ısıtıcı.
Çıktı: results/17_iki_kademe.png
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import live as L, preprocess as pp, simulator as S, train as T  # noqa: E402
from src.hardware import Board  # noqa: E402

df = T.load_table()
hold = L.holdout_groups(df, 2, 1)
clf = L.train_model(hold, 1)
pool = S.ClipPool(groups=hold, seed=1)
for scen in ["bos:5,rezistif:180,bos:300,rezistif:150,bos:5", "bos:5,sac_kurutma:420,bos:5", "bos:5,utu:300,bos:5"]:
    list(S.cycles(S.parse_scenario(scen), pool, 1))          # 17_uyari'deki sırayla aynı klibe gel
pk = [p for _, p in S.packets(S.cycles(S.parse_scenario("bos:5,utu:30,bos:2"), pool, 1), Board(seed=1))]

cap = {}
orig = L.LivePipeline._window


def win(self, a, b):
    v, i = orig(self, a, b)
    cap["vi"] = (v, i, a)
    return v, i


L.LivePipeline._window = win
msgs = L.replay(pk, L.LivePipeline(clf), printer=None)
L.LivePipeline._window = orig
v, i, a = cap["vi"]
old = pp.process_record(v, i, L.FS, L.F, apply_hw_filter=False, min_level_frac=0.0)
new = pp.process_record(v, i, L.FS, L.F, apply_hw_filter=False, min_level_frac=0.5)
rms = np.sqrt((new.I ** 2).mean(1))
k = np.arange(len(rms))
p_old = float(np.mean(old.V[old.steady].mean(0) * old.I[old.steady].mean(0)))
p_new = float(np.mean(new.V[new.steady].mean(0) * new.I[new.steady].mean(0)))
ans = [m for m in msgs if m.kind == "takildi"][0]

fig, ax = plt.subplots(figsize=(10, 3.6))
ax.semilogy(k / 50, rms, color="black", lw=1.2)
for sl, col, txt in [(old.steady, "#c00000", f"eski seçim: bekleme akımı\n{rms[old.steady].mean():.2f} A, {p_old:.0f} W → \"tanımadım\""),
                     (new.steady, "#1a7f37", f"yeni seçim (≥ pencere sonundaki akımın yarısı)\n{rms[new.steady].mean():.1f} A, {p_new:.0f} W → \"{L.pretty(ans.label).split(' (')[0]}\"")]:
    ax.axvspan(sl.start / 50, sl.stop / 50, color=col, alpha=0.18)
    if col == "#1a7f37":
        ax.text(sl.start / 50, rms[sl].mean() * 2.2, txt, color=col, fontsize=8.5)
    else:
        ax.annotate(txt, xy=((sl.start + sl.stop) / 100, rms[sl].mean()), xytext=(0.2, 0.25), color=col, fontsize=8.5,
                    arrowprops=dict(arrowstyle="->", color=col, lw=1))
ax.set_xlabel("sınıflandırma penceresi içinde zaman [s]")
ax.set_ylabel("akım RMS [A] (log)")
ax.set_ylim(0.01, rms.max() * 8)
ax.set_title("İki kademeli açılan ısıtıcı (PLAID/house32): önce ~0.07 A bekleme, sonra ısıtıcı; akım oturmadan yükseliyor",
             fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(ROOT / "results" / "17_iki_kademe.png", dpi=130)
print(f"eski: {p_old:.0f} W, yeni: {p_new:.0f} W, cevap: {ans.label}")
