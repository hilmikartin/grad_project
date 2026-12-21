/*
 * link.c: ayrıntılı açıklama link.h'de.
 *
 * Bütçe (her 20 ms'de bir paket):
 *   NORMAL     1036 bayt -> 1 Mbaud'da ~10.4 ms (sürenin ~%52'si)
 *   KALIBRASYON 1548 bayt -> ~15.5 ms (~%77)
 * Gönderim DMA ile yapılır; işlemci paketi kurduktan sonra boşta kalır.
 */
#include "link.h"
#include "main.h"
#include "usart.h"
#include "protocol.h"

#if PKT_N != N_PER_HALF
#error "protocol.h PKT_N ile sampling.h N_PER_HALF aynı olmalı"
#endif

#define TX_LPUART  0x01u
#define TX_USART1  0x02u

static uint8_t pkt_buf[PKT_MAX_LEN];      /* DMA bu bellekten okur: gönderim bitene kadar dokunma */
static volatile uint8_t tx_busy = 0;      /* hangi portlarda gönderim sürüyor */
static volatile uint8_t mode = PKT_TYPE_NORMAL;
static uint8_t rx_lp, rx_u1;              /* gelen tek bayt */
static uint8_t pending_flags = 0;         /* bir sonraki pakete eklenecek bayraklar */
static uint32_t dropped = 0;
static uint32_t last_sampling_ovr = 0;

void link_start(void)
{
    HAL_UART_Receive_IT(&hlpuart1, &rx_lp, 1);
    HAL_UART_Receive_IT(&huart1, &rx_u1, 1);
}

uint32_t link_dropped(void)
{
    return dropped;
}

void link_send_frame(const sampling_frame_t *f)
{
    if (tx_busy) {                        /* önceki paket hâlâ gidiyor */
        dropped++;
        pending_flags |= PKT_FLAG_OVERRUN;
        return;
    }

    uint8_t flags = pending_flags;
    pending_flags = 0;
    uint32_t ovr = sampling_overruns();   /* ana döngü yetişemediyse o da bir kayıp */
    if (ovr != last_sampling_ovr) {
        flags |= PKT_FLAG_OVERRUN;
        last_sampling_ovr = ovr;
    }

    size_t len;
    if (mode == PKT_TYPE_CAL) {
        len = pkt_build_cal(pkt_buf, flags, f->sample_index, f->i1, f->i8, f->v1, PKT_N);
    } else {
        const uint16_t *cur;
        flags |= pkt_choose_gain(f->i1, f->i8, PKT_N, &cur);
        /* Gerilim: seçilen akım kanalıyla AYNI ANDA ölçülmüş olan */
        const uint16_t *volt = (cur == f->i8) ? f->v8 : f->v1;
        len = pkt_build_normal(pkt_buf, flags, f->sample_index, cur, volt, PKT_N);
    }

    tx_busy = TX_LPUART | TX_USART1;
    if (HAL_UART_Transmit_DMA(&hlpuart1, pkt_buf, (uint16_t)len) != HAL_OK) tx_busy &= (uint8_t)~TX_LPUART;
    if (HAL_UART_Transmit_DMA(&huart1,   pkt_buf, (uint16_t)len) != HAL_OK) tx_busy &= (uint8_t)~TX_USART1;
}

/* ---- HAL geri çağırmaları (kesme içinde) ---- */

void HAL_UART_TxCpltCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == LPUART1) tx_busy &= (uint8_t)~TX_LPUART;
    else if (huart->Instance == USART1) tx_busy &= (uint8_t)~TX_USART1;
}

static void handle_cmd(uint8_t c)
{
    if (c == PKT_CMD_CAL)         mode = PKT_TYPE_CAL;      /* bir sonraki paketten itibaren */
    else if (c == PKT_CMD_NORMAL) mode = PKT_TYPE_NORMAL;
    /* başka baytlar yok sayılır */
}

void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == LPUART1) { handle_cmd(rx_lp); HAL_UART_Receive_IT(&hlpuart1, &rx_lp, 1); }
    else if (huart->Instance == USART1) { handle_cmd(rx_u1); HAL_UART_Receive_IT(&huart1, &rx_u1, 1); }
}

/* Gürültü/çerçeve hatası (ör. kablo takılı değilken RX boşta salınırsa) alımı durdurur:
 * gönderim sürmüyorsa bayrağı temizle, alımı yeniden kur. */
void HAL_UART_ErrorCallback(UART_HandleTypeDef *huart)
{
    if (huart->Instance == LPUART1) {
        if (huart->gState == HAL_UART_STATE_READY) tx_busy &= (uint8_t)~TX_LPUART;
        HAL_UART_Receive_IT(&hlpuart1, &rx_lp, 1);
    } else if (huart->Instance == USART1) {
        if (huart->gState == HAL_UART_STATE_READY) tx_busy &= (uint8_t)~TX_USART1;
        HAL_UART_Receive_IT(&huart1, &rx_u1, 1);
    }
}
