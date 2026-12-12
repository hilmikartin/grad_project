"""
Kontrol paneli: testleri, eğitimi ve canlı demoyu tarayıcıdan çalıştır. Kullanım kılavuzu: panel-kullanim.md

Kurulum (bir kez):   pip install streamlit
Çalıştırma:          python -m streamlit run panel.py   (sinyal işleme klasöründen; tarayıcıda kendiliğinden açılır)

Sekmeler:
  Eğitim ve değerlendirme   model, öznitelik seti ve bölme seç → cihaz bazlı F1, sınıf F1'leri, karışıklık matrisi
  Tek kayıt                 bir kaydı seç → dalga şekli, V-I eğrisi, öznitelikler, modelin cevabı ("tanımadım" dahil)
  Canlı demo                senaryo yaz → simülatörden geçen akış, bulunan olaylar ve kararlar, ısıtıcı güvenliği uyarıları,
                            güç, enerji ve aylık fatura etkisi
  Testler                   alıcı, simülatör ve kalibrasyonun kendini sınaması (kart gerekmez)
  Kayıtlar                  prototipten alınan kayıtlar ve kalibrasyon dosyaları
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import streamlit as st

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src import energy as EN, features as ft, preprocess as pp, train as T  # noqa: E402
from src.openset import UNKNOWN  # noqa: E402

st.set_page_config(page_title="Akıllı priz", layout="wide")
st.markdown("<style>[data-testid='stAppDeployButton']{display:none}</style>", unsafe_allow_html=True)  # Rerun menüde kalsın
NAMES = {"rezistif": "kettle / ısıtıcı", "sac_kurutma": "saç kurutma", "laptop": "laptop",
         "vantilator": "vantilatör", "akkor_ampul": "akkor ampul", "supurge": "süpürge"}
CO, OR, GR, RED = "#1f4fd1", "#d9531e", "#9aa3b8", "#b3261e"
plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.titlelocation": "left",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#555", "axes.labelcolor": "#333", "xtick.color": "#555",
                     "ytick.color": "#555", "figure.dpi": 110})


def human(lbl: str) -> str:
    """Modelin ham cevabını ekrana yazılacak hale getirir.
    "rezistif ısıtıcı (muhtemelen sac_kurutma, %54)" → "ısıtıcı (saç kurutma olabilir)", UNKNOWN → "tanınmadı"."""
    if not lbl:
        return ""
    if lbl == UNKNOWN:
        return "tanınmadı"
    if lbl.startswith("rezistif ısıtıcı"):
        m = re.search(r"muhtemelen ([a-z_]+)", lbl)
        guess = NAMES.get(m.group(1), m.group(1)) if m else ""
        return f"ısıtıcı ({guess.replace('kettle / ısıtıcı', 'kettle')} olabilir)" if guess else "ısıtıcı"
    return NAMES.get(lbl, lbl)


@st.cache_data(show_spinner=False)
def table():
    return T.load_table()


def run_captured(fn, *a, **kw):
    """Bir fonksiyonu çalıştır, ekrana yazdıklarını yakala."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            out = fn(*a, **kw)
        except SystemExit as e:
            out = e.code
        except Exception as e:                                 # noqa: BLE001
            out = e
            print(f"HATA: {type(e).__name__}: {e}")
    return out, buf.getvalue()


# ---------------------------------------------------------------------------
st.title("Akıllı priz")
df = table()
st.caption(f"Eğitim verisi: PLAID, WHITED ve COOLL'dan {len(df)} kayıt, {df.group.nunique()} cihaz, 6 sınıf.")
tab_e, tab_k, tab_c, tab_t, tab_r = st.tabs(["Eğitim ve değerlendirme", "Tek kayıt", "Canlı demo", "Testler", "Kayıtlar"])


# --- 1. Eğitim ve değerlendirme -------------------------------------------
@st.cache_data(show_spinner=False)
def evaluate(model, fset, split, n_seeds):
    r = T.evaluate(table(), T.FEATURE_SETS[fset], model, split, seeds=range(n_seeds), feature_set=fset)
    return T.summarize(r), r.confusion, r.classes, r.per_seed


with tab_e:
    c1, c2, c3, c4 = st.columns(4)
    try:
        import xgboost  # noqa: F401
        models = ["RF", "XGB"]
    except ImportError:
        models = ["RF"]
    model = c1.selectbox("Model", models, help=None if len(models) == 2 else
                         "XGBoost kurulu değil; kurmak için: pip install xgboost")
    fset = c2.selectbox("Öznitelik seti", list(T.FEATURE_SETS), index=list(T.FEATURE_SETS).index("hepsi"))
    split = c3.selectbox("Bölme", ["cihaz", "rastgele"],
                         help="cihaz: test edilen cihaz eğitimde hiç yok. rastgele: aynı cihazın kayıtları iki tarafa da düşebilir.")
    n_seeds = c4.slider("Tohum sayısı", 1, 10, 3, help="Raporlanan sonuçlar 10 tohumla. Az tohum hızlı ama sonuç daha çok oynar.")
    if st.button("Eğit ve değerlendir", type="primary"):
        st.session_state["egitim"] = (model, fset, split, n_seeds)
    if "egitim" in st.session_state:
        model, fset, split, n_seeds = st.session_state["egitim"]
        st.caption(f"{model}, {fset} öznitelikleri, {split} bölme, {n_seeds} tohum")
        with st.spinner("Çapraz doğrulama sürüyor…"):
            s, cm, classes, per_seed = evaluate(model, fset, split, n_seeds)
        m1, m2, m3 = st.columns(3)
        m1.metric("Makro F1", f"{s['makro_f1_ort']:.3f}")
        m2.metric("Tohumlar arası std", f"{s['makro_f1_std']:.3f}" if n_seeds > 1 else "–")
        m3.metric("Doğruluk, 50 Hz kayıtlar", f"{s['dogruluk_50hz_ort']:.3f}")
        st.caption("Karşılaştırma için: RF, hepsi, cihaz bölme, 10 tohum → 0.900 ± 0.018.")
        if split == "rastgele":
            st.caption("Rastgele bölmede aynı cihaz hem eğitimde hem testte olabilir, bu yüzden sonuç olduğundan iyi görünür.")
        a, b = st.columns(2)
        f1 = pd.Series({NAMES[c]: s[f"f1_{c}"] for c in classes}).sort_values()
        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        ax.barh(f1.index, f1.values, color=[OR if v < 0.8 else CO for v in f1.values])
        for y, v in enumerate(f1.values):
            ax.text(v + 0.01, y, f"{v:.2f}", va="center", fontsize=9)
        ax.set_xlim(0, 1.1)
        ax.set_title("Sınıf F1")
        a.pyplot(fig, clear_figure=True)
        cmn = cm / cm.sum(1, keepdims=True)
        fig, ax = plt.subplots(figsize=(6.5, 5.0))
        ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
        lab = [NAMES[c] for c in classes]
        ax.set_xticks(range(len(lab)), lab, rotation=40, ha="right", fontsize=8)
        ax.set_yticks(range(len(lab)), lab, fontsize=8)
        for i in range(len(lab)):
            for j in range(len(lab)):
                if cmn[i, j] >= 0.01:
                    ax.text(j, i, f"{cmn[i, j]:.2f}", ha="center", va="center", fontsize=8,
                            color="white" if cmn[i, j] > 0.5 else "black")
        ax.set_xlabel("tahmin")
        ax.set_ylabel("gerçek")
        ax.set_title("Karışıklık matrisi (satırlar 1'e tamamlanır)")
        b.pyplot(fig, clear_figure=True)
        with st.expander("Tohum başına sonuçlar"):
            st.dataframe(per_seed.round(3), hide_index=True)
    else:
        st.caption("RF, hepsi, cihaz bölme ve 3 tohumla yaklaşık 30–60 saniye sürer.")


# --- 2. Tek kayıt ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def model_without(group):
    from src.live import train_model
    return train_model([group], seed=0, cache=False)


@st.cache_data(show_spinner=False)
def load_clip(dataset, rid, orig_label):
    from src.simulator import _records
    for r in _records(dataset, [orig_label]):
        if int(r.rid) == int(rid):
            return r.v, r.i, r.fs, r.f_grid
    return None


with tab_k:
    c1, c2, c3 = st.columns([1, 1, 2])
    ds = c1.selectbox("Veri seti", sorted(df.dataset.unique()))
    sub = df[df.dataset == ds]
    lab = c2.selectbox("Sınıf", sorted(sub.label.unique()), format_func=lambda x: NAMES.get(x, x))
    sub = sub[sub.label == lab]
    pick = c3.selectbox("Kayıt", sub.index, format_func=lambda k: f"{sub.loc[k, 'group']} · rid {sub.loc[k, 'rid']}")
    if st.button("Kaydı aç ve modele sor", type="primary"):
        st.session_state["kayit"] = int(pick)
    if "kayit" in st.session_state:
        row = df.loc[st.session_state["kayit"]]
        with st.spinner("Kayıt okunuyor…"):
            try:
                rec = load_clip(row.dataset, int(row.rid), row.orig_label)
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()
        if rec is None:
            st.error("Ham kayıt bulunamadı (data/ klasöründe bu veri seti var mı?).")
        else:
            v, i, fs, fg = rec
            p = pp.process_record(v, i, fs, fg)
            fv = ft.feature_vector(p.v_cycle, p.i_cycle)
            fv.update(ft.transient_features(p.I, p.steady, p.f_est))
            with st.spinner(f"Model, bu cihaz ({row.group}) hariç eğitiliyor…"):
                clf = model_without(row.group)
            x = np.array([[fv.get(c, np.nan) for c in T.FEATURE_SETS["hepsi"]]])
            x[0, ~np.isfinite(x[0])] = clf.median_[~np.isfinite(x[0])]
            out = clf.predict(x)[0]
            proba = clf.rf_.predict_proba(x)[0]
            z = float(clf.unknown_score(x)[0])
            ok = out == row.label or (out.startswith("rezistif ısıtıcı") and row.label in ("rezistif", "sac_kurutma"))
            m1, m2, m3 = st.columns(3)
            m1.metric("Gerçek", NAMES[row.label])
            m2.metric("Model", human(out))
            m2.markdown(":green[doğru]" if ok else ":red[yanlış]")
            m3.metric("Yabancılık skoru", f"{z:+.2f}",
                      help="Kayıt, eğitimde görülen cihazlara ne kadar benzemiyor. Eşiği aşarsa model isim vermez.")
            m3.caption(f"eşik {clf.threshold_:+.2f}")
            h = EN.default_hours(row.label)
            kwh, tl = EN.monthly(fv["p"], h)
            st.markdown(f"**{fv['p']:.0f} W**, {fv['irms']:.2f} A, {float(np.sqrt(np.mean(p.v_cycle ** 2))):.0f} V. "
                        f"Günde {h:g} saat kullanılırsa ayda {kwh:.1f} kWh, yaklaşık {tl:.0f} TL.")
            a, b, c = st.columns(3)
            n = int(round(fs / fg))
            on = np.argmax(np.sqrt(np.mean(p.I ** 2, 1)) > 0.1 * np.median(np.sqrt(np.mean(p.I[p.steady] ** 2, 1))))
            fig, ax = plt.subplots(figsize=(4.6, 3))
            k0 = max(0, int(p.zc[on]) - 2 * n) if len(p.zc) > on else 0
            seg = slice(k0, k0 + 8 * n)
            t = np.arange(len(i))[seg] / fs * 1000
            ax.plot(t, i[seg], color=CO, lw=1)
            ax.set_xlabel("ms")
            ax.set_ylabel("A")
            ax.set_title("Açılış (ham akım)")
            a.pyplot(fig, clear_figure=True)
            fig, ax = plt.subplots(figsize=(4.6, 3))
            ph = np.arange(256) / 256 * 360
            ax2 = ax.twinx()
            ax2.spines["right"].set_visible(True)
            ax.plot(ph, p.v_cycle, color=GR, lw=1)
            ax2.plot(ph, p.i_cycle, color=CO, lw=1.6)
            ax.set_xlabel("periyot içinde açı [°]")
            ax.set_ylabel("V", color=GR)
            ax2.set_ylabel("A", color=CO)
            ax.set_title("Bir periyot (10 periyot ortalaması)")
            b.pyplot(fig, clear_figure=True)
            fig, ax = plt.subplots(figsize=(4.6, 3))
            ax.plot(p.v_cycle, p.i_cycle, color=CO, lw=1.4)
            ax.set_xlabel("V")
            ax.set_ylabel("A")
            ax.set_title("V-I eğrisi")
            c.pyplot(fig, clear_figure=True)
            a, b = st.columns(2)
            pr = pd.Series(proba, index=[NAMES[c] for c in clf.classes]).sort_values(ascending=False)
            fig, ax = plt.subplots(figsize=(6.4, 3.4))
            ax.barh(pr.index[::-1], pr.values[::-1], color=CO, height=0.6)
            ax.set_xlim(0, 1)
            ax.set_title("Sınıf olasılıkları")
            a.pyplot(fig, clear_figure=True)
            pct = lambda v: f"%{100 * v:.1f}"  # noqa: E731
            rows = [("irms", "Akım (RMS)", lambda v: f"{v:.2f} A"), ("p", "Aktif güç", lambda v: f"{v:.0f} W"),
                    ("pf", "Güç faktörü", lambda v: f"{v:.3f}"), ("thd", "THD", pct),
                    ("crest", "Tepe faktörü", lambda v: f"{v:.2f}"), ("h3_oran", "3. harmonik / temel", pct),
                    ("h5_oran", "5. harmonik / temel", pct), ("acilis_tepe", "Açılış tepesi / kararlı", lambda v: f"{v:.2f}"),
                    ("oturma_s", "Oturma süresi", lambda v: f"{v:.2f} s"),
                    ("kayma_25", "25 periyot sonra fark", lambda v: f"%{100 * v:+.1f}")]
            b.markdown("**Öznitelikler**")
            b.dataframe(pd.DataFrame([{"": name, "değer": f(float(fv[k])), "kodda": k} for k, name, f in rows]),
                        hide_index=True)
            st.caption("Model bu cihazın hiçbir kaydını görmeden eğitildi.")


# --- 3. Canlı demo ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def live_model(holdout: bool, seed: int, only230: bool = False):
    from src.live import holdout_groups, train_model
    hold = holdout_groups(table(), 2, seed, only_230=only230) if holdout else []
    return train_model(hold, seed), hold


PRESETS = {
    "Dört cihaz": ("bos:2,laptop:6,bos:3,rezistif:6,bos:3,sac_kurutma:6,bos:3,vantilator:6,bos:2", 1.0),
    "Altı sınıf": ("bos:2,laptop:8,bos:3,vantilator:8,bos:3,akkor_ampul:8,bos:3,supurge:8,bos:3,"
                                     "rezistif:8,bos:3,sac_kurutma:8,bos:2", 1.0),
    "Isıtıcı uyarıları (kısaltılmış süreler, ~6 dk)": ("bos:3,rezistif:80,bos:10,utu:240,bos:5", 0.1),
}
TRUTH_NAMES = {"utu": "ütü", "isitici": "oda ısıtıcısı"}
EVENT = {"takildi": "takıldı", "degisti": "değişti", "cikarildi": "çıkarıldı", "uyari": "uyarı"}


@st.cache_data(show_spinner=False, max_entries=8)
def play(scen, seed, honest, scale=1.0, only230=True):
    from src import alerts as AL, simulator as S
    from src.hardware import Board
    from src.live import LivePipeline, demo_pool, replay
    from src.receiver import Stream
    clf, hold = live_model(honest, seed, only230)
    try:
        steps = S.parse_scenario(scen)
    except ValueError:
        return None
    pool = demo_pool(hold, seed, only_230=only230)
    segs = []
    pk = [p for _, p in S.packets(S.cycles(steps, pool, seed, segments=segs), Board(seed=seed))]
    pipe = LivePipeline(clf, rules=AL.Rules().scaled(scale))
    msgs = replay(pk, pipe, printer=None)
    eps = [{"başlangıç": e.start, "süre_s": e.elapsed(e.end or 0), "döngü": e.cycles, "açık_s": e.on_total,
            "kWh": e.energy_wh / 1000, "davranış": AL.behavior(e, e.end or 0, pipe.watch.rules)}
           for e in pipe.watch.episodes]
    sess = list(pipe.sessions)
    if (o := pipe.open_session()) is not None:
        sess.append(o)
    stm = Stream()
    for q in pk:
        stm.add(q)
    ii, _, _ = stm.arrays()
    m = len(ii) // 256
    return msgs, segs, np.sqrt(np.mean(ii[: m * 256].reshape(m, 256) ** 2, 1)), sess, eps


with tab_c:
    preset = st.selectbox("Hazır senaryo", list(PRESETS))
    p_scen, p_scale = PRESETS[preset]
    c1, c2, c3, c4 = st.columns([3, 1, 1.3, 1.4])
    scen = c1.text_input("Senaryo", p_scen, key=f"scen_{preset}",
                         help="sınıf:saniye, virgülle ayrılmış. bos = priz boş. utu ve isitici termostatla açılıp kapanır.")
    seed = c2.number_input("Tohum", 0, 99, 0)
    honest = c3.checkbox("Görülmemiş cihazlar", True,
                         help="Her sınıftan 2 cihaz eğitimden çıkarılır, demo yalnızca onları oynatır.")
    only230 = c3.checkbox("Yalnız 230 V cihazlar", True,
                          help="Yalnızca 230 V / 50 Hz'de kaydedilmiş cihazlar (WHITED, COOLL; laptoplar BLOND'dan). "
                               "Kapalıyken ABD kayıtları (PLAID, 120 V) da gelir.")
    scale = c4.radio("Uyarı süreleri", [1.0, 0.1], index=0 if p_scale == 1.0 else 1, key=f"scale_{preset}",
                     format_func=lambda x: "gerçek (10 / 30 dk)" if x == 1.0 else "10 kat kısa (1 / 3 dk)",
                     help="Yalnızca uyarı eşiklerini kısaltır, termostatın kendisi değişmez.")
    if st.button("Oynat", type="primary"):
        st.session_state["demo"] = (scen, int(seed), bool(honest), float(scale), bool(only230))
    if "demo" in st.session_state and len(st.session_state["demo"]) == 5:
        scen, seed, honest, scale, only230 = st.session_state["demo"]
        with st.spinner("Hazırlanıyor (ilk seferde yaklaşık 1 dakika)…"):
            try:
                res = play(scen, seed, honest, scale, only230)
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()
        if res is None:
            st.error("Senaryo okunamadı. Örnek biçim: laptop:6,bos:3,kettle yerine rezistif:6")
            st.stop()
        msgs, segs, rms, sess, eps = res
        m = len(rms)
        long_ = m / 50 > 300                                 # 5 dk'dan uzun akış: eksen dakika
        u = 60.0 if long_ else 1.0
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch
        fig, ax = plt.subplots(figsize=(11, 3.4))
        tt = np.arange(m) / 50 / u
        top = rms.max()
        prev_tag = None
        for sgm in segs:
            if sgm.label != "bos":
                x0, x1 = sgm.start / 12800 / u, sgm.end / 12800 / u
                ax.axvspan(x0, x1, color=CO, alpha=0.07, lw=0)
                if not sgm.tag or sgm.tag != prev_tag:       # termostat döngülerinde yalnızca ilk bant
                    ax.text(x0, top * 1.13, TRUTH_NAMES.get(sgm.tag, NAMES.get(sgm.label, sgm.label)),
                            fontsize=9, color=CO, va="bottom")
                prev_tag = sgm.tag
        ax.plot(tt, rms, color="#222", lw=1 if not long_ else 0.5)
        last_ans = None
        for mm in msgs:
            if mm.kind in ("takildi", "degisti", "cikarildi"):
                ax.axvline(mm.t / u, color=GR if mm.kind == "cikarildi" else CO, lw=1 if not long_ else 0.5, ls="--")
            if mm.kind in ("takildi", "degisti") and human(mm.label) != last_ans:
                ax.text(mm.t / u + 0.15 / u, top * 0.97, human(mm.label), fontsize=8.5, color="#111", va="top",
                        bbox=dict(facecolor="white", edgecolor="none", alpha=0.9, pad=1.5))
                last_ans = human(mm.label)
            if mm.kind == "cikarildi" and not long_:
                last_ans = None
            if mm.kind == "uyari":
                ax.axvline(mm.t / u, color=RED, lw=1.8)
                ax.text(mm.t / u, top * 1.13, " uyarı", color=RED, fontsize=9, va="bottom")
        ax.set_xlabel("dakika" if long_ else "saniye")
        ax.set_ylabel("akım RMS [A]")
        ax.set_ylim(0, top * 1.12)
        ax.set_xlim(0, tt[-1] if len(tt) else 1)
        ax.spines["top"].set_visible(False)
        handles = [Patch(color=CO, alpha=0.15, label="gerçekte takılı (mavi yazı)"),
                   Line2D([], [], color=CO, ls="--", lw=1, label="modelin kararı (siyah yazı)"),
                   Line2D([], [], color=GR, ls="--", lw=1, label="çıkarıldı")]
        if any(x.kind == "uyari" for x in msgs):
            handles.append(Line2D([], [], color=RED, lw=1.8, label="uyarı"))
        ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=len(handles),
                  frameon=False, fontsize=8.5)
        st.pyplot(fig, clear_figure=True)
        warns = [x for x in msgs if x.kind == "uyari"]
        infos = [x for x in msgs if x.kind == "bilgi"]
        mmss = lambda t: f"{int(t // 60):02d}:{int(t % 60):02d}"  # noqa: E731
        num = lambda v, f: "" if v is None or not np.isfinite(v) else format(v, f)  # noqa: E731
        rows, cur = [], ""
        for x in msgs:
            if x.kind in ("takildi", "degisti"):
                cur = human(x.label)
            if x.kind not in EVENT:
                continue
            rows.append({"zaman": mmss(x.t), "olay": EVENT[x.kind],
                         "cihaz": x.text if x.kind == "uyari" else cur,
                         "güç [W]": num(x.p_w, ".0f"),
                         "açık kaldı [s]": num(x.duration_s, ".1f"), "enerji [Wh]": num(x.energy_wh, ".2f"),
                         "tanıma süresi [s]": num(x.latency_s, ".1f")})
            if x.kind == "cikarildi":
                cur = ""
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        if infos:
            with st.expander(f"Diğer mesajlar ({len(infos)})"):
                for x in infos:
                    st.text(f"{mmss(x.t)}  {x.text.lstrip('↻ ')}")
        truth = [{"cihaz": TRUTH_NAMES.get(s.tag, NAMES.get(s.label, s.label)), "kayıt": s.group,
                  "takıldığı an [s]": round(s.onset / 12800, 1)} for s in segs if s.label != "bos"]
        with st.expander("Gerçekte takılanlar"):
            st.dataframe(pd.DataFrame(truth), hide_index=True)

        # --- güç, enerji ve fatura (T-07) ---
        st.subheader("Güç ve enerji")
        if not sess:
            st.caption("Bu akışta takılan cihaz yok.")
        else:
            st.dataframe(pd.DataFrame([{
                "cihaz": human(x["cihaz"]),
                "açık kaldı [s]": round(x["sure_s"], 1),
                "ortalama güç [W]": round(x["p_w"]),
                "gerilim [V]": round(x["vrms"]),
                "enerji [Wh]": round(x["wh"], 3),
                **({"": "hâlâ takılı" if x.get("acik") else ""} if any(y.get("acik") for y in sess) else {})}
                for x in sess]), hide_index=True)
            note = f"Toplam {sum(x['wh'] for x in sess):.2f} Wh."
            if any(x["vrms"] < 170 for x in sess):
                note += " 120 V'ta kaydedilmiş cihazların gücü Türkiye'deki halinden farklıdır."
            st.caption(note)

            st.subheader("Aylık fatura")
            c1, c2 = st.columns([1, 3])
            tariff = c1.number_input("Birim fiyat [TL/kWh]", 0.0, 50.0, float(EN.TARIFE_TL_KWH), 0.01,
                                     help=f"Mesken, vergiler dahil, tek zamanlı. {EN.TARIFE_KAYNAK}.")
            days = c1.number_input("Ay kaç gün", 1, 31, EN.GUN_AY)
            g = (pd.DataFrame([{"cihaz": human(x["cihaz"]), "sinif": x["cihaz"], "p": x["p_w"]} for x in sess])
                 .groupby("cihaz", sort=False).agg(sinif=("sinif", "first"), p=("p", "mean")).reset_index())
            base = pd.DataFrame({"cihaz": g.cihaz, "güç [W]": g.p.round(0),
                                 "günde kullanım [saat]": [EN.default_hours(c) for c in g.sinif]})
            ed = c2.data_editor(base, hide_index=True, disabled=["cihaz"],
                                key=f"fatura_{scen}_{seed}_{honest}")
            c2.caption("Güç ve günlük kullanım tabloda değiştirilebilir. Kullanım süreleri tahmindir.")
            res_ = [EN.monthly(float(p), float(h), tariff, int(days))
                    for p, h in zip(ed["güç [W]"], ed["günde kullanım [saat]"])]
            kwh_m, tl_m = [k for k, _ in res_], [t for _, t in res_]
            a, b = st.columns([3, 1])
            fig, ax = plt.subplots(figsize=(9, 0.6 + 0.36 * len(ed)))
            ax.barh(ed["cihaz"][::-1], tl_m[::-1], color=CO, height=0.6)
            for yy, (tl_, kwh_) in enumerate(zip(tl_m[::-1], kwh_m[::-1])):
                ax.text(tl_, yy, f"  {tl_:.0f} TL  ({kwh_:.1f} kWh)", va="center", fontsize=8.5, color="#333")
            ax.set_xlabel("TL / ay")
            ax.set_xlim(0, max(tl_m + [1]) * 1.35)
            a.pyplot(fig, clear_figure=True)
            b.metric("Aylık toplam", f"{sum(tl_m):.0f} TL")
            b.caption(f"{sum(kwh_m):.1f} kWh")

        # --- uyarılar (T-08) ---
        st.subheader("Uyarılar")
        unknown = [x for x in infos if x.text.startswith("Tanınmayan")]
        for x in warns:
            st.error(f"{mmss(x.t)}  {x.text}")
        for x in unknown:
            st.markdown(f"{mmss(x.t)}  Tanınmayan bir cihaz takıldı.")
        if not warns and not unknown:
            st.caption("Uyarı yok.")
        if scale != 1.0:
            st.caption("Uyarı süreleri 10 kat kısaltıldı: 1 dk ve 3 dk (gerçekte 10 dk ve 30 dk).")
        if eps:
            with st.expander(f"Isıtıcı oturumları ({len(eps)})", expanded=bool(warns)):
                st.dataframe(pd.DataFrame([{"başlangıç": mmss(e["başlangıç"]), "süre": mmss(e["süre_s"]),
                                            "döngü": e["döngü"], "toplam açık": mmss(e["açık_s"]),
                                            "enerji [kWh]": round(e["kWh"], 3), "davranış": e["davranış"]}
                                           for e in eps]), hide_index=True)
                st.caption("Uyarı, bir ısıtıcı 10 dk kesintisiz çalışınca ya da 30 dk boyunca termostatla açılıp "
                           "kapanınca verilir. Aynı güç 3 dk içinde geri gelirse aynı oturum sayılır.")


# --- 4. Testler ------------------------------------------------------------
with tab_t:
    st.caption("Kart gerektirmeyen testler. Her biri birkaç saniye ile 1 dakika arası sürer.")
    tests = {
        "Alıcı ve paket formatı": lambda: __import__("src.receiver", fromlist=["x"]).self_test(),
        "Simülatör, alıcı ve olay tespiti": lambda: __import__("src.simulator", fromlist=["x"]).self_test(),
        "Kalibrasyon (kusurlu sanal kart)": lambda: __import__("src.calibrate", fromlist=["x"]).main(
            ["--sim", "--otomatik", "--cikti", str(ROOT / "kalibrasyon" / "kal_panel_sim.json")]),
        "Güç ve enerji hesabı": lambda: __import__("src.energy", fromlist=["x"]).self_test(),
        "Isıtıcı uyarı kuralları": lambda: __import__("src.alerts", fromlist=["x"]).self_test(),
    }
    done = st.session_state.setdefault("testler", {})
    for name, fn in tests.items():
        if st.button(name):
            with st.spinner(f"{name}…"):
                out, log = run_captured(fn)
            done[name] = (not isinstance(out, Exception) and out is not False and "KALDI" not in log
                          and "HATA" not in log, log)
        if name in done:
            passed, log = done[name]
            st.markdown(":green[Geçti]" if passed else ":red[Kaldı.] Ayrıntı aşağıdaki çıktıda.")
            with st.expander("Çıktı", expanded=not passed):
                st.code(log or "(çıktı yok)", language=None)


# --- 5. Kayıtlar ------------------------------------------------------------
with tab_r:
    idx = ROOT / "kayitlar" / "kayitlar.csv"
    if idx.exists():
        k = pd.read_csv(idx)
        ok = k.uyari.isna() | (k.uyari == "")
        st.metric("Prototip kayıtları", f"{len(k)}")
        st.caption(f"{int(ok.sum())} kayıt sorunsuz")
        st.dataframe(k.assign(sorunsuz=ok).groupby(["sinif", "cihaz", "kademe"]).agg(
            kayit=("dosya", "size"), sorunsuz=("sorunsuz", "sum"), i_rms_a=("i_rms_a", "median"),
            p_w=("p_w", "median")).reset_index(), hide_index=True)
        with st.expander("Bütün kayıtlar"):
            st.dataframe(k, hide_index=True)
    else:
        st.caption("Henüz prototip kaydı yok. Kart gelince: `python -m src.collect --port COMx --cihaz … --sinif …`")
    cals = sorted((ROOT / "kalibrasyon").glob("kal_*.json"))
    st.subheader("Kalibrasyon dosyaları")
    if cals:
        f = st.selectbox("Dosya", cals, format_func=lambda p: p.name)
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        info = d.pop("_bilgi", {})
        a, b = st.columns(2)
        a.json(d)
        if info:
            b.json(info)
    else:
        st.caption("Henüz kalibrasyon yok. Kart gelince: `python -m src.calibrate --port COMx`")
