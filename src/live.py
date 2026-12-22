"""
Canlı hat: kart (ya da simülatör) → paketler → olay tespiti → öznitelik → "tanımadım" kapılı sınıflandırıcı → ekran.

Komut satırı (sinyal işleme klasöründen):
  python -m src.live sim                       # simülatörle, modelin hiç görmediği cihazlarla canlı demo
  python -m src.live sim --senaryo "bos:2,laptop:8,bos:3,rezistif:8,bos:2" --hiz 5
  python -m src.live port --port COM5          # gerçek kart
  python -m src.live dosya kayitlar/x.npz      # alıcının ya da simülatörün kaydını yeniden oynat
  python -m src.live degerlendir --n 40        # simülatörde toplu doğruluk ve gecikme (rapor için)

Akış, periyot periyot:
  1. Her paket (256 örnek = 20 ms) volta ve ampere çevrilir. Kayıp paketin yeri bir öncekinin kopyasıyla doldurulur.
  2. Periyodun RMS'i olay dedektörüne (D-12, ThresholdDetector h=0.8) verilir.
  3. Dedektör "açma" ya da "değişim" bildirip akım oturunca, yeterince kararlı periyot birikmesi beklenir.
     Sonra açılıştan 10 periyot önceden başlayan pencere (T-03 kuralı) eğitimdeki ön işleme ve özniteliklerden geçer.
  4. OpenSetClassifier (D-11) karar verir: sınıf, "rezistif ısıtıcı (muhtemelen …)" ya da "tanımadım".
  5. "Kapama" gelince "çıkarıldı". Saniyede bir anlık akım, gerilim ve güç de yazılabilir.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import sys
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import alerts as AL, config, energy as EN, events as E, features as ft, preprocess as pp, protocol as P, train as T
from .calibration import Calibration, correct_phase, load_json
from .hardware import Board
from .openset import HEATERS, UNKNOWN, OpenSetClassifier
from .receiver import to_physical

N = config.SAMPLES_PER_CYCLE
FS = config.FS_HW
F = config.F_GRID
COLS = T.FEATURE_SETS["hepsi"]
LOG_FEATS = ["thd", "crest", "irms", "acilis_tepe", "oturma_s"] + [f"h{h}_oran" for h in range(2, 16)]
LOG_IDX = [COLS.index(c) for c in LOG_FEATS if c in COLS]
HEATER_P = 0.67                 # D-11
PRE = 10                        # açılıştan önce pencereye alınan periyot (T-03: ≥ 10)
MIN_AFTER = 60                  # açılıştan sonra en az bu kadar periyot bekle (kayma_25 + kararlı blok)
MAX_WAIT = 200                  # T-10: akım oturmadıysa açılıştan en fazla bu kadar periyot (4 s) bekle
RECHECK = 5                     # T-10: oturmadıysa bu kadar periyot sonra yeniden bak
MODEL_DIR = T.ROOT / "results" / "canli_modeller"
DEMO_JSON = T.ROOT / "results" / "20_demo_cihazlar.json"      # demo kartının çaldığı cihazlar (scripts/20)

NAMES = {"rezistif": "kettle", "sac_kurutma": "saç kurutma", "laptop": "laptop",
         "vantilator": "vantilatör", "akkor_ampul": "akkor ampul", "supurge": "süpürge", UNKNOWN: "TANIMADIM"}


def pretty(label: str) -> str:
    if label.startswith("rezistif ısıtıcı"):
        inner = label[label.index("(") + 1: -1]                      # "muhtemelen sac_kurutma, %55"
        for k, v in NAMES.items():
            inner = inner.replace(k, v)
        return f"rezistif ısıtıcı ({inner})"
    return NAMES.get(label, label)


# ---------------------------------------------------------------------------
# 1. Model: 05 tablosuyla eğitilen OpenSetClassifier (dışarıda tutulan cihazlar hariç), önbellekli
# ---------------------------------------------------------------------------
V_230 = 170.0      # bu gerilimin üstündeki kayıtlar "230 V" sayılır (D-16)


@functools.lru_cache(maxsize=1)
def group_vrms() -> dict[str, float]:
    """Her cihazın (grubun) kayıtlarındaki ortanca şebeke gerilimi [V] (05'in temsilci periyotlarından)."""
    df, V, _ = T.load_table(with_cycles=True)
    v = np.sqrt((V ** 2).mean(1))
    v = np.where(v < 50, 230.0, v)                       # gerilimi kaydedilmemiş tek COOLL kaydı (D-16)
    return pd.Series(v, index=df.index).groupby(df.group.to_numpy()).median().to_dict()


def holdout_groups(df: pd.DataFrame, per_class=2, seed=0, only_230=False) -> list[str]:
    """
    Her sınıftan rastgele `per_class` cihaz (grup): dürüst demo için eğitime girmezler.

    only_230 (T-09): cihazlar yalnızca 230 V'ta kaydedilmiş olanlar arasından seçilir. Laptop gibi
    simulator.BLOND_230'daki sınıflar için tablodan cihaz çıkarılmaz; demo onları BLOND'dan alır
    (BLOND eğitimde hiç yok, yani zaten görülmemiş).
    """
    from .simulator import BLOND_230
    rng = np.random.default_rng(seed)
    gv = group_vrms() if only_230 else None
    out = []
    for lab, g in df.groupby("label"):
        groups = sorted(g.group.unique())
        if not only_230:
            out += list(rng.choice(groups, size=min(per_class, len(groups) - 1), replace=False))
            continue
        if lab in BLOND_230:
            continue
        g230 = [x for x in groups if gv.get(x, 0.0) >= V_230]
        k = min(per_class, max(len(g230) - 1, 0))
        out += list(rng.choice(g230, size=k, replace=False)) if k else []
    return out


def demo_pool(hold, seed=0, only_230=False):
    """Simülatörün cihaz havuzu. hold boşsa bütün cihazlar (only_230 ise yalnız 230 V olanlar)."""
    from . import simulator as S
    if not only_230:
        return S.ClipPool(groups=hold or None, seed=seed)
    groups = list(hold) or [g for g, v in group_vrms().items() if v >= V_230]
    return S.ClipPool(groups=groups, seed=seed, blond_labels=S.BLOND_230)


def demo_groups() -> list[str]:
    """Demo modunda kartın çaldığı cihazlar: eğitimden çıkarılır ki model onları önceden görmüş olmasın."""
    return sorted({d["grup"] for d in json.loads(DEMO_JSON.read_text(encoding="utf-8"))})


def train_model(exclude_groups=(), seed=0, cache=True) -> OpenSetClassifier:
    import joblib
    df = T.load_table()
    key = hashlib.md5(json.dumps(sorted(exclude_groups)).encode() + str(seed).encode()).hexdigest()[:10]
    path = MODEL_DIR / f"model_{key}.joblib"
    if cache and path.exists():
        return joblib.load(path)
    tr = df[~df.group.isin(exclude_groups)]
    clf = OpenSetClassifier(sorted(df.label.unique()), LOG_IDX, heater_p=HEATER_P, seed=seed)
    clf.fit(tr[COLS].values, tr.label.values, tr.group.values)
    clf.median_ = tr[COLS].median().values                 # eksik öznitelik olursa yerine
    clf.exclude_groups_ = list(exclude_groups)
    if cache:
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(clf, path)
    return clf


# ---------------------------------------------------------------------------
# 2. Canlı hat
# ---------------------------------------------------------------------------
@dataclass
class Message:
    t: float                    # akışın başından saniye
    kind: str                   # "takildi", "cikarildi", "degisti", "durum", "uyari", "bilgi" (T-08)
    text: str
    label: str = ""             # sınıflandırıcının ham çıktısı
    p: float = np.nan           # en olası sınıfın olasılığı
    z: float = np.nan           # yabancılık skoru (eşik: clf.threshold_)
    onset: int = -1             # olayın periyodu
    latency_s: float = np.nan   # açılıştan karara kadar geçen süre
    irms: float = np.nan
    p_w: float = np.nan             # takıldı: kararlı güç; çıkarıldı: açık kaldığı süredeki ortalama güç
    energy_wh: float = np.nan       # çıkarıldı: cihazın harcadığı enerji (T-07)
    duration_s: float = np.nan      # çıkarıldı: açık kalma süresi
    vrms: float = np.nan
    pf: float = np.nan              # takıldı: güç faktörü ve THD (T-08: "direnç mi?" kuralı)
    thd: float = np.nan


@dataclass
class LivePipeline:
    clf: OpenSetClassifier
    board: Board = field(default_factory=Board)
    cal: Calibration | None = None
    keep_s: float = 30.0
    status_every_s: float = 0.0             # > 0 ise bu aralıkla "durum" mesajı
    rules: AL.Rules | None = None           # ısıtıcı güvenliği kuralları (T-08); None → varsayılan
    alerts: bool = True

    def __post_init__(self):
        if self.cal is None:
            self.cal = Calibration.nominal(self.board)
        self.det = E.ThresholdDetector(h=0.8, fast_off=True)   # T-12: çıkarma kararı gürültüyü beklemesin
        self.det.reset()
        self.cyc: deque = deque(maxlen=int(self.keep_s * F))   # (k, v, i)
        self.k_next = None
        self.pending: list[tuple[E.Event, int]] = []
        self.current = None                                     # şu an takılı cihazın etiketi
        self.lost_cycles = 0
        self._last_status = 0
        self.total_j = 0.0                                      # akışın başından beri toplam enerji [J]
        self.sess: dict | None = None                           # şu an takılı cihazın enerji sayacı
        self.sessions: list[dict] = []                          # biten oturumlar (cihaz, süre, güç, enerji)
        self.watch = AL.HeaterWatch(self.rules or AL.Rules()) if self.alerts else None
        self._det_last, self._det_state = None, None            # dedektörün birleştirmesini izlemek için
        self._classified: set[int] = set()                      # sınıflandırılmış olayların açılış periyodu

    # --- paket girişi ---
    def feed(self, packets) -> list[Message]:
        out = []
        for p in packets:
            if p.type != P.TYPE_NORMAL:
                continue
            k = p.sample_index // N
            i, v = to_physical(p, self.board, self.cal)
            if self.k_next is not None and k > self.k_next and self.cyc:
                _, v0, i0 = self.cyc[-1]
                for kk in range(self.k_next, k):                # kayıp: öncekinin kopyası
                    self.lost_cycles += 1
                    out += self._cycle(kk, v0, i0)
            elif self.k_next is not None and k < self.k_next:
                continue                                        # geç gelen / tekrar eden paket
            out += self._cycle(k, v, i)
            self.k_next = k + 1
        return out

    # --- periyot ---
    def _cycle(self, k, v, i) -> list[Message]:
        out = []
        self.cyc.append((k, v, i))
        pk = EN.cycle_power(v, i)
        self.total_j += pk / F
        if self.sess is not None:
            self.sess["j"] += pk / F
            self.sess["v2"] += float(np.mean(v ** 2))
            self.sess["n"] += 1
        rms = float(np.sqrt(np.mean((i - i.mean()) ** 2)))
        ev = self.det.update(float(E.to_log(np.array([rms]))[0]))
        k0 = self.cyc[0][0]
        if ev is not None:
            onset, settled = ev.onset + self._det_offset(k), ev.settled + self._det_offset(k)
            if ev.kind == "kapama":
                for pev, _ in list(self.pending):              # T-10: akımın oturmasını beklerken çıkarıldı
                    if onset - pev.onset >= MIN_AFTER:          # yeterince açık kaldıysa eldekiyle karar ver
                        out.append(self._classify(pev, onset, k0))
                        self._classified.add(pev.onset)
                self.pending.clear()
                what = f" ({pretty(self.current)})" if self.current else ""
                m = Message(k / F, "cikarildi", f"ÇIKARILDI{what}", onset=onset)
                s = self._close_session(onset)
                if s:
                    m.energy_wh, m.duration_s, m.p_w, m.vrms = s["wh"], s["sure_s"], s["p_w"], s["vrms"]
                    m.text += f"  · {s['sure_s']:.1f} s açık, ort. {s['p_w']:.0f} W, {s['wh']:.2f} Wh"
                out.append(m)
                self.current = None
            else:
                if self.sess is None:
                    self._open_session(onset)
                due = max(settled + config.N_STEADY_CYCLES + 2, onset + MIN_AFTER)
                self.pending.append((E.Event(ev.alarm, onset, settled, ev.kind, ev.before, ev.after), due))
        self._follow_merge(k)
        for ev, due in list(self.pending):
            if k >= due:
                self.pending.remove((ev, due))
                before = self.current
                m = self._classify(ev, k, k0, may_wait=k < ev.onset + MAX_WAIT)
                if m is None:
                    self.pending.append((ev, k + RECHECK))    # T-10: akım hâlâ değişiyor (ör. motor kalkışı), bekle
                    continue
                self._classified.add(ev.onset)
                if ev.kind == "birlesim" and m.label == before:
                    continue          # birleştirme sonrası yeniden sınıflandırma aynı cevabı verdi: mesaj gereksiz (T-09)
                out.append(m)
        if self.status_every_s and k - self._last_status >= self.status_every_s * F:
            self._last_status = k
            out.append(self._status(k))
        if self.watch is not None:                              # ısıtıcı güvenliği (T-08)
            extra = []
            for m in out:
                if m.kind in ("takildi", "degisti", "cikarildi"):
                    extra += self.watch.on_message(m)
            if k % int(F) == 0:
                extra += self.watch.tick(k / F)
            out += [Message(t, kind, txt) for t, kind, txt in extra]
        return out

    def finish(self) -> list[Message]:
        """Akış bittiğinde: süren ısıtıcı oturumunun özeti (varsa)."""
        if self.watch is None or self.k_next is None:
            return []
        return [Message(t, kind, txt) for t, kind, txt in self.watch.finish(self.k_next / F)]

    # --- enerji sayacı (T-07) ---
    def _open_session(self, onset):
        # açılış, tespitten birkaç periyot önce: o periyotları geçmişten ekle
        past = [(EN.cycle_power(v, i), float(np.mean(v ** 2))) for kk, v, i in self.cyc if kk >= onset]
        self.sess = {"on": onset, "j": sum(p for p, _ in past) / F, "v2": sum(q for _, q in past), "n": len(past)}

    def _close_session(self, off):
        s, self.sess = self.sess, None
        if s is None:
            return None
        # kapanıştan sonra sayılmış periyotları çıkar (güçleri ~0 ama tam olsun)
        after = [(EN.cycle_power(v, i), float(np.mean(v ** 2))) for kk, v, i in self.cyc if kk >= off]
        j = s["j"] - sum(p for p, _ in after) / F
        n = max(s["n"] - len(after), 1)
        dur = max(off - s["on"], 1) / F
        out = {"cihaz": self.current or "?", "basla_s": s["on"] / F, "sure_s": dur, "p_w": j / dur,
               "wh": j / 3600, "vrms": float(np.sqrt((s["v2"] - sum(q for _, q in after)) / n))}
        self.sessions.append(out)
        return out

    def open_session(self, k=None) -> dict | None:
        """Akış bittiğinde hâlâ takılı cihaz varsa onun o ana kadarki durumu."""
        if self.sess is None:
            return None
        k = self.k_next if k is None else k
        dur = max(k - self.sess["on"], 1) / F
        return {"cihaz": self.current or "?", "basla_s": self.sess["on"] / F, "sure_s": dur,
                "p_w": self.sess["j"] / dur, "wh": self.sess["j"] / 3600,
                "vrms": float(np.sqrt(self.sess["v2"] / max(self.sess["n"], 1))), "acik": True}

    def _follow_merge(self, k):
        """
        Dedektör, bir açılıştan sonraki 3 s içinde gelen ikinci adımı ayrı olay saymaz, ilk olaya
        birleştirir (events.CusumDetector.merge: önce fan/lamba, sonra ısıtıcı). Canlı hat bunu
        izlemezse sınıflandırma yalnızca ilk küçük adıma bakar (T-08'de bulundu: iki kademeli
        açılan bir ısıtıcı "tanımadım" oldu). Birleştirme olunca:
          - olay henüz sınıflandırılmadıysa sınıflandırma ikinci adımın oturmasına ertelenir;
          - sınıflandırıldıysa yeniden sınıflandırılır; cevap değiştiyse "DEĞİŞTİ" mesajı çıkar, aynıysa
            mesaj yazılmaz (T-09: şarja başlayan laptoplarda gereksiz "DEĞİŞTİ → laptop" mesajları çıkıyordu).
        """
        last = self.det.events[-1] if self.det.events else None
        state = (last.settled, last.after) if last is not None else None
        if last is not None and last is self._det_last and state != self._det_state and last.kind != "kapama":
            off = self._det_offset(k)
            onset = last.onset + off
            settled = (last.settled + off) if last.settled >= 0 else k
            due = max(settled + config.N_STEADY_CYCLES + 2, onset + MIN_AFTER, k + 1)
            waiting = [(e, d) for e, d in self.pending if e.onset == onset]
            for item in waiting:
                self.pending.remove(item)
            kind = "acma" if waiting or onset not in self._classified else "birlesim"
            self.pending.append((E.Event(last.alarm + off, onset, settled, kind, last.before, last.after), due))
        self._det_last, self._det_state = last, state

    def _det_offset(self, k):
        # dedektörün periyot sayacı ile akışın periyot numarası arasındaki fark (akış 0'dan başlamayabilir)
        return k - self.det.k

    def _window(self, a, b):
        sel = [(v, i) for kk, v, i in self.cyc if a <= kk <= b]
        return np.concatenate([s[0] for s in sel]), np.concatenate([s[1] for s in sel])

    def _classify(self, ev: E.Event, k, k0, may_wait=False) -> Message | None:
        a = max(ev.onset - PRE, k0)
        v, i = self._window(a, k)
        p = pp.process_record(v, i, FS, F, apply_hw_filter=False, min_level_frac=0.5)   # T-08
        if may_wait and p.steady.stop < len(p.I) - 1:
            # T-10: kararlı blok pencerenin sonunda değil → akım hâlâ değişiyor (motor kalkışı gibi). Sabit bir
            # süre sonra karar vermek, vantilatörün 3.3 A'lik kalkış tepesine bakıp "ısıtıcı"/"tanımadım"
            # demesine yol açıyordu. Arayan bir süre sonra yeniden dener (en fazla açılıştan MAX_WAIT periyot).
            return None
        v_cycle = correct_phase(p.v_cycle, self.cal)          # kalibrasyonun faz düzeltmesi (D-14)
        fv = ft.feature_vector(v_cycle, p.i_cycle)
        fv.update(ft.transient_features(p.I, p.steady, p.f_est))
        x = np.array([[fv.get(c, np.nan) for c in COLS]], float)
        bad = ~np.isfinite(x[0])
        x[0, bad] = self.clf.median_[bad]
        label = self.clf.predict(x)[0]
        proba = self.clf.rf_.predict_proba(x)[0]
        z = float(self.clf.unknown_score(x)[0])
        kind = "takildi" if ev.kind == "acma" else "degisti"
        self.current = label
        word = "TAKILDI" if kind == "takildi" else "DEĞİŞTİ"
        txt = f"{word} → {pretty(label)}"
        if label != UNKNOWN and not label.startswith("rezistif ısıtıcı"):
            txt += f" (%{100 * proba.max():.0f})"
        txt += f"  · {fv['irms']:.2f} A, {fv['p']:.0f} W"
        return Message(k / F, kind, txt, label, float(proba.max()), z, ev.onset, (k - ev.onset) / F,
                       float(fv["irms"]), float(fv["p"]), pf=float(fv["pf"]), thd=float(fv["thd"]))

    def _status(self, k) -> Message:
        last = list(self.cyc)[-int(F):]
        v = np.concatenate([c[1] for c in last])
        i = np.concatenate([c[2] for c in last])
        i, v = i - i.mean(), v - v.mean()                     # AC bileşen: merkez (ofset) hatası ekrana yansımasın
        irms, vrms, pw = np.sqrt(np.mean(i ** 2)), np.sqrt(np.mean(v ** 2)), np.mean(v * i)
        return Message(k / F, "durum", f"{irms:5.2f} A  {vrms:5.0f} V  {pw:6.0f} W  · toplam {self.total_j / 3600:.2f} Wh",
                       irms=irms, p_w=pw, vrms=vrms)


# ---------------------------------------------------------------------------
# 3. Kaynaklar ve çalıştırma
# ---------------------------------------------------------------------------
def run(source, pipe: LivePipeline, printer=print, until=None):
    """source: read(n) → bytes (pyserial, SimSerial). Mesajları yazar, hepsini döndürür."""
    parser, msgs = P.Parser(), []
    t0 = time.time()
    while True:
        chunk = source.read(8192)
        if chunk:
            for m in pipe.feed(parser.feed(chunk)):
                msgs.append(m)
                if printer:
                    printer(f"[{m.t:6.1f} s] {m.text}")
        elif getattr(source, "done", False):
            break
        if until and time.time() - t0 > until:
            break
    return msgs, parser.stats


def replay(packets, pipe: LivePipeline, printer=print):
    msgs = []
    for p in packets:
        for m in pipe.feed([p]):
            msgs.append(m)
            if printer:
                printer(f"[{m.t:6.1f} s] {m.text}")
    for m in pipe.finish():                                  # süren ısıtıcı oturumunun özeti (T-08)
        msgs.append(m)
        if printer:
            printer(f"[{m.t:6.1f} s] {m.text}")
    return msgs


class PortSession:
    """
    Gerçek karttan canlı akış (panelin "Gerçek kart" kaynağı). Arka planda portu okur, paketleri
    LivePipeline'a verir; panel snapshot() ile o ana kadarki durumu alır. Komut satırındaki
    `python -m src.live port` ile aynı hat, yalnızca ekran farklı.
    """

    def __init__(self, port, clf, cal=None, rules=None, baud=1_000_000, keep_min=60):
        import threading
        self.port, self.baud = port, baud
        self.pipe = LivePipeline(clf, Board(), cal, status_every_s=1.0, rules=rules)
        self.parser = P.Parser()
        self.msgs: list[Message] = []
        self.rms: deque = deque(maxlen=int(keep_min * 60 * F))   # (periyot no, akım RMS)
        self.error: str | None = None
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._loop, daemon=True)
        self._th.start()

    @property
    def alive(self) -> bool:
        return self._th.is_alive()

    def _loop(self):
        from .receiver import open_port
        try:
            with open_port(self.port, self.baud) as ser:
                ser.write(P.CMD_NORMAL)                       # kart kalibrasyon kipinde kalmışsa
                ser.reset_input_buffer()
                while not self._stop.is_set():
                    chunk = ser.read(8192)
                    if not chunk:
                        continue
                    pk = self.parser.feed(chunk)
                    with self._lock:
                        for p in pk:
                            if p.type == P.TYPE_NORMAL:
                                i, _ = to_physical(p, self.pipe.board, self.pipe.cal)
                                self.rms.append((p.sample_index // N, float(np.sqrt(np.mean((i - i.mean()) ** 2)))))
                        self.msgs += self.pipe.feed(pk)
        except BaseException as e:                            # noqa: BLE001 (port açılamadı, kablo çekildi…)
            self.error = f"{type(e).__name__}: {e}"

    def stop(self):
        self._stop.set()
        self._th.join(timeout=2)

    def snapshot(self) -> dict:
        """Zamanlar akışın başından saniye (kartın açılıştan beri saydığı indeksten bağımsız)."""
        from dataclasses import replace
        with self._lock:
            ks = np.array([k for k, _ in self.rms], dtype=float)
            r = np.array([x for _, x in self.rms])
            t0 = ks[0] / F if len(ks) else 0.0
            now = (self.pipe.k_next or 0) / F
            msgs = [replace(m, t=m.t - t0) for m in self.msgs]
            sess = list(self.pipe.sessions)
            if (o := self.pipe.open_session()) is not None:
                sess.append(o)
            w = self.pipe.watch
            eps = [] if w is None else [
                {"başlangıç": e.start - t0, "süre_s": e.elapsed(e.end or now), "döngü": e.cycles, "açık_s": e.on_total,
                 "kWh": e.energy_wh / 1000, "davranış": AL.behavior(e, e.end or now, w.rules)} for e in w.episodes]
            st = dict(self.parser.stats)
        last = next((m for m in reversed(msgs) if m.kind == "durum"), None)
        return {"t": (ks - ks[0]) / F if len(ks) else ks, "rms": r, "msgs": msgs, "sess": sess, "eps": eps,
                "stats": st, "last": last, "sure_s": float(now - t0) if len(ks) else 0.0, "error": self.error}


# ---------------------------------------------------------------------------
# 4. Simülatörde toplu değerlendirme (rapor için sayı)
# ---------------------------------------------------------------------------
def evaluate(n_steps=40, seed=0, per_class=2, printer=None, only_230=False):
    """
    Modelin görmediği cihazlarla rastgele senaryolar: her adım "bos:3, <sınıf>:8".
    Ölçülen: olay bulundu mu, karar doğru mu (hiyerarşik çıktı ayrı), gecikme.
    only_230 (T-09): görülmemiş cihazlar yalnız 230 V kayıtlardan; laptop BLOND'dan.
    """
    from . import simulator as S
    df = T.load_table()
    hold = holdout_groups(df, per_class, seed, only_230=only_230)
    clf = train_model(hold, seed)
    pool = demo_pool(hold, seed, only_230=only_230)
    rng = np.random.default_rng(seed)
    classes = sorted(set(pool.df.label.unique()) | set(pool.blond))
    steps = []
    for _ in range(n_steps):
        steps += [("bos", 3.0), (str(rng.choice(classes)), 8.0)]
    steps.append(("bos", 3.0))
    segs: list[S.Segment] = []
    pk = [p for _, p in S.packets(S.cycles(steps, pool, seed, segments=segs), Board(seed=seed))]
    msgs = replay(pk, LivePipeline(clf), printer)
    rows = []
    for s in segs:
        if s.label == S.OFF:
            continue
        m = [x for x in msgs if x.kind in ("takildi", "degisti") and s.start // N <= x.onset < s.end // N]
        out = m[0].label if m else "(bulunamadı)"
        rows.append(dict(gercek=s.label, cikti=out, grup=s.group, gecikme_s=m[0].latency_s if m else np.nan,
                         tam_dogru=out == s.label,
                         hiyerarsik=out.startswith("rezistif ısıtıcı") and s.label in HEATERS,
                         tanimadim=out == UNKNOWN, ek_olay=max(0, len(m) - 1)))
    r = pd.DataFrame(rows)
    kap = [x for x in msgs if x.kind == "cikarildi"]
    summary = {
        "adim": len(r), "dogru": round(r.tam_dogru.mean(), 3),
        "dogru_veya_hiyerarsik": round((r.tam_dogru | r.hiyerarsik).mean(), 3),
        "tanimadim": round(r.tanimadim.mean(), 3),
        "yanlis_isim": round((~r.tam_dogru & ~r.hiyerarsik & ~r.tanimadim & (r.cikti != "(bulunamadı)")).mean(), 3),
        "bulunamadi": int((r.cikti == "(bulunamadı)").sum()), "ek_olay": int(r.ek_olay.sum()),
        "cikarildi_mesaji": len(kap), "gecikme_medyan_s": round(r.gecikme_s.median(), 2),
        "gecikme_p90_s": round(r.gecikme_s.quantile(0.9), 2), "disarida_tutulan_grup": len(hold),
    }
    return r, summary


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Canlı hat")
    sub = ap.add_subparsers(dest="komut", required=True)
    s = sub.add_parser("sim")
    s.add_argument("--senaryo", default="bos:2,laptop:8,bos:3,rezistif:8,bos:3,sac_kurutma:8,bos:3,vantilator:8,bos:2")
    s.add_argument("--hiz", type=float, default=1.0, help="1 = gerçek zaman, 5 = beş kat hızlı")
    s.add_argument("--tohum", type=int, default=0)
    s.add_argument("--hepsi", action="store_true", help="modelin eğitimde gördüğü cihazlar da seçilebilsin")
    s.add_argument("--durum", type=float, default=0.0, help="bu kadar saniyede bir anlık A/V/W yaz")
    s.add_argument("--yalniz230", action="store_true",
                   help="yalnız 230 V'ta kaydedilmiş cihazlar (WHITED, COOLL); laptop BLOND'dan (T-09)")
    po = sub.add_parser("port")
    po.add_argument("--port", required=True)
    po.add_argument("--baud", type=int, default=1_000_000)
    po.add_argument("--kalibrasyon", default=None, help="kalibrasyon .json (yoksa nominal değerler)")
    po.add_argument("--durum", type=float, default=1.0)
    po.add_argument("--demo", action="store_true", help="kart demo modunda (DEMO_DAC 1): çalınan cihazlar eğitim dışı")
    d = sub.add_parser("dosya")
    d.add_argument("dosya")
    e = sub.add_parser("degerlendir")
    e.add_argument("--n", type=int, default=40)
    e.add_argument("--tohum", type=int, default=0)
    e.add_argument("--yalniz230", action="store_true", help="görülmemiş cihazlar yalnız 230 V'tan; laptop BLOND'dan")
    args = ap.parse_args(argv)

    if args.komut == "sim":
        from . import simulator as S
        df = T.load_table()
        hold = [] if args.hepsi else holdout_groups(df, 2, args.tohum, only_230=args.yalniz230)
        print("Model hazırlanıyor (ilk seferde ~1 dk, sonra önbellekten)…", flush=True)
        clf = train_model(hold, args.tohum)
        pool = demo_pool(hold, args.tohum, only_230=args.yalniz230)
        steps = S.parse_scenario(args.senaryo)
        src = S.SimSerial(steps, pool, args.tohum, speed=args.hiz)
        print(f"Senaryo: {args.senaryo}  ({'modelin görmediği ' + str(len(hold)) + ' cihazdan' if hold else 'bütün cihazlardan'})\n")
        msgs, st = run(src, LivePipeline(clf, status_every_s=args.durum))
        print("\nGerçekte olan:")
        for g in src.segments:
            if g.label != S.OFF:
                print(f"  {g.onset / FS:6.1f} s  {pretty(g.label):16s} {g.group}")
    elif args.komut == "port":
        from .receiver import open_port
        clf = train_model(demo_groups() if args.demo else [], 0)
        board = Board()
        cal = load_json(args.kalibrasyon) if args.kalibrasyon else None
        with open_port(args.port, args.baud) as ser:
            ser.reset_input_buffer()
            run(ser, LivePipeline(clf, board, cal, status_every_s=args.durum))
    elif args.komut == "dosya":
        from .receiver import load_recording
        packets, meta = load_recording(args.dosya)
        replay(packets, LivePipeline(train_model([], 0)))
        if "gercek" in meta:
            print("\nGerçekte olan:", [(round(g["onset"] / FS, 1), g["label"]) for g in meta["gercek"] if g["label"] != "bos"])
    elif args.komut == "degerlendir":
        r, summ = evaluate(args.n, args.tohum, only_230=args.yalniz230)
        print(r.groupby("gercek")[["tam_dogru", "hiyerarsik", "tanimadim"]].mean().round(2))
        print(json.dumps(summ, ensure_ascii=False, indent=1))
        out = T.ROOT / "results" / ("19_canli_230v.csv" if args.yalniz230 else "12_canli_degerlendirme.csv")
        r.to_csv(out, index=False)
        print("→", out)


if __name__ == "__main__":
    main()
