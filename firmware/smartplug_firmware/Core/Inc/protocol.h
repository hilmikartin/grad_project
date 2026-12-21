/*
 * Kart -> bilgisayar paket formatı, sürüm 1 (C tarafı).
 * Python karşılığı ve ayrıntılı açıklama: src/protocol.py. İki dosya birbirine uymak ZORUNDA.
 *
 * Bayt düzeni (little-endian):
 *   [0..1]  sync         0xA5 0x5A
 *   [2]     type         0 = NORMAL (I, V)   1 = KALIBRASYON (I1, I8, V)
 *   [3]     flags        bit0 GAIN8, bit1 OVERRUN, bit2 CLIP
 *   [4..5]  n            örnek sayısı (256)
 *   [6..9]  sample_index ilk örneğin indeksi (uint32)
 *   [10..]  payload      örnek başına k adet uint16 (NORMAL k=2, KALIBRASYON k=3)
 *   [son 2] crc          CRC-16/CCITT-FALSE, [2]'den payload sonuna kadar (sync hariç)
 *
 * Kullanım (taslak, kendi DMA düzenine uyarla):
 *   - Zamanlayıcı 12.8 kHz'de ADC'leri tetikler; DMA 512 örneklik çift tampona yazar.
 *   - HAL_ADC_ConvHalfCpltCallback / ConvCpltCallback içinde dolan 256 örneklik yarı için
 *     pkt_choose_gain() ile kanal seçilir, pkt_build() ile paket kurulur ve USART DMA ile
 *     gönderilir. Önceki gönderim bitmemişse yeni paket gönderilmez ve bir sonrakinde
 *     PKT_FLAG_OVERRUN set edilir (bilgisayar kaybı sample_index'ten de görür).
 *   - sample_index her pakette n kadar artar; gönderilemeyen tamponlar için de artmalı.
 */
#ifndef AKILLI_PRIZ_PROTOCOL_H
#define AKILLI_PRIZ_PROTOCOL_H

#include <stdint.h>
#include <stddef.h>

/* PC -> MCU komutlari (tek bayt, USART RX). Kalibrasyon araci (python -m src.calibrate) gonderir.
 * 'C': kalibrasyon modu -> TYPE_CAL paketleri (x1, x8, gerilim; 3 kanal)
 * 'N': normal mod       -> TYPE_NORMAL paketleri (secilen akim kanali, gerilim)
 * RX kesmesinde tek bayt okuyup bir bayragi degistirmek yeterli; bir sonraki DMA yarisindan itibaren gecerli. */
#define PKT_CMD_CAL     'C'
#define PKT_CMD_NORMAL  'N'

#define PKT_SYNC0          0xA5u
#define PKT_SYNC1          0x5Au
#define PKT_TYPE_NORMAL    0u
#define PKT_TYPE_CAL       1u
#define PKT_FLAG_GAIN8     0x01u
#define PKT_FLAG_OVERRUN   0x02u
#define PKT_FLAG_CLIP      0x04u
#define PKT_N              256u
#define PKT_HEADER_LEN     10u
#define PKT_CODE_LO        102u     /* x8 secimi: aralığın %95'i */
#define PKT_CODE_HI        3993u
#define PKT_MAX_LEN        (PKT_HEADER_LEN + 2u * PKT_N * 3u + 2u)   /* 1548 */

/* CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF. Test: "123456789" -> 0x29B1. */
static inline uint16_t pkt_crc16(const uint8_t *p, size_t len)
{
    uint16_t crc = 0xFFFFu;
    while (len--) {
        crc ^= (uint16_t)(*p++) << 8;
        for (int b = 0; b < 8; b++)
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u) : (uint16_t)(crc << 1);
    }
    return crc;
}
/* Not: STM32G4'ün donanım CRC birimi de bu polinomu yapabilir (CRC_POLYLENGTH_16B,
 * init 0xFFFF, giriş/çıkış ters çevirme yok). Yazılım sürümü 1 KB için ~0.1 ms, yeterli. */

/* Bir tampon için akım kanalı seçimi. x1, x8: n adet 12 bit kod. Dönüş: flags (GAIN8, CLIP). */
static inline uint8_t pkt_choose_gain(const uint16_t *x1, const uint16_t *x8, size_t n,
                                      const uint16_t **selected)
{
    uint16_t lo = 0xFFFFu, hi = 0u;
    for (size_t i = 0; i < n; i++) { if (x8[i] < lo) lo = x8[i]; if (x8[i] > hi) hi = x8[i]; }
    uint8_t flags = 0u;
    const uint16_t *sel = x1;
    if (lo >= PKT_CODE_LO && hi <= PKT_CODE_HI) { sel = x8; flags |= PKT_FLAG_GAIN8; }
    for (size_t i = 0; i < n; i++) if (sel[i] == 0u || sel[i] >= 4095u) { flags |= PKT_FLAG_CLIP; break; }
    *selected = sel;
    return flags;
}

/*
 * NORMAL paket kur: cur = seçilen akım kodları, volt = gerilim kodları (n adet).
 * out en az PKT_HEADER_LEN + 4n + 2 bayt. Dönüş: paketin bayt sayısı.
 * KALIBRASYON için aynı mantık, örnek başına üç kanal (I1, I8, V) ve type = PKT_TYPE_CAL.
 */
static inline size_t pkt_build_normal(uint8_t *out, uint8_t flags, uint32_t sample_index,
                                      const uint16_t *cur, const uint16_t *volt, uint16_t n)
{
    uint8_t *p = out;
    *p++ = PKT_SYNC0; *p++ = PKT_SYNC1;
    *p++ = PKT_TYPE_NORMAL; *p++ = flags;
    *p++ = (uint8_t)(n & 0xFF); *p++ = (uint8_t)(n >> 8);
    *p++ = (uint8_t)(sample_index); *p++ = (uint8_t)(sample_index >> 8);
    *p++ = (uint8_t)(sample_index >> 16); *p++ = (uint8_t)(sample_index >> 24);
    for (uint16_t i = 0; i < n; i++) {
        *p++ = (uint8_t)(cur[i] & 0xFF);  *p++ = (uint8_t)(cur[i] >> 8);
        *p++ = (uint8_t)(volt[i] & 0xFF); *p++ = (uint8_t)(volt[i] >> 8);
    }
    uint16_t crc = pkt_crc16(out + 2, (size_t)(p - out - 2));
    *p++ = (uint8_t)(crc & 0xFF); *p++ = (uint8_t)(crc >> 8);
    return (size_t)(p - out);
}

/*
 * KALIBRASYON paketi kur: örnek başına üç kanal [I1, I8, V] (protocol.py: TYPE_CAL).
 * volt: I1 ile aynı anda ölçülen gerilim. out en az PKT_HEADER_LEN + 6n + 2 bayt.
 */
static inline size_t pkt_build_cal(uint8_t *out, uint8_t flags, uint32_t sample_index,
                                   const uint16_t *i1, const uint16_t *i8, const uint16_t *volt,
                                   uint16_t n)
{
    uint8_t *p = out;
    *p++ = PKT_SYNC0; *p++ = PKT_SYNC1;
    *p++ = PKT_TYPE_CAL; *p++ = flags;
    *p++ = (uint8_t)(n & 0xFF); *p++ = (uint8_t)(n >> 8);
    *p++ = (uint8_t)(sample_index); *p++ = (uint8_t)(sample_index >> 8);
    *p++ = (uint8_t)(sample_index >> 16); *p++ = (uint8_t)(sample_index >> 24);
    for (uint16_t i = 0; i < n; i++) {
        *p++ = (uint8_t)(i1[i] & 0xFF);   *p++ = (uint8_t)(i1[i] >> 8);
        *p++ = (uint8_t)(i8[i] & 0xFF);   *p++ = (uint8_t)(i8[i] >> 8);
        *p++ = (uint8_t)(volt[i] & 0xFF); *p++ = (uint8_t)(volt[i] >> 8);
    }
    uint16_t crc = pkt_crc16(out + 2, (size_t)(p - out - 2));
    *p++ = (uint8_t)(crc & 0xFF); *p++ = (uint8_t)(crc >> 8);
    return (size_t)(p - out);
}

#endif /* AKILLI_PRIZ_PROTOCOL_H */
