/*
 * sampling.c: ayrıntılı açıklama sampling.h'de.
 *
 * Bellek düzeni:
 *   adc_buf (1024 kelime, DMA halka tamponu)
 *     [0   .. 511]  ilk yarı  -> HalfCplt kesmesi
 *     [512 .. 1023] ikinci yarı -> Cplt kesmesi
 *   frames[2]: açılmış çerçeveler. Kesme birine yazarken ana döngü öbürünü okur (ping-pong).
 */
#include "sampling.h"
#include "main.h"
#include "adc.h"
#include "opamp.h"
#include "tim.h"

#define ADC_BUF_LEN  (2u * 2u * N_PER_HALF)

static uint32_t adc_buf[ADC_BUF_LEN];
static sampling_frame_t frames[2];
static volatile int8_t   ready = -1;
static volatile uint32_t overruns = 0;
static uint8_t  write_idx = 0;
static uint32_t next_index = 0;

void sampling_start(void)
{

    if (HAL_OPAMP_Start(&hopamp3) != HAL_OK) Error_Handler();


    if (HAL_ADCEx_Calibration_Start(&hadc1, ADC_SINGLE_ENDED) != HAL_OK) Error_Handler();
    if (HAL_ADCEx_Calibration_Start(&hadc2, ADC_SINGLE_ENDED) != HAL_OK) Error_Handler();


    __HAL_TIM_SET_AUTORELOAD(&htim6, HAL_RCC_GetPCLK1Freq() / FS_HZ - 1u);


    if (HAL_ADCEx_MultiModeStart_DMA(&hadc1, adc_buf, ADC_BUF_LEN) != HAL_OK) Error_Handler();


    if (HAL_TIM_Base_Start(&htim6) != HAL_OK) Error_Handler();
}


static void unpack(const uint32_t *src)
{
    sampling_frame_t *f = &frames[write_idx];

    for (uint32_t k = 0; k < N_PER_HALF; k++) {
        uint32_t r1 = src[2u * k];        /* Rank 1: (V, I x1) */
        uint32_t r2 = src[2u * k + 1u];   /* Rank 2: (V, I x8) */
        f->v1[k] = (uint16_t)(r1 & 0xFFFFu);
        f->i1[k] = (uint16_t)(r1 >> 16);
        f->v8[k] = (uint16_t)(r2 & 0xFFFFu);
        f->i8[k] = (uint16_t)(r2 >> 16);
    }
    f->sample_index = next_index;
    next_index += N_PER_HALF;

    if (ready >= 0) overruns++;
    ready = (int8_t)write_idx;
    write_idx ^= 1u;
}

const sampling_frame_t *sampling_get_frame(void)
{
    const sampling_frame_t *f = NULL;
    __disable_irq();
    if (ready >= 0) {
        f = &frames[(uint8_t)ready];
        ready = -1;
    }
    __enable_irq();
    return f;
}

uint32_t sampling_overruns(void)
{
    return overruns;
}


void HAL_ADC_ConvHalfCpltCallback(ADC_HandleTypeDef *hadc)
{
    if (hadc->Instance == ADC1) unpack(&adc_buf[0]);
}


void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *hadc)
{
    if (hadc->Instance == ADC1) unpack(&adc_buf[ADC_BUF_LEN / 2u]);
}
