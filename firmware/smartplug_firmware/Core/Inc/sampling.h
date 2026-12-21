/*
 * sampling: örnekleme zinciri (TIM6 -> ADC1+ADC2 dual -> DMA -> çerçeveler)
 *
 * TIM6 saniyede FS_HZ kez tetikler. Her tetikte iki çift ölçüm alınır:
 *   Rank 1: ADC1 = V (PA0), ADC2 = I x1 (PA1)
 *   Rank 2: ADC1 = V (PA0), ADC2 = I x8 (OPAMP3 -> VOPAMP3, girişi PB0)
 * DMA her ölçümü 32 bitlik bir kelime olarak yazar: alt 16 bit ADC1, üst 16 bit ADC2.
 *
 * Her 20 ms'de (256 örnek = 1 şebeke periyodu) DMA kesmesi gelir, kelimeler
 * dört ayrı diziye açılır ve bir "çerçeve" hazır olur. Ana döngü
 * sampling_get_frame() ile alır.
 */
#ifndef SAMPLING_H
#define SAMPLING_H

#include <stdint.h>

#define FS_HZ        12800u   /* örnekleme frekansı; 51.2 kHz deneyi için yalnızca bunu değiştir */
#define N_PER_HALF   256u     /* çerçeve başına örnek = paket başına örnek (PKT_N) */

typedef struct {
    uint16_t i1[N_PER_HALF];  /* akım x1 kodları (0..4095) */
    uint16_t i8[N_PER_HALF];  /* akım x8 kodları */
    uint16_t v1[N_PER_HALF];  /* gerilim, i1 ile aynı anda ölçülen */
    uint16_t v8[N_PER_HALF];  /* gerilim, i8 ile aynı anda ölçülen */
    uint32_t sample_index;    /* bu çerçevenin ilk örneğinin baştan beri sırası */
} sampling_frame_t;

/* OPAMP'i açar, ADC'leri kalibre eder, DMA'yı ve TIM6'yı başlatır. Hata olursa Error_Handler. */
void sampling_start(void);

/* Yeni çerçeve varsa işaretçisini döndürür, yoksa NULL.
 * Dönen çerçeve bir sonraki çağrıya kadar (en az ~20 ms) değişmez. */
const sampling_frame_t *sampling_get_frame(void);

/* Ana döngü yetişemediği için üzerine yazılan çerçeve sayısı (0 kalmalı). */
uint32_t sampling_overruns(void);

#endif /* SAMPLING_H */
