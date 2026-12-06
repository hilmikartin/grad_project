"""
Projenin sabitleri. Donanım kararları değişirse yalnızca burası güncellenir.
"""

# --- Donanım (STM32G474RE prototipi) ---
FS_HW = 12_800            # ADC örnekleme frekansı [Hz]
F_GRID = 50.0             # Türkiye şebeke frekansı [Hz]
SAMPLES_PER_CYCLE = 256   # 12800 / 50
AAF_CUTOFF_HZ = 2_300     # Akım ve gerilim kanalındaki RC anti-aliasing filtresinin kesimi
ADC_BITS = 12

# --- Analiz ---
N_STEADY_CYCLES = 10      # Kararlı durumdan alınacak periyot sayısı (IEC 61000-4-7: 10 periyot)
N_HARMONICS = 15          # Öznitelik olarak kullanılacak harmonik sayısı
