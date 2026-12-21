/*
 * link: kart <-> bilgisayar bağlantısı (UART).
 *
 * Her çerçeveden bir paket kurar (protocol.h) ve İKİ porttan aynı anda DMA ile gönderir:
 *   LPUART1 (PA2/PA3)  -> ST-LINK sanal COM portu  (geliştirme, şebeke YOKKEN)
 *   USART1  (PA9/PA10) -> CP2102 -> ADuM3160 -> PC (ölçüm modu)
 * İki porttan gelen tek baytlık komutlar kabul edilir: 'C' kalibrasyon, 'N' normal.
 * 1 Mbaud, 8N1.
 */
#ifndef LINK_H
#define LINK_H

#include <stdint.h>
#include "sampling.h"

/* RX kesmelerini kurar. sampling_start()'tan önce ya da sonra çağrılabilir. */
void link_start(void);

/* Çerçeveyi pakete çevirip gönderir. Önceki gönderim bitmediyse bu çerçeveyi atlar
 * ve bir sonraki pakete OVERRUN bayrağı koyar (PC kaybı sample_index'ten de görür). */
void link_send_frame(const sampling_frame_t *f);

/* Gönderilemeyip atlanan çerçeve sayısı (0 kalmalı). */
uint32_t link_dropped(void);

#endif /* LINK_H */
