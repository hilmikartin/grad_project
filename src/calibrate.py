"""
Kalibrasyon aracı: gerçek kartla üç kayıt alır, `calibration.py`'nin hesabını (D-14) uygular, sonucu JSON'a yazar.

Kullanım (sinyal işleme klasöründen):
  python -m src.calibrate --port COM5                         # kartla, adım adım
  python -m src.calibrate --sim --otomatik                     # kart yokken: kusurlu sanal bir kartla dene
  python -m src.calibrate --kayitlar kalibrasyon/2026-12-18 --ref-v 229.4 --ref-r 25.9   # kayıtlardan yeniden hesapla

Adımlar (D-14):
  1. Sıfır yük, kalibrasyon modunda (×1, ×8 ve gerilim birlikte): üç kanalın gerçek merkezi (ofset) ve gürültüsü.
  2. Akkor lamba (40–200 W), kalibrasyon modunda: ×8 kanalın gerçek kazancı (×8 / ×1 oranı).
  3. Kettle (suyla dolu), normal modda: gerilim ve akım ölçekleri ile kanallar arası faz hatası (harmonik başına).
     Referans: multimetreyle okunan şebeke gerilimi (kettle çalışırken) ve kettle'ın direnci
     (fiş prizden ÇEKİLİYKEN, multimetrenin ohm kademesiyle) → I = V / R. Wattmetre yok (6 Aralık kararı).

Firmware kalibrasyon modunu ('C' komutu, TYPE_CAL paketleri) henüz desteklemiyorsa yedek yol:
  - ×8 ofseti sıfır yükteki normal paketlerden (boştayken ×8 seçilir),
  - ×1 ofseti kettle kaydından (rezistif yükün akımında DC yok; tam periyot ortalaması ×1'in merkezi),
  - ×8 kazancı nominal 8 kalır (uyarı verilir; PGA kazanç hatası tipik ±%1).

Çıktılar: kalibrasyon/kal_<tarih>.json (canlı hat ve kayıt aracı `--kalibrasyon` ile okur),
          kalibrasyon/<tarih>/{sifir,lamba,kettle}.npz (ham kayıtlar; yeniden hesaplamak için).
"""
from __future__ import annotations

import argparse
import sys
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np

from . import config, preprocess as pp, protocol as P
from .calibration import Calibration, correct_phase, save_json, step_gain8, step_kettle, step_offsets
from .hardware import Board
from .receiver import BAUD, Stream, load_recording, open_port, save_recording

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "kalibrasyon"
N = config.SAMPLES_PER_CYCLE
FS = config.FS_HW
F = config.F_GRID


# ---------------------------------------------------------------------------
# Kaynaklar
# ---------------------------------------------------------------------------
class PortSource:
    def __init__(self, port, baud=BAUD):
        self.ser = open_port(port, baud)

    def command(self, cmd: bytes):
        self.ser.write(cmd)
        self.ser.flush()

    def capture(self, seconds, step):
        self.ser.reset_input_buffer()
        parser, pk = P.Parser(), []
        t0 = time.time()
        while time.time() - t0 < seconds:
            pk += parser.feed(self.ser.read(8192))
        return pk


class SimSource:
    """
    Kart yokken: kusurları bilinen sanal bir kart (D-14'teki aralıklardan rastgele). Referans değerler
    "gerçek" sinyalden, multimetre hatası (±%0.5) eklenerek üretilir; böylece kalibrasyonun ne kadar
    düzelttiği gerçeğe karşı ölçülebilir.
    """

    def __init__(self, seed=3, firmware_cal=True):
        from . import simulator as S
        self.S = S
        rng = np.random.default_rng(seed)
        f0, fc0 = 50.0, 2300.0
        self.true = dict(i1_offset_lsb=rng.uniform(-40, 40), i8_offset_lsb=rng.uniform(-30, 30),
                         v_offset_lsb=rng.uniform(-40, 40), sens_err=rng.uniform(-0.03, 0.03),
                         v_scale_err=rng.uniform(-0.2, 0.2), gain_err=rng.uniform(-0.015, 0.015),
                         L_i=rng.uniform(0.3, 2.0), L_v=rng.uniform(0.5, 5.0), fz=rng.uniform(5e3, 20e3))
        t = self.true
        self.board = Board(seed=seed, i1_offset_lsb=t["i1_offset_lsb"], i8_offset_lsb=t["i8_offset_lsb"],
                           v_offset_lsb=t["v_offset_lsb"], sens_err=t["sens_err"], v_scale_err=t["v_scale_err"],
                           gain_err=t["gain_err"],
                           resp_i=lambda f: np.exp(1j * np.deg2rad(t["L_i"] * f0 / f)),
                           resp_v=lambda f: np.exp(1j * np.deg2rad(t["L_v"] * f0 / f)) / (1 + 1j * f / t["fz"]))
        self.pool = S.ClipPool(datasets=["COOLL", "WHITED"], seed=seed)
        self.mode_cal = False
        self.firmware_cal = firmware_cal
        self.rng = rng
        self.ref = {}

    def command(self, cmd: bytes):
        if self.firmware_cal:
            self.mode_cal = cmd == P.CMD_CAL

    def capture(self, seconds, step):
        label = {"sifir": "bos", "lamba": "akkor_ampul", "kettle": "rezistif"}[step]
        n = int(seconds * F)
        if label == "bos":
            cyc = self.S.cycles([("bos", seconds)], None)
        else:
            clip = self.pool.pick(label)
            st_v, st_i = clip.V[clip.steady], clip.I[clip.steady]
            if label == "rezistif":
                # Kettle: gerçek bir şebeke geriliminin (kaydın kendisinden) saf dirençteki akımı, 2 kW.
                # Veri setindeki kettle akımını doğrudan kullanmıyoruz: o kayıtların kendi ölçüm zincirinin
                # faz hataları var (WHITED'da temelde ~4°, D-10), "gerçek" referans olamaz.
                R = 230.0 ** 2 / 2000.0
                st_i = st_v / R
                vr, ir = np.sqrt(np.mean(st_v ** 2)), np.sqrt(np.mean(st_i ** 2))
                self.ref = dict(v=vr * (1 + self.rng.normal(0, 0.005)), r=vr / ir * (1 + self.rng.normal(0, 0.005)),
                                v_true=vr, i_true=ir, p_true=float(np.mean(st_v * st_i)))
            cyc = ((st_v[k % len(st_v)], st_i[k % len(st_i)]) for k in range(n))
        return [p for _, p in self.S.packets(cyc, self.board, cal_mode=self.mode_cal)]


# ---------------------------------------------------------------------------
# Paketlerden diziler
# ---------------------------------------------------------------------------
def split(packets):
    """(TYPE_CAL kodları [c1, c8, cv] ya da None, TYPE_NORMAL paketleri)"""
    cal = [p for p in packets if p.type == P.TYPE_CAL]
    norm = [p for p in packets if p.type == P.TYPE_NORMAL]
    codes = None
    if cal:
        d = np.concatenate([p.data for p in cal]).astype(float)
        codes = d[:, 0], d[:, 1], d[:, 2]
    return codes, norm


def noise_lsb(x):
    m = len(x) // N * N
    return float(np.std(x[:m]))


def measure(norm_packets, board, cal):
    """Normal paketleri çevir → (V_rms, I_rms, P, PF, temsilci v ve i periyotları)."""
    st = Stream(board=board, cal=cal)
    for p in norm_packets:
        st.add(p)
    i, v, _ = st.arrays()
    pr = pp.process_record(v, i, FS, F, apply_hw_filter=False)
    vc = correct_phase(pr.v_cycle, cal)
    ic = pr.i_cycle
    vr, ir, pw = np.sqrt(np.mean(vc ** 2)), np.sqrt(np.mean(ic ** 2)), np.mean(vc * ic)
    return dict(v=float(vr), i=float(ir), p=float(pw), pf=float(pw / (vr * ir))), pr.v_cycle, ic


def run(src, board, ref_v=None, ref_r=None, ref_i=None, auto=False, save_dir=None, seconds=3.0):
    """Üç adım. Dönüş: (Calibration, rapor sözlüğü)."""
    cal0 = Calibration.nominal(board)
    cal = cal0
    rep = {"uyarilar": []}
    recs = {}

    def ask(msg):
        if not auto:
            input(msg)

    # 1) sıfır yük
    src.command(P.CMD_CAL)
    ask("\n[1/3] Prizde HİÇBİR cihaz yok. Hazırsan Enter (3 s kayıt): ")
    pk = src.capture(seconds, "sifir")
    recs["sifir"] = pk
    codes, norm = split(pk)
    if codes is not None:
        c1, c8, cv = codes
        cal = step_offsets(c1, c8, cv, board, cal)
        rep["gurultu_lsb"] = {"x1": noise_lsb(c1), "x8": noise_lsb(c8)}      # gerilim kanalında sinüs var
        rep["firmware_kal_modu"] = True
    else:
        rep["firmware_kal_modu"] = False
        rep["uyarilar"].append("Kalibrasyon paketi gelmedi (firmware 'C' komutunu desteklemiyor?): yedek yol kullanıldı.")
        d = np.concatenate([p.data for p in norm]).astype(float)
        g8 = np.concatenate([np.full(p.n, p.gain8) for p in norm])
        c8, cv = d[g8, 0], d[:, 1]
        cal = replace(cal, i8_center=float(np.mean(c8)) * board.lsb,
                      v_center=float(np.mean(cv[: len(cv) // N * N])) * board.lsb)
        rep["gurultu_lsb"] = {"x8": noise_lsb(c8)}
    print(f"    ofsetler: ×1 {(cal.i1_center - cal0.i1_center) / board.lsb:+.1f} LSB, "
          f"×8 {(cal.i8_center - cal0.i8_center) / board.lsb:+.1f} LSB, V {(cal.v_center - cal0.v_center) / board.lsb:+.1f} LSB"
          f"  · gürültü: " + ", ".join(f"{k} {v:.2f} LSB" for k, v in rep["gurultu_lsb"].items()))

    # 2) lamba
    if codes is not None:
        ask("[2/3] Akkor lambayı (40–200 W) tak, yandıktan sonra Enter: ")
        pk = src.capture(seconds, "lamba")
        recs["lamba"] = pk
        codes, _ = split(pk)
        if codes is None:
            rep["uyarilar"].append("Lamba adımında kalibrasyon paketi yok: ×8 kazancı nominal kaldı.")
        else:
            c1, c8, _ = codes
            if c8.max() > 0.98 * 2 ** board.bits or c8.min() < 0.02 * 2 ** board.bits:
                rep["uyarilar"].append("Lamba ×8 kanalını taşırıyor: daha küçük (≤ 100 W) bir lamba kullan.")
            elif np.std(c1) < 20:
                rep["uyarilar"].append("Lamba akımı çok küçük (×1'de < 20 LSB): kazanç belirsiz, lamba takılı mı?")
            else:
                cal = step_gain8(c1, c8, board, cal)
        print(f"    ×8 kazancı: {cal.gain8:.4f} (nominal 8)")
    else:
        rep["uyarilar"].append("×8 kazancı nominal 8 kabul edildi (PGA hatası tipik ±%1).")

    # 3) kettle
    src.command(P.CMD_NORMAL)
    ask("[3/3] Kettle'ı (suyla dolu) tak ve çalıştır, 2–3 s sonra Enter: ")
    pk = src.capture(seconds, "kettle")
    recs["kettle"] = pk
    _, norm = split(pk)
    if not rep["firmware_kal_modu"]:                     # yedek yol: ×1 ofseti kettle'dan
        d = np.concatenate([p.data[:, 0] for p in norm if not p.gain8]).astype(float)
        cal = replace(cal, i1_center=float(np.mean(d[: len(d) // N * N])) * board.lsb)
    if getattr(src, "ref", None):
        ref_v = ref_v or src.ref["v"]
        ref_r = ref_r or src.ref["r"]
    if ref_v is None and not auto:
        ref_v = float(input("    Kettle çalışırken multimetrede okunan şebeke gerilimi [V]: ").replace(",", "."))
    if ref_i is None and ref_r is None and not auto:
        ref_r = float(input("    Kettle'ın direnci [Ω] (fiş ÇEKİLİYKEN ölçülmüş): ").replace(",", "."))
    ref_i = ref_i or ref_v / ref_r
    before, _, _ = measure(norm, board, cal0)
    mid, vc, ic = measure(norm, board, cal)
    cal, info = step_kettle(vc, ic, ref_v, ref_i, cal)
    after, _, _ = measure(norm, board, cal)
    rep.update(ref={"v": ref_v, "i": ref_i, "p": ref_v * ref_i}, once=before, sonra=after, faz=info,
               e_model=[round(float(x), 3) for x in cal.e_deg(np.arange(1, 16))])
    if save_dir:
        for name, pkts in recs.items():
            save_recording(Path(save_dir) / f"{name}.npz", pkts, {"adim": name, "ref_v": ref_v, "ref_i": ref_i})
    return cal, rep


def report(rep, true=None):
    r, b, a = rep["ref"], rep["once"], rep["sonra"]
    print("\nKettle ile kontrol            kalibrasyonsuz     kalibrasyonlu     referans")
    for k, unit in (("v", "V"), ("i", "A"), ("p", "W")):
        eb, ea = 100 * (b[k] / r[k] - 1), 100 * (a[k] / r[k] - 1)
        print(f"  {unit:2s}  {b[k]:10.2f} ({eb:+5.1f}%)   {a[k]:10.2f} ({ea:+5.1f}%)   {r[k]:10.2f}")
    print(f"  PF  {b['pf']:10.4f}            {a['pf']:10.4f}            1 (saf direnç)")
    print(f"  Faz modeli e(h) [°], h = 1, 3, 5, 7: {rep['e_model'][0]:+.2f}, {rep['e_model'][2]:+.2f}, "
          f"{rep['e_model'][4]:+.2f}, {rep['e_model'][6]:+.2f}  (ölçülen harmonikler: {rep['faz']['harmonikler']})")
    if true:
        print(f"  Gerçek (sanal kart): V {true['v_true']:.2f}, I {true['i_true']:.3f}, P {true['p_true']:.1f}  "
              f"→ kalibrasyonlu P hatası {100 * (a['p'] / true['p_true'] - 1):+.2f}%")
    for w in rep["uyarilar"]:
        print("  UYARI:", w)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kalibrasyon (D-14)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--port")
    g.add_argument("--sim", action="store_true")
    g.add_argument("--kayitlar", help="daha önce alınmış sifir/lamba/kettle.npz klasörü")
    ap.add_argument("--baud", type=int, default=BAUD)
    ap.add_argument("--ref-v", type=float)
    ap.add_argument("--ref-r", type=float, help="kettle direnci [Ω]")
    ap.add_argument("--ref-i", type=float, help="kettle akımı [A], pens ampermetre varsa")
    ap.add_argument("--otomatik", action="store_true")
    ap.add_argument("--kal-modu-yok", action="store_true", help="(--sim) firmware kalibrasyon modunu desteklemiyor")
    ap.add_argument("--tohum", type=int, default=3)
    ap.add_argument("--cikti", default=None)
    a = ap.parse_args(argv)

    day = datetime.now().strftime("%Y-%m-%d")
    board = Board()
    save_dir = None
    if a.port:
        src = PortSource(a.port, a.baud)
        save_dir = OUT / day
    elif a.sim:
        src = SimSource(a.tohum, firmware_cal=not a.kal_modu_yok)   # yazılımın "board"u nominal: kusurları bilmez
    else:
        src = Replay(Path(a.kayitlar))
    cal, rep = run(src, board, a.ref_v, a.ref_r, a.ref_i, auto=a.otomatik or bool(a.kayitlar), save_dir=save_dir)
    report(rep, getattr(src, "ref", None) if a.sim else None)
    if a.sim:
        t = src.true
        print(f"  Gerçek kusurlar: ×1 ofset {t['i1_offset_lsb']:+.1f}, ×8 ofset {t['i8_offset_lsb']:+.1f}, "
              f"V ofset {t['v_offset_lsb']:+.1f} LSB, ×8 kazanç {8 * (1 + t['gain_err']):.4f}")
        e_true = [np.rad2deg(np.angle(src.board.resp_i(h * F) / src.board.resp_v(h * F))) for h in (1, 3, 5, 7)]
        print("  Gerçek faz farkı e(h) [°], h = 1, 3, 5, 7: " + ", ".join(f"{x:+.2f}" for x in e_true))
    out = Path(a.cikti) if a.cikti else (OUT / f"kal_{day}{'_sim' if a.sim else ''}.json")
    save_json(cal, out, {"tarih": datetime.now().isoformat(timespec="seconds"), **{k: rep[k] for k in
                         ("ref", "once", "sonra", "e_model", "uyarilar", "gurultu_lsb", "firmware_kal_modu")}})
    print(f"\nKalibrasyon → {out}\nKullanım: python -m src.live port --port COMx --kalibrasyon {out}")
    return cal, rep


class Replay:
    """Kaydedilmiş sifir/lamba/kettle.npz dosyalarından yeniden hesaplamak için."""

    def __init__(self, folder: Path):
        self.files = {n: load_recording(folder / f"{n}.npz")[0] for n in ("sifir", "lamba", "kettle")
                      if (folder / f"{n}.npz").exists()}

    def command(self, cmd):
        pass

    def capture(self, seconds, step):
        return self.files.get(step, [])


if __name__ == "__main__":
    main()
