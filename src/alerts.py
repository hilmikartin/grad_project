"""
Isıtıcı güvenliği ve uyarılar (T-08).

Isıtıcılar (kettle, saç kurutma, ütü, oda ısıtıcısı) saf direnç: dalga şekilleri neredeyse aynı,
bu yüzden adlarını dalga şeklinden güvenle ayıramıyoruz (D-10, D-16). Ama zaman içindeki
davranışları farklı ve tehlikeli olan da bu davranış:
  - kettle bir kez 2–5 dk çalışır, kendi kapanır;
  - ütü termostatla açılıp kapanır (~15–45 s açık, ~20–60 s kapalı), fişte kaldıkça sürer;
  - oda ısıtıcısı uzun açık kalır, termostatı dakikalar ölçeğinde açıp kapatır.

Bu modül canlı hattın mesajlarını izler:
  1. Oturum: ısıtıcı kapandıktan sonra gap_s içinde benzer güçte yeniden açılırsa aynı cihazın
     termostat döngüsü sayılır (fişin çekilmesi ile termostatın kapatması elektriksel olarak aynı
     görünür; ayırt eden, aynı gücün kısa süre içinde geri gelmesi).
  2. Isıtıcı mı? Sınıflandırıcı "kettle / saç kurutma / rezistif ısıtıcı" dediyse (ve güç ≥ 250 W) YA DA fizik
     "direnç" diyorsa (PF ≥ 0.97, THD ≤ %10, P ≥ 500 W). İkinci yol sınıflandırıcı "tanımadım"
     dese de çalışır: veri setlerindeki hiç görülmemiş ütü, tost makinesi, ocak, su ısıtıcısı
     kayıtlarını da ısıtıcı diye işaretliyor; ampul, laptop, vantilatör, süpürgeyi işaretlemiyor.
  3. Kurallar (ismi bilmek gerekmez, ailenin "ısıtıcı" olması yeter):
       R1 kesintisiz: bir ısıtıcı cont_max_s'den uzun süre hiç kapanmadan çalışıyor
       R2 açık unutulmuş: termostatla en az min_cycles döngü ve oturum session_max_s'yi geçti
       R3 tanımadım: tanınmayan cihaz takıldı (bilgi)
  4. Davranış tahmini (oturum bitince ya da sürerken): "kettle'a / ütüye / oda ısıtıcısına benziyor".
     Eşikler tipik değerler; kendi uzun kayıtlarımızla (ütü, kettle, ısıtıcı) güncellenecek.

Mesajlar (zaman, tür, metin) olarak döner; tür "uyari" ya da "bilgi". live.LivePipeline bunları
kendi mesaj akışına katar.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import config
from .energy import class_of
from .openset import UNKNOWN

HEATERS = ("rezistif", "sac_kurutma")


def is_heater(label: str | None) -> bool:
    return bool(label) and class_of(label) in HEATERS


def looks_resistive(pf: float, thd: float, p_w: float, r: "Rules") -> bool:
    """Fizik: güç faktörü ~1, harmonik bozulma çok az, güç yüksek → ısıtıcı direnç (adı ne olursa olsun)."""
    return pf >= r.res_pf_min and thd <= r.res_thd_max and p_w >= r.res_p_min


@dataclass
class Rules:
    gap_s: float = 180.0            # termostat en fazla bu kadar kapalı kalırsa aynı cihazın döngüsü
    power_tol: float = 0.25         # yeniden açılışta güç bu oranda benzer olmalı
    cont_max_s: float = 600.0       # R1: kesintisiz bu kadar çalışan ısıtıcı (kettle 2–5 dk)
    session_max_s: float = 1800.0   # R2: termostatla bu kadar süredir açık
    min_cycles: int = 3             # termostat davranışı için en az döngü
    repeat_s: float = 600.0         # aynı uyarıyı en erken bu kadar sonra tekrarla
    # davranış tahmini (tipik değerler; kendi kayıtlarla güncellenecek)
    iron_on_max_s: float = 90.0     # ütüde tek açık kalma çoğunlukla bundan kısa
    kettle_on_max_s: float = 360.0  # kettle tek seferde en fazla ~6 dk
    # sınıflandırıcıdan bağımsız "direnç" kuralı (güvenlik katmanı sınıflandırıcıya bel bağlamasın)
    res_pf_min: float = 0.97
    res_thd_max: float = 0.10
    res_p_min: float = 500.0
    # sınıflandırıcı "ısıtıcı" dese bile bu gücün altındaki cihaz ısıtıcı sayılmaz (T-09: WHITED'daki 157 W'lık
    # Honeywell CL25AE hava soğutucusuna sınıflandırıcı "rezistif ısıtıcı" diyordu; uzun çalışınca yanlış uyarı olurdu)
    heater_p_min: float = 250.0

    def scaled(self, k: float) -> "Rules":
        """Demo için uyarı sürelerini (ve onlarla eşleşen kettle süresini) kısaltır; termostat döngüsüne
        ait süreler (gap_s, iron_on_max_s) fiziksel, değişmez."""
        from dataclasses import replace
        return replace(self, cont_max_s=self.cont_max_s * k, session_max_s=self.session_max_s * k,
                       repeat_s=self.repeat_s * k, kettle_on_max_s=self.kettle_on_max_s * k)


@dataclass
class Episode:
    start: float
    p_ref: float
    on_since: float | None
    cycles: int = 1
    on_total: float = 0.0
    on_periods: list = field(default_factory=list)
    last_off: float | None = None
    energy_wh: float = 0.0
    labels: list = field(default_factory=list)
    end: float | None = None

    def elapsed(self, t):
        return (self.end if self.end is not None else t) - self.start

    def mean_on(self, t):
        per = self.on_periods + ([t - self.on_since] if self.on_since is not None else [])
        return sum(per) / len(per) if per else 0.0


def behavior(ep: Episode, t: float, r: Rules) -> str:
    """Oturumun davranışından tür tahmini (yalnızca ısıtıcı ailesi içinde)."""
    m = ep.mean_on(t)
    if ep.cycles >= r.min_cycles and m <= r.iron_on_max_s:
        return "ütüye benziyor (kısa termostat döngüleri)"
    if ep.cycles >= 2 and m > r.iron_on_max_s:
        return "oda ısıtıcısına benziyor (uzun termostat döngüleri)"
    if ep.cycles == 1 and ep.on_since is None and ep.on_total <= r.kettle_on_max_s:
        if ep.labels and ep.labels[-1] == "sac_kurutma":      # adı kesin verildi: kettle tahmini onunla çelişmesin
            return "tek seferlik kısa çalışma"
        return "kettle'a benziyor (tek seferlik kısa çalışma)"
    if ep.cycles == 1 and ep.on_since is not None and t - ep.on_since > r.kettle_on_max_s:
        return "uzun süre kesintisiz çalışıyor (kettle olamaz; ısıtıcı?)"
    if ep.cycles == 1 and ep.on_since is None and ep.on_total > r.kettle_on_max_s:
        return "uzun süre kesintisiz çalıştı (kettle değil; ısıtıcı ya da saç kurutma?)"
    return "henüz belirsiz"


def _mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60} dk {s % 60:02d} s" if s >= 60 else f"{s} s"


@dataclass
class HeaterWatch:
    rules: Rules = field(default_factory=Rules)

    def __post_init__(self):
        self.ep: Episode | None = None
        self.episodes: list[Episode] = []
        self._last_alert: dict[str, float] = {}

    # --- canlı hattın mesajları ---
    def on_message(self, m) -> list[tuple[float, str, str]]:
        out = []
        t_on = m.onset / config.F_GRID if getattr(m, "onset", -1) >= 0 else m.t
        if m.kind in ("takildi", "degisti"):
            if m.label == UNKNOWN:
                out.append((m.t, "bilgi", "Tanınmayan bir cihaz takıldı (tanımadım)."))
            heater = ((is_heater(m.label) and m.p_w >= self.rules.heater_p_min)
                      or looks_resistive(getattr(m, "pf", 0.0), getattr(m, "thd", 1.0), m.p_w, self.rules))
            if heater:
                ep = self.ep
                same = (ep is not None and ep.on_since is None and ep.last_off is not None
                        and t_on - ep.last_off <= self.rules.gap_s
                        and abs(m.p_w - ep.p_ref) <= self.rules.power_tol * max(ep.p_ref, 1.0))
                if same:
                    ep.cycles += 1
                    ep.on_since = t_on
                    ep.labels.append(m.label)
                    if ep.cycles == 2:                  # ekranı doldurmamak için yalnızca ilk iki kez
                        out.append((m.t, "bilgi", f"↻ Aynı ısıtıcı {_mmss(t_on - ep.last_off)} sonra yeniden "
                                                  "açıldı (termostat?)"))
                    elif ep.cycles == self.rules.min_cycles:
                        out.append((m.t, "bilgi", f"↻ {ep.cycles}. döngü: termostatlı ısıtıcı davranışı, "
                                                  f"{behavior(ep, m.t, self.rules).split(' (')[0]}"))
                elif ep is None or ep.on_since is None:
                    out += self._close(m.t)
                    self.ep = Episode(start=t_on, p_ref=m.p_w, on_since=t_on, labels=[m.label])
            else:
                out += self._close(m.t)
        elif m.kind == "cikarildi" and self.ep is not None and self.ep.on_since is not None:
            ep = self.ep
            ep.on_periods.append(t_on - ep.on_since)
            ep.on_total += t_on - ep.on_since
            ep.on_since, ep.last_off = None, t_on
            if m.energy_wh == m.energy_wh:          # NaN değilse
                ep.energy_wh += m.energy_wh
        return out

    # --- zaman geçtikçe (saniyede bir) ---
    def tick(self, t: float) -> list[tuple[float, str, str]]:
        ep, r, out = self.ep, self.rules, []
        if ep is None:
            return out
        if ep.on_since is None and ep.last_off is not None and t - ep.last_off > r.gap_s:
            return self._close(t)
        if ep.on_since is not None and t - ep.on_since > r.cont_max_s and self._due("R1", t):
            out.append((t, "uyari", f"⚠ Bir ısıtıcı {_mmss(t - ep.on_since)} süredir hiç kapanmadan çalışıyor. "
                                    "Kettle bu kadar uzun çalışmaz; açık unutulmuş bir ısıtıcı olabilir."))
        if ep.cycles >= r.min_cycles and ep.elapsed(t) > r.session_max_s and self._due("R2", t):
            out.append((t, "uyari", f"⚠ Bir ısıtıcı {_mmss(ep.elapsed(t))} süredir termostatla açılıp kapanıyor "
                                    f"({ep.cycles} döngü, {behavior(ep, t, r).split(' (')[0]}). Ütü ya da ısıtıcı açık mı unutuldu?"))
        return out

    def _due(self, key, t):
        last = self._last_alert.get(key)
        if last is None or t - last >= self.rules.repeat_s:
            self._last_alert[key] = t
            return True
        return False

    def _close(self, t) -> list[tuple[float, str, str]]:
        ep, self.ep = self.ep, None
        self._last_alert.clear()
        if ep is None:
            return []
        if ep.on_since is not None:                  # açıkken başka cihaz takıldı (olmamalı)
            ep.on_periods.append(t - ep.on_since)
            ep.on_total += t - ep.on_since
            ep.on_since, ep.last_off = None, t
        ep.end = ep.last_off if ep.last_off is not None else t
        self.episodes.append(ep)
        return [(t, "bilgi", f"Isıtıcı oturumu bitti: {ep.cycles} döngü, {_mmss(ep.elapsed(t))} boyunca, "
                             f"toplam {_mmss(ep.on_total)} açık, {ep.energy_wh / 1000:.3f} kWh · "
                             f"{behavior(ep, ep.end, self.rules)}")]

    def finish(self, t) -> list[tuple[float, str, str]]:
        """Akış bittiğinde açık oturumu kapat (özet için)."""
        return self._close(t) if self.ep is not None else []

    def current(self, t) -> dict | None:
        """Paneldeki durum kutusu için: süren oturumun özeti."""
        ep = self.ep
        if ep is None:
            return None
        return {"baslangic_s": ep.start, "sure_s": ep.elapsed(t), "dongu": ep.cycles,
                "acik_s": ep.on_total + (t - ep.on_since if ep.on_since is not None else 0.0),
                "su_an": "açık" if ep.on_since is not None else "kapalı (termostat?)",
                "davranis": behavior(ep, t, self.rules)}


# ---------------------------------------------------------------------------
def self_test() -> bool:
    """Sahte mesajlarla kuralların sınanması (model ve veri gerekmez, < 1 s)."""
    from types import SimpleNamespace as M

    def run(events, t_end):
        w, out = HeaterWatch(), []
        ev = sorted(events, key=lambda e: e[0])
        i = 0
        for t in range(int(t_end) + 1):
            while i < len(ev) and ev[i][0] <= t:
                t0, kind, label, p, pf, thd = ev[i]
                out += w.on_message(M(t=t0, kind=kind, label=label, onset=int(t0 * config.F_GRID), p_w=p,
                                      pf=pf, thd=thd, energy_wh=float("nan")))
                i += 1
            out += w.tick(float(t))
        out += w.finish(float(t_end))
        return [o for o in out if o[1] == "uyari"], out

    ok = True
    # 1. kettle 3 dk: uyarı yok, "kettle'a benziyor"
    u, out = run([(0, "takildi", "rezistif", 2000, 1, .02, ), (180, "cikarildi", "", 0, 0, 0)], 400)
    ok &= not u and "kettle'a benziyor" in out[-1][2]
    # 2. kesintisiz 11 dk: R1 ~600. saniyede
    u, _ = run([(0, "takildi", "sac_kurutma", 1500, 1, .03), (660, "cikarildi", "", 0, 0, 0)], 700)
    ok &= len(u) == 1 and 600 <= u[0][0] <= 602 and "hiç kapanmadan" in u[0][2]
    # 3. ütü: 30 s açık / 40 s kapalı, 40 dk → R2 ~1800. saniyede, "ütüye benziyor"
    ev = []
    for c in range(35):
        ev += [(c * 70, "takildi", "rezistif", 1800, 1, .02), (c * 70 + 30, "cikarildi", "", 0, 0, 0)]
    u, out = run(ev, 2500)
    r2 = [x for x in u if "termostatla" in x[2]]
    ok &= bool(r2) and 1800 <= r2[0][0] <= 1802 and "ütüye benziyor" in out[-1][2]
    # 4. sınıflandırıcı "tanımadım" ama fizik direnç diyor → yine ısıtıcı (R1)
    u, _ = run([(0, "takildi", UNKNOWN, 1200, 0.995, 0.03), (700, "cikarildi", "", 0, 0, 0)], 720)
    ok &= len(u) == 1
    # 5. sınıflandırıcı "ısıtıcı" ama 157 W (hava soğutucu, T-09) → ısıtıcı sayılmaz, uyarı yok
    u, _ = run([(0, "takildi", "rezistif ısıtıcı (muhtemelen sac_kurutma, %47)", 157, 0.9, 0.2),
                (700, "cikarildi", "", 0, 0, 0)], 720)
    ok &= not u
    # 6. laptop 20 dk: ısıtıcı değil → uyarı yok
    u, _ = run([(0, "takildi", "laptop", 60, 0.5, 1.4), (1200, "cikarildi", "", 0, 0, 0)], 1300)
    ok &= not u
    # 7. kesin "saç kurutma" denmişse kısa çalışma "kettle'a benziyor" diye yorumlanmaz
    u, out = run([(0, "takildi", "sac_kurutma", 1500, 1, .03), (8, "cikarildi", "", 0, 0, 0)], 300)
    ok &= not u and "kettle" not in out[-1][2] and "kısa çalışma" in out[-1][2]
    print(f"alerts self_test: {'GEÇTİ' if ok else 'KALDI'}")
    return bool(ok)


if __name__ == "__main__":
    raise SystemExit(0 if self_test() else 1)
