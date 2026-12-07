"""
Veri toplama aracı: prototipten (ya da kart yokken simülatörden) cihaz takma/çıkarma kayıtları alır.

Kullanım (sinyal işleme klasöründen):
  python -m src.collect --port COM5 --cihaz kettle_arcelik --sinif rezistif --tekrar 20
  python -m src.collect --port COM5 --cihaz sac_philips --sinif sac_kurutma --kademe yuksek --tekrar 20 --acik 30
  python -m src.collect --port COM5 --cihaz bos --sinif bos --tekrar 1 --once 10 --acik 0 --sonra 0   # sıfır yük
  python -m src.collect --sim --cihaz deneme --sinif laptop --tekrar 3 --otomatik                    # kart olmadan dene
  python -m src.collect ozet                                                                           # şimdiye kadar ne var?

Her tekrar:
  1. Cihaz prizden ÇEKİLİ. Enter → kayıt başlar (D-08 dersi: açılış anı kaçmasın diye kayıt takmadan önce başlar).
  2. `--once` saniye sonra ekranda "TAK" yazar. Cihazı tak (elle takmak açılış anını periyodun rastgele bir yerine
     düşürür; D-09'daki COOLL protokolünün yaptığı da bu).
  3. `--acik` saniye sonra "ÇIKAR". `--sonra` saniye daha kaydedip durur.
  4. Kontrol: paket kaybı, açılış ve kapanış görüldü mü (D-12 dedektörü), açıkken akım ve güç. Sorun varsa uyarır,
     tekrar almak isteyip istemediğini sorar.
  5. Ham paketler kayitlar/<tarih>/<cihaz>/<kademe>_<NN>.npz'ye (alıcının biçimi, sonradan yeniden kalibre
     edilebilsin diye kodlar) yazılır; kayitlar/kayitlar.csv'ye bir satır eklenir.

Okuma: `iter_records()` kayıtları loader.Record olarak verir (05 tablosu gibi öznitelik çıkarmak için).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, events as E, protocol as P
from .calibration import Calibration
from .hardware import Board
from .receiver import BAUD, Stream, load_recording, open_port, save_recording

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "kayitlar"
INDEX = OUT / "kayitlar.csv"
N = config.SAMPLES_PER_CYCLE
F = config.F_GRID
COLUMNS = ["dosya", "tarih", "cihaz", "sinif", "kademe", "tekrar", "etiket_guc_w", "sure_s", "paket", "crc_hatasi",
           "kayip_ornek", "acma_s", "kapama_s", "i_rms_a", "p_w", "x8_orani", "uyari", "not"]


def load_calibration(path) -> Calibration | None:
    if not path:
        return None
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    d["phase"] = tuple(d.get("phase", (0, 0, 0)))
    return Calibration(**{k: v for k, v in d.items() if k in Calibration.__dataclass_fields__})


# ---------------------------------------------------------------------------
# Bir kaydı kontrol et
# ---------------------------------------------------------------------------
def check(packets, stats, expect_on: bool, cal=None) -> dict:
    st = Stream(cal=cal)
    for p in packets:
        st.add(p)
    i, v, g8 = st.arrays()
    out = {"sure_s": round(st.n / config.FS_HW, 2), "paket": len(packets),
           "crc_hatasi": stats.get("crc_hatasi", 0), "kayip_ornek": stats.get("kayip_ornek", 0),
           "x8_orani": round(float(g8.mean()), 3) if len(g8) else np.nan,
           "acma_s": np.nan, "kapama_s": np.nan, "i_rms_a": np.nan, "p_w": np.nan}
    warn = []
    if not packets:
        out["uyari"] = "hiç paket gelmedi (port, baud, firmware?)"
        return out
    m = len(i) // N
    I, V = i[: m * N].reshape(m, N), v[: m * N].reshape(m, N)
    rms = np.sqrt(np.mean((I - I.mean(1, keepdims=True)) ** 2, axis=1))
    evs = E.ThresholdDetector(h=0.8).run(E.to_log(rms))
    on = [e for e in evs if e.kind == "acma"]
    off = [e for e in evs if e.kind == "kapama"]
    if on:
        out["acma_s"] = round(on[0].onset / F, 2)
        a, b = on[0].onset + 25, (off[0].onset if off else m) - 5
        if b > a:
            out["i_rms_a"] = round(float(np.sqrt(np.mean(I[a:b] ** 2))), 3)
            out["p_w"] = round(float(np.mean(V[a:b] * I[a:b])), 1)
    if off:
        out["kapama_s"] = round(off[0].onset / F, 2)
    if not expect_on and not on:                       # sıfır yük: gürültü tabanı (D-13'ün ilk ölçümü)
        out["i_rms_a"] = round(float(np.sqrt(np.mean((i - i.mean()) ** 2))), 5)
        out["p_w"] = round(float(np.mean(v * i)), 2)
    if expect_on and not on:
        warn.append("açılış görülmedi")
    if expect_on and not off:
        warn.append("kapanış görülmedi")
    if len(on) > 1 or len(off) > 1:
        warn.append(f"{len(on)} açılış, {len(off)} kapanış (beklenen 1/1)")
    if out["kayip_ornek"] or out["crc_hatasi"]:
        warn.append(f"veri kaybı: {out['kayip_ornek']} örnek, {out['crc_hatasi']} CRC")
    if stats.get("clip"):
        warn.append(f"{stats['clip']} pakette taşma (CLIP)")
    if stats.get("overrun"):
        warn.append(f"{stats['overrun']} pakette OVERRUN (MCU yetişemedi)")
    out["uyari"] = "; ".join(warn)
    return out


# ---------------------------------------------------------------------------
# Kaynaklar
# ---------------------------------------------------------------------------
class PortSource:
    def __init__(self, port, baud=BAUD):
        self.ser = open_port(port, baud)

    def start(self, **_):
        self.ser.reset_input_buffer()

    def read(self, n=8192):
        return self.ser.read(n)


class SimSource:
    """Kart yokken: her tekrarda simülatörden 'boş → cihaz → boş' akışı (sınıf adıyla)."""

    def __init__(self, label, seed=0):
        from . import simulator as S
        self.S, self.label, self.seed = S, label, seed
        self.pool = S.ClipPool(seed=seed)
        self.src = None

    def start(self, pre, on, post, rep):
        steps = [("bos", pre + 0.3)] + ([(self.label, on), ("bos", post)] if on > 0 and self.label != "bos" else
                                         [("bos", on + post)])
        self.src = self.S.SimSerial(steps, self.pool, self.seed + rep, speed=1.0)

    def read(self, n=8192):
        return self.src.read(n)


def record_once(src, pre, on, post, auto=False, say=print):
    """Bir tekrar: ekrana TAK / ÇIKAR yazarak kaydeder. Dönüş: (paketler, parser istatistiği)."""
    parser, pk = P.Parser(), []
    total = pre + on + post
    src.start(pre=pre, on=on, post=post, rep=int(time.time()))
    t0, said_on, said_off, last = time.time(), False, on <= 0, -1
    while (t := time.time() - t0) < total:
        chunk = src.read(8192)
        if chunk:
            pk += parser.feed(chunk)
        if not said_on and t >= pre and on > 0:
            say("\a  >>> TAK <<<")
            said_on = True
        if not said_off and t >= pre + on:
            say("\a  >>> ÇIKAR <<<")
            said_off = True
        if int(t) != last:
            last = int(t)
            left = (pre - t) if not said_on else (pre + on - t) if not said_off else (total - t)
            what = "takmaya" if not said_on else "çıkarmaya" if not said_off else "bitişe"
            print(f"    {what} {max(0, left):4.0f} s   (paket {len(pk)})", end="\r", flush=True)
    print(" " * 60, end="\r")
    return pk, dict(parser.stats)


# ---------------------------------------------------------------------------
# Dosyalar
# ---------------------------------------------------------------------------
def next_rep(dev_dir: Path, kademe: str) -> int:
    ex = sorted(dev_dir.glob(f"{kademe}_*.npz"))
    return 1 + max([int(p.stem.rsplit("_", 1)[1]) for p in ex], default=0)


def append_index(row: dict):
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([{c: row.get(c, "") for c in COLUMNS}])
    df.to_csv(INDEX, mode="a", header=not INDEX.exists(), index=False, encoding="utf-8")


def iter_records(root=OUT, cal=None, only_ok=True):
    """kayitlar.csv'deki kayıtları loader.Record olarak verir (v, i: volt ve amper, 12.8 kHz)."""
    from .loader import Record
    idx = pd.read_csv(Path(root) / "kayitlar.csv")
    for n, r in idx.iterrows():
        if only_ok and isinstance(r.uyari, str) and r.uyari:
            continue
        packets, meta = load_recording(Path(root) / r.dosya)
        st = Stream(cal=cal)
        for p in packets:
            st.add(p)
        i, v, _ = st.arrays()
        rec = Record(int(n), r.sinif, f"KENDI/{r.cihaz}", float(config.FS_HW), F, v, i)
        rec.dataset, rec.region, rec.kademe, rec.tekrar, rec.source = "KENDI", "TR", r.kademe, int(r.tekrar), r.dosya
        yield rec


def show_index():
    if not INDEX.exists():
        print("Henüz kayıt yok:", INDEX)
        return
    df = pd.read_csv(INDEX)
    ok = df.uyari.isna() | (df.uyari == "")
    print(f"{len(df)} kayıt ({ok.sum()} sorunsuz), {df.cihaz.nunique()} cihaz\n")
    g = df.assign(ok=ok).groupby(["sinif", "cihaz", "kademe"]).agg(
        kayit=("dosya", "size"), sorunsuz=("ok", "sum"), i_rms_a=("i_rms_a", "median"), p_w=("p_w", "median"))
    print(g.to_string())


# ---------------------------------------------------------------------------
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "ozet":
        show_index()
        return
    ap = argparse.ArgumentParser(description="Prototipten cihaz kaydı al")
    src_g = ap.add_mutually_exclusive_group(required=True)
    src_g.add_argument("--port", help="örn. COM5")
    src_g.add_argument("--sim", action="store_true", help="kart yerine simülatör (deneme için)")
    ap.add_argument("--baud", type=int, default=BAUD)
    ap.add_argument("--cihaz", required=True, help="kısa ad, örn. kettle_arcelik (boşluksuz)")
    ap.add_argument("--sinif", required=True,
                    help="rezistif, sac_kurutma, laptop, vantilator, akkor_ampul, supurge, bos ya da yeni bir ad")
    ap.add_argument("--kademe", default="tek", help="saç kurutma için dusuk/yuksek vb.")
    ap.add_argument("--tekrar", type=int, default=20)
    ap.add_argument("--once", type=float, default=3.0, help="takmadan önce kayıt [s]")
    ap.add_argument("--acik", type=float, default=10.0, help="cihaz takılı kalma süresi [s]")
    ap.add_argument("--sonra", type=float, default=3.0, help="çıkardıktan sonra kayıt [s]")
    ap.add_argument("--guc", type=float, default=np.nan, help="etiketteki güç [W]")
    ap.add_argument("--not", dest="notlar", default="")
    ap.add_argument("--kalibrasyon", default=None, help="kontrol için kalibrasyon .json (kayıt ham kalır)")
    ap.add_argument("--otomatik", action="store_true", help="Enter bekleme (simülatörle deneme için)")
    a = ap.parse_args(argv)

    cal = load_calibration(a.kalibrasyon)
    src = PortSource(a.port, a.baud) if a.port else SimSource(a.sinif)
    day = datetime.now().strftime("%Y-%m-%d")
    dev_dir = OUT / day / a.cihaz
    expect_on = a.acik > 0 and a.sinif != "bos"
    print(f"\n{a.cihaz} ({a.sinif}, {a.kademe}) · {a.tekrar} tekrar · her biri {a.once:.0f} + {a.acik:.0f} + "
          f"{a.sonra:.0f} s · kayıtlar: {dev_dir}\n")
    done = 0
    while done < a.tekrar:
        rep = next_rep(dev_dir, a.kademe)
        if not a.otomatik:
            ans = input(f"[{done + 1}/{a.tekrar}] Cihaz prizden çekili mi? Enter = başla, q = bitir: ").strip().lower()
            if ans == "q":
                break
        pk, stats = record_once(src, a.once, a.acik, a.sonra, a.otomatik)
        res = check(pk, stats, expect_on, cal)
        print(f"    {res['paket']} paket, açılış {res['acma_s']} s, kapanış {res['kapama_s']} s, "
              f"{res['i_rms_a']} A, {res['p_w']} W" + (f"\n    UYARI: {res['uyari']}" if res["uyari"] else "  ✓"))
        if res["uyari"] and not a.otomatik:
            if input("    Kaydedilsin mi? (e = yine de kaydet, Enter = atla ve tekrar al): ").strip().lower() != "e":
                continue
        path = dev_dir / f"{a.kademe}_{rep:02d}.npz"
        meta = {"cihaz": a.cihaz, "sinif": a.sinif, "kademe": a.kademe, "tekrar": rep, "etiket_guc_w": a.guc,
                "once_s": a.once, "acik_s": a.acik, "sonra_s": a.sonra, "kaynak": "sim" if a.sim else a.port,
                "not": a.notlar, "tarih": datetime.now().isoformat(timespec="seconds"), "istatistik": stats}
        save_recording(path, pk, meta)
        append_index({**res, "dosya": str(path.relative_to(OUT)).replace("\\", "/"), "tarih": meta["tarih"],
                      "cihaz": a.cihaz, "sinif": a.sinif, "kademe": a.kademe, "tekrar": rep,
                      "etiket_guc_w": a.guc, "not": a.notlar})
        done += 1
    print(f"\nBitti: {done} kayıt. Özet: python -m src.collect ozet")


if __name__ == "__main__":
    main()
