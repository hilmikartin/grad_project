"""
Kartta mod testi (T-06): 'N' (normal) ve 'C' (kalibrasyon) komutları çalışıyor mu?

Çalıştır (sinyal işleme klasöründen):  python scripts/19_kart_mod_testi.py --port COM6

Üç evre: normal 3 s → 'C' gönder, kalibrasyon 5 s → 'N' gönder, normal 3 s.
Her evrede paket türü, sayısı ve kanal başına ortalama/gürültü yazılır. Mod değişimi bir sonraki
çerçeveden itibaren geçerli olduğu için evre başında bir paket eski türde olabilir; o yüzden ilk
0.2 s sayılmaz. Bütün süre boyunca CRC hatası ve kayıp örnek 0 kalmalı.

Orta nokta testinde (bütün analog girişler aynı ~1.65 V noktada) beklenen: kalibrasyonda
I×1, I×8 ve V'nin üçü de ≈ aynı kod (~2060).
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import protocol as P            # noqa: E402
from src.receiver import open_port       # noqa: E402

KANAL_ADI = {P.TYPE_NORMAL: ["I (seçilen)", "V"], P.TYPE_CAL: ["I×1", "I×8", "V"]}
TUR_ADI = {P.TYPE_NORMAL: "NORMAL", P.TYPE_CAL: "KALİBRASYON"}


def evre(ser, parser, saniye, atla=0.2):
    pk, t0 = [], time.time()
    while time.time() - t0 < saniye:
        got = parser.feed(ser.read(8192))
        if time.time() - t0 >= atla:
            pk += got
    return pk


def rapor(baslik, pk):
    print(f"\n== {baslik}: {len(pk)} paket")
    for t in sorted({p.type for p in pk}):
        sec = [p for p in pk if p.type == t]
        d = np.concatenate([p.data for p in sec]).astype(float)
        g8 = np.mean([p.gain8 for p in sec]) if t == P.TYPE_NORMAL else None
        ek = f", ×8 oranı {g8:.2f}" if g8 is not None else ""
        print(f"   {TUR_ADI[t]}: {len(sec)} paket{ek}")
        for k, ad in enumerate(KANAL_ADI[t]):
            print(f"      {ad:12s} ort {d[:, k].mean():7.1f} kod   gürültü {d[:, k].std():5.2f} LSB rms")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    a = ap.parse_args()
    parser = P.Parser()
    with open_port(a.port) as ser:
        ser.write(P.CMD_NORMAL); ser.flush()
        ser.reset_input_buffer()
        rapor("1) Normal mod", evre(ser, parser, 3))
        ser.write(P.CMD_CAL); ser.flush()
        rapor("2) 'C' gönderildi: kalibrasyon modu", evre(ser, parser, 5))
        ser.write(P.CMD_NORMAL); ser.flush()
        rapor("3) 'N' gönderildi: normal moda dönüş", evre(ser, parser, 3))
    s = parser.stats
    print(f"\nToplam: CRC hatası {s['crc_hatasi']}, kayıp örnek {s['kayip_ornek']}, overrun {s['overrun']}, "
          f"atlanan bayt {s['atlanan_bayt']} (ilk yarım paket için birkaç yüz normal)")
    ok = s["crc_hatasi"] == 0 and s["kayip_ornek"] == 0
    print("SONUÇ:", "GEÇTİ" if ok else "KALDI (CRC ya da kayıp var)")


if __name__ == "__main__":
    main()
