"""
Demo modu (B planı): sensör ve şebeke olmadan, yalnız NUCLEO ile canlı tanıma. Açıklama: firmware/demo-modu.md.

  python scripts/20_demo_karti.py uret                 # demo_waves.c ve results/20_demo_cihazlar.json
  python scripts/20_demo_karti.py test                 # kart olmadan: C kodunu bilgisayarda derleyip uçtan uca sınar (gcc gerekir)
  python scripts/20_demo_karti.py kontrol --port COMx  # kartta: jumper, gerilim ve ×8 kazancı denetimi

Demo cihazları sınıflandırıcının eğitiminden çıkarılır (`python -m src.live port --demo`, panelde "Demo kartı").
"""
from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import live as L, protocol as P, simulator as S, train as T   # noqa: E402
from src.hardware import Board                                         # noqa: E402

CORE = ROOT / "firmware" / "smartplug_firmware" / "Core"
N = 256
DAC_LO, DAC_HI = 248, 3847

# (sınıf, görünen ad, veri seti, kayıt no, açılış periyodu). Sıra = butona her basışta gelen sıra. BLOND'da no =
# kesit indeksi. Açılış periyodu: kaydın başından kaç periyot olduğu gibi çalınır; sonra kararlı 10 periyot döner.
# Akım oturmadan kesilirse grafikte kayıtta olmayan bir basamak çıkar. Bellek: periyot başına 1 KB, toplam ≤ ~450.
DEVICES = [
    ("laptop", "Laptop (ASUS N750JV)", "BLOND", 327, 110),
    ("rezistif", "Kettle (Alaska)", "WHITED", 560, 40),
    ("sac_kurutma", "Sac kurutma (Valera)", "WHITED", 432, 60),
    ("supurge", "Supurge (Maximus)", "WHITED", 1241, 80),
    ("vantilator", "Vantilator (Salco, 22 W)", "WHITED", 262, 40),
    ("vantilator", "Vantilator (Cyclone3000, 280 W)", "WHITED", 232, 60),   # bilerek: "tanımadım" örneği
]


def clip_of(label, ds, rid):
    if ds == "BLOND":
        return S.blond_clip(rid, label)
    df = T.load_table()
    return S.fetch_clip(df[(df.dataset == ds) & (df.rid == rid)].iloc[0])


def wave_codes(c, n_onset):
    """Klip → DAC kodları: açılıştan 2 periyot önce başlayan n_onset periyot + kararlı 10 periyot."""
    a = max(c.onset - 2, 0)
    idx = np.r_[np.arange(a, a + n_onset), np.arange(c.steady.start, c.steady.stop)]
    if c.steady.start < a + n_onset:
        raise ValueError(f"{c.group}: kararlı blok açılışa çok yakın")
    b = Board()
    s = b.sens_per_turn * b.turns
    conv = lambda x: np.clip(np.round(x / b.lsb), DAC_LO, DAC_HI).astype(np.uint16)   # noqa: E731
    return conv(b.v_center + c.V[idx] * b.v_scale), conv(b.vbias + c.I[idx] * s)


def uret():
    out = ["/* scripts/20_demo_karti.py üretti, elle değiştirme. */", '#include "demo.h"', "#if DEMO_DAC",
           '#include "demo_waves.h"', ""]
    table, info = [], []
    for k, (label, name, ds, rid, n_on) in enumerate(DEVICES):
        c = clip_of(label, ds, rid)
        v, i = wave_codes(c, n_on)
        for ch, x in (("v", v), ("i", i)):
            out.append(f"static const uint16_t w{k}_{ch}[{x.size}] = {{")
            flat = x.ravel()
            out += [",".join(map(str, flat[j: j + 32])) + "," for j in range(0, flat.size, 32)]
            out.append("};")
        table.append(f'    {{"{name}", w{k}_v, w{k}_i, {len(v)}u, {n_on}u}},')
        info.append({"sira": k + 1, "sinif": label, "ad": name, "veri": ds, "kayit": rid, "grup": c.group})
        print(f"{k + 1}. {name:34s} {c.group}, {v.nbytes + i.nbytes} bayt")
    out += ["", "const demo_wave_t demo_waves[] = {", *table, "};",
            f"const uint8_t DEMO_WAVE_COUNT = {len(DEVICES)}u;", "#endif", ""]
    (CORE / "Src" / "demo_waves.c").write_text("\n".join(out), encoding="utf-8")
    L.DEMO_JSON.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")


def test(tekrar=5, vbias=2060, gain8=7.7):
    """
    demo.c'nin mantığını bilgisayarda derler; çıkışını jumper → ADC modelinden geçirip canlı hatta verir.
    Model: 22 Aralık'ta kartta ölçülen gürültü (V 3.9, ×1 4.1, ×8 12.8 LSB rms) ve Vbias (2060), 910R bölücüyle
    beklenen ×8 kazancı, çerçeve sınırı şebeke periyoduna hizasız.
    """
    clf = L.train_model(L.demo_groups(), 0, cache=False)
    tmp = Path(tempfile.mkdtemp())
    results, saved = [], []
    for sd in range(tekrar):
        so = tmp / f"demo{sd}.so"
        subprocess.run(["gcc", "-shared", "-fPIC", "-O1", "-Wall", "-Wextra", "-Werror", "-DDEMO_DAC=1", "-DDEMO_HOST_TEST",
                        f"-I{CORE / 'Inc'}", str(CORE / "Src" / "demo.c"), str(CORE / "Src" / "demo_waves.c"),
                        "-o", str(so)], check=True)
        lib = ctypes.CDLL(str(so))
        rng = np.random.default_rng(sd)
        shift = int(rng.integers(1, N))
        pipe = L.LivePipeline(clf, alerts=False)
        ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)              # noqa: E731
        qv, qi = [np.full(shift, 2048, np.uint16)], [np.full(shift, 2048, np.uint16)]
        press = [200 + j for k in range(len(DEVICES)) for j in (500 * k, 500 * k + 300)]
        msgs, ready_at = [], None
        fv, fi = np.zeros(N, np.uint16), np.zeros(N, np.uint16)
        for k in range(200 + 500 * len(DEVICES)):
            if k in press:
                lib.demo_button()
            lib.demo_fill(ptr(fv), ptr(fi))
            qv.append(fv.copy()); qi.append(fi.copy())
            av, ai = np.concatenate(qv), np.concatenate(qi)
            v, i = av[:N].astype(float), ai[:N].astype(float)
            qv, qi = [av[N:]], [ai[N:]]
            q = lambda x, s: np.clip(np.round(x + rng.normal(0, s, N)), 0, 4095).astype(np.uint16)   # noqa: E731
            c1, c8, cv = q(i, 4.1), q(vbias + (i - vbias) * gain8, 12.8), q(v, 3.9)
            lib.demo_on_frame(ptr(c1), ptr(c8), ptr(cv))
            if ready_at is None and lib.demo_is_ready():
                ready_at = k
            sel, flags = P.choose_gain(c1, c8)
            msgs += pipe.feed([P.Packet(P.TYPE_NORMAL, flags, k * N, np.c_[sel, cv])])
        ev = [m for m in msgs if m.kind in ("takildi", "cikarildi", "degisti")]
        for j, (label, name, *_) in enumerate(DEVICES):
            a, b = press[2 * j], press[2 * j + 1]
            on = [m for m in ev if m.kind != "cikarildi" and a - 3 <= m.onset <= b]
            off = [m for m in ev if m.kind == "cikarildi" and b - 3 <= m.onset <= b + 20]
            lab = on[-1].label if on else "YOK"
            results.append((name, label, lab, len(on) >= 1 and len(off) == 1, on[-1].p_w if on else np.nan))
            if sd == 0:
                saved.append(on[-1].text if on else "YOK")
        print(f"tekrar {sd + 1}: hazır {ready_at * 0.02 if ready_at else -1:.1f} s, kayma {shift} örnek, olay {len(ev)}")
    print()
    for j, (label, name, *_) in enumerate(DEVICES):
        r = [x for x in results if x[0] == name]
        labs = {}
        for x in r:
            labs[L.pretty(x[2]).split(" (")[0]] = labs.get(L.pretty(x[2]).split(" (")[0], 0) + 1
        print(f"{name:34s} olay {sum(x[3] for x in r)}/{len(r)}  {labs}  örnek: {saved[j]}")


def kontrol(port, baud):
    """Kartta: boşta gerilim ve akım; sonra cihaz takılıyken ×8 / ×1 oranı (kalibrasyon paketleriyle)."""
    from src.receiver import open_port

    def oku(ser, typ, sn):
        parser, out, t0 = P.Parser(), [], time.time()
        while time.time() - t0 < sn:
            out += [p for p in parser.feed(ser.read(8192)) if p.type == typ]
        if len(out) < 10:
            raise SystemExit("Paket gelmiyor. Port doğru mu, kart yüklü ve açık mı?")
        return np.concatenate([p.data for p in out]).astype(float)

    b = Board()
    with open_port(port, baud) as ser:
        try:
            ser.write(P.CMD_CAL); time.sleep(0.2); ser.reset_input_buffer()
            print("Priz BOŞ olmalı (LED yavaş yanıp sönüyor). Ölçülüyor…")
            d = oku(ser, P.TYPE_CAL, 2.0)
            vrms = d[:, 2].std() * b.lsb / b.v_scale
            print(f"  gerilim {vrms:5.1f} V   {'TAMAM' if 200 < vrms < 260 else 'HATA: PA4 (A2) → A0 jumper'}")
            m1, m8 = d[:, 0].mean(), d[:, 1].mean()
            print(f"  ×1 {m1:.0f}, ×8 {m8:.0f} kod   {'TAMAM' if abs(m8 - m1) < 20 else 'HATA: A3 jumper ya da PB2 bölücü'}")
            input("Mavi butona bas: laptop takılsın (LED sürekli yanar). Sonra Enter… ")
            ser.reset_input_buffer()
            d = oku(ser, P.TYPE_CAL, 2.0)
            x1, x8 = d[:, 0] - d[:, 0].mean(), d[:, 1] - d[:, 1].mean()
            ok = np.abs(x8) < 1800                                      # ×8'in doymadığı örnekler
            g = float((x1[ok] * x8[ok]).sum() / (x1[ok] ** 2).sum()) if ok.any() and x1.std() > 8 else float("nan")
            print(f"  ×8 kazancı {g:.2f}   {'TAMAM' if 6.2 < g < 8.5 else 'HATA: bölücü dirençleri ya da akım jumperları'}")
        finally:
            ser.write(P.CMD_NORMAL)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Demo modu")
    ap.add_argument("komut", choices=["uret", "test", "kontrol"])
    ap.add_argument("--port")
    ap.add_argument("--baud", type=int, default=1_000_000)
    a = ap.parse_args()
    if a.komut == "uret":
        uret()
    elif a.komut == "test":
        test()
    elif not a.port:
        ap.error("--port gerekli")
    else:
        kontrol(a.port, a.baud)
