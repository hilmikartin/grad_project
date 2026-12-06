"""
Bilgisayar tarafı: seri porttan (CP2102) paketleri oku, denetle, volt ve ampere çevir, kaydet.

Komut satırı (sinyal işleme klasörünün içinden):
  python -m src.receiver test                                  # kart olmadan kendini sına
  python -m src.receiver izle   --port COM5                    # canlı: saniyede bir özet satırı
  python -m src.receiver kaydet --port COM5 --sure 10 --cikti kayitlar/sifir_yuk.npz
  python -m src.receiver oku kayitlar/sifir_yuk.npz            # kaydın özeti

`izle`, firmware'i ilk kez çalıştırırken ne olduğunu görmek için: paket/s 50 olmalı, kayıp
ve CRC hatası 0, gerilim ~230 V rms (kalibrasyondan önce yaklaşık).

Seri port için pyserial gerekir: pip install pyserial (yalnızca izle/kaydet için).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import config, protocol as P
from .calibration import Calibration
from .hardware import Board

BAUD = 1_000_000
FS = config.FS_HW


# ---------------------------------------------------------------------------
# Kodlardan fiziksel büyüklüklere (paket başına kazanç)
# ---------------------------------------------------------------------------
def to_physical(pkt: P.Packet, board: Board, cal: Calibration) -> tuple[np.ndarray, np.ndarray]:
    """NORMAL paket → (akım [A], gerilim [V]). Kanal, paketin GAIN8 bitinden."""
    lsb, s = board.lsb, board.sens_per_turn * board.turns
    ci, cv = pkt.data[:, 0].astype(float), pkt.data[:, 1].astype(float)
    if pkt.gain8:
        i = (ci * lsb - cal.i8_center) / (s * cal.gain8)
    else:
        i = (ci * lsb - cal.i1_center) / s
    v = (cv * lsb - cal.v_center) / board.v_scale
    return i * cal.k_i, v * cal.k_v


@dataclass
class Stream:
    """
    Paketleri sürekli bir akışa ekler. Paket kaybında akış kopar: `breaks` kopmanın olduğu
    örnek konumlarını tutar (olay tespiti ve periyot kesme orada sıfırlanmalı).
    """
    board: Board = field(default_factory=Board)
    cal: Calibration | None = None
    i: list = field(default_factory=list)
    v: list = field(default_factory=list)
    gain8: list = field(default_factory=list)
    breaks: list = field(default_factory=list)
    n: int = 0
    _next: int | None = None

    def __post_init__(self):
        if self.cal is None:
            self.cal = Calibration.nominal(self.board)

    def add(self, pkt: P.Packet):
        if pkt.type != P.TYPE_NORMAL:
            return
        if self._next is not None and pkt.sample_index != self._next:
            self.breaks.append(self.n)
        i, v = to_physical(pkt, self.board, self.cal)
        self.i.append(i)
        self.v.append(v)
        self.gain8.append(np.full(pkt.n, pkt.gain8))
        self.n += pkt.n
        self._next = (pkt.sample_index + pkt.n) & 0xFFFFFFFF

    def arrays(self):
        if not self.i:
            return np.zeros(0), np.zeros(0), np.zeros(0, bool)
        return np.concatenate(self.i), np.concatenate(self.v), np.concatenate(self.gain8)


# ---------------------------------------------------------------------------
# Kayıt dosyası: ham paketler (kodlar), sonradan farklı kalibrasyonla yeniden çevrilebilsin diye
# ---------------------------------------------------------------------------
def save_recording(path, packets: list[P.Packet], meta: dict):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        type=np.array([p.type for p in packets], np.uint8),
        flags=np.array([p.flags for p in packets], np.uint8),
        sample_index=np.array([p.sample_index for p in packets], np.uint32),
        n=np.array([p.n for p in packets], np.uint16),
        data=np.concatenate([p.data.reshape(-1) for p in packets]) if packets else np.zeros(0, np.uint16),
        meta=json.dumps({"fs": FS, "protokol": P.VERSION, **meta}, ensure_ascii=False),
    )


def load_recording(path) -> tuple[list[P.Packet], dict]:
    z = np.load(path)
    packets, pos = [], 0
    for t, f, idx, n in zip(z["type"], z["flags"], z["sample_index"], z["n"]):
        n, k = int(n), P.CHANNELS[int(t)]                  # numpy uint16 taşmasın diye int'e çevir
        packets.append(P.Packet(int(t), int(f), int(idx), z["data"][pos: pos + n * k].reshape(n, k)))
        pos += n * k
    return packets, json.loads(str(z["meta"]))


# ---------------------------------------------------------------------------
# Seri port
# ---------------------------------------------------------------------------
def open_port(port: str, baud: int = BAUD):
    try:
        import serial
    except ImportError:
        sys.exit("pyserial kurulu değil: pip install pyserial")
    return serial.Serial(port, baud, timeout=0.05)


def read_packets(port: str, seconds: float, baud: int = BAUD, on_packets=None):
    """seconds boyunca oku; her okumada on_packets(paketler, parser) çağrılır. Dönüş: (paketler, istatistik)."""
    parser = P.Parser()
    allp = []
    with open_port(port, baud) as ser:
        ser.reset_input_buffer()
        t_end = time.time() + seconds
        while time.time() < t_end:
            chunk = ser.read(8192)
            if chunk:
                got = parser.feed(chunk)
                allp += got
                if on_packets:
                    on_packets(got, parser)
    return allp, parser.stats


def summary(packets: list[P.Packet], stats: dict | None = None, board: Board | None = None,
            cal: Calibration | None = None) -> dict:
    board = board or Board()
    st = Stream(board=board, cal=cal)
    for p in packets:
        st.add(p)
    i, v, g8 = st.arrays()
    out = {"paket": len(packets), "sure_s": round(st.n / FS, 2), "kopma": len(st.breaks)}
    if len(i):
        out.update({"I_rms_A": round(float(np.sqrt(np.mean((i - i.mean()) ** 2))), 4),
                    "V_rms_V": round(float(np.sqrt(np.mean((v - v.mean()) ** 2))), 1),
                    "x8_orani": round(float(g8.mean()), 3)})
    if stats:
        out.update({k: stats[k] for k in ("crc_hatasi", "kayip_ornek", "atlanan_bayt", "overrun", "clip")})
    return out


# ---------------------------------------------------------------------------
# Kart olmadan kendini sına
# ---------------------------------------------------------------------------
def synthetic_bytes(seconds=2.0, i_rms=0.3, seed=0, corrupt=True):
    """Kartın göndereceği bayt akışının benzetimi (sinüs akım ve gerilim, kusurlarla)."""
    rng = np.random.default_rng(seed)
    b = Board(seed=seed)
    n_tot = int(seconds * FS) // P.N_SAMPLES * P.N_SAMPLES
    t = np.arange(n_tot) / FS
    v = 325 * np.sin(2 * np.pi * 50 * t)
    i = i_rms * np.sqrt(2) * np.sin(2 * np.pi * 50 * t - 0.3)
    c1, c8, cv = b.codes(v, i, FS)
    out, sent = bytearray(), []
    for k in range(n_tot // P.N_SAMPLES):
        sl = slice(k * P.N_SAMPLES, (k + 1) * P.N_SAMPLES)
        sel, flags = P.choose_gain(c1[sl], c8[sl])
        pkt = P.encode(P.TYPE_NORMAL, flags, k * P.N_SAMPLES, np.c_[sel, cv[sl]])
        if corrupt and k == 10:
            continue                                    # bir paket kayboldu
        if corrupt and k == 20:
            pkt = bytearray(pkt)
            pkt[500] ^= 0xFF                            # bir bayt bozuldu
            pkt = bytes(pkt)
        if corrupt and k == 30:
            out += rng.integers(0, 256, 37, dtype=np.uint8).tobytes()   # araya çöp
        out += pkt
        sent.append(k)
    return bytes(out), sent


def self_test():
    print("CRC kontrolü (\"123456789\" → 0x29B1):", hex(P.crc16(b"123456789")),
          hex(P.crc16_ccitt(b"123456789")))
    data, sent = synthetic_bytes()
    parser = P.Parser()
    rng = np.random.default_rng(1)
    packets, pos = [], 0
    while pos < len(data):                               # seri port gibi rastgele parçalarla besle
        step = int(rng.integers(1, 3000))
        packets += parser.feed(data[pos: pos + step])
        pos += step
    s = summary(packets, parser.stats)
    print("Özet:", s)
    ok = (s["paket"] == len(sent) - 1 and s["crc_hatasi"] >= 1 and s["kayip_ornek"] == 2 * P.N_SAMPLES
          and abs(s["I_rms_A"] - 0.3) < 0.01 and abs(s["V_rms_V"] - 229.8) < 1.5)
    print("Beklenen: 1 kayıp + 1 bozuk paket (2 × 256 kayıp örnek), I ≈ 0.300 A, V ≈ 229.8 V")
    print("SONUÇ:", "GEÇTİ" if ok else "KALDI")
    return ok


# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="Akıllı priz: karttan veri alma")
    sub = ap.add_subparsers(dest="komut", required=True)
    sub.add_parser("test")
    a = sub.add_parser("izle"); a.add_argument("--port", required=True); a.add_argument("--baud", type=int, default=BAUD)
    a.add_argument("--sure", type=float, default=3600)
    k = sub.add_parser("kaydet"); k.add_argument("--port", required=True); k.add_argument("--baud", type=int, default=BAUD)
    k.add_argument("--sure", type=float, default=10); k.add_argument("--cikti", required=True)
    k.add_argument("--not", dest="notlar", default="")
    o = sub.add_parser("oku"); o.add_argument("dosya")
    args = ap.parse_args(argv)

    if args.komut == "test":
        sys.exit(0 if self_test() else 1)
    if args.komut == "oku":
        packets, meta = load_recording(args.dosya)
        print(meta)
        print(summary(packets))
        return
    if args.komut == "izle":
        last = {"t": time.time(), "buf": []}

        def show(got, parser):
            last["buf"] += got
            if time.time() - last["t"] >= 1.0:
                s = summary(last["buf"])
                print(f"{s['paket']:3d} paket/s  I={s.get('I_rms_A', 0):.3f} A  V={s.get('V_rms_V', 0):.0f} V  "
                      f"×8={s.get('x8_orani', 0):.2f}  | toplam: CRC hatası {parser.stats['crc_hatasi']}, "
                      f"kayıp örnek {parser.stats['kayip_ornek']}, overrun {parser.stats['overrun']}", flush=True)
                last["t"], last["buf"] = time.time(), []
        read_packets(args.port, args.sure, args.baud, on_packets=show)
        return
    if args.komut == "kaydet":
        packets, stats = read_packets(args.port, args.sure, args.baud)
        save_recording(args.cikti, packets, {"port": args.port, "sure_s": args.sure, "not": args.notlar,
                                             "tarih": time.strftime("%Y-%m-%d %H:%M:%S"), "istatistik": stats})
        print("Kaydedildi:", args.cikti, summary(packets, stats))


if __name__ == "__main__":
    main()
