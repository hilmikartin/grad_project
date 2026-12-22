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

Dil: sağ üstteki seçimle English (varsayılan) ya da Türkçe. Ekrandaki her metin tx("türkçe", "english") çiftiyle
yazılı; src/ içinden gelen Türkçe mesajlar (ısıtıcı uyarıları, davranış tahmini) msg_en() ile çevriliyor.
Hesaplar dilden bağımsız. Testlerin konsol çıktısı Türkçe kalır.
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

st.set_page_config(page_title="Smart plug", layout="wide")
st.markdown("""<style>
[data-testid='stAppDeployButton']{display:none}               /* Rerun menüde kalsın, Deploy gizli */
.block-container{padding-top:3.6rem}
.hdr{font-size:1.45rem;font-weight:700;letter-spacing:-.01em;line-height:1.2;margin:0}
.pills{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center;margin:.35rem 0 .1rem}
.pill{display:inline-block;padding:.12rem .55rem;border-radius:999px;font-size:.78rem;line-height:1.35;
      background:#f1f3f6;color:#3a3f4a;border:1px solid #e1e4ea;white-space:nowrap}
.pill b{font-weight:600;color:#1c1c1e}
.seq-l{font-size:.75rem;color:#6b7280;margin-bottom:.15rem}
.arr{color:#a0a6b2;font-size:.8rem}
.k-bos{background:#f4f5f7;color:#6b7280;border-color:#e5e7eb}
.k-heat{background:#fff1e8;color:#9a3b0b;border-color:#fbd5bd}
.k-elec{background:#eef0ff;color:#3730a3;border-color:#d4d8fb}
.k-motor{background:#e9f7ef;color:#166534;border-color:#c6ead4}
.k-bulb{background:#fff8db;color:#854d0e;border-color:#f6e39b}
.k-err{background:#fdecec;color:#b3261e;border-color:#f5c2c0}
</style>""", unsafe_allow_html=True)

NAMES_TR = {"rezistif": "kettle / ısıtıcı", "sac_kurutma": "saç kurutma", "laptop": "laptop",
            "vantilator": "vantilatör", "akkor_ampul": "akkor ampul", "supurge": "süpürge"}
NAMES_EN = {"rezistif": "kettle / heater", "sac_kurutma": "hair dryer", "laptop": "laptop",
            "vantilator": "fan", "akkor_ampul": "incandescent bulb", "supurge": "vacuum cleaner"}
CO, OR, GR, RED = "#1f4fd1", "#d9531e", "#9aa3b8", "#b3261e"
plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.titlelocation": "left",
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#555", "axes.labelcolor": "#333", "xtick.color": "#555",
                     "ytick.color": "#555", "figure.dpi": 110})

# --- dil -------------------------------------------------------------------
_h, _l = st.columns([6, 1])
LANG_EN = _l.selectbox("Dil / Language", ["English", "Türkçe"], key="lang", label_visibility="collapsed") == "English"
NAMES = NAMES_EN if LANG_EN else NAMES_TR
LK = "en" if LANG_EN else "tr"   # widget anahtarlarına ek: dil değişince seçim kutuları yeni dilde baştan kurulur


def tx(tr: str, en: str) -> str:
    """Ekrandaki metin: seçili dile göre."""
    return en if LANG_EN else tr


_BEHAVIOR_EN = {
    "ütüye benziyor": "looks like an iron",
    "kısa termostat döngüleri": "short thermostat cycles",
    "oda ısıtıcısına benziyor": "looks like a space heater",
    "uzun termostat döngüleri": "long thermostat cycles",
    "kettle'a benziyor": "looks like a kettle",
    "tek seferlik kısa çalışma": "one short run",
    "uzun süre kesintisiz çalışıyor": "running continuously for a long time",
    "kettle olamaz; ısıtıcı?": "cannot be a kettle; heater?",
    "uzun süre kesintisiz çalıştı": "ran continuously for a long time",
    "kettle değil; ısıtıcı ya da saç kurutma?": "not a kettle; heater or hair dryer?",
    "henüz belirsiz": "not clear yet",
}


def msg_en(s: str) -> str:
    """src/alerts.py'nin Türkçe mesajlarını İngilizceye çevirir (bilinmeyen biçim olduğu gibi kalır)."""
    s = s.replace("⚠ ", "").replace("↻ ", "")
    for a, b in sorted(_BEHAVIOR_EN.items(), key=lambda kv: -len(kv[0])):
        s = s.replace(a, b)
    s = re.sub(r"(\d+) dk (\d+) s", r"\1 min \2 s", s)
    pats = [
        (r"Tanınmayan bir cihaz takıldı \(tanımadım\)\.", "An unrecognized device was plugged in."),
        (r"Aynı ısıtıcı (.+) sonra yeniden açıldı \(termostat\?\)", r"The same heater switched on again after \1 (thermostat?)"),
        (r"(\d+)\. döngü: termostatlı ısıtıcı davranışı, (.+)", r"Cycle \1: thermostat-controlled heater, \2"),
        (r"Bir ısıtıcı (.+) süredir hiç kapanmadan çalışıyor\. Kettle bu kadar uzun çalışmaz; açık unutulmuş bir ısıtıcı olabilir\.",
         r"A heater has been running for \1 without switching off. A kettle never runs this long; a heater may have been left on."),
        (r"Bir ısıtıcı (.+) süredir termostatla açılıp kapanıyor \((\d+) döngü, (.+)\)\. Ütü ya da ısıtıcı açık mı unutuldu\?",
         r"A heater has been switching on and off with its thermostat for \1 (\2 cycles, \3). Was an iron or heater left on?"),
        (r"Isıtıcı oturumu bitti: (\d+) döngü, (.+) boyunca, toplam (.+) açık, ([\d.]+) kWh · (.+)",
         r"Heater session ended: \1 cycles over \2, on for \3 in total, \4 kWh · \5"),
    ]
    for p, r in pats:
        s, n = re.subn(p, r, s)
        if n:
            break
    return s


def msg(s: str) -> str:
    return msg_en(s) if LANG_EN else s.replace("⚠ ", "").replace("↻ ", "")


def human(lbl: str) -> str:
    """Modelin ham cevabını ekrana yazılacak hale getirir.
    "rezistif ısıtıcı (muhtemelen sac_kurutma, %54)" → "ısıtıcı (saç kurutma olabilir)" / "heater (possibly hair dryer)",
    UNKNOWN → "tanınmadı" / "not recognized"."""
    if not lbl:
        return ""
    if lbl == UNKNOWN:
        return tx("tanınmadı", "not recognized")
    if lbl.startswith("rezistif ısıtıcı"):
        m = re.search(r"muhtemelen ([a-z_]+)", lbl)
        guess = NAMES.get(m.group(1), m.group(1)) if m else ""
        guess = guess.replace("kettle / ısıtıcı", "kettle").replace("kettle / heater", "kettle")
        if not guess:
            return tx("ısıtıcı", "heater")
        return tx(f"ısıtıcı ({guess} olabilir)", f"heater (possibly {guess})")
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


def wide_button(col, label: str) -> bool:
    """Sütunu dolduran birincil düğme (eski Streamlit sürümlerinde use_container_width ile)."""
    try:
        return col.button(label, type="primary", width="stretch")
    except TypeError:
        return col.button(label, type="primary", use_container_width=True)


def pills(items) -> str:
    """Küçük bilgi kutucukları: [("1,279", "recordings"), ("PLAID · WHITED · COOLL", "")] → HTML."""
    return '<div class="pills">' + "".join(
        f'<span class="pill"><b>{a}</b> {b}</span>' if b else f'<span class="pill">{a}</span>' for a, b in items) + "</div>"


# ---------------------------------------------------------------------------
df = table()
_n = lambda v: f"{v:,}".replace(",", "." if not LANG_EN else ",")  # noqa: E731  (1,279 / 1.279)
_h.markdown(
    f'<div class="hdr">{tx("Akıllı priz", "Smart plug")}</div><div class="pills">'
    f'<span class="pill"><b>{_n(len(df))}</b> {tx("kayıt", "recordings")}</span>'
    f'<span class="pill"><b>{df.group.nunique()}</b> {tx("cihaz", "devices")}</span>'
    f'<span class="pill"><b>{df.label.nunique()}</b> {tx("sınıf", "classes")}</span>'
    f'<span class="pill">PLAID · WHITED · COOLL</span></div>', unsafe_allow_html=True)
tab_e, tab_k, tab_c, tab_t, tab_r = st.tabs([tx("Eğitim ve değerlendirme", "Training and evaluation"),
                                             tx("Tek kayıt", "Single recording"), tx("Canlı demo", "Live demo"),
                                             tx("Testler", "Tests"), tx("Kayıtlar", "Recordings")])
FSET_EN = {"olceksiz": "shape only", "olceksiz+mutlak": "shape + magnitude",
           "olceksiz+acilis": "shape + turn-on", "hepsi": "all"}


# --- 1. Eğitim ve değerlendirme -------------------------------------------
@st.cache_data(show_spinner=False)
def evaluate(model, fset, split, n_seeds):
    r = T.evaluate(table(), T.FEATURE_SETS[fset], model, split, seeds=range(n_seeds), feature_set=fset)
    return T.summarize(r), r.confusion, r.classes, r.per_seed


with tab_e:
    card = st.container(border=True)
    c1, c2, c3, c4, c5 = card.columns([1, 1.3, 1.1, 1.4, 1.3], vertical_alignment="bottom")
    try:
        import xgboost  # noqa: F401
        models = ["RF", "XGB"]
    except ImportError:
        models = ["RF"]
    model = c1.selectbox("Model", models, key=f"e_model_{LK}", help=None if len(models) == 2 else
                         tx("XGBoost kurulu değil; kurmak için: pip install xgboost",
                            "XGBoost is not installed: pip install xgboost"))
    fset = c2.selectbox(tx("Öznitelik seti", "Feature set"), list(T.FEATURE_SETS), key=f"e_fset_{LK}",
                        index=list(T.FEATURE_SETS).index("hepsi"),
                        format_func=lambda k: FSET_EN[k] if LANG_EN else k)
    split = c3.selectbox(tx("Bölme", "Split"), ["cihaz", "rastgele"], key=f"e_split_{LK}",
                         format_func=lambda k: {"cihaz": "by device", "rastgele": "random"}[k] if LANG_EN else k,
                         help=tx("cihaz: test edilen cihaz eğitimde hiç yok. rastgele: aynı cihazın kayıtları iki tarafa da düşebilir.",
                                 "by device: the tested device is never in the training set. "
                                 "random: recordings of the same device can end up on both sides."))
    n_seeds = c4.slider(tx("Tohum sayısı", "Seeds"), 1, 10, 3, key=f"e_seeds_{LK}",
                        help=tx("Raporlanan sonuçlar 10 tohumla. Az tohum hızlı ama sonuç daha çok oynar.",
                                "Reported results use 10 seeds. Fewer seeds are faster but less stable."))
    if wide_button(c5, tx("▶ Eğit ve değerlendir", "▶ Train and evaluate")):
        st.session_state["egitim"] = (model, fset, split, n_seeds)
    card.caption(tx("Model her katta test cihazlarını görmeden eğitilir. RF, hepsi, cihaz bölme ve 3 tohumla "
                    "yaklaşık 30–60 saniye sürer.",
                    "In each fold the model is trained without the test devices. RF, all features, by-device "
                    "split and 3 seeds take about 30–60 seconds."))
    st.divider()
    if "egitim" in st.session_state:
        model, fset, split, n_seeds = st.session_state["egitim"]
        st.markdown(pills([(model, ""), (FSET_EN[fset] if LANG_EN else fset, tx("öznitelikler", "features")),
                           ({"cihaz": "by-device", "rastgele": "random"}[split] if LANG_EN else split,
                            tx("bölme", "split")), (n_seeds, tx("tohum", "seeds"))]), unsafe_allow_html=True)
        with st.spinner(tx("Çapraz doğrulama sürüyor…", "Running cross-validation…")):
            s, cm, classes, per_seed = evaluate(model, fset, split, n_seeds)
        m1, m2, m3 = st.columns(3)
        m1.metric(tx("Makro F1", "Macro F1"), f"{s['makro_f1_ort']:.3f}")
        m2.metric(tx("Tohumlar arası std", "Std across seeds"), f"{s['makro_f1_std']:.3f}" if n_seeds > 1 else "–")
        m3.metric(tx("Doğruluk, 50 Hz kayıtlar", "Accuracy, 50 Hz recordings"), f"{s['dogruluk_50hz_ort']:.3f}")
        st.caption(tx("Karşılaştırma için: RF, hepsi, cihaz bölme, 10 tohum → 0.900 ± 0.018.",
                      "For reference: RF, all features, by-device split, 10 seeds → 0.900 ± 0.018."))
        if split == "rastgele":
            st.caption(tx("Rastgele bölmede aynı cihaz hem eğitimde hem testte olabilir, bu yüzden sonuç olduğundan iyi görünür.",
                          "With a random split the same device can be in both training and test sets, "
                          "so the result looks better than it is."))
        a, b = st.columns(2)
        f1 = pd.Series({NAMES[c]: s[f"f1_{c}"] for c in classes}).sort_values()
        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        ax.barh(f1.index, f1.values, color=[OR if v < 0.8 else CO for v in f1.values])
        for y, v in enumerate(f1.values):
            ax.text(v + 0.01, y, f"{v:.2f}", va="center", fontsize=9)
        ax.set_xlim(0, 1.1)
        ax.set_title(tx("Sınıf F1", "F1 per class"))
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
        ax.set_xlabel(tx("tahmin", "predicted"))
        ax.set_ylabel(tx("gerçek", "true"))
        ax.set_title(tx("Karışıklık matrisi (satırlar 1'e tamamlanır)", "Confusion matrix (rows sum to 1)"))
        b.pyplot(fig, clear_figure=True)
        with st.expander(tx("Tohum başına sonuçlar", "Results per seed")):
            ps = per_seed.round(3)
            if LANG_EN:
                ps = ps.rename(columns=lambda c: {"makro_f1": "macro F1", "dogruluk": "accuracy",
                                                  "dogruluk_50hz": "accuracy, 50 Hz"}.get(c, c))
            st.dataframe(ps, hide_index=True)
    else:
        st.caption(tx("Sonuçlar burada görünecek.", "Results will appear here."))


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
    card = st.container(border=True)
    c1, c2, c3, c4 = card.columns([1, 1.1, 2.3, 1.2], vertical_alignment="bottom")
    ds = c1.selectbox(tx("Veri seti", "Dataset"), sorted(df.dataset.unique()), key=f"k_ds_{LK}")
    sub = df[df.dataset == ds]
    lab = c2.selectbox(tx("Sınıf", "Class"), sorted(sub.label.unique()), key=f"k_lab_{LK}", format_func=lambda x: NAMES.get(x, x))
    sub = sub[sub.label == lab]
    pick = c3.selectbox(tx("Kayıt", "Recording"), sub.index, key=f"k_pick_{LK}",
                        format_func=lambda k: f"{sub.loc[k, 'group']} · rid {sub.loc[k, 'rid']}")
    if wide_button(c4, tx("▶ Kaydı aç ve sor", "▶ Open and classify")):
        st.session_state["kayit"] = int(pick)
    card.caption(tx("Model bu cihazın hiçbir kaydını görmeden eğitilir. Bir cihaz ilk kez seçildiğinde 30–60 saniye sürer.",
                    "The model is trained without any recording of this device. The first time a device is "
                    "chosen this takes 30–60 seconds."))
    st.divider()
    if "kayit" in st.session_state:
        row = df.loc[st.session_state["kayit"]]
        with st.spinner(tx("Kayıt okunuyor…", "Reading the recording…")):
            try:
                rec = load_clip(row.dataset, int(row.rid), row.orig_label)
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()
        if rec is None:
            st.error(tx("Ham kayıt bulunamadı (data/ klasöründe bu veri seti var mı?).",
                        "Raw recording not found (is this dataset in the data/ folder?)."))
        else:
            v, i, fs, fg = rec
            p = pp.process_record(v, i, fs, fg)
            fv = ft.feature_vector(p.v_cycle, p.i_cycle)
            fv.update(ft.transient_features(p.I, p.steady, p.f_est))
            with st.spinner(tx(f"Model, bu cihaz ({row.group}) hariç eğitiliyor…",
                               f"Training the model without this device ({row.group})…")):
                clf = model_without(row.group)
            x = np.array([[fv.get(c, np.nan) for c in T.FEATURE_SETS["hepsi"]]])
            x[0, ~np.isfinite(x[0])] = clf.median_[~np.isfinite(x[0])]
            out = clf.predict(x)[0]
            proba = clf.rf_.predict_proba(x)[0]
            z = float(clf.unknown_score(x)[0])
            ok = out == row.label or (out.startswith("rezistif ısıtıcı") and row.label in ("rezistif", "sac_kurutma"))
            m1, m2, m3 = st.columns(3)
            m1.metric(tx("Gerçek", "True class"), NAMES[row.label])
            m2.metric(tx("Model", "Model"), human(out))
            m2.markdown(tx(":green[doğru]", ":green[correct]") if ok else tx(":red[yanlış]", ":red[wrong]"))
            m3.metric(tx("Yabancılık skoru", "Novelty score"), f"{z:+.2f}",
                      help=tx("Kayıt, eğitimde görülen cihazlara ne kadar benzemiyor. Eşiği aşarsa model isim vermez.",
                              "How unlike the training devices this recording is. Above the threshold the model "
                              "gives no name."))
            m3.caption(tx(f"eşik {clf.threshold_:+.2f}", f"threshold {clf.threshold_:+.2f}"))
            h = EN.default_hours(row.label)
            kwh, tl = EN.monthly(fv["p"], h)
            vr = float(np.sqrt(np.mean(p.v_cycle ** 2)))
            st.markdown(tx(f"**{fv['p']:.0f} W**, {fv['irms']:.2f} A, {vr:.0f} V. "
                           f"Günde {h:g} saat kullanılırsa ayda {kwh:.1f} kWh, yaklaşık {tl:.0f} TL.",
                           f"**{fv['p']:.0f} W**, {fv['irms']:.2f} A, {vr:.0f} V. "
                           f"Used {h:g} h a day: {kwh:.1f} kWh, about {tl:.0f} TL per month."))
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
            ax.set_title(tx("Açılış (ham akım)", "Turn-on (raw current)"))
            a.pyplot(fig, clear_figure=True)
            fig, ax = plt.subplots(figsize=(4.6, 3))
            ph = np.arange(256) / 256 * 360
            ax2 = ax.twinx()
            ax2.spines["right"].set_visible(True)
            ax.plot(ph, p.v_cycle, color=GR, lw=1)
            ax2.plot(ph, p.i_cycle, color=CO, lw=1.6)
            ax.set_xlabel(tx("periyot içinde açı [°]", "phase angle [°]"))
            ax.set_ylabel("V", color=GR)
            ax2.set_ylabel("A", color=CO)
            ax.set_title(tx("Bir periyot (10 periyot ortalaması)", "One cycle (average of 10 cycles)"))
            b.pyplot(fig, clear_figure=True)
            fig, ax = plt.subplots(figsize=(4.6, 3))
            ax.plot(p.v_cycle, p.i_cycle, color=CO, lw=1.4)
            ax.set_xlabel("V")
            ax.set_ylabel("A")
            ax.set_title(tx("V-I eğrisi", "V-I trajectory"))
            c.pyplot(fig, clear_figure=True)
            a, b = st.columns(2)
            pr = pd.Series(proba, index=[NAMES[c] for c in clf.classes]).sort_values(ascending=False)
            fig, ax = plt.subplots(figsize=(6.4, 3.4))
            ax.barh(pr.index[::-1], pr.values[::-1], color=CO, height=0.6)
            ax.set_xlim(0, 1)
            ax.set_title(tx("Sınıf olasılıkları", "Class probabilities"))
            a.pyplot(fig, clear_figure=True)
            pct = lambda v: tx(f"%{100 * v:.1f}", f"{100 * v:.1f}%")  # noqa: E731
            rows = [("irms", tx("Akım (RMS)", "Current (RMS)"), lambda v: f"{v:.2f} A"),
                    ("p", tx("Aktif güç", "Active power"), lambda v: f"{v:.0f} W"),
                    ("pf", tx("Güç faktörü", "Power factor"), lambda v: f"{v:.3f}"), ("thd", "THD", pct),
                    ("crest", tx("Tepe faktörü", "Crest factor"), lambda v: f"{v:.2f}"),
                    ("h3_oran", tx("3. harmonik / temel", "3rd harmonic / fundamental"), pct),
                    ("h5_oran", tx("5. harmonik / temel", "5th harmonic / fundamental"), pct),
                    ("acilis_tepe", tx("Açılış tepesi / kararlı", "Turn-on peak / steady"), lambda v: f"{v:.2f}"),
                    ("oturma_s", tx("Oturma süresi", "Settling time"), lambda v: f"{v:.2f} s"),
                    ("kayma_25", tx("25 periyot sonra fark", "Change after 25 cycles"),
                     lambda v: tx(f"%{100 * v:+.1f}", f"{100 * v:+.1f}%"))]
            b.markdown(tx("**Öznitelikler**", "**Features**"))
            b.dataframe(pd.DataFrame([{"": name, tx("değer", "value"): f(float(fv[k])), tx("kodda", "in code"): k}
                                      for k, name, f in rows]), hide_index=True)


# --- 3. Canlı demo ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def live_model(holdout: bool, seed: int, only230: bool = False):
    from src.live import holdout_groups, train_model
    hold = holdout_groups(table(), 2, seed, only_230=only230) if holdout else []
    return train_model(hold, seed), hold


@st.cache_resource(show_spinner=False)
def demo_board_model():
    """Kart demo modundayken (DEMO_DAC 1): kartın çaldığı cihazlar eğitim dışında."""
    from src.live import demo_groups, train_model
    return train_model(demo_groups(), 0)


PRESETS = {          # anahtar: (Türkçe ad, İngilizce ad, senaryo, uyarı süresi ölçeği)
    "dort": ("Dört cihaz", "Four devices",
             "bos:2,laptop:6,bos:3,rezistif:6,bos:3,sac_kurutma:6,bos:3,vantilator:6,bos:2", 1.0),
    "alti": ("Altı sınıf", "All six classes",
             "bos:2,laptop:8,bos:3,vantilator:8,bos:3,akkor_ampul:8,bos:3,supurge:8,bos:3,"
             "rezistif:8,bos:3,sac_kurutma:8,bos:2", 1.0),
    "isitici": ("Isıtıcı uyarıları (kısaltılmış süreler, ~6 dk)", "Heater warnings (shortened times, ~6 min)",
                "bos:3,rezistif:80,bos:10,utu:240,bos:5", 0.1),
}
SEQ_KIND = {"bos": "k-bos", "rezistif": "k-heat", "sac_kurutma": "k-heat", "utu": "k-heat", "isitici": "k-heat",
            "laptop": "k-elec", "vantilator": "k-motor", "supurge": "k-motor", "akkor_ampul": "k-bulb"}


def seq_html(text: str) -> str:
    """'bos:2,laptop:6,…' → [Boş 2 s] → [laptop 6 s] → … (yalnızca gösterim; simülatör metnin kendisini okur)."""
    lbl = tx("Dizi", "Sequence")
    try:
        from src.simulator import parse_scenario
        steps = parse_scenario(text)
    except Exception:                                      # noqa: BLE001
        return (f'<div class="seq-l">{lbl}</div><div class="pills"><span class="pill k-err">'
                f'{tx("Dizi okunamadı: ham metni düzelt", "Could not read the sequence: fix the raw text")}</span></div>')

    def name(c):
        if c == "bos":
            return tx("Boş", "Idle")
        if c in TRUTH_NAMES:
            return TRUTH_NAMES[c]
        return {"rezistif": "kettle"}.get(c, NAMES.get(c, c))

    def dur(x):
        return f"{x:g} s" if x < 120 else (f"{x / 60:g} {tx('dk', 'min')}" if x % 60 == 0 else f"{x:g} s")

    parts = [f'<span class="pill {SEQ_KIND.get(c, "")}">{name(c)} <b>{dur(x)}</b></span>' for c, x in steps]
    total = sum(x for _, x in steps)
    tot = f"{total:g} s" if total < 120 else f"{total / 60:.1f} {tx('dk', 'min')}"
    return (f'<div class="seq-l">{lbl} · {tx("toplam", "total")} {tot}</div>'
            f'<div class="pills">{" <span class=arr>→</span> ".join(parts)}</div>')


TRUTH_TR = {"utu": "ütü", "isitici": "oda ısıtıcısı"}
TRUTH_EN = {"utu": "iron", "isitici": "space heater"}
TRUTH_NAMES = TRUTH_EN if LANG_EN else TRUTH_TR
EVENT = ({"takildi": "plugged in", "degisti": "changed", "cikarildi": "unplugged", "uyari": "warning"} if LANG_EN else
         {"takildi": "takıldı", "degisti": "değişti", "cikarildi": "çıkarıldı", "uyari": "uyarı"})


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


def render_run(msgs, segs, rms, sess, eps, scale, ekey, tt=None):
    """Canlı akışın sonuçları: grafik, olay tablosu, güç ve enerji, aylık fatura, uyarılar.
    Simülatör ve gerçek kart aynı görünümü kullanır (segs: simülatörün "gerçekte takılı" bantları, kartta boş)."""
    m = len(rms)
    if tt is None:
        tt = np.arange(m) / 50
    long_ = m / 50 > 300                                 # 5 dk'dan uzun akış: eksen dakika
    u = 60.0 if long_ else 1.0
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    fig, ax = plt.subplots(figsize=(11, 3.4))
    tt = np.asarray(tt) / u
    top = max(float(rms.max()) if m else 0.0, 0.05)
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
            ax.text(mm.t / u, top * 1.13, " " + EVENT["uyari"], color=RED, fontsize=9, va="bottom")
    ax.set_xlabel(tx("dakika", "minutes") if long_ else tx("saniye", "seconds"))
    ax.set_ylabel(tx("akım RMS [A]", "current RMS [A]"))
    ax.set_ylim(0, top * 1.12)
    ax.set_xlim(0, tt[-1] if len(tt) else 1)
    ax.spines["top"].set_visible(False)
    handles = ([Patch(color=CO, alpha=0.15, label=tx("gerçekte takılı (mavi yazı)", "actually plugged in (blue text)"))]
               if segs else []) + [Line2D([], [], color=CO, ls="--", lw=1, label=tx("modelin kararı (siyah yazı)", "model's decision (black text)")),
               Line2D([], [], color=GR, ls="--", lw=1, label=EVENT["cikarildi"])]
    if any(x.kind == "uyari" for x in msgs):
        handles.append(Line2D([], [], color=RED, lw=1.8, label=EVENT["uyari"]))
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
        rows.append({tx("zaman", "time"): mmss(x.t), tx("olay", "event"): EVENT[x.kind],
                     tx("cihaz", "device"): tx("ısıtıcı (Uyarılar'a bak)", "heater (see Warnings)")
                     if x.kind == "uyari" else cur,
                     tx("güç [W]", "power [W]"): num(x.p_w, ".0f"),
                     tx("açık kaldı [s]", "on for [s]"): num(x.duration_s, ".1f"),
                     tx("enerji [Wh]", "energy [Wh]"): num(x.energy_wh, ".2f"),
                     tx("tanıma süresi [s]", "time to identify [s]"): num(x.latency_s, ".1f")})
        if x.kind == "cikarildi":
            cur = ""
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    if infos:
        with st.expander(tx(f"Diğer mesajlar ({len(infos)})", f"Other messages ({len(infos)})")):
            for x in infos:
                st.text(f"{mmss(x.t)}  {msg(x.text)}")
    truth = [{tx("cihaz", "device"): TRUTH_NAMES.get(s.tag, NAMES.get(s.label, s.label)),
              tx("kayıt", "recording"): s.group,
              tx("takıldığı an [s]", "plugged in at [s]"): round(s.onset / 12800, 1)} for s in segs if s.label != "bos"]
    if truth:
        with st.expander(tx("Gerçekte takılanlar", "What was actually plugged in")):
            st.dataframe(pd.DataFrame(truth), hide_index=True)

    # --- güç, enerji ve fatura (T-07) ---
    st.subheader(tx("Güç ve enerji", "Power and energy"))
    if not sess:
        st.caption(tx("Bu akışta takılan cihaz yok.", "No device was plugged in during this run."))
    else:
        st.dataframe(pd.DataFrame([{
            tx("cihaz", "device"): human(x["cihaz"]),
            tx("açık kaldı [s]", "on for [s]"): round(x["sure_s"], 1),
            tx("ortalama güç [W]", "average power [W]"): round(x["p_w"]),
            tx("gerilim [V]", "voltage [V]"): round(x["vrms"]),
            tx("enerji [Wh]", "energy [Wh]"): round(x["wh"], 3),
            **({"": tx("hâlâ takılı", "still plugged in") if x.get("acik") else ""}
               if any(y.get("acik") for y in sess) else {})}
            for x in sess]), hide_index=True)
        note = tx(f"Toplam {sum(x['wh'] for x in sess):.2f} Wh.", f"Total {sum(x['wh'] for x in sess):.2f} Wh.")
        if any(x["vrms"] < 170 for x in sess):
            note += tx(" 120 V'ta kaydedilmiş cihazların gücü Türkiye'deki halinden farklıdır.",
                       " Devices recorded at 120 V draw different power than they would at 230 V.")
        st.caption(note)

        st.subheader(tx("Aylık fatura", "Monthly bill"))
        c1, c2 = st.columns([1, 3])
        tariff = c1.number_input(tx("Birim fiyat [TL/kWh]", "Price [TL/kWh]"), 0.0, 50.0, float(EN.TARIFE_TL_KWH),
                                 0.01, key=f"c_tariff_{LK}",
                                 help=tx(f"Mesken, vergiler dahil, tek zamanlı. {EN.TARIFE_KAYNAK}.",
                                         "Turkish residential tariff, taxes included, single rate "
                                         "(EPDK, April 2026: 100 kWh = 323.8 TL)."))
        days = c1.number_input(tx("Ay kaç gün", "Days per month"), 1, 31, EN.GUN_AY, key=f"c_days_{LK}")
        g = (pd.DataFrame([{"cihaz": human(x["cihaz"]), "sinif": x["cihaz"], "p": x["p_w"]} for x in sess])
             .groupby("cihaz", sort=False).agg(sinif=("sinif", "first"), p=("p", "mean")).reset_index())
        col_d, col_p, col_h = tx("cihaz", "device"), tx("güç [W]", "power [W]"), tx("günde kullanım [saat]", "use per day [h]")
        base = pd.DataFrame({col_d: g.cihaz, col_p: g.p.round(0),
                             col_h: [EN.default_hours(c) for c in g.sinif]})
        ed = c2.data_editor(base, hide_index=True, disabled=[col_d],
                            key=f"fatura_{ekey}_{LANG_EN}")
        c2.caption(tx("Güç ve günlük kullanım tabloda değiştirilebilir. Kullanım süreleri tahmindir.",
                      "Power and daily use can be edited in the table. Daily use times are estimates."))
        res_ = [EN.monthly(float(p), float(h), tariff, int(days))
                for p, h in zip(ed[col_p], ed[col_h])]
        kwh_m, tl_m = [k for k, _ in res_], [t for _, t in res_]
        a, b = st.columns([3, 1])
        fig, ax = plt.subplots(figsize=(9, 0.6 + 0.36 * len(ed)))
        ax.barh(ed[col_d][::-1], tl_m[::-1], color=CO, height=0.6)
        for yy, (tl_, kwh_) in enumerate(zip(tl_m[::-1], kwh_m[::-1])):
            ax.text(tl_, yy, f"  {tl_:.0f} TL  ({kwh_:.1f} kWh)", va="center", fontsize=8.5, color="#333")
        ax.set_xlabel(tx("TL / ay", "TL / month"))
        ax.set_xlim(0, max(tl_m + [1]) * 1.35)
        a.pyplot(fig, clear_figure=True)
        b.metric(tx("Aylık toplam", "Monthly total"), f"{sum(tl_m):.0f} TL")
        b.caption(f"{sum(kwh_m):.1f} kWh")

    # --- uyarılar (T-08) ---
    st.subheader(tx("Uyarılar", "Warnings"))
    unknown = [x for x in infos if x.text.startswith("Tanınmayan")]
    for x in warns:
        st.error(f"{mmss(x.t)}  {msg(x.text)}")
    for x in unknown:
        st.markdown(f"{mmss(x.t)}  " + tx("Tanınmayan bir cihaz takıldı.", "An unrecognized device was plugged in."))
    if not warns and not unknown:
        st.caption(tx("Uyarı yok.", "No warnings."))
    if scale != 1.0:
        st.caption(tx("Uyarı süreleri 10 kat kısaltıldı: 1 dk ve 3 dk (gerçekte 10 dk ve 30 dk).",
                      "Warning times are 10× shorter: 1 min and 3 min (normally 10 min and 30 min)."))
    if eps:
        with st.expander(tx(f"Isıtıcı oturumları ({len(eps)})", f"Heater sessions ({len(eps)})"), expanded=bool(warns)):
            st.dataframe(pd.DataFrame([{tx("başlangıç", "start"): mmss(e["başlangıç"]),
                                        tx("süre", "duration"): mmss(e["süre_s"]),
                                        tx("döngü", "cycles"): e["döngü"],
                                        tx("toplam açık", "total on"): mmss(e["açık_s"]),
                                        tx("enerji [kWh]", "energy [kWh]"): round(e["kWh"], 3),
                                        tx("davranış", "behaviour"): msg(e["davranış"])}
                                       for e in eps]), hide_index=True)
            st.caption(tx("Uyarı, bir ısıtıcı 10 dk kesintisiz çalışınca ya da 30 dk boyunca termostatla açılıp "
                          "kapanınca verilir. Aynı güç 3 dk içinde geri gelirse aynı oturum sayılır.",
                          "A warning is given when a heater runs for 10 min without a break, or keeps switching "
                          "on and off with its thermostat for 30 min. If the same power returns within 3 min, "
                          "it counts as the same session."))


def sim_ui():
    card = st.container(border=True)
    r1a, r1b, r1c = card.columns([3.2, 0.9, 1.9], vertical_alignment="bottom")
    preset = r1a.selectbox(tx("Hazır senaryo", "Preset scenario"), list(PRESETS), key=f"c_preset_{LK}",
                           format_func=lambda k: PRESETS[k][1] if LANG_EN else PRESETS[k][0])
    _, _, p_scen, p_scale = PRESETS[preset]
    seed = r1b.number_input(tx("Tohum", "Seed"), 0, 99, 0, key=f"c_seed_{LK}")
    scale = r1c.radio(tx("Uyarı süreleri", "Warning times"), [1.0, 0.1], index=0 if p_scale == 1.0 else 1,
                      key=f"scale_{preset}_{LK}", horizontal=True,
                      format_func=lambda x: (tx("gerçek (10 / 30 dk)", "real (10 / 30 min)") if x == 1.0
                                             else tx("10 kat kısa (1 / 3 dk)", "10× shorter (1 / 3 min)")),
                      help=tx("Yalnızca uyarı eşiklerini kısaltır, termostatın kendisi değişmez.",
                              "Only shortens the warning thresholds; the thermostat itself is unchanged."))
    r2a, r2b, r2c = card.columns([1.6, 4.4, 1.0], vertical_alignment="center")
    honest = r2a.checkbox(tx("Görülmemiş cihazlar", "Unseen devices"), True, key=f"c_honest_{LK}",
                          help=tx("Her sınıftan 2 cihaz eğitimden çıkarılır, demo yalnızca onları oynatır.",
                                  "Two devices per class are left out of training and the demo plays only those."))
    only230 = r2a.checkbox(tx("Yalnız 230 V cihazlar", "230 V devices only"), True, key=f"c_230_{LK}",
                           help=tx("Yalnızca 230 V / 50 Hz'de kaydedilmiş cihazlar (WHITED, COOLL; laptoplar BLOND'dan). "
                                   "Kapalıyken ABD kayıtları (PLAID, 120 V) da gelir.",
                                   "Only devices recorded at 230 V / 50 Hz (WHITED, COOLL; laptops from BLOND). "
                                   "When off, US recordings (PLAID, 120 V) are included too."))
    scen_key = f"scen_{preset}_{LK}"
    scen = st.session_state.get(scen_key, p_scen)          # ham metin aşağıdaki "Edit raw sequence" kutusunda
    r2b.markdown(seq_html(scen), unsafe_allow_html=True)
    play_clicked = wide_button(r2c, tx("▶ Oynat", "▶ Play"))
    with card.expander(tx("Ham diziyi düzenle", "Edit raw sequence")):
        scen = st.text_input(tx("Senaryo", "Scenario"), p_scen, key=scen_key, label_visibility="collapsed",
                             help=tx("sınıf:saniye, virgülle ayrılmış. bos = priz boş. utu ve isitici termostatla açılıp kapanır.",
                                     "class:seconds, comma separated. bos = socket empty. Classes: rezistif (kettle), "
                                     "sac_kurutma (hair dryer), laptop, vantilator (fan), akkor_ampul (bulb), supurge "
                                     "(vacuum). utu (iron) and isitici (space heater) cycle on a thermostat."))
        st.caption(tx("Biçim: sınıf:saniye, virgülle ayrılmış. bos = priz boş. Sınıflar: rezistif, sac_kurutma, laptop, "
                      "vantilator, akkor_ampul, supurge; termostatlı: utu, isitici.",
                      "Format: class:seconds, comma separated. bos = socket empty. Classes: rezistif (kettle), "
                      "sac_kurutma (hair dryer), laptop, vantilator (fan), akkor_ampul (bulb), supurge (vacuum); "
                      "thermostat-cycled: utu (iron), isitici (space heater)."))
    if play_clicked:
        st.session_state["demo"] = (scen, int(seed), bool(honest), float(scale), bool(only230))
    st.divider()
    if "demo" in st.session_state and len(st.session_state["demo"]) == 5:
        scen, seed, honest, scale, only230 = st.session_state["demo"]
        with st.spinner(tx("Hazırlanıyor (ilk seferde yaklaşık 1 dakika)…", "Preparing (about 1 minute the first time)…")):
            try:
                res = play(scen, seed, honest, scale, only230)
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()
        if res is None:
            st.error(tx("Senaryo okunamadı. Örnek biçim: laptop:6,bos:3,rezistif:6",
                        "Could not read the scenario. Example: laptop:6,bos:3,rezistif:6"))
            st.stop()
        msgs, segs, rms, sess, eps = res
        render_run(msgs, segs, rms, sess, eps, scale, f"{scen}_{seed}_{honest}")


def list_ports():
    """[(aygıt, etiket)]: Windows'ta COM3 · Silicon Labs CP210x … gibi."""
    try:
        from serial.tools import list_ports as lp
    except ImportError:
        return []
    return [(q.device, f"{q.device} · {q.description}") for q in lp.comports()]


fragment = getattr(st, "fragment", None)


def port_view():
    """Gerçek kart akışının görünümü; st.fragment varsa saniyede bir kendini yeniler."""
    ps = st.session_state.get("port_sess")
    if ps is None:
        return
    sn = ps.snapshot()
    if sn["error"]:
        st.error(tx(f"Port okunamadı: {sn['error']}", f"Could not read the port: {sn['error']}"))
    stt, last = sn["stats"], sn["last"]
    c = st.columns(6)
    c[0].metric(tx("Akım", "Current"), f"{last.irms:.2f} A" if last else "–")
    c[1].metric(tx("Gerilim", "Voltage"), f"{last.vrms:.0f} V" if last else "–")
    c[2].metric(tx("Güç", "Power"), f"{last.p_w:.0f} W" if last else "–")
    c[3].metric(tx("Süre", "Elapsed"), f"{int(sn['sure_s'] // 60):02d}:{int(sn['sure_s'] % 60):02d}")
    c[4].metric(tx("CRC hatası", "CRC errors"), stt.get("crc_hatasi", 0))
    c[5].metric(tx("Kayıp örnek", "Lost samples"), stt.get("kayip_ornek", 0))
    if len(sn["rms"]) < 50:
        st.info(tx("Veri bekleniyor… Kart açık ve doğru port seçili mi?", "Waiting for data… Is the board on and the right port selected?"))
        return
    render_run(sn["msgs"], [], sn["rms"], sn["sess"], sn["eps"], st.session_state.get("port_scale", 1.0),
               "kart", tt=sn["t"])


if fragment is not None:
    port_view_live = fragment(run_every=1.0)(port_view)
else:                                                       # eski Streamlit: elle yenile
    port_view_live = port_view


def port_ui():
    card = st.container(border=True)
    ps = st.session_state.get("port_sess")
    running = ps is not None and ps.alive
    c1, c2, c3, c4 = card.columns([2.4, 1.8, 1.9, 1.0], vertical_alignment="bottom")
    ports = list_ports()
    labels = dict(ports)
    port = c1.selectbox(tx("Seri port", "Serial port"), [d for d, _ in ports] or ["COM3"], key=f"p_port_{LK}",
                        format_func=lambda d: labels.get(d, d), disabled=running,
                        help=tx("Ölçümde CP2102 (Silicon Labs CP210x). ST-LINK portu yalnızca şebekesiz sınama içindir.",
                                "For measurements use the CP2102 (Silicon Labs CP210x). The ST-LINK port is only for tests without mains."))
    cal_dir = T.ROOT / "kalibrasyon"
    cals = ["(nominal)"] + sorted(q.name for q in cal_dir.glob("*.json") if "sim" not in q.name)
    cal_name = c2.selectbox(tx("Kalibrasyon", "Calibration"), cals, key=f"p_cal_{LK}", disabled=running,
                            help=tx("python -m src.calibrate --port COMx ile üretilen dosya. Yoksa nominal değerler.",
                                    "File made by python -m src.calibrate --port COMx. Otherwise nominal values."))
    scale = c3.radio(tx("Uyarı süreleri", "Warning times"), [1.0, 0.1], key=f"p_scale_{LK}", horizontal=True,
                     disabled=running,
                     format_func=lambda x: (tx("gerçek (10 / 30 dk)", "real (10 / 30 min)") if x == 1.0
                                            else tx("10 kat kısa (1 / 3 dk)", "10× shorter (1 / 3 min)")))
    demo = card.checkbox(tx("Demo kartı (sinyal kayıttan, sensör yok)", "Demo board (recorded signal, no sensors)"),
                         key=f"p_demo_{LK}", disabled=running,
                         help=tx("Firmware DEMO_DAC 1 ile yüklüyse işaretle. Kartın çaldığı cihazlar modelin eğitiminden çıkarılır.",
                                 "Tick when the firmware is built with DEMO_DAC 1. The devices it plays are left out of training."))
    if running:
        if wide_button(c4, tx("■ Durdur", "■ Stop")):
            ps.stop()
            st.rerun()
    else:
        if wide_button(c4, tx("▶ Başlat", "▶ Start")):
            from src import alerts as AL
            from src.calibration import load_json
            from src.live import PortSession
            with st.spinner(tx("Model hazırlanıyor (ilk seferde yaklaşık 1 dakika)…", "Preparing the model (about 1 minute the first time)…")):
                clf = demo_board_model() if demo else live_model(False, 0)[0]
            cal = None if cal_name == "(nominal)" else load_json(cal_dir / cal_name)
            if ps is not None:
                ps.stop()
            st.session_state["port_sess"] = PortSession(port, clf, cal, AL.Rules().scaled(scale))
            st.session_state["port_scale"] = scale
            st.rerun()
    card.caption(tx("⚠ Kutu prizdeyken ST-LINK micro-USB'si takılı olmaz; veri CP2102 → ADuM3160 yolundan gelir. "
                    "Demo kartı işaretli değilse model bütün veriyle eğitilmiştir.",
                    "⚠ While the box is plugged into the mains the ST-LINK micro-USB stays unplugged; data comes through "
                    "CP2102 → ADuM3160. Unless Demo board is ticked, the model is trained on all data."))
    st.divider()
    if ps is None:
        st.caption(tx("Portu seçip ▶ Başlat'a bas. Ekran saniyede bir yenilenir.", "Choose the port and press ▶ Start. The view refreshes every second."))
        return
    if not running:
        st.caption(tx("Akış durdu. Son durum aşağıda; yeniden başlatmak için ▶ Başlat.", "Stream stopped. Last state below; press ▶ Start to restart."))
        port_view()
    else:
        if fragment is None and st.button(tx("Yenile", "Refresh")):
            pass
        port_view_live()


with tab_c:
    source = st.radio(tx("Kaynak", "Source"), ["sim", "kart"], horizontal=True, key=f"c_src_{LK}",
                      format_func=lambda k: {"sim": tx("Simülatör (veri setleri)", "Simulator (datasets)"),
                                             "kart": tx("Gerçek kart (seri port)", "Real board (serial port)")}[k])
    if source == "kart":
        port_ui()
    else:
        sim_ui()

# --- 4. Testler ------------------------------------------------------------
with tab_t:
    st.caption(tx("Kart gerektirmeyen testler. Her biri birkaç saniye ile 1 dakika arası sürer.",
                  "Self-tests that need no hardware. Each takes a few seconds to a minute. "
                  "Their console output is in Turkish."))
    tests = {   # anahtar: (Türkçe ad, İngilizce ad, fonksiyon)
        "alici": ("Alıcı ve paket formatı", "Receiver and packet format",
                  lambda: __import__("src.receiver", fromlist=["x"]).self_test()),
        "sim": ("Simülatör, alıcı ve olay tespiti", "Simulator, receiver and event detection",
                lambda: __import__("src.simulator", fromlist=["x"]).self_test()),
        "kal": ("Kalibrasyon (kusurlu sanal kart)", "Calibration (faulty virtual board)",
                lambda: __import__("src.calibrate", fromlist=["x"]).main(
                    ["--sim", "--otomatik", "--cikti", str(ROOT / "kalibrasyon" / "kal_panel_sim.json")])),
        "enerji": ("Güç ve enerji hesabı", "Power and energy calculation",
                   lambda: __import__("src.energy", fromlist=["x"]).self_test()),
        "uyari": ("Isıtıcı uyarı kuralları", "Heater warning rules",
                  lambda: __import__("src.alerts", fromlist=["x"]).self_test()),
    }
    done = st.session_state.setdefault("testler", {})
    for key, (name_tr, name_en, fn) in tests.items():
        name = tx(name_tr, name_en)
        if st.button(name, key=f"t_{key}_{LK}"):
            with st.spinner(f"{name}…"):
                out, log = run_captured(fn)
            done[key] = (not isinstance(out, Exception) and out is not False and "KALDI" not in log
                         and "HATA" not in log, log)
        if key in done:
            passed, log = done[key]
            st.markdown(tx(":green[Geçti]", ":green[Passed]") if passed else
                        tx(":red[Kaldı.] Ayrıntı aşağıdaki çıktıda.", ":red[Failed.] See the output below."))
            with st.expander(tx("Çıktı", "Output"), expanded=not passed):
                st.code(log or tx("(çıktı yok)", "(no output)"), language=None)


# --- 5. Kayıtlar ------------------------------------------------------------
with tab_r:
    idx = ROOT / "kayitlar" / "kayitlar.csv"
    if idx.exists():
        k = pd.read_csv(idx)
        ok = k.uyari.isna() | (k.uyari == "")
        st.metric(tx("Prototip kayıtları", "Prototype recordings"), f"{len(k)}")
        st.caption(tx(f"{int(ok.sum())} kayıt sorunsuz", f"{int(ok.sum())} without problems"))
        summ = k.assign(sorunsuz=ok).groupby(["sinif", "cihaz", "kademe"]).agg(
            kayit=("dosya", "size"), sorunsuz=("sorunsuz", "sum"), i_rms_a=("i_rms_a", "median"),
            p_w=("p_w", "median")).reset_index()
        if LANG_EN:
            summ = summ.rename(columns={"sinif": "class", "cihaz": "device", "kademe": "setting", "kayit": "recordings",
                                        "sorunsuz": "ok", "i_rms_a": "I rms [A]", "p_w": "P [W]"})
        st.dataframe(summ, hide_index=True)
        with st.expander(tx("Bütün kayıtlar", "All recordings")):
            st.dataframe(k, hide_index=True)
    else:
        st.caption(tx("Henüz prototip kaydı yok. Kart gelince: `python -m src.collect --port COMx --cihaz … --sinif …`",
                      "No prototype recordings yet. Once the board is here: "
                      "`python -m src.collect --port COMx --cihaz … --sinif …`"))
    cals = sorted((ROOT / "kalibrasyon").glob("kal_*.json"))
    st.subheader(tx("Kalibrasyon dosyaları", "Calibration files"))
    if cals:
        f = st.selectbox(tx("Dosya", "File"), cals, key=f"r_cal_{LK}", format_func=lambda p: p.name)
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        info = d.pop("_bilgi", {})
        a, b = st.columns(2)
        a.json(d)
        if info:
            b.json(info)
    else:
        st.caption(tx("Henüz kalibrasyon yok. Kart gelince: `python -m src.calibrate --port COMx`",
                      "No calibration yet. Once the board is here: `python -m src.calibrate --port COMx`"))
