/*
 * demo: "takılmış gibi" modu (B planı). Sensör ve şebeke YOKKEN, yalnız NUCLEO ile canlı tanıma.
 *
 * Kart, kayıtlı bir cihazın gerilim ve akım dalgasını kendi DAC'larından üretir; jumper'lar bu sinyali
 * ADC girişlerine geri verir. Örnekleme, x1/x8 seçimi, paket ve UART asıl firmware'in aynısıdır.
 *
 *   PA4 (A2,  DAC1_OUT1) -> PA0 (A0)              gerilim
 *   PA6 (D12, DAC2_OUT1) -> PA1 (A1) ve PB0 (A3)  akım (x1 ve x8 girişi)
 *   3V3 - 910R - PB2 - 910R - GND                 Vbias (10k DEĞİL: demo.c'deki nota bak)
 *
 * Mavi buton (B1): takar / çıkarır; her takışta sıradaki cihaz gelir.
 * LED: hızlı yanıp sönme = hazırlanıyor ya da jumper hatası, 1 s'lik yavaş = hazır (priz boş), sürekli = cihaz takılı.
 *
 * !! DEMO_DAC 1 iken sinyal kartı / sensörler BAĞLI OLMAZ: DAC ile aynı pinleri sürerler.
 * !! Gerçek ölçüm için DEMO_DAC 0 yapıp yeniden derle ve yükle.
 */
#ifndef DEMO_H
#define DEMO_H

#include <stdint.h>

#ifndef DEMO_DAC
#define DEMO_DAC  0          /* 0 = asıl firmware, 1 = demo modu. Yalnızca bu satır değişir. */
#endif

#define DEMO_N  256u         /* periyot başına örnek (N_PER_HALF ile aynı) */

#if DEMO_DAC

/* DAC'ları, TIM7'yi ve DMA'yı başlatır. sampling_start()'tan SONRA çağrılır. */
void demo_start(void);

/* Her çerçevede: Vbias farkını giderir ve jumper'ları denetler. */
void demo_on_frame(const uint16_t *i1, const uint16_t *i8, const uint16_t *v);

/* LED'i demo sürüyorsa 1 döndürür; 0 ise ana döngü kalp atışını kendisi yapar. */
int demo_led(uint32_t frame_count);

#else   /* asıl firmware: hepsi boş, hiçbir kod üretilmez */

static inline void demo_start(void) {}
static inline void demo_on_frame(const uint16_t *i1, const uint16_t *i8, const uint16_t *v)
{ (void)i1; (void)i8; (void)v; }
static inline int demo_led(uint32_t frame_count) { (void)frame_count; return 0; }

#endif
#endif /* DEMO_H */
