"""
Ön işleme: ham akım/gerilim kaydından tek bir "temsilci periyot" çıkarmak.

Boru hattı:
    ham v, i (herhangi bir fs, 50 veya 60 Hz)
      -> 1. donanım filtresinin benzetimi (RC anti-aliasing)
      -> 2. gerilimin yükselen sıfır geçişlerini bul (alt-örnek hassasiyetinde)
      -> 3. her periyodu tam 256 örneğe yeniden örnekle
      -> 4. kararlı durumdaki son N periyodu seç
      -> 5. bu periyotların ortalamasını al -> tek temsilci periyot (v, i)

Neden böyle?
  - Alıştırma 1'de gördük: şebeke 50 Hz'den kayınca sabit uzunluklu pencerede
    spektral sızıntı oluşuyor ve 5. harmonikte ~%5 hata çıkıyor.
    Periyotları gerilimin sıfır geçişinden kesip 256 örneğe getirince
    FFT'nin k. kutusu tam olarak k. harmonik olur, sızıntı ortadan kalkar.
  - Aynı adım 60 Hz'lik PLAID kayıtlarını ve 50 Hz'lik kendi verimizi
    aynı forma sokar: ikisinde de "bir periyot = 256 örnek".
  - V-I yörüngesi öznitelikleri tam olarak bir periyotluk, gerilime göre
    hizalanmış akım ve gerilim ister.

Literatür:
  - Periyotları gerilimin sıfır geçişine göre hizalayıp sabit örnek sayısına
    getirmek PLAID üzerindeki V-I çalışmalarında standart ön işleme adımıdır:
    Hassan, Javed, Arshad (2014, IEEE Trans. Smart Grid);
    De Baets vd. (2018, Energy and Buildings, V-I görüntüsü + CNN);
    Gao vd. (2015, IEEE GlobalSIP).
  - Kararlı durumdan birden fazla periyodun ortalamasını almak gürültüyü
    sqrt(N) oranında azaltır. Pencere uzunluğu olarak 10 periyot, harmonik
    ölçüm standardı IEC 61000-4-7'den alındı.
  - Donanım filtresinin veri setine uygulanması proje kararı: model,
    kendi donanımımızın göreceği bant genişliğiyle eğitilsin diye.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal
from scipy.interpolate import CubicSpline

from . import config


# ---------------------------------------------------------------------------
# 1. Donanım filtresinin benzetimi
# ---------------------------------------------------------------------------
def simulate_rc_filter(x: np.ndarray, fs: float, fc: float = config.AAF_CUTOFF_HZ) -> np.ndarray:
    """
    Birinci dereceden RC alçak geçiren filtrenin sayısal karşılığı.

    Analog H(s) = 1 / (1 + s/(2*pi*fc)) bilineer dönüşümle ayrıklaştırılır.
    Bilineer dönüşüm frekans eksenini büker; kesim frekansının doğru yerde
    kalması için fc önceden "prewarp" edilir (signal.bilinear_zpk fs ile).

    Not: Veri setinin fs'i (PLAID'de 30 kHz) bizim 12.8 kHz'den yüksek.
    Filtreyi yüksek fs'te uygulamak, analog filtrenin ADC'den ÖNCE
    çalışmasını doğru modeller.
    """
    wc = 2 * np.pi * fc
    # Analog sistemin sıfır-kutup-kazanç gösterimi: kutup s = -wc, kazanç wc
    z, p, k = signal.bilinear_zpk([], [-wc], wc, fs)
    sos = signal.zpk2sos(z, p, k)
    return signal.sosfilt(sos, x)


# ---------------------------------------------------------------------------
# 2. Sıfır geçişler
# ---------------------------------------------------------------------------
def rising_zero_crossings(v: np.ndarray, fs: float, f_nominal: float) -> np.ndarray:
    """
    Gerilimin negatiften pozitife geçtiği anları örnek indeksinden daha hassas
    (kesirli indeks olarak) döndürür.

    Adımlar:
      a) DC'yi çıkar.
      b) Gürültü yüzünden sıfır civarında birden fazla geçiş görmemek için
         geçişleri temel frekansa dar bantta süzülmüş gerilim üzerinde ara.
         filtfilt kullanıldığı için bu filtre faz kaydırmaz.
      c) İşaret değiştiren her (n, n+1) çifti için doğrusal interpolasyonla
         kesirli geçiş anını bul.
      d) Birbirine yarım periyottan yakın geçişleri at.

    Dikkat: Dar bantlı filtrenin kaydın başında ve sonunda geçici bozulması
    var (ilk testte son periyotlarda ~%0.5 harmonik hatası yaptı). Bu yüzden
    filtfilt'e uzun bir uzatma (padlen) veriyoruz ve kaydın ilk/son
    EDGE_CYCLES periyodundaki geçişleri atıyoruz.
    """
    EDGE_CYCLES = 3
    period = fs / f_nominal
    v = v - np.mean(v)
    b, a = signal.butter(2, [0.5 * f_nominal, 1.5 * f_nominal], btype="band", fs=fs)
    padlen = min(len(v) - 1, int(10 * period))
    vf = signal.filtfilt(b, a, v, padlen=padlen)

    idx = np.where((vf[:-1] < 0) & (vf[1:] >= 0))[0]
    edge = EDGE_CYCLES * period
    idx = idx[(idx > edge) & (idx < len(v) - 1 - edge)]
    frac = -vf[idx] / (vf[idx + 1] - vf[idx])        # 0..1 arası kesir
    zc = idx + frac

    min_gap = 0.5 * fs / f_nominal
    keep = [zc[0]] if len(zc) else []
    for z in zc[1:]:
        if z - keep[-1] > min_gap:
            keep.append(z)
    return np.asarray(keep)


# ---------------------------------------------------------------------------
# 3. Periyotları 256 örneğe getirme
# ---------------------------------------------------------------------------
def extract_cycles(v: np.ndarray, i: np.ndarray, zc: np.ndarray,
                   n: int = config.SAMPLES_PER_CYCLE) -> tuple[np.ndarray, np.ndarray]:
    """
    Ardışık iki sıfır geçişi arasını tam n örneğe yeniden örnekler.

    Dönüş: (V, I), her biri (periyot_sayısı, n) boyutunda.
    Her satırın ilk örneği gerilimin yükselen sıfır geçişine denk gelir.

    Neden kübik spline? Teoride doğrusal interpolasyon yüksek harmonikleri
    hafifçe bastırır, kübik spline bant sınırlı sinyalde daha doğrudur.
    Sentetik testte ise iki yöntem arasında ölçülebilir fark çıkmadı. İlk
    testteki %0.5'lik hatanın asıl sebebi filtfilt'in kenar etkisiydi
    (bkz. teori.md, deney günlüğü D-02 ve D-03). Spline'ı zararsız ve teorik
    olarak daha doğru olduğu için tuttuk.
    """
    k = np.arange(len(v))
    v_spline = CubicSpline(k, v)
    i_spline = CubicSpline(k, i)
    V, I = [], []
    for start, end in zip(zc[:-1], zc[1:]):
        t = start + (end - start) * np.arange(n) / n   # kesirli örnek indeksleri
        V.append(v_spline(t))
        I.append(i_spline(t))
    return np.asarray(V), np.asarray(I)


# ---------------------------------------------------------------------------
# 4. Kararlı durum
# ---------------------------------------------------------------------------
def cycle_rms(X: np.ndarray) -> np.ndarray:
    return np.sqrt(np.mean(X ** 2, axis=1))


def steady_state_slice(I: np.ndarray, n_cycles: int = config.N_STEADY_CYCLES,
                       tol: float = 0.03, min_level_frac: float = 0.0) -> slice:
    """
    Kaydın sonundan geriye doğru, akım RMS'inin son periyotlara göre
    %tol'den az değiştiği n_cycles uzunluğunda bir blok arar.

    PLAID kayıtları cihazın açılışını içerir: başta ani akım (inrush),
    sonda kararlı çalışma vardır. Bu yüzden aramaya sondan başlanır.
    Uygun blok bulunamazsa son n_cycles periyot döner.

    min_level_frac > 0 ise blok, kaydın SON n_cycles periyodundaki RMS'in (ortanca) bu oranından
    düşük olamaz. Canlı hat 0.5 kullanır (T-08): pencere cihaz açılmadan önceki periyotları da
    içerdiği için, iki kademeli açılan ve akımı oturmadan yükselen bir ısıtıcıda arama
    geriye, sıfıra yakın bekleme akımına kadar gidebiliyordu. T-10: ilk sürümde referans kaydın
    EN YÜKSEK RMS'iydi; motorlu cihazlarda en yüksek değer kalkış tepesi olduğu için (vantilatör
    3.3 A → 1.4 A) asıl çalışma akımı eleniyordu. Son periyotlar ise cihazın vardığı seviyeyi
    gösterir: iki kademeli ısıtıcıda ~6 A (bekleme akımı elenir), motorda ~1.4 A (elenmez).
    Veri seti tablosu (05) 0 ile (eski davranış) hesaplanır.
    """
    rms = cycle_rms(I)
    m = len(rms)
    floor = min_level_frac * float(np.median(rms[-n_cycles:])) if m else 0.0
    for end in range(m, n_cycles - 1, -1):
        block = rms[end - n_cycles:end]
        ref = np.median(block)
        if ref > 0 and ref >= floor and np.max(np.abs(block - ref)) / ref < tol:
            return slice(end - n_cycles, end)
    return slice(max(0, m - n_cycles), m)


# ---------------------------------------------------------------------------
# 5. Tüm boru hattı
# ---------------------------------------------------------------------------
@dataclass
class Processed:
    v_cycle: np.ndarray       # (256,) temsilci gerilim periyodu
    i_cycle: np.ndarray       # (256,) temsilci akım periyodu
    V: np.ndarray             # (m, 256) tüm periyotlar
    I: np.ndarray
    steady: slice             # kararlı durum bloğunun periyot indeksleri
    f_est: float              # sıfır geçişlerden kestirilen şebeke frekansı [Hz]
    zc: np.ndarray            # sıfır geçiş anları [örnek indeksi, kesirli]
    steady_ok: bool           # RMS'i %3 içinde sabit bir blok bulundu mu?


def hw_cutoff_for(f_grid: float) -> float:
    """
    Donanım filtresinin, f_grid'lik bir şebekeden gelen veriye uygulanacak
    eşdeğer kesim frekansı.

    Öznitelikler harmonik cinsinden (h. harmonik), filtre ise Hz cinsinden
    çalışır. 60 Hz'lik PLAID'de 15. harmonik 900 Hz'de, bizim 50 Hz'lik
    şebekede 750 Hz'de. Kesimi aynı oranla ölçeklersek (2.3 kHz × 60/50 =
    2.76 kHz) her harmonik, bizim donanımda göreceği zayıflamayı ve faz
    kaymasını birebir görür:
        |H(60·h; 2.76 kHz)| = |H(50·h; 2.3 kHz)|
    Bkz. teori.md, D-06.
    """
    return config.AAF_CUTOFF_HZ * f_grid / config.F_GRID


def process_record(v: np.ndarray, i: np.ndarray, fs: float, f_nominal: float,
                   apply_hw_filter: bool = True, min_level_frac: float = 0.0) -> Processed:
    if apply_hw_filter:
        fc = hw_cutoff_for(f_nominal)
        v = simulate_rc_filter(v, fs, fc)
        i = simulate_rc_filter(i, fs, fc)

    zc = rising_zero_crossings(v, fs, f_nominal)
    if len(zc) < config.N_STEADY_CYCLES + 1:
        raise ValueError(f"Yeterli periyot yok ({len(zc) - 1})")

    V, I = extract_cycles(v, i, zc)
    sl = steady_state_slice(I, min_level_frac=min_level_frac)
    f_est = fs / np.mean(np.diff(zc))
    block = cycle_rms(I[sl])
    ref = np.median(block)
    steady_ok = bool(ref > 0 and np.max(np.abs(block - ref)) / ref < 0.03)

    return Processed(
        v_cycle=V[sl].mean(axis=0),
        i_cycle=I[sl].mean(axis=0),
        V=V, I=I, steady=sl, f_est=f_est, zc=zc, steady_ok=steady_ok,
    )
