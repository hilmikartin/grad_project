/* Demo dalgaları. demo_waves.c'yi scripts/20_demo_karti.py üretir (elle değiştirme). */
#ifndef DEMO_WAVES_H
#define DEMO_WAVES_H
#include <stdint.h>

typedef struct {
    const char     *name;
    const uint16_t *v;          /* n_cycles x 256 DAC kodu */
    const uint16_t *i;
    uint16_t        n_cycles;
    uint16_t        loop_start; /* bu periyottan sonrası (kararlı durum) cihaz takılı kaldıkça döner */
} demo_wave_t;

extern const demo_wave_t demo_waves[];
extern const uint8_t DEMO_WAVE_COUNT;
#endif
