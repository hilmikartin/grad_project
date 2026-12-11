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

st.set_page_config(page_title="Akıllı Priz · Kontrol Paneli", layout="wide")
NAMES = {"rezistif": "kettle / ısıtıcı", "sac_kurutma": "saç kurutma", "laptop": "laptop",
         "vantilator": "vantilatör", "akkor_ampul": "akkor ampul", "supurge": "süpürge"}
CO, OR, GR = "#1240e0", "#e8410a", "#9aa3b8"


def nice(lbl: str) -> str:
    from src.live import pretty
    return pretty(lbl)


def short(lbl: str) -> str:
    """Grafik için kısa cevap: "rezistif ısıtıcı (muhtemelen kettle, %61)" → "ısıtıcı (muht. kettle)"."""
    t = nice(lbl)
    if t.startswith("rezistif ısıtıcı"):
        m = re.search(r"muhtemelen ([^,)]+)", t)
        return "ısıtıcı" + (f" (muht. {m.group(1)})" if m else "")
    return re.sub(r"\s*\(%\d+\)", "", t)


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
st.title("Akıllı priz · kontrol paneli")
df = table()
st.caption(f"6 sınıflı tablo: {len(df)} kayıt, {df.group.nunique()} cihaz · "
           f"veri: PLAID, WHITED, COOLL · temel çizgi (T-01): RF, hepsi, cihaz bazlı F1 0.900 ± 0.018")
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
                         help="cihaz: test cihazı eğitimde hiç yok (dürüst). rastgele: aynı cihazın kayıtları iki tarafta da olabilir.")
    n_seeds = c4.slider("Seed sayısı", 1, 10, 3, help="T-01'de 10. Az seed hızlıdır ama sonuç daha çok oynar.")
    if st.button("Eğit ve değerlendir", type="primary"):
        st.session_state["egitim"] = (model, fset, split, n_seeds)
    if "egitim" in st.session_state:
        model, fset, split, n_seeds = st.session_state["egitim"]
        st.caption(f"Gösterilen: {model}, {fset}, {split} bölme, {n_seeds} seed")
        with st.spinner("5 katlı çapraz doğrulama…"):
            s, cm, classes, per_seed = evaluate(model, fset, split, n_seeds)
        m1, m2, m3 = st.columns(3)
        m1.metric("Makro F1", f"{s['makro_f1_ort']:.3f}", f"{s['makro_f1_ort'] - 0.900:+.3f} (T-01'e göre)")
        m2.metric("± std (seed'ler arası)", f"{s['makro_f1_std']:.3f}" if n_seeds > 1 else "—")
        m3.metric("50 Hz doğruluğu", f"{s['dogruluk_50hz_ort']:.3f}")
        if split == "rastgele":
            st.warning("Rastgele bölme: aynı cihazın kayıtları hem eğitimde hem testte. Sonuç iyimser (T-01'de 0.997).")
        a, b = st.columns(2)
        f1 = pd.Series({NAMES[c]: s[f"f1_{c}"] for c in classes}).sort_values()
        fig, ax = plt.subplots(figsize=(5.5, 3.2))
        ax.barh(f1.index, f1.values, color=[OR if v < 0.8 else CO for v in f1.values])
        for y, v in enumerate(f1.values):
            ax.text(v + 0.01, y, f"{v:.2f}", va="center", fontsize=9)
        ax.set_xlim(0, 1.1)
        ax.set_title("Sınıf bazında F1")
        ax.spines[["top", "right"]].set_visible(False)
        a.pyplot(fig, clear_figure=True)
        cmn = cm / cm.sum(1, keepdims=True)
        fig, ax = plt.subplots(figsize=(5.5, 4.2))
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
        ax.set_title("Karışıklık matrisi (satır oranı)")
        b.pyplot(fig, clear_figure=True)
        with st.expander("Seed başına sonuçlar"):
            st.dataframe(per_seed.round(3), hide_index=True)
    else:
        st.info("Ayarları seç, sonra **Eğit ve değerlendir**. RF, hepsi, cihaz bazlı ve 3 seed ~30–60 s sürer.")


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
            m2.metric("Modelin cevabı", nice(out), "doğru" if ok else "yanlış",
                      delta_color="normal" if ok else "inverse")
            m3.metric("Yabancılık skoru", f"{z:+.2f}", f"eşik {clf.threshold_:+.2f}", delta_color="off")
            h = EN.default_hours(row.label)
            kwh, tl = EN.monthly(fv["p"], h)
            st.info(f"**Güç:** {fv['p']:.0f} W ({fv['irms']:.2f} A, kayıt {float(np.sqrt(np.mean(p.v_cycle ** 2))):.0f} V'ta alınmış). "
                    f"Günde {h:g} saat kullanılırsa aylık ≈ {kwh:.1f} kWh → **{tl:.0f} TL** "
                    f"({EN.TARIFE_TL_KWH:.2f} TL/kWh). Kendi kullanım sürenle hesap için: Canlı demo sekmesi.")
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
            ax.set_title("Açılış anı (ham akım)")
            ax.spines[["top", "right"]].set_visible(False)
            a.pyplot(fig, clear_figure=True)
            fig, ax = plt.subplots(figsize=(4.6, 3))
            ph = np.arange(256) / 256 * 360
            ax2 = ax.twinx()
            ax.plot(ph, p.v_cycle, color=GR, lw=1)
            ax2.plot(ph, p.i_cycle, color=CO, lw=1.6)
            ax.set_xlabel("periyot içinde açı [°]")
            ax.set_ylabel("V", color=GR)
            ax2.set_ylabel("A", color=CO)
            ax.set_title("Temsilci periyot (10 periyot ortalaması)")
            b.pyplot(fig, clear_figure=True)
            fig, ax = plt.subplots(figsize=(4.6, 3))
            ax.plot(p.v_cycle, p.i_cycle, color=CO, lw=1.4)
            ax.set_xlabel("V")
            ax.set_ylabel("A")
            ax.set_title("V-I eğrisi")
            ax.spines[["top", "right"]].set_visible(False)
            c.pyplot(fig, clear_figure=True)
            a, b = st.columns(2)
            pr = pd.Series(proba, index=[NAMES[c] for c in clf.classes]).sort_values(ascending=False)
            fig, ax = plt.subplots(figsize=(5, 2.8))
            ax.barh(pr.index[::-1], pr.values[::-1], color=CO)
            ax.set_xlim(0, 1)
            ax.set_title("Sınıf olasılıkları (Random Forest)")
            ax.spines[["top", "right"]].set_visible(False)
            a.pyplot(fig, clear_figure=True)
            b.write("**Öznitelikler**")
            keys = ["irms", "p", "pf", "thd", "crest", "h3_oran", "h5_oran", "acilis_tepe", "oturma_s", "kayma_25"]
            b.dataframe(pd.DataFrame({"değer": [round(float(fv[k]), 4) for k in keys]}, index=keys))
            st.caption("Model bu cihazın hiçbir kaydını görmeden eğitildi (cihaz bazlı, dürüst). "
                       "Yabancılık skoru eşiği aşarsa cevap 'tanımadım' olur (D-11).")


# --- 3. Canlı demo ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def live_model(holdout: bool, seed: int, only230: bool = False):
    from src.live import holdout_groups, train_model
    hold = holdout_groups(table(), 2, seed, only_230=only230) if holdout else []
    return train_model(hold, seed), hold


PRESETS = {
    "Dört cihaz": ("bos:2,laptop:6,bos:3,rezistif:6,bos:3,sac_kurutma:6,bos:3,vantilator:6,bos:2", 1.0),
    "Karışık bir gün (altı sınıf)": ("bos:2,laptop:8,bos:3,vantilator:8,bos:3,akkor_ampul:8,bos:3,supurge:8,bos:3,"
                                     "rezistif:8,bos:3,sac_kurutma:8,bos:2", 1.0),
    "Isıtıcı uyarıları · kısaltılmış süreler (~6 dk akış)": ("bos:3,rezistif:80,bos:10,utu:240,bos:5", 0.1),
}
TRUTH_NAMES = {"utu": "ütü (simülasyon)", "isitici": "oda ısıtıcısı (simülasyon)"}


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
    preset = st.selectbox("Hazır senaryo", list(PRESETS), help="Senaryo kutusunu doldurur; istersen sonra değiştir.")
    p_scen, p_scale = PRESETS[preset]
    c1, c2, c3, c4 = st.columns([3, 1, 1.3, 1.4])
    scen = c1.text_input("Senaryo (sınıf:saniye, bos = priz boş; utu ve isitici termostatlı)", p_scen, key=f"scen_{preset}")
    seed = c2.number_input("Tohum", 0, 99, 0)
    honest = c3.checkbox("Görülmemiş cihazlar", True, help="Her sınıftan 2 cihaz eğitimden çıkarılır, simülatör yalnızca onları gösterir (T-04).")
    only230 = c3.checkbox("Yalnız 230 V cihazlar", True,
                          help="Prizimiz gibi 230 V / 50 Hz'de kaydedilmiş cihazlar: WHITED ve COOLL; laptop BLOND'daki "
                               "Alman laptoplarından (eğitimde hiç yok). Kapalıyken ABD (PLAID, 120 V) cihazları da "
                               "seçilebilir; cihaz sayısı fazla olduğu için seçimlerin çoğu onlardan gelir (T-09).")
    scale = c4.radio("Uyarı süreleri", [1.0, 0.1], index=0 if p_scale == 1.0 else 1, key=f"scale_{preset}",
                     format_func=lambda x: "gerçek (10 / 30 dk)" if x == 1.0 else "demo: 10 kat kısa (1 / 3 dk)",
                     help="Isıtıcı uyarıları: kesintisiz çalışma ve termostatla açık kalma süresi (T-08). "
                          "Demo seçeneği yalnızca uyarı eşiklerini kısaltır; termostatın kendisi değişmez.")
    if st.button("Oynat", type="primary"):
        st.session_state["demo"] = (scen, int(seed), bool(honest), float(scale), bool(only230))
    if "demo" in st.session_state and len(st.session_state["demo"]) == 5:
        scen, seed, honest, scale, only230 = st.session_state["demo"]
        with st.spinner("Model hazırlanıyor (ilk seferde ~1 dk), simülatör akışı üretiyor, canlı hat işliyor…"):
            try:
                res = play(scen, seed, honest, scale, only230)
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()
        if res is None:
            st.error("Senaryo okunamadı. Biçim: laptop:6,bos:3,…")
            st.stop()
        msgs, segs, rms, sess, eps = res
        m = len(rms)
        long_ = m / 50 > 300                                 # 5 dk'dan uzun akış: eksen dakika
        u = 60.0 if long_ else 1.0
        fig, ax = plt.subplots(figsize=(11, 3.2))
        tt = np.arange(m) / 50 / u
        prev_tag = None
        for sgm in segs:
            if sgm.label != "bos":
                ax.axvspan(sgm.start / 12800 / u, sgm.end / 12800 / u, color=CO, alpha=0.08)
                if not sgm.tag or sgm.tag != prev_tag:       # termostat döngülerinde yalnızca ilk bant
                    ax.text(sgm.start / 12800 / u + 0.1 / u, rms.max() * 1.05,
                            TRUTH_NAMES.get(sgm.tag, NAMES.get(sgm.label, sgm.label)), fontsize=9, color=CO)
                prev_tag = sgm.tag
        ax.plot(tt, rms, color="black", lw=1 if not long_ else 0.5)
        last_ans = None
        for mm in msgs:
            if mm.kind in ("takildi", "degisti", "cikarildi"):
                ax.axvline(mm.t / u, color=OR if mm.kind == "cikarildi" else CO, lw=1.2 if not long_ else 0.5, ls="--")
            if mm.kind in ("takildi", "degisti") and short(mm.label) != last_ans:
                ax.text(mm.t / u + 0.15 / u, rms.max() * 0.80, "→ " + short(mm.label), fontsize=8, color="black",
                        bbox=dict(facecolor="white", edgecolor="none", alpha=0.85, pad=1))
                last_ans = short(mm.label)
            if mm.kind == "cikarildi" and not long_:
                last_ans = None
            if mm.kind == "uyari":
                ax.axvline(mm.t / u, color="#c00000", lw=2)
                ax.text(mm.t / u, rms.max() * 1.12, " ⚠ uyarı", color="#c00000", fontsize=9, fontweight="bold")
        ax.set_xlabel("dakika" if long_ else "s")
        ax.set_ylabel("akım RMS [A]")
        ax.set_ylim(0, rms.max() * 1.15)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_title("Mavi bant ve mavi yazı = gerçekte takılı cihaz · kesikli çizgi ve siyah yazı (→) = canlı hattın kararı",
                     fontsize=10)
        st.pyplot(fig, clear_figure=True)
        warns = [x for x in msgs if x.kind == "uyari"]
        infos = [x for x in msgs if x.kind == "bilgi"]
        mmss = lambda t: f"{int(t // 60):02d}:{int(t % 60):02d}"  # noqa: E731
        st.dataframe(pd.DataFrame([{"zaman": mmss(x.t), "mesaj": x.text,
                                    "gecikme [s]": None if np.isnan(x.latency_s) else round(x.latency_s, 2)}
                                   for x in msgs if x.kind != "bilgi"]), hide_index=True)
        if infos:
            with st.expander(f"Bilgi mesajları ({len(infos)})"):
                for x in infos:
                    st.write(f"{mmss(x.t)} · {x.text}")
        truth = [{"gerçek": TRUTH_NAMES.get(s.tag, NAMES.get(s.label, s.label)), "kayıt": s.group,
                  "açılış [s]": round(s.onset / 12800, 1)} for s in segs if s.label != "bos"]
        with st.expander("Gerçekte olan"):
            st.dataframe(pd.DataFrame(truth), hide_index=True)

        # --- güç, enerji ve fatura (T-07) ---
        st.markdown("#### Güç ve enerji")
        if not sess:
            st.info("Bu akışta takılan cihaz yok.")
        else:
            st.dataframe(pd.DataFrame([{
                "cihaz (sistemin cevabı)": nice(x["cihaz"]),
                "açık kalma [s]": round(x["sure_s"], 1),
                "ortalama güç [W]": round(x["p_w"]),
                "gerilim [V]": round(x["vrms"]),
                "enerji [Wh]": round(x["wh"], 3),
                "not": "akış bittiğinde hâlâ takılı" if x.get("acik") else ""} for x in sess]), hide_index=True)
            st.caption(f"Bu akışta toplam {sum(x['wh'] for x in sess):.2f} Wh. Enerji, her periyodun (20 ms) aktif "
                       "gücünün (ortalama v·i) toplanmasıyla bulunuyor (T-07). Gerilim sütunu kaydın alındığı şebekeyi "
                       "gösterir: PLAID kayıtları ABD'de 120 V'ta alındı, bu yüzden güçleri Türkiye'deki (230 V) "
                       "değerlerinden farklı. Gerçek prizde kartın 230 V'ta ölçtüğü güç kullanılacak.")

            st.markdown("#### Aylık faturaya etkisi")
            c1, c2 = st.columns([1, 3])
            tariff = c1.number_input("Birim fiyat [TL/kWh]", 0.0, 50.0, float(EN.TARIFE_TL_KWH), 0.01,
                                     help=f"Mesken, vergiler dahil. Kaynak: {EN.TARIFE_KAYNAK}.")
            days = c1.number_input("Ay kaç gün", 1, 31, EN.GUN_AY)
            g = (pd.DataFrame([{"cihaz": nice(x["cihaz"]), "sinif": x["cihaz"], "p": x["p_w"]} for x in sess])
                 .groupby("cihaz", sort=False).agg(sinif=("sinif", "first"), p=("p", "mean")).reset_index())
            base = pd.DataFrame({"cihaz": g.cihaz, "güç [W]": g.p.round(0),
                                 "günde kullanım [saat]": [EN.default_hours(c) for c in g.sinif]})
            c2.caption("Güç, demodan ölçülen değer; günlük kullanım varsayılan bir tahmin. İkisini de tabloda "
                       "değiştirebilirsin (hücreye çift tıkla).")
            ed = c2.data_editor(base, hide_index=True, disabled=["cihaz"],
                                key=f"fatura_{scen}_{seed}_{honest}")
            res_ = [EN.monthly(float(p), float(h), tariff, int(days))
                    for p, h in zip(ed["güç [W]"], ed["günde kullanım [saat]"])]
            ed = ed.assign(**{"aylık [kWh]": [round(k, 2) for k, _ in res_], "aylık [TL]": [round(t, 1) for _, t in res_]})
            a, b = st.columns([2, 1])
            a.dataframe(ed, hide_index=True)
            tot_kwh, tot_tl = ed["aylık [kWh]"].sum(), ed["aylık [TL]"].sum()
            b.metric("Toplam aylık", f"{tot_tl:.0f} TL", f"{tot_kwh:.1f} kWh", delta_color="off")
            fig, ax = plt.subplots(figsize=(7, 0.5 + 0.45 * len(ed)))
            ax.barh(ed["cihaz"][::-1], ed["aylık [TL]"][::-1], color=CO)
            for yy, vv in enumerate(ed["aylık [TL]"][::-1]):
                ax.text(vv, yy, f" {vv:.0f} TL", va="center", fontsize=9)
            ax.set_xlabel("aylık TL")
            ax.spines[["top", "right"]].set_visible(False)
            a.pyplot(fig, clear_figure=True)
            st.caption("Hesap: güç [W] × günlük saat × gün ÷ 1000 = kWh; kWh × birim fiyat = TL. "
                       "Tek zamanlı tarife varsayıldı; yıllık tüketim limitini aşan abonelerde birim fiyat daha yüksek.")

        # --- uyarılar (T-08) ---
        st.markdown("#### Uyarılar")
        unknown = [x for x in infos if x.text.startswith("Tanınmayan")]
        for x in warns:
            st.error(f"**{mmss(x.t)}** · {x.text}")
        for x in unknown:
            st.info(f"**{mmss(x.t)}** · {x.text}")
        if not warns and not unknown:
            st.caption("Uyarı yok.")
        if scale != 1.0:
            st.caption("Uyarı süreleri demo için 10 kat kısaltıldı (kesintisiz: 1 dk, termostatla açık: 3 dk). "
                       "Gerçek değerler 10 dk ve 30 dk.")
        if eps:
            with st.expander(f"Isıtıcı oturumları ({len(eps)})", expanded=bool(warns)):
                st.dataframe(pd.DataFrame([{"başlangıç": mmss(e["başlangıç"]), "süre": mmss(e["süre_s"]),
                                            "döngü": e["döngü"], "toplam açık": mmss(e["açık_s"]),
                                            "enerji [kWh]": round(e["kWh"], 3), "davranış": e["davranış"]}
                                           for e in eps]), hide_index=True)
                st.caption("Isıtıcı uyarıları cihazın adına değil davranışına bakar: bir ısıtıcı 10 dk'dan uzun hiç "
                           "kapanmadan çalışırsa ya da 30 dk'dır termostatla açılıp kapanıyorsa. Sınıflandırıcı "
                           "'ısıtıcı' dese de, fizik 'direnç' dese de (PF ≥ 0.97, THD ≤ %10, P ≥ 500 W) ısıtıcı sayılır. "
                           "Termostatın kapatması ile fişin çekilmesi elektriksel olarak aynı görünür; aynı güç 3 dk "
                           "içinde geri gelirse aynı cihazın döngüsü sayılır (T-08). Benzer güçte iki farklı ısıtıcı "
                           "art arda takılırsa tek oturum sayılır. Simülasyondaki ütü ve ısıtıcı, bir rezistif kaydın "
                           "termostat desenine göre açılıp kapatılmasıyla taklit ediliyor (senaryoda utu:2400, "
                           "isitici:2400 ile gerçek sürelerle de denenebilir).")


# --- 4. Testler ------------------------------------------------------------
with tab_t:
    st.write("Kart gerekmeyen kendini sınama testleri. Her biri birkaç saniye ile 1 dakika arası sürer.")
    tests = {
        "Alıcı ve paket formatı (T-02)": lambda: __import__("src.receiver", fromlist=["x"]).self_test(),
        "Simülatör → alıcı → olay tespiti (T-03)": lambda: __import__("src.simulator", fromlist=["x"]).self_test(),
        "Kalibrasyon, kusurlu sanal kartla (T-06)": lambda: __import__("src.calibrate", fromlist=["x"]).main(
            ["--sim", "--otomatik", "--cikti", str(ROOT / "kalibrasyon" / "kal_panel_sim.json")]),
        "Güç ve enerji hesabı (T-07)": lambda: __import__("src.energy", fromlist=["x"]).self_test(),
        "Isıtıcı güvenliği kuralları (T-08)": lambda: __import__("src.alerts", fromlist=["x"]).self_test(),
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
            (st.success if passed else st.error)("GEÇTİ" if passed else "KALDI ya da hata: çıktıya bak")
            with st.expander("Çıktı", expanded=not passed):
                st.code(log or "(çıktı yok)", language=None)


# --- 5. Kayıtlar ------------------------------------------------------------
with tab_r:
    idx = ROOT / "kayitlar" / "kayitlar.csv"
    if idx.exists():
        k = pd.read_csv(idx)
        ok = k.uyari.isna() | (k.uyari == "")
        st.metric("Prototip kayıtları", f"{len(k)}", f"{int(ok.sum())} sorunsuz", delta_color="off")
        st.dataframe(k.assign(sorunsuz=ok).groupby(["sinif", "cihaz", "kademe"]).agg(
            kayit=("dosya", "size"), sorunsuz=("sorunsuz", "sum"), i_rms_a=("i_rms_a", "median"),
            p_w=("p_w", "median")).reset_index(), hide_index=True)
        with st.expander("Bütün kayıtlar"):
            st.dataframe(k, hide_index=True)
    else:
        st.info("Henüz prototip kaydı yok. Kart gelince: python -m src.collect --port COMx --cihaz … --sinif … (T-05)")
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
        st.info("Henüz kalibrasyon yok. Kart gelince: python -m src.calibrate --port COMx (T-06)")
