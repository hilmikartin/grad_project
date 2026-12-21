"""
Kart → bilgisayar paket formatı (sürüm 1). Firmware'in C tarafı: firmware/smartplug_firmware/Core/Inc/protocol.h.

Neden bir format? UART bir bayt akışı: nerede bir paketin başladığını, bir baytın bozulup
bozulmadığını, arada paket kaybolup kaybolmadığını kendisi söylemez. Bunları paketin
içine koyuyoruz: başlangıç işareti (sync), sayaç (örnek indeksi) ve sağlama (CRC).

Bir paket = bir DMA yarım tamponu = 256 örnek (12.8 kHz'de 20 ms, yaklaşık bir şebeke
periyodu; sıfır geçişine hizalı DEĞİL, hizalamayı bilgisayar yapıyor).

Bayt düzeni (hepsi little-endian, Cortex-M'in doğal düzeni):

  ofset  boy  alan
  0      2    sync          0xA5, 0x5A
  2      1    type          0 = NORMAL (akım + gerilim), 1 = KALIBRASYON (×1, ×8, gerilim)
  3      1    flags         bit0 GAIN8: NORMAL'de akım ×8 kanalından (0 ise ×1)
                            bit1 OVERRUN: bu tampon zamanında gönderilemedi / ADC taşması
                            bit2 CLIP: seçilen akım kanalında 0 ya da 4095 kodu var
  4      2    n             paketteki örnek sayısı (256)
  6      4    sample_index  ilk örneğin, açılıştan beri sayılan indeksi (uint32, ~93 saatte döner)
  10     2·n·k payload      örnek başına k kanal, uint16; NORMAL: [I, V], KALIBRASYON: [I1, I8, V]
  10+..  2    crc           CRC-16/CCITT-FALSE, type'tan payload'ın sonuna kadar (sync hariç)

Boyut: NORMAL 12 + 1024 = 1036 bayt / 20 ms = 51.8 kB/s (1 Mbaud ≈ 100 kB/s'nin ~%52'si).
KALIBRASYON 12 + 1536 = 1548 bayt / 20 ms = 77.4 kB/s (kısa süreli, ~%77).

Kanal seçimi MCU'da, paket başına: ×8 kanalının bütün kodları [102, 3993] aralığındaysa
(aralığın %95'i, src/hardware.py → Board.margin) GAIN8 = 1 ve ×8 gönderilir, değilse ×1.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

import numpy as np

SYNC = b"\xA5\x5A"
VERSION = 1
TYPE_NORMAL, TYPE_CAL = 0, 1
FLAG_GAIN8, FLAG_OVERRUN, FLAG_CLIP = 0x01, 0x02, 0x04
# PC → MCU komutları (tek bayt, CP2102'nin TX'inden STM32'nin USART RX'ine). Firmware bunları desteklemiyorsa
# kalibrasyon aracı yedek yolla çalışır (calibrate.py): ×1 ofseti kettle kaydından, ×8 kazancı nominal.
CMD_CAL = b"C"          # kalibrasyon moduna geç: TYPE_CAL paketleri (×1, ×8, gerilim)
CMD_NORMAL = b"N"       # normal moda dön: TYPE_NORMAL paketleri

N_SAMPLES = 256
CHANNELS = {TYPE_NORMAL: 2, TYPE_CAL: 3}
HEADER = struct.Struct("<BBHI")          # type, flags, n, sample_index (sync hariç)
HEADER_LEN = 2 + HEADER.size             # 10
CRC_LEN = 2
CODE_LO, CODE_HI = 102, 3993             # ×8 seçimi için aralık (4096 · (1 ∓ 0.95) / 2)


def crc16_ccitt(data: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, başlangıç 0xFFFF). "123456789" → 0x29B1."""
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


# Python'da bayt bayt CRC yavaş (paket başına ~1 ms); tablo ile ~10 kat hızlı.
_TABLE = []
for _i in range(256):
    _c = _i << 8
    for _ in range(8):
        _c = ((_c << 1) ^ 0x1021) if _c & 0x8000 else (_c << 1)
    _TABLE.append(_c & 0xFFFF)


def crc16(data: bytes, crc: int = 0xFFFF) -> int:
    t = _TABLE
    for b in data:
        crc = ((crc << 8) & 0xFFFF) ^ t[(crc >> 8) ^ b]
    return crc


@dataclass
class Packet:
    type: int
    flags: int
    sample_index: int
    data: np.ndarray            # (n, k) uint16

    @property
    def gain8(self) -> bool:
        return bool(self.flags & FLAG_GAIN8)

    @property
    def n(self) -> int:
        return self.data.shape[0]


def encode(type_: int, flags: int, sample_index: int, data: np.ndarray) -> bytes:
    """Paket baytları (simülatör ve testler için; firmware'deki karşılığı protocol.h → pkt_build)."""
    data = np.asarray(data, dtype="<u2")
    k = CHANNELS[type_]
    assert data.ndim == 2 and data.shape[1] == k
    body = HEADER.pack(type_, flags, data.shape[0], sample_index & 0xFFFFFFFF) + data.tobytes()
    return SYNC + body + struct.pack("<H", crc16(body))


def choose_gain(codes_x1: np.ndarray, codes_x8: np.ndarray) -> tuple[np.ndarray, int]:
    """MCU'nun yapacağı seçim (bir tampon için): (gönderilecek akım kodları, flags)."""
    if codes_x8.min() >= CODE_LO and codes_x8.max() <= CODE_HI:
        sel, flags = codes_x8, FLAG_GAIN8
    else:
        sel, flags = codes_x1, 0
    if sel.min() == 0 or sel.max() == 4095:
        flags |= FLAG_CLIP
    return sel, flags


class Parser:
    """
    Bayt akışından paket çıkaran durum makinesi. Akış istenen boyda parçalarla
    beslenebilir (seri port ne kadar verirse). Bozuk paket atlanır ve bir sonraki
    sync'te yeniden hizalanır.
    """

    def __init__(self):
        self.buf = bytearray()
        self.stats = {"paket": 0, "crc_hatasi": 0, "atlanan_bayt": 0, "kayip_ornek": 0,
                      "overrun": 0, "clip": 0}
        self._next_index = None

    def feed(self, chunk: bytes) -> list[Packet]:
        self.buf += chunk
        out = []
        while True:
            i = self.buf.find(SYNC)
            if i < 0:
                keep = 1 if self.buf.endswith(SYNC[:1]) else 0     # yarım sync'i sakla
                self.stats["atlanan_bayt"] += len(self.buf) - keep
                del self.buf[: len(self.buf) - keep]
                break
            if i > 0:
                self.stats["atlanan_bayt"] += i
                del self.buf[:i]
            if len(self.buf) < HEADER_LEN:
                break
            type_, flags, n, idx = HEADER.unpack_from(self.buf, 2)
            if type_ not in CHANNELS or n == 0 or n > 1024:          # sync gibi görünen rastgele bayt
                self.stats["atlanan_bayt"] += 1
                del self.buf[:1]
                continue
            total = HEADER_LEN + 2 * n * CHANNELS[type_] + CRC_LEN
            if len(self.buf) < total:
                break
            body = bytes(self.buf[2: total - CRC_LEN])
            (crc,) = struct.unpack_from("<H", self.buf, total - CRC_LEN)
            if crc16(body) != crc:
                self.stats["crc_hatasi"] += 1
                self.stats["atlanan_bayt"] += 1
                del self.buf[:1]                                       # bir sonraki sync'i ara
                continue
            data = np.frombuffer(body, dtype="<u2", offset=HEADER.size).reshape(n, CHANNELS[type_]).copy()
            del self.buf[:total]
            if self._next_index is not None:
                gap = (idx - self._next_index) & 0xFFFFFFFF
                if 0 < gap < 2 ** 31:
                    self.stats["kayip_ornek"] += gap
            self._next_index = (idx + n) & 0xFFFFFFFF
            self.stats["paket"] += 1
            self.stats["overrun"] += bool(flags & FLAG_OVERRUN)
            self.stats["clip"] += bool(flags & FLAG_CLIP)
            out.append(Packet(type_, flags, idx, data))
        return out
