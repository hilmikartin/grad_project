"""
Kartın yerine geçen benzetici: veri setlerindeki kayıtlardan, kartın göndereceği bayt akışının aynısını üretir.

Ne için?
  - Canlı hattı (alıcı → olay tespiti → öznitelik → sınıflandırıcı → ekran) kart gelmeden kurup sınamak.
  - B planı: kart son anda çalışmazsa sunumdaki canlı demo simülatörle yapılır.

Nasıl?
  1. Senaryo: "laptop:10,bos:3,rezistif:8" = laptop 10 s çalışır, 3 s priz boş, kettle 8 s çalışır.
  2. Her cihaz adımı için 6 sınıflı tablodan (05) bir kayıt seçilir ve periyotlarına bölünür (gerilimin
     yükselen sıfır geçişinden başlayan 256 örnek; ön işlemeyle aynı). Kayıt kısa olduğu için açılıştan sonra
     kararlı 10 periyot, küçük bir oynamayla (%0.2) tekrar edilerek istenen süreye uzatılır.
  3. Akış periyot periyot kartın benzetiminden (`hardware.Board`, 12 bit, ×1/×8) geçer. Her periyot = 256 örnek
     = bir paket (`protocol`). Kanal seçimi MCU'daki kuralın aynısı (`choose_gain`).
  4. Çıktı ya bir dosya (alıcının kayıt biçimiyle, .npz) ya da gerçek zamanlı bir bayt akışı (`SimSerial`).

Gerilim: cihaz çalışırken kaydın kendi gerilimi kullanılır (öznitelikler eğitimdekiyle aynı çıksın diye; PLAID'de
120 V). Priz boşken bir önceki kaydın gerilim periyodu sürer. Her periyot sıfır geçişinden başladığı için
kayıtların birleştiği yerde faz kopmuyor; yalnızca genlik değişebiliyor.

Komut satırı:
  python -m src.simulator test
  python -m src.simulator dosya --senaryo "laptop:10,bos:3,rezistif:8,bos:3,sac_kurutma:8" --cikti kayitlar/sim.npz
  python -m src.simulator dosya --senaryo ... --veri COOLL,WHITED --tohum 3 --kalibrasyon
"""
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, loader, preprocess as pp, protocol as P
from .hardware import Board

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TABLE = ROOT / "results" / "05_oznitelikler_6sinif.csv"
BLOND_CUTS = ROOT / "results" / "12_blond_kesitler.npz"   # D-15'in açılış kesitleri (230 V, 50 Hz, 6.4 kHz)
BLOND_LABELS = {"Laptop": "laptop"}                      # BLOND sınıfı → proje sınıfı
BLOND_230 = ("laptop",)                                  # "yalnız 230 V" demoda BLOND'dan gelen sınıflar (T-09)
N = config.SAMPLES_PER_CYCLE
FS = config.FS_HW
OFF = "bos"

# Termostatlı ısıtıcılar (T-08): aynı rezistif klip, termostat desenine göre açılıp kapanır.
# Süreler saniye; her döngüde aralıktan rastgele seçilir. Kendi uzun kayıtlarımız gelince
# gerçek ütü ve ısıtıcı ölçümleriyle güncellenecek (şimdilik tipik değerler).
THERMO = {
    "utu": {"on": (15.0, 45.0), "off": (20.0, 60.0)},
    "isitici": {"on": (120.0, 300.0), "off": (60.0, 180.0)},
}


# ---------------------------------------------------------------------------
# 1. Kayıt → periyotlar ("klip")
# ---------------------------------------------------------------------------
@dataclass
class Clip:
    label: str
    dataset: str
    group: str
    rid: int
    V: np.ndarray            # (periyot, 256) [V]
    I: np.ndarray            # (periyot, 256) [A]
    steady: slice            # kararlı 10 periyot
    onset: int = 0           # cihazın gerçekten açıldığı periyot (kayıtlar açılıştan biraz önce başlar)


def make_clip(r: loader.Record, dataset: str, label: str) -> Clip:
    fc = pp.hw_cutoff_for(r.f_grid)
    v = pp.simulate_rc_filter(r.v, r.fs, fc)            # kartın RC filtresi (ön işlemedeki gibi)
    i = pp.simulate_rc_filter(r.i, r.fs, fc)
    zc = pp.rising_zero_crossings(v, r.fs, r.f_grid)
    V, I = pp.extract_cycles(v, i, zc)
    sl = pp.steady_state_slice(I)
    V, I = V[: sl.stop], I[: sl.stop]                    # kararlı bloktan sonrası (kapanış vb.) atılır
    rms = np.sqrt(np.mean(I ** 2, axis=1))
    on = np.where(rms > 0.1 * np.median(rms[sl]))[0]     # features.transient_features ile aynı tanım
    return Clip(label, dataset, f"{dataset}/{r.location}", int(r.rid), V, I, sl, int(on[0]) if len(on) else 0)


def _records(dataset: str, orig_labels: list[str]):
    if dataset == "PLAID":                                # 05'teki iki önbellek grubuyla aynı (hızlı okunur)
        g1 = ["Heater", "Hairdryer", "Laptop"]
        group = g1 if set(orig_labels) <= set(g1) else ["Fan", "Incandescent Light Bulb", "Vacuum"]
        return iter(loader.load_plaid(DATA / "6170897.zip", labels=group))
    if dataset == "WHITED":
        return loader.iter_whited(DATA / "whited_ana_kayitlar.zip", labels=orig_labels)
    if dataset == "COOLL":
        return loader.iter_cooll(DATA, labels=orig_labels)
    raise ValueError(dataset)


def fetch_clip(row) -> Clip:
    """Tablodaki bir satırın (dataset, rid) ham kaydını bulup klibe çevirir."""
    for r in _records(row.dataset, [row.orig_label]):
        if int(r.rid) == int(row.rid):
            return make_clip(r, row.dataset, row.label)
    raise KeyError(f"{row.dataset} rid={row.rid} bulunamadı")


class ClipPool:
    """
    Senaryodaki sınıflar için 05 tablosundan rastgele kayıt seçer; okunanları bellekte tutar.

    blond_labels: bu sınıflar 05 tablosundan değil BLOND-50 açılış kesitlerinden gelir (T-09). Önce
    cihaz (laptop modeli), sonra o cihazın bir açılışı rastgele seçilir; böylece 178 açılışı olan
    Lenovo T420 tek başına havuzu doldurmaz. BLOND hiçbir zaman eğitim tablosunda olmadığı için bu
    cihazlar her zaman "görülmemiş"tir.
    """

    def __init__(self, datasets=None, groups=None, exclude_groups=None, seed=0, table=TABLE, blond_labels=()):
        df = pd.read_csv(table)
        df = df[df.steady_ok.astype(bool) & df.hata.isna()] if "hata" in df else df[df.steady_ok.astype(bool)]
        if datasets:
            df = df[df.dataset.isin(datasets)]
        if groups:
            df = df[df.group.isin(groups)]
        if exclude_groups:
            df = df[~df.group.isin(exclude_groups)]
        self.df, self.rng, self.cache = df, np.random.default_rng(seed), {}
        self.blond = {lab: _blond_index(lab) for lab in blond_labels}

    def pick(self, label: str) -> Clip:
        if label in self.blond:
            by_dev = self.blond[label]
            dev = sorted(by_dev)[int(self.rng.integers(len(by_dev)))]
            k = by_dev[dev][int(self.rng.integers(len(by_dev[dev])))]
            if ("BLOND", k) not in self.cache:
                self.cache[("BLOND", k)] = blond_clip(k, label)
            return self.cache[("BLOND", k)]
        cand = self.df[self.df.label == label]
        if cand.empty:
            raise ValueError(f"'{label}' için kayıt yok (veri seti/grup filtresine bak)")
        row = cand.iloc[int(self.rng.integers(len(cand)))]
        key = (row.dataset, int(row.rid))
        if key not in self.cache:
            self.cache[key] = fetch_clip(row)
        return self.cache[key]


_BLOND = {}


def _blond_data():
    """BLOND açılış kesitlerini bir kez yükler (results/12_blond_kesitler.npz, scripts/12_blond.py kes)."""
    if not _BLOND:
        if not BLOND_CUTS.exists():
            raise FileNotFoundError(f"{BLOND_CUTS} yok. BLOND kesitleri için: python scripts/12_blond.py kes "
                                    "(ya da bu dosyayı başka bir bilgisayardan kopyala).")
        z = np.load(BLOND_CUTS)
        _BLOND["v"], _BLOND["i"] = z["v"], z["i"]
        _BLOND["meta"] = pd.DataFrame(json.loads(str(z["meta"])))
    return _BLOND


def _blond_index(label: str) -> dict[str, list[int]]:
    """Proje sınıfı → {cihaz modeli: [açılış kesiti indeksleri]} (yalnızca açılışı olan kesitler)."""
    m = _blond_data()["meta"]
    src = [k for k, v in BLOND_LABELS.items() if v == label]
    sel = m[(m.tur == "acilis") & m.cls.isin(src)]
    if sel.empty:
        raise ValueError(f"BLOND'da '{label}' için açılış kesiti yok")
    return {dev: list(g.index) for dev, g in sel.groupby("model")}


def blond_clip(k: int, label: str) -> Clip:
    b = _blond_data()
    m = b["meta"].iloc[k]
    r = loader.Record(int(k), str(m.cls), str(m.model), float(loader.BLOND_FS), 50.0,
                      b["v"][k].astype(np.float64), b["i"][k].astype(np.float64))
    return make_clip(r, "BLOND", label)


# ---------------------------------------------------------------------------
# 2. Senaryo → periyot akışı
# ---------------------------------------------------------------------------
def parse_scenario(text: str) -> list[tuple[str, float]]:
    """'laptop:10,bos:3' → [('laptop', 10.0), ('bos', 3.0)]"""
    out = []
    for part in text.split(","):
        name, sec = part.strip().split(":")
        out.append((name.strip(), float(sec)))
    return out


def nominal_cycle(v_rms=230.0) -> np.ndarray:
    """Priz başta boşken kullanılacak gerilim: sinüs + %3 5. harmonik (tipik şebeke)."""
    t = np.arange(N) / N
    v = np.sin(2 * np.pi * t) + 0.03 * np.sin(2 * np.pi * 5 * t + np.pi)
    return v * v_rms / np.sqrt(np.mean(v ** 2))


@dataclass
class Segment:
    label: str
    start: int               # örnek indeksi (akışın başından)
    end: int
    dataset: str = ""
    group: str = ""
    rid: int = -1
    onset: int = -1          # cihazın açıldığı örnek (segment başından birkaç periyot sonra olabilir)
    tag: str = ""            # termostatlı senaryoda "utu" / "isitici" (aynı cihazın döngüleri)


def cycles(steps, pool: ClipPool | None, seed=0, jitter=0.002, segments: list | None = None):
    """
    Senaryodaki adımları sırayla (v_cycle, i_cycle) periyotlarına çevirir (üreteç).
    segments listesi verilirse her adımın gerçek başlangıç/bitişi oraya yazılır (doğruluk tablosu).
    """
    rng = np.random.default_rng(seed + 1)
    state = {"k": 0, "v_last": nominal_cycle()}
    zero = np.zeros(N)

    def off(n_cyc):
        if segments is not None:
            segments.append(Segment(OFF, state["k"] * N, (state["k"] + n_cyc) * N))
        for _ in range(n_cyc):
            yield state["v_last"], zero
            state["k"] += 1

    def on(c, label, n_cyc, tag=""):
        k = state["k"]
        if segments is not None:
            segments.append(Segment(label, k * N, (k + n_cyc) * N, c.dataset, c.group, c.rid,
                                    (k + min(c.onset, n_cyc - 1)) * N, tag))
        st_v, st_i = c.V[c.steady], c.I[c.steady]
        for j in range(n_cyc):
            if j < len(c.I):
                vc, ic = c.V[j], c.I[j]
            else:                                         # kararlı bloğu küçük oynamayla tekrar et
                m = (j - len(c.I)) % len(st_i)
                vc, ic = st_v[m], st_i[m] * (1 + jitter * rng.standard_normal())
            yield vc, ic
            state["k"] += 1
        state["v_last"] = st_v[-1]

    for label, sec in steps:
        n_cyc = int(round(sec * config.F_GRID))
        if label == OFF:
            yield from off(n_cyc)
        elif label in THERMO:                             # termostat: aynı klip açılıp kapanır
            c, left, is_on = pool.pick("rezistif"), n_cyc, True
            while left > 0:
                lo, hi = THERMO[label]["on" if is_on else "off"]
                n = min(left, int(round(rng.uniform(lo, hi) * config.F_GRID)))
                yield from (on(c, "rezistif", n, label) if is_on else off(n))
                left -= n
                is_on = not is_on
        else:
            yield from on(pool.pick(label), label, n_cyc)


# ---------------------------------------------------------------------------
# 3. Periyotlar → paketler → baytlar
# ---------------------------------------------------------------------------
def packets(cyc, board: Board | None = None, cal_mode=False, start_index=0):
    """Her periyot bir paket: kartın benzetiminden geçir, kanal seç, kodla. (bytes, Packet) üretir."""
    board = board or Board()
    idx = start_index
    for vc, ic in cyc:
        c1, c8, cv = board.codes(np.asarray(vc, float), np.asarray(ic, float), FS)
        c1, c8, cv = (x.astype(np.uint16) for x in (c1, c8, cv))
        if cal_mode:
            data, flags = np.c_[c1, c8, cv], 0
            _, f = P.choose_gain(c1, c8)
            flags |= f & P.FLAG_CLIP
            typ = P.TYPE_CAL
        else:
            sel, flags = P.choose_gain(c1, c8)
            data, typ = np.c_[sel, cv], P.TYPE_NORMAL
        yield P.encode(typ, flags, idx, data), P.Packet(typ, flags, idx, data)
        idx += N


def stream_bytes(steps, pool, seed=0, board=None, cal_mode=False, drop=0.0, corrupt=0.0, segments=None):
    """Baytlar (paket paket). drop / corrupt: paket başına kayıp ve bozulma olasılığı (alıcıyı sınamak için)."""
    rng = np.random.default_rng(seed + 2)
    for raw, _ in packets(cycles(steps, pool, seed, segments=segments), board or Board(seed=seed), cal_mode):
        if drop and rng.random() < drop:
            continue
        if corrupt and rng.random() < corrupt:
            raw = bytearray(raw)
            raw[int(rng.integers(len(raw)))] ^= 0xFF
            raw = bytes(raw)
        yield raw


class SimSerial:
    """
    pyserial'in yerine geçer: read(n) çağrıldığında o ana kadar "kartın göndermiş olacağı" baytları verir.
    Gerçek zamanlı (hiz=1) ya da hızlandırılmış (hiz=10). Senaryo bitince boş döner.
    Canlı hat, port yerine bunu alırsa kart olmadan aynen çalışır.
    """

    def __init__(self, steps, pool, seed=0, speed=1.0, **kw):
        self.segments: list[Segment] = []
        self._gen = stream_bytes(steps, pool, seed, segments=self.segments, **kw)
        self._buf, self._sent_packets = bytearray(), 0
        self.speed, self.t0, self.done = speed, None, False

    def read(self, size=8192) -> bytes:
        if self.t0 is None:
            self.t0 = time.perf_counter()
        due = int((time.perf_counter() - self.t0) * config.F_GRID * self.speed) + 1
        while self._sent_packets < due and not self.done:
            try:
                self._buf += next(self._gen)
                self._sent_packets += 1
            except StopIteration:
                self.done = True
        out, self._buf = bytes(self._buf[:size]), self._buf[size:]
        if not out and not self.done:
            time.sleep(0.005)
        return out

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


# ---------------------------------------------------------------------------
# 4. Dosyaya yaz (alıcının kayıt biçimi) ve kendini sına
# ---------------------------------------------------------------------------
def simulate_to_file(path, steps, pool, seed=0, cal_mode=False, notes=""):
    from .receiver import save_recording
    segs: list[Segment] = []
    pk = [p for _, p in packets(cycles(steps, pool, seed, segments=segs), Board(seed=seed), cal_mode)]
    meta = {"kaynak": "simulator", "senaryo": steps, "tohum": seed, "not": notes,
            "gercek": [s.__dict__ for s in segs]}
    save_recording(path, pk, meta)
    return pk, segs


def truth_events(segs: list[Segment]) -> list[tuple[int, str]]:
    """Senaryodan beklenen olaylar: (periyot, 'acma' | 'kapama')."""
    out, prev = [], OFF
    for s in segs:
        if s.label != OFF and prev == OFF:
            out.append(((s.onset if s.onset >= 0 else s.start) // N, "acma"))
        elif s.label == OFF and prev != OFF:
            out.append((s.start // N, "kapama"))
        elif s.label != OFF and prev != OFF:
            out.append((s.start // N, "degisim"))
        prev = s.label
    return out


def self_test(seed=0):
    from . import events as E
    from .receiver import Stream, to_physical
    steps = parse_scenario("bos:2,laptop:6,bos:3,rezistif:5,bos:3,sac_kurutma:5,bos:2")
    pool = ClipPool(datasets=["PLAID", "WHITED", "COOLL"], seed=seed)
    t = time.time()
    segs: list[Segment] = []
    raw = b"".join(stream_bytes(steps, pool, seed, segments=segs, drop=0.01, corrupt=0.01))
    print(f"Senaryo {sum(s for _, s in steps):.0f} s → {len(raw)} bayt ({time.time() - t:.1f} s'de üretildi)")
    for s in segs:
        if s.label != OFF:
            print(f"  {s.start / FS:5.1f}–{s.end / FS:5.1f} s  {s.label:12s} {s.group} (rid {s.rid}), "
                  f"açılış {s.onset / FS:.2f} s")

    parser = P.Parser()
    pk = []
    rng = np.random.default_rng(1)
    pos = 0
    while pos < len(raw):                                  # seri port gibi rastgele parçalarla
        step = int(rng.integers(100, 4000))
        pk += parser.feed(raw[pos: pos + step])
        pos += step
    st = Stream()
    for p in pk:
        st.add(p)
    i, v, g8 = st.arrays()
    print("Alıcı:", {k: parser.stats[k] for k in ("paket", "crc_hatasi", "kayip_ornek")},
          f"×8 oranı {g8.mean():.2f}")

    # Olay tespiti (kayıplar akışı kaydırmasın diye paketlerin örnek indeksine göre yerleştir)
    total = (pk[-1].sample_index + N) // N
    rms = np.full(total, np.nan)
    for p in pk:
        ii, _ = to_physical(p, st.board, st.cal)
        rms[p.sample_index // N] = np.sqrt(np.mean((ii - ii.mean()) ** 2))
    rms = pd.Series(rms).ffill().bfill().to_numpy()       # kayıp periyot: bir öncekini tekrar
    found = [(e.onset, e.kind) for e in E.ThresholdDetector(h=0.8).run(E.to_log(rms))]
    want = truth_events(segs)
    print("Beklenen olaylar:", want)
    print("Bulunan olaylar :", found)
    ok = len(found) == len(want) and all(abs(a - b) <= 2 and ka == kb for (a, ka), (b, kb) in zip(found, want))
    print("SONUÇ:", "GEÇTİ" if ok else "KALDI (yukarıdaki listeleri karşılaştır)")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kart benzetici")
    sub = ap.add_subparsers(dest="komut", required=True)
    sub.add_parser("test")
    d = sub.add_parser("dosya")
    d.add_argument("--senaryo", required=True)
    d.add_argument("--cikti", required=True)
    d.add_argument("--veri", default="PLAID,WHITED,COOLL", help="virgülle: PLAID,WHITED,COOLL")
    d.add_argument("--tohum", type=int, default=0)
    d.add_argument("--kalibrasyon", action="store_true", help="3 kanallı kalibrasyon paketleri")
    args = ap.parse_args(argv)
    if args.komut == "test":
        raise SystemExit(0 if self_test() else 1)
    pool = ClipPool(datasets=args.veri.split(","), seed=args.tohum)
    pk, segs = simulate_to_file(args.cikti, parse_scenario(args.senaryo), pool, args.tohum, args.kalibrasyon)
    print(f"{len(pk)} paket ({len(pk) / config.F_GRID:.1f} s) → {args.cikti}")
    for s in segs:
        print(f"  {s.start / FS:6.1f}–{s.end / FS:6.1f} s  {s.label:12s} {s.group}")


if __name__ == "__main__":
    main()
