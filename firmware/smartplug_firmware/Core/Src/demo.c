/*
 * demo.c: ayrıntılı açıklama demo.h'de.
 *
 * Akış:
 *   TIM7 (12.8 kHz, TIM6'dan yarım örnek kaymış) -> DAC1 (V) + DAC2 (I) -> jumper -> ADC (TIM6)
 *   Yarım örnek kayma: DAC çıkışı, ADC örnek almadan ~39 us önce değişip oturmuş olur.
 *   DMA halka tamponu 2 x 256 örnek; her 20 ms'de boşalan yarıyı demo_fill() doldurur.
 *
 * Neden 910R bölücü? x8 yükseltecinin kazanç ağı PB2'ye ~10k üzerinden bağlı. Bölücünün iç direnci bu
 * dirence eklenir: 10k/10k'da (5k) kazanç 8 yerine ~5.7, 910R/910R'de (455R) ~7.7 olur.
 *
 * Üstteki "mantık" bölümü donanıma dokunmaz; scripts/20_demo_karti.py onu bilgisayarda derleyip sınar.
 */
#include "demo.h"

#if DEMO_DAC

#include "demo_waves.h"

#define MID        2048
#define DAC_LO     248          /* tamponlu DAC çıkışı 0.2 .. 3.1 V arasında doğrusal */
#define DAC_HI     3847
#define CHK_SKIP   10u          /* düzeltmenin tampondan çıkıp ölçüme ulaşması için beklenen çerçeve */
#define CHK_LEN    25u

/* ------------------------------ Mantık (donanımdan bağımsız) ------------------------------ */
static volatile uint8_t toggle_req = 0;   /* butona basıldı */
static volatile uint8_t plugged = 0;
static volatile uint8_t ready_ok = 0;     /* Vbias farkı giderildi, jumper'lar doğru */
static volatile int32_t i_off = 0;        /* akım DAC'ına eklenen düzeltme (kod) */
static uint8_t  dev = 0, next_dev = 0;
static uint16_t cyc = 0;

static uint32_t chk_n = 0;
static int32_t  chk_i1 = 0, chk_i8 = 0;
static uint16_t v_min = 4095, v_max = 0;

static uint16_t clip_dac(int32_t x)
{
    return (uint16_t)(x < DAC_LO ? DAC_LO : (x > DAC_HI ? DAC_HI : x));
}

/* Bir periyot üretir. Takma/çıkarma yalnızca periyot başında, yani gerilimin sıfır geçişinde olur. */
void demo_fill(uint16_t *v, uint16_t *i)
{
    if (toggle_req) {
        toggle_req = 0;
        plugged = !plugged;
        if (plugged) {
            dev = next_dev;
            next_dev = (uint8_t)((next_dev + 1u) % DEMO_WAVE_COUNT);
        }
        cyc = 0;
    }
    const demo_wave_t *w = &demo_waves[dev];
    if (!plugged && cyc < w->loop_start) cyc = w->loop_start;   /* boşken gerilim sürer, akım sıfır */

    const uint16_t *wv = &w->v[(uint32_t)cyc * DEMO_N];
    const uint16_t *wi = &w->i[(uint32_t)cyc * DEMO_N];
    int32_t off = i_off;
    for (uint32_t k = 0; k < DEMO_N; k++) {
        v[k] = wv[k];
        i[k] = clip_dac((plugged ? (int32_t)wi[k] : MID) + off);
    }
    if (++cyc >= w->n_cycles) cyc = w->loop_start;              /* kararlı 10 periyot döner */
}

void demo_button(void)
{
    if (ready_ok) toggle_req = 1;
}

/*
 * Açılışta (priz boşken): DAC'ın ortası ile gerçek Vbias birkaç mV farklıdır ve x8 bunu 8 kat büyütür.
 * DAC = Vbias olduğunda x1 ve x8 aynı kodu verir. Fark d = m8 - m1 = 7 * (DAC - Vbias); DAC'ı d/7 kaydır.
 */
void demo_on_frame(const uint16_t *i1, const uint16_t *i8, const uint16_t *v)
{
    if (ready_ok) return;
    if (++chk_n <= CHK_SKIP) return;

    int32_t s1 = 0, s8 = 0;
    for (uint32_t k = 0; k < DEMO_N; k++) {
        s1 += i1[k];
        s8 += i8[k];
        if (v[k] < v_min) v_min = v[k];
        if (v[k] > v_max) v_max = v[k];
    }
    chk_i1 += s1 / (int32_t)DEMO_N;
    chk_i8 += s8 / (int32_t)DEMO_N;
    if (chk_n < CHK_SKIP + CHK_LEN) return;

    int32_t m1 = chk_i1 / (int32_t)CHK_LEN, m8 = chk_i8 / (int32_t)CHK_LEN, d = m8 - m1;
    int32_t swing = (int32_t)v_max - (int32_t)v_min;
    if (d > -12 && d < 12 && m1 > MID - 200 && m1 < MID + 200 && swing > 1000 && swing < 2200) {
        ready_ok = 1;
    } else {
        int32_t o = i_off - d / 7;
        i_off = o < -200 ? -200 : (o > 200 ? 200 : o);
    }
    chk_n = 0; chk_i1 = 0; chk_i8 = 0; v_min = 4095; v_max = 0;
}

int demo_is_ready(void)   { return ready_ok; }
int demo_is_plugged(void) { return plugged; }

/* ------------------------------ Donanım ------------------------------ */
#ifndef DEMO_HOST_TEST

#include "main.h"
#include "sampling.h"

#if DEMO_N != N_PER_HALF
#error "DEMO_N ile sampling.h N_PER_HALF aynı olmalı"
#endif

static DMA_HandleTypeDef hdma_v, hdma_i;
static uint16_t buf_v[2u * DEMO_N], buf_i[2u * DEMO_N];

static void half_cb(DMA_HandleTypeDef *h) { (void)h; demo_fill(&buf_v[0], &buf_i[0]); }
static void full_cb(DMA_HandleTypeDef *h) { (void)h; demo_fill(&buf_v[DEMO_N], &buf_i[DEMO_N]); }

static void dma_init(DMA_HandleTypeDef *h, DMA_Channel_TypeDef *ch, uint32_t request)
{
    h->Instance = ch;
    h->Init.Request = request;
    h->Init.Direction = DMA_MEMORY_TO_PERIPH;
    h->Init.PeriphInc = DMA_PINC_DISABLE;
    h->Init.MemInc = DMA_MINC_ENABLE;
    h->Init.PeriphDataAlignment = DMA_PDATAALIGN_WORD;       /* DAC yazmaçları 32 bit erişilir */
    h->Init.MemDataAlignment = DMA_MDATAALIGN_HALFWORD;
    h->Init.Mode = DMA_CIRCULAR;
    h->Init.Priority = DMA_PRIORITY_HIGH;
    if (HAL_DMA_Init(h) != HAL_OK) Error_Handler();
}

static void dac_init(DAC_TypeDef *dac)
{
    dac->CR = 0;
    dac->MCR = DAC_MCR_HFSEL_0;                              /* AHB 80-160 MHz; MODE1 = 0: tamponlu, pine çıkar */
    dac->DHR12R1 = MID;
    dac->CR = DAC_CR_TSEL1_1 | DAC_CR_TEN1 | DAC_CR_DMAEN1;  /* TSEL = 2: TIM7 TRGO */
    dac->CR |= DAC_CR_EN1;
}

void demo_start(void)
{
    GPIO_InitTypeDef g = {0};

    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_DAC1_CLK_ENABLE();
    __HAL_RCC_DAC2_CLK_ENABLE();
    __HAL_RCC_TIM7_CLK_ENABLE();
    g.Pin = GPIO_PIN_4 | GPIO_PIN_6;
    g.Mode = GPIO_MODE_ANALOG;
    g.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &g);

    demo_fill(&buf_v[0], &buf_i[0]);
    demo_fill(&buf_v[DEMO_N], &buf_i[DEMO_N]);

    dma_init(&hdma_v, DMA1_Channel4, DMA_REQUEST_DAC1_CHANNEL1);
    dma_init(&hdma_i, DMA1_Channel5, DMA_REQUEST_DAC2_CHANNEL1);
    hdma_i.XferHalfCpltCallback = half_cb;                   /* iki kanal aynı tetikle ilerler: biri yeter */
    hdma_i.XferCpltCallback = full_cb;
    HAL_NVIC_SetPriority(DMA1_Channel5_IRQn, 1, 0);          /* örneklemenin (0) altında; süresi 20 ms */
    HAL_NVIC_EnableIRQ(DMA1_Channel5_IRQn);

    dac_init(DAC1);
    dac_init(DAC2);
    HAL_Delay(1);                                            /* DAC çıkış tamponunun uyanması */
    if (HAL_DMA_Start(&hdma_v, (uint32_t)buf_v, (uint32_t)&DAC1->DHR12R1, 2u * DEMO_N) != HAL_OK) Error_Handler();
    if (HAL_DMA_Start_IT(&hdma_i, (uint32_t)buf_i, (uint32_t)&DAC2->DHR12R1, 2u * DEMO_N) != HAL_OK) Error_Handler();

    TIM7->PSC = 0;
    TIM7->ARR = TIM6->ARR;                                   /* sampling_start() ayarladı: aynı frekans */
    TIM7->CR2 = TIM_CR2_MMS_1;                               /* TRGO = taşma */
    TIM7->EGR = TIM_EGR_UG;
    uint32_t period = TIM6->ARR + 1u;
    __disable_irq();
    TIM7->CNT = (TIM6->CNT + period / 2u) % period;          /* yarım örnek kayma */
    TIM7->CR1 = TIM_CR1_CEN;
    __enable_irq();
}

int demo_led(uint32_t frame_count)
{
    if (!demo_is_ready()) {
        if (frame_count % 5u == 0u) HAL_GPIO_TogglePin(LD2_GPIO_Port, LD2_Pin);
        return 1;
    }
    if (demo_is_plugged()) {
        HAL_GPIO_WritePin(LD2_GPIO_Port, LD2_Pin, GPIO_PIN_SET);
        return 1;
    }
    return 0;
}

void DMA1_Channel5_IRQHandler(void)
{
    HAL_DMA_IRQHandler(&hdma_i);
}

void HAL_GPIO_EXTI_Callback(uint16_t pin)
{
    static uint32_t last = 0;
    uint32_t now = HAL_GetTick();
    if (pin == B1_Pin && now - last > 300u) {                /* buton sıçraması */
        last = now;
        demo_button();
    }
}

#endif /* DEMO_HOST_TEST */
#endif /* DEMO_DAC */
