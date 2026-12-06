"""
Kendi ölçüm kartımızın sayısal benzetimi (D-13).

Açık veri setleri 16–24 bit, gürültüsü düşük cihazlarla kaydedildi. Bizim kartta:
  - SCT-013-020 akım trafosu: tur başına 50 mV/A (2 turda 100 mV/A), 1.65 V ofset (Vbias)
  - ×1 ve ×8 iki akım kanalı (×8: STM32G474'ün dahili OPAMP'ı, PGA modu)
  - ZMPT101B gerilim modülü + 10k/20k bölücü: 325 V tepe → ±0.6 V, merkez 1.67 V
  - RC anti-aliasing (2.3 kHz), 12.8 kHz, 12 bit ADC (0–3.3 V, 1 LSB = 0.806 mV)
  - ADC gürültüsü: tipik ENOB ≈ 10.8 bit varsayıldı (12 bit SAR ADC'lerde olağan; STM32G4
    veri sayfasındaki değerle doğrulanmalı). SINAD = 6.02·ENOB + 1.76
    ≈ 66.8 dB → tam ölçekli sinüse göre ~0.66 LSB rms toplam gürültü. Kuantalamanın payı
    1/√12 = 0.29 LSB; geri kalan ~0.59 LSB rms "analog" gürültü olarak ekleniyor.
    (Bu bir varsayım; kart gelince sıfır yükte ölçülüp güncellenecek: eylem-plani 4.5.)

Kanal seçimi (MCU'da yapılacak olan): her periyot için ×8 kanalı ADC aralığının
%95'ini aşmıyorsa ×8, aşıyorsa ×1 kullanılır. PC'ye yalnızca seçilen kanal gider.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

import numpy as np
from scipy import signal

from . import config
from .preprocess import hw_cutoff_for, simulate_rc_filter


@dataclass
class Board:
    vref: float = 3.3
    bits: int = config.ADC_BITS
    vbias: float = 1.65
    sens_per_turn: float = 0.05        # V/A, SCT-013-020
    turns: int = 2
    gain_hi: float = 8.0
    v_center: float = 1.67
    v_scale: float = 0.6 / 325.0       # ADC'deki V / şebeke V (tepe 325 V → 0.6 V)
    noise_lsb: float = 0.59            # analog gürültü, LSB rms (kuantalama hariç)
    extra_noise_lsb: float = 0.0       # ek gürültü (parazit, Vbias dalgalanması): duyarlılık analizi için
    margin: float = 0.95               # ×8 kanalı aralığın bu kadarını aşarsa ×1'e geç
    gain_err: float = 0.0              # ×8 kazancının gerçek değeri (1 + gain_err)·8; kalibrasyon yoksa ≠ 0
    # --- Kalibrasyonsuz kartın kusurları (D-14). Yazılım bunları bilmez; hepsi 0 = ideal kart.
    i1_offset_lsb: float = 0.0         # ×1 kanalın gerçek merkezi, nominal Vbias'tan sapma
    i8_offset_lsb: float = 0.0         # ×8 kanalın merkez sapması (OPAMP ofseti ×8 dahil)
    v_offset_lsb: float = 0.0          # gerilim kanalı merkez sapması
    sens_err: float = 0.0              # akım trafosu hassasiyetinin bağıl hatası
    v_scale_err: float = 0.0           # ZMPT + pot ölçeğinin bağıl hatası
    resp_i: object = None              # f [Hz] → karmaşık kazanç; akım zincirinin nominalden sapması
    resp_v: object = None              # aynısı gerilim zinciri için
    f_grid: float = config.F_GRID
    seed: int = 0
    rng: np.random.Generator = field(init=False, repr=False)

    def __post_init__(self):
        self.rng = np.random.default_rng(self.seed)

    # --- temel büyüklükler -------------------------------------------------
    @property
    def lsb(self) -> float:
        return self.vref / 2 ** self.bits

    @property
    def amps_per_lsb(self) -> dict:
        s = self.sens_per_turn * self.turns
        return {1: self.lsb / s, 8: self.lsb / (s * self.gain_hi)}

    def full_scale_peak(self, gain: int) -> float:
        """Kanalın taşmadan ölçebildiği en büyük tepe akım [A]."""
        return self.vbias / (self.sens_per_turn * self.turns * (self.gain_hi if gain == 8 else 1))

    # --- ADC ---------------------------------------------------------------
    def _adc(self, volts: np.ndarray) -> np.ndarray:
        sigma = np.hypot(self.noise_lsb, self.extra_noise_lsb)
        x = volts / self.lsb + self.rng.normal(0, sigma, volts.shape)
        return np.clip(np.round(x), 0, 2 ** self.bits - 1)

    def current_codes(self, i: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        s = self.sens_per_turn * self.turns
        c1 = self._adc(self.vbias + i * s)
        c8 = self._adc(self.vbias + i * s * self.gain_hi * (1 + self.gain_err))
        return c1, c8

    def measure_current(self, i: np.ndarray, n_per_cycle: int) -> tuple[np.ndarray, np.ndarray]:
        """
        Akımı (A, zaten donanım hızında ve filtrelenmiş) ADC kodlarına çevirip geri
        amper olarak verir; her periyotta kanal seçimiyle. Dönüş: (akım [A], periyot başına kazanç).
        Geri çevirmede ×8 kazancı yazılımın bildiği değerle (8) bölünür: gain_err ≠ 0 ise
        hata buradan girer.
        """
        c1, c8 = self.current_codes(i)
        s = self.sens_per_turn * self.turns
        a1 = (c1 * self.lsb - self.vbias) / s
        a8 = (c8 * self.lsb - self.vbias) / (s * self.gain_hi)
        m = len(i) // n_per_cycle
        lo, hi = (1 - self.margin) / 2 * 2 ** self.bits, (1 + self.margin) / 2 * 2 ** self.bits
        out = a1.copy()
        gains = np.ones(m, int)
        for k in range(m):
            sl = slice(k * n_per_cycle, (k + 1) * n_per_cycle)
            if c8[sl].min() > lo and c8[sl].max() < hi:
                out[sl] = a8[sl]
                gains[k] = 8
        return out, gains

    def measure_voltage(self, v: np.ndarray) -> np.ndarray:
        c = self._adc(self.v_center + v * self.v_scale)
        return (c * self.lsb - self.v_center) / self.v_scale

    # --- kusurlu kart: ham kodlar (D-14) ------------------------------------
    def _apply_resp(self, x: np.ndarray, resp, fs: float) -> np.ndarray:
        """Frekans yanıtı sapmasını uygula (kayıt periyodik varsayılıyor: tam periyot sayısı)."""
        if resp is None:
            return x
        key = (id(resp), len(x), fs)
        cache = self.__dict__.setdefault("_resp_cache", {})
        if key not in cache:
            f = np.fft.rfftfreq(len(x), 1 / fs)
            cache[key] = np.array([resp(fk) if fk > 0 else 1.0 for fk in f])
        return np.fft.irfft(np.fft.rfft(x) * cache[key], n=len(x))

    def codes(self, v: np.ndarray, i: np.ndarray, fs: float):
        """
        Kusurlu kartın üç kanalının ham ADC kodları: (×1, ×8, gerilim).
        Kusurlar: frekans yanıtı sapmaları, ölçek hataları, merkez (ofset) sapmaları, ×8 kazanç hatası.
        Yazılım bu kodları nominal sabitlerle ya da bir Calibration ile ampere/volta çevirir.
        """
        i = self._apply_resp(i, self.resp_i, fs) * (1 + self.sens_err)
        v = self._apply_resp(v, self.resp_v, fs) * (1 + self.v_scale_err)
        s = self.sens_per_turn * self.turns
        c1 = self._adc(self.vbias + self.i1_offset_lsb * self.lsb + i * s)
        c8 = self._adc(self.vbias + self.i8_offset_lsb * self.lsb + i * s * self.gain_hi * (1 + self.gain_err))
        cv = self._adc(self.v_center + self.v_offset_lsb * self.lsb + v * self.v_scale)
        return c1, c8, cv

    # --- uçtan uca: açık veri kaydı → bizim kartın göreceği kayıt ------------
    def record(self, v: np.ndarray, i: np.ndarray, fs: float, f_grid: float):
        """
        Ham kaydı karttan geçir: RC filtre (fs'te, ADC'den önce) → periyot başına 256
        örneğe yeniden örnekleme (50 Hz'de 12.8 kHz; 60 Hz PLAID'de 15.36 kHz, D-06 ile
        aynı eşdeğerlik) → ADC + kanal seçimi.
        Dönüş: (v, i, fs_out, kazançlar)
        """
        fc = hw_cutoff_for(f_grid)
        v = simulate_rc_filter(v, fs, fc)
        i = simulate_rc_filter(i, fs, fc)
        fs_out = config.SAMPLES_PER_CYCLE * f_grid
        fr = Fraction(fs_out / fs).limit_denominator(1000)
        v = signal.resample_poly(v, fr.numerator, fr.denominator)
        i = signal.resample_poly(i, fr.numerator, fr.denominator)
        n = config.SAMPLES_PER_CYCLE
        i_m, gains = self.measure_current(i, n)
        v_m = self.measure_voltage(v)
        return v_m, i_m, fs_out, gains
