"""
Öznitelik çıkarımı. Girdi: preprocess.process_record'un verdiği
temsilci periyot (v_cycle, i_cycle), her biri tam 256 örnek.

Bu dosya Hafta 2'de büyüyecek (V-I yörüngesi öznitelikleri vb.).
Şimdilik: harmonik spektrumu ve temel güç büyüklükleri.

Literatür:
  - Harmonik genlikleri ve THD: Srinivasan, Ng, Liew (2006, IEEE Trans.
    Power Delivery); Gao vd. (2015) bunları ayrı bir özellik kümesi olarak
    RF ile test eder.
  - P, Q, PF: Hart (1992, Proc. IEEE) cihazları gerçek-reaktif güç
    düzlemindeki konumlarıyla ayırır. Sinüs olmayan durumda güç tanımları
    için IEEE Std 1459.
"""

from __future__ import annotations

import numpy as np

from . import config


def harmonic_spectrum(x_cycle: np.ndarray, n_harm: int = config.N_HARMONICS) -> tuple[np.ndarray, np.ndarray]:
    """
    Tek periyotluk (256 örnek) sinyalin harmonik genlik ve fazları.

    Alıştırma 1'den farkı: Burada pencere TAM BİR periyot olduğu için
    FFT'nin k. kutusu doğrudan k. harmoniktir (k=1 temel). Sıfır geçiş
    senkronizasyonu sayesinde sızıntı yok, pencere fonksiyonu gerekmez.

    Dönüş: (genlik[1..n_harm], faz[1..n_harm]); genlik tepe değeridir.
    """
    n = len(x_cycle)
    X = np.fft.rfft(x_cycle)
    amp = np.abs(X) * 2 / n
    phase = np.angle(X)
    return amp[1:n_harm + 1], phase[1:n_harm + 1]


def thd(h_amp: np.ndarray) -> float:
    """THD = sqrt(A2^2 + A3^2 + ...) / A1"""
    return float(np.sqrt(np.sum(h_amp[1:] ** 2)) / h_amp[0])


def power_quantities(v_cycle: np.ndarray, i_cycle: np.ndarray) -> dict:
    """
    Tek periyot üzerinden güç büyüklükleri.

      P  = ortalama(v*i)             gerçek (aktif) güç
      S  = Vrms * Irms               görünür güç
      PF = P / S                     güç faktörü (bozulmayı da içerir)
      Q1 = V1*I1*sin(phi1)/2         temel bileşen reaktif gücü (IEEE 1459)
      crest = Ipeak / Irms           adaptörlerde yüksek, ısıtıcıda ~1.41
    """
    vrms = np.sqrt(np.mean(v_cycle ** 2))
    irms = np.sqrt(np.mean(i_cycle ** 2))
    p = np.mean(v_cycle * i_cycle)
    s = vrms * irms

    V = np.fft.rfft(v_cycle)
    I = np.fft.rfft(i_cycle)
    n = len(v_cycle)
    v1, i1 = np.abs(V[1]) * 2 / n, np.abs(I[1]) * 2 / n
    phi1 = np.angle(V[1]) - np.angle(I[1])     # gerilim akımın ne kadar önünde
    q1 = v1 * i1 * np.sin(phi1) / 2

    return {
        "vrms": vrms,
        "irms": irms,
        "p": p,
        "s": s,
        "q1": q1,
        "pf": p / s if s > 0 else 0.0,
        "crest": np.max(np.abs(i_cycle)) / irms if irms > 0 else 0.0,
    }


# Ölçekten bağımsız öznitelikler: gerilim seviyesinden (120 / 230 V) ve
# cihazın gücünden bağımsız, yalnızca dalga şeklini anlatırlar. 60 Hz → 50 Hz
# aktarımında bunların taşınması beklenir (teori.md Bölüm 10.2).
SCALE_FREE = (
    [f"h{h}_oran" for h in range(2, config.N_HARMONICS + 1)]
    + ["thd", "pf", "cos_phi1", "crest", "form"]
    + [f"h{h}_faz_{k}" for h in (3, 5, 7) for k in ("cos", "sin")]
)
# Mutlak öznitelikler: gerilim seviyesine ve ülkeye bağlı.
ABSOLUTE = ["irms", "p", "q1"]
# Açılış (geçici durum) öznitelikleri: kararlı akıma göre oran ve saniye
# cinsinden süre, yani ölçekten ve şebeke frekansından bağımsız.
TRANSIENT = ["acilis_tepe", "oturma_s", "kayma_25"]


def transient_features(I: np.ndarray, steady: slice, f_grid: float) -> dict:
    """
    Cihazın açılışını anlatan öznitelikler. Girdi: tüm periyotlar (I) ve
    kararlı blok. Periyot RMS'i kararlı RMS'e bölünerek normalize edilir.

      acilis_tepe : açılıştan sonraki ilk 10 periyottaki en büyük RMS / kararlı RMS
      oturma_s    : RMS'in kararlı değerin %5'i içine ilk girdiği an [s]
      kayma_25    : açılıştan 25 periyot sonra RMS / kararlı RMS − 1

    Açılış anı = RMS'in ilk kez kararlı değerin %10'unu aştığı periyot.

    Neden? Kettle ile saç kurutma makinesi kararlı durumda neredeyse aynı
    (ikisi de rezistif ısıtıcı; D-07). Açılışta ise farklılar: kettle anında
    oturuyor, saç kurutma birkaç periyotluk küçük bir tepe yapıyor.
    Literatür: WHITED (Kahl vd., 2016) özellikle açılış geçici durumlarına
    odaklanır; Gao vd. (2015) de açılış öznitelikleri kullanır.
    """
    rms = np.sqrt(np.mean(I ** 2, axis=1))
    ss = np.median(rms[steady])
    nan = {k: np.nan for k in TRANSIENT}
    if ss <= 0:
        return nan
    on = np.where(rms > 0.1 * ss)[0]
    if len(on) == 0:
        return nan
    seg = rms[on[0]:] / ss
    within = np.where(np.abs(seg - 1) < 0.05)[0]
    settle = within[0] if len(within) else len(seg)
    return {
        "acilis_tepe": float(seg[:10].max()),
        "oturma_s": float(settle / f_grid),
        "kayma_25": float(seg[min(len(seg) - 1, 25)] - 1),
    }


def feature_vector(v_cycle: np.ndarray, i_cycle: np.ndarray) -> dict:
    """
    Tek temsilci periyottan öznitelik sözlüğü.

    Harmonik fazı: h. harmoniğin fazı tek başına anlamsız, çünkü periyodun
    nereden başladığına bağlı. Temel bileşene göre göreli faz
    φ_h − h·φ_1 ise dalga şeklinin kendisini anlatır: örneğin 3. harmoniğin
    temel bileşenle aynı fazda mı ters fazda mı olduğu, dalganın tepesinin
    sivri mi basık mı olduğunu belirler (Alıştırma 1, "kendin dene" 1).
    Açı sürekliliği için cos ve sin olarak veriliyor.
    """
    amp, ph = harmonic_spectrum(i_cycle)
    pq = power_quantities(v_cycle, i_cycle)
    V1 = np.fft.rfft(v_cycle)[1]
    I1 = np.fft.rfft(i_cycle)[1]
    out = {f"h{h}_oran": amp[h - 1] / amp[0] for h in range(2, len(amp) + 1)}
    out["thd"] = thd(amp)
    out["pf"] = pq["pf"]
    out["cos_phi1"] = float(np.cos(np.angle(V1) - np.angle(I1)))
    out["crest"] = pq["crest"]
    out["form"] = pq["irms"] / np.mean(np.abs(i_cycle)) if pq["irms"] > 0 else 0.0
    for h in (3, 5, 7):
        rel = ph[h - 1] - h * ph[0]
        out[f"h{h}_faz_cos"] = float(np.cos(rel))
        out[f"h{h}_faz_sin"] = float(np.sin(rel))
    out.update({k: pq[k] for k in ABSOLUTE})
    return out


# ---------------------------------------------------------------------------
# Rezistif artık (D-10): akımın, gerilimin ölçeklenmiş kopyasından ne kadar saptığı
# ---------------------------------------------------------------------------
"""
Fikir: Saf bir dirençte akım her an gerilimle orantılıdır, i[n] = g·v[n]. Bir
periyodun 256 noktasına en küçük kareler ile tek bir g oturtulursa

    ĝ = Σ v·i / Σ v²            (i vektörünün v doğrultusuna izdüşümü)
    r = i − ĝ·v                 (artık: v'ye dik kalan kısım)
    ρ = ‖r‖ / ‖i‖               (akımın "dirençle açıklanamayan" payı)

Kettle'da ρ ≈ 0 beklenir. Saç kurutma makinesinde ısıtıcıya ek olarak küçük bir
fan motoru var (çoğu modelde köprü diyotla beslenen DC motor). Motorun doğrusal
olmayan akımı r'de kalmalı.

İnce nokta, faz: Gerilim ve akım kanalları arasında küçük bir zaman kayması varsa
(sensör, filtre ya da veri setinin kendi ölçüm zinciri) saf bir direnç bile artık
bırakır: δ derecelik kayma ρ ≈ sin δ demek (1° → %1.7), yani aradığımız motor izi
kadar. Bu yüzden ikinci bir model daha oturtuluyor:

    i ≈ a·v + b·v_q             v_q: v'nin 90° kaydırılmışı (Hilbert dönüşümü)

Bu model "direnç + doğrusal reaktif yük + faz kayması" olan her şeyi açıklar.
Geriye kalan ρ_lin yalnızca doğrusal olmayan kısmı, yani gerilimin şeklini takip
etmeyen akımı ölçer. Gerilimin kendi bozulması (şebeke harmonikleri) da otomatik
olarak dışarıda kalır: rezistif yük o bozulmayı aynen taşıdığı için a·v onu açıklar.
THD'ye göre avantajı bu: THD şebekeye bağlı (D-07), ρ_lin bağlı değil.
"""

RESIDUAL = ["artik_rho", "artik_rho_lin", "artik_h2", "artik_h3", "artik_h5",
            "artik_cift", "artik_yuksek"]


def quadrature(x: np.ndarray) -> np.ndarray:
    """Periyodik bir periyodun 90° kaydırılmış hâli (her harmoniğin fazı −90°)."""
    X = np.fft.rfft(x - x.mean())
    X[0] = 0
    return np.fft.irfft(-1j * X, n=len(x))


def resistive_residual(v_cycle: np.ndarray, i_cycle: np.ndarray,
                       n_harm: int = config.N_HARMONICS) -> dict:
    """
    Dönüş:
      artik_rho      saf direnç modelinden artık / ‖i‖
      artik_rho_lin  direnç + doğrusal reaktif (faz dahil) modelden artık / ‖i‖
      artik_faz      doğrusal modelin eşdeğer faz kayması [derece] (yalnızca tanı için,
                     öznitelik setine girmez: veri setinin ölçüm faz hatasını da içerir)
      artik_h2/h3/h5 doğrusal artığın 2., 3., 5. harmoniği / akımın temel genliği
      artik_cift     artığın çift harmonikleri (2, 4, …) toplamı / temel
      artik_yuksek   artığın 8.–15. harmonikleri toplamı / temel
    """
    v = v_cycle - v_cycle.mean()
    i = i_cycle - i_cycle.mean()
    ni = np.linalg.norm(i)
    if ni == 0 or np.linalg.norm(v) == 0:
        return {k: np.nan for k in RESIDUAL + ["artik_faz"]}

    g = (v @ i) / (v @ v)
    r1 = i - g * v
    A = np.column_stack([v, quadrature(v)])
    coef, *_ = np.linalg.lstsq(A, i, rcond=None)
    r2 = i - A @ coef

    amp_i, _ = harmonic_spectrum(i, n_harm)
    amp_r, _ = harmonic_spectrum(r2, n_harm)
    i1 = amp_i[0] if amp_i[0] > 0 else np.nan
    h = np.arange(1, n_harm + 1)
    return {
        "artik_rho": float(np.linalg.norm(r1) / ni),
        "artik_rho_lin": float(np.linalg.norm(r2) / ni),
        "artik_faz": float(np.degrees(np.arctan2(coef[1], coef[0]))),
        "artik_h2": float(amp_r[1] / i1),
        "artik_h3": float(amp_r[2] / i1),
        "artik_h5": float(amp_r[4] / i1),
        "artik_cift": float(np.sqrt(np.sum(amp_r[h % 2 == 0] ** 2)) / i1),
        "artik_yuksek": float(np.sqrt(np.sum(amp_r[h >= 8] ** 2)) / i1),
    }
