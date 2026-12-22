"""
Olay tespiti: cihaz prize takıldı mı, çıkarıldı mı, kademesi değişti mi?

Canlı demoda akım sürekli akıyor. Sınıflandırıcıya "şimdi yeni bir cihaz var, şu
periyotlara bak" diyen bir parça gerekiyor. Bu modül o parça.

Fikir (teori.md D-12):
  1. Her periyot için tek bir sayı: x = log(I_rms + I0). Log, "%10 arttı" ile
     "%10 azaldı"yı her akım seviyesinde aynı büyüklükte gösterir; I0 ölçüm
     tabanı, cihaz yokken log'un -∞'a gitmesini engeller.
  2. CUSUM (Page, 1954): küçük farkları biriktirir.
        g⁺ ← max(0, g⁺ + (x − μ) − ν)        yukarı değişim
        g⁻ ← max(0, g⁻ − (x − μ) − ν)        aşağı değişim
     ν ("tolerans"): bundan küçük sapmalar gürültü sayılır ve birikmez.
     h (eşik): birikim h'yi aşınca alarm. Değişimin başladığı an, g'nin en son
     sıfır olduğu periyot (Page'in değişim noktası kestirimi).
  3. Alarmdan sonra sinyalin oturmasını bekle (son K periyodun yayılımı < ν/2,
     en fazla `max_settle` periyot). Oturunca yeni taban μ = o K periyodun ortalaması.
  4. Olayın türü eski ve yeni tabana bakarak: "acma", "kapama", "degisim".
     Taban farkı ν'den küçükse olay bir "sıçrama" sayılıp atılır (örn. tek
     periyotluk bir parazit ya da kendi kendine sönen bir tepe).

Bu yapı aynı zamanda canlı hattın bölütleyicisi: olay anından oturma anına kadar
olan periyotlar açılış (geçici durum), oturmadan sonraki periyotlar kararlı durum.
Mevcut ön işleme ilk 3 periyodu atıyordu (D-03, D-08 kısıtı); burada açılışın
başı kaybolmuyor.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

I0 = 0.01   # A; log(I_rms + I0). Ölçüm tabanının kaba değeri (kalibrasyonla güncellenecek)


def cycle_rms_blocks(i: np.ndarray, fs: float, f_grid: float) -> np.ndarray:
    """
    Akımı nominal periyot uzunluğunda bloklara bölüp her bloğun RMS'i.
    Olay tespiti için sıfır geçişine hizalamaya gerek yok: blok RMS'i, şebeke
    50 Hz'den biraz kaysa bile ±%0.1 içinde aynı. MCU'da da en ucuz hesap bu.
    """
    n = int(round(fs / f_grid))
    m = len(i) // n
    return np.sqrt(np.mean(i[: m * n].reshape(m, n) ** 2, axis=1))


def to_log(rms: np.ndarray, i0: float = I0) -> np.ndarray:
    return np.log(rms + i0)


@dataclass
class Event:
    alarm: int          # alarmın verildiği periyot (bu ana kadar olan veriyle)
    onset: int          # kestirilen değişim anı (periyot)
    settled: int        # sinyalin oturduğu periyot (-1: oturmadı)
    kind: str           # "acma", "kapama", "degisim"
    before: float       # eski taban (log)
    after: float        # yeni taban (log)

    @property
    def delay(self) -> int:
        return self.alarm - self.onset


@dataclass
class CusumDetector:
    """
    Periyot periyot beslenen (çevrimiçi) iki yönlü CUSUM dedektörü.

    nu: tolerans, log biriminde. 0.1 ≈ %10'luk değişim "gürültü" sayılmaz.
    h: alarm eşiği, log biriminde. Büyük h → daha az yanlış alarm, daha geç tespit.
    k_settle: oturma için bakılan periyot sayısı.
    max_settle: en fazla bu kadar periyot oturma beklenir (50 Hz'de 150 = 3 s).
    alpha: değişim yokken tabanın yavaş takibi (ısınan rezistans gibi kaymalar için).
    merge: bir açma ya da değişimin başlangıcından sonraki bu kadar periyot içinde gelen yeni
        bir yükselme ya da değişim, ayrı bir olay değil aynı olayın devamı sayılır: motorun
        yavaş hızlanması, rezistansın ısınması, iki kademeli açılış (önce fan, sonra ısıtıcı;
        mikrodalgada önce lamba, sonra magnetron). Kapama hiçbir zaman birleştirilmez:
        cihaz çıkarıldıysa bunu hemen bilmek istiyoruz. 150 periyot = 3 s.
    off_level: bu tabanın altı "cihaz yok" sayılır (log(0.02 + I0) ≈ -3.5).
    """
    nu: float = 0.1
    h: float = 0.5
    k_settle: int = 5
    max_settle: int = 150
    alpha: float = 0.02
    off_level: float = float(np.log(0.02 + I0))
    n_init: int = 5
    merge: int = 150

    events: list[Event] = field(default_factory=list)

    def __post_init__(self):
        self.reset()

    def reset(self):
        self.k = -1
        self.mu = None
        self.gp = self.gm = 0.0
        self.last_zero_p = self.last_zero_m = 0
        self.buf: list[float] = []
        self.pending: Event | None = None
        self.events = []

    # --- yardımcı -----------------------------------------------------------
    def _classify(self, before, after):
        """
        acma: kapalıdan açığa ya da akım 5 kattan fazla arttı.
        kapama: açıktan kapalıya ya da akım 5 kattan fazla azaldı (bazı aletler
        kapandıktan sonra bir süre ~0.1 A çekmeye devam ediyor, COOLL'da görüldü).
        degisim: geri kalan her şey (kademe değişimi, laptopun yük değişimi).
        """
        big = np.log(5.0)
        if after > self.off_level and (before <= self.off_level or after - before > big):
            return "acma"
        if before > self.off_level and (after <= self.off_level or before - after > big):
            return "kapama"
        return "degisim"

    # --- ana döngü ----------------------------------------------------------
    def update(self, x: float) -> Event | None:
        """Bir periyodun log RMS'ini ver; oturmuş (kesinleşmiş) bir olay varsa onu döndür."""
        self.k += 1
        k = self.k
        self.buf.append(x)
        if len(self.buf) > self.k_settle:
            self.buf.pop(0)

        # 1) Başlangıç: ilk n_init periyottan taban
        if self.mu is None:
            if len(self.buf) >= min(self.n_init, self.k_settle):
                self.mu = float(np.mean(self.buf))
                self.last_zero_p = self.last_zero_m = k
            return None

        # 2) Bir alarmdan sonra oturmayı bekliyoruz
        if self.pending is not None:
            ev = self.pending
            waited = k - ev.alarm
            spread = max(self.buf) - min(self.buf) if len(self.buf) == self.k_settle else np.inf
            if spread < self.nu / 2 or waited >= self.max_settle:
                after = float(np.mean(self.buf))
                ev.after = after
                ev.settled = k if spread < self.nu / 2 else -1
                self.pending = None
                self.mu = after
                self.gp = self.gm = 0.0
                self.last_zero_p = self.last_zero_m = k
                last = self.events[-1] if self.events else None
                if last is not None and ev.onset - last.onset <= self.merge \
                        and last.kind != "kapama" and self._classify(ev.before, after) != "kapama":
                    # önceki olayın oturması sürüyormuş: onu güncelle, yeni olay sayma
                    last.after, last.settled = after, ev.settled
                    last.kind = self._classify(last.before, after)
                    return None
                if abs(after - ev.before) < self.nu:     # geri döndü: sıçrama, olay değil
                    return None
                ev.kind = self._classify(ev.before, after)
                self.events.append(ev)
                return ev
            return None

        # 3) CUSUM
        d = x - self.mu
        self.gp = max(0.0, self.gp + d - self.nu)
        self.gm = max(0.0, self.gm - d - self.nu)
        if self.gp == 0.0:
            self.last_zero_p = k
        if self.gm == 0.0:
            self.last_zero_m = k
        if self.gp > self.h or self.gm > self.h:
            onset = (self.last_zero_p if self.gp > self.h else self.last_zero_m) + 1
            self.pending = Event(alarm=k, onset=onset, settled=-1, kind="?",
                                 before=self.mu, after=np.nan)
            return None
        if self.gp == 0.0 and self.gm == 0.0:          # değişim kanıtı yok: tabanı yavaşça takip et
            self.mu += self.alpha * d
        return None

    def run(self, xs: np.ndarray) -> list[Event]:
        self.reset()
        for x in xs:
            self.update(float(x))
        return list(self.events)


@dataclass
class ThresholdDetector(CusumDetector):
    """
    Karşılaştırma için en basit dedektör (Shewhart): tek bir periyot tabandan
    h'den fazla saparsa alarm. Biriktirme yok; oturma ve sınıflandırma CUSUM'la aynı.

    fast_off (T-12, canlı hatta açık): çıkarma için "oturdu" ölçütü gevşer. Priz boşken yalnız gürültü
    kalır; küçük bir sayının logaritması çok oynadığı için %5'lik oturma ölçütü sağlanmayabilir ve karar
    max_settle'a (3 s) kalırdı. Bunun yerine son k_settle periyodun hepsi "kapama" seviyesindeyse ve
    aralarındaki fark h/2'den küçükse karar hemen verilir. Varsayılan kapalı: D-12 sonuçları değişmesin.
    """
    fast_off: bool = False

    def update(self, x: float) -> Event | None:
        if self.mu is not None and self.pending is None:
            # CUSUM yerine tek periyot kuralı: g'yi |x − μ| ile değiştir
            self.k += 1
            k = self.k
            self.buf.append(x)
            if len(self.buf) > self.k_settle:
                self.buf.pop(0)
            d = x - self.mu
            if abs(d) > self.h:
                self.pending = Event(alarm=k, onset=k, settled=-1, kind="?", before=self.mu, after=np.nan)
            else:
                self.mu += self.alpha * d
            return None
        waiting = self.pending
        ev = super().update(x)
        if self.fast_off and ev is None and waiting is not None and self.pending is waiting \
                and len(self.buf) == self.k_settle and self.k - waiting.alarm >= self.k_settle - 1 \
                and max(self.buf) - min(self.buf) < self.h / 2 \
                and all(self._classify(waiting.before, b) == "kapama" for b in self.buf):
            waiting.after = self.mu = float(np.mean(self.buf))
            waiting.settled, waiting.kind = self.k, "kapama"
            self.pending = None
            self.gp = self.gm = 0.0
            self.last_zero_p = self.last_zero_m = self.k
            self.events.append(waiting)
            return waiting
        return ev


def oracle_events(rms: np.ndarray) -> list[tuple[int, str]]:
    """
    Kaydın tamamını görerek (geriye dönük) gerçek açma/kapama anları: değerlendirme
    için "doğru cevap".
      kapalı seviye = ilk 5 periyodun medyanı; açık seviye = en yüksek %50'nin medyanı.
      Kayıt kapalı başlamıyorsa (açık seviye < 3 × kapalı) olay yok.
      Eşik = kapalı seviyenin 2 katı (+5 mA): cihaz yokken akımın gerçekten "kapalı"dan
      ayrıldığı ilk an. İki kademeli açılışta (mikrodalgada önce lamba) ilk kademe sayılır.
      Açma: eşiği geçen ve sonraki 5 periyodun en az 3'ünde eşiğin üstünde kalan ilk periyot
      (laptop adaptörünün 1–2 periyotluk kondansatör dolma darbesi açma sayılmaz).
      Kapama: açık seviyenin %20'sinin üstündeki son periyottan bir sonraki periyot
      (aynı kalıcılık kuralıyla).
    Açık veri setlerindeki kayıtlar kapalı başlıyor (PLAID, WHITED, COOLL); COOLL
    ayrıca kapalı bitiyor.
    """
    off = np.median(rms[:5])
    on = np.median(np.sort(rms)[len(rms) // 2:])
    if on < max(3 * off, off + 0.01):
        return []
    th = 2 * off + 0.005
    above = rms > th
    n = len(rms)
    persist = np.array([above[k:k + 5].sum() >= 3 for k in range(n)])
    starts = np.where(above & persist)[0]
    if not len(starts):
        return []
    ev = [(int(starts[0]), "acma")]
    # Kapama için eşik açık seviyenin %20'si: bazı el aletleri kapandıktan sonra
    # bir süre ~%10 akım çekmeye devam ediyor (COOLL), bu "kapalı" sayılmalı.
    th_k = off + 0.2 * (on - off)
    above = rms > th_k
    tail_off = np.median(rms[-5:])
    if tail_off < th_k:
        persist_b = np.array([above[max(0, k - 4):k + 1].sum() >= 3 for k in range(n)])
        ends = np.where(above & persist_b)[0]
        if len(ends) and ends[-1] < n - 3:
            ev.append((int(ends[-1]) + 1, "kapama"))
    return ev
