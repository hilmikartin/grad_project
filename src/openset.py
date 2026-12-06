"""
openset.py · "Tanımadım" diyebilen karar katmanı (D-11) ve hiyerarşik çıktı (D-10 kararı)

Sorun: Sınıflandırıcı çoktan seçmeli sınavdaki öğrenci gibi; şıklarda doğru cevap
yoksa bile bir şık işaretliyor. Listede olmayan bir cihaz (telefon şarjı, ütü, matkap)
takılınca yanlış bir isim söylüyor. Burada iki "kapı bekçisi" var:

1. Olasılık eşiği: RF'in en yüksek sınıf olasılığı τ'nun altındaysa "tanımadım".
   En basiti. Zayıf yanı: ağaçlar hiç görmedikleri bölgelerde de emin olabiliyor.
2. Mesafe eşiği (GaussianGate): Her sınıf, standartlaştırılmış öznitelik uzayında bir
   Gauss bulutu olarak modelleniyor (ortalama + kovaryans). Yeni bir kaydın her sınıfa
   Mahalanobis uzaklığı hesaplanıyor; en yakın sınıf bile uzaksa "tanımadım".
   Tahmin yine RF'ten geliyor, mesafe yalnızca kapıda duruyor.

Mahalanobis uzaklığı (karesi):  d² = (x − μ)ᵀ Σ⁻¹ (x − μ)
  Öklid uzaklığının "bulutun şekline göre ayarlanmış" hâli: bulutun uzun olduğu
  doğrultuda uzaklık ucuz, kısa olduğu doğrultuda pahalı. Kovaryans az veriyle
  kestirildiği için Ledoit-Wolf büzülmesi kullanılıyor (Σ'yı köşegene doğru çeker,
  tersini kararlı yapar).

Hiyerarşik çıktı: Kettle ile saç kurutma güvenilir ayrılamıyor (D-10, ikili F1 0.84).
Model bu ikisinden birini söylüyor ama emin değilse "rezistif ısıtıcı (muhtemelen X, %p)"
deniyor: grup doğru, alt tahmin güven skoruyla.
"""

from __future__ import annotations

import numpy as np
from sklearn.covariance import LedoitWolf
from sklearn.preprocessing import StandardScaler

HEATERS = ("rezistif", "sac_kurutma")
UNKNOWN = "tanımadım"


class GaussianGate:
    """Sınıf başına Gauss modeli; score() en yakın sınıfa Mahalanobis uzaklığının karesi."""

    def __init__(self, log_cols: list[int] | None = None):
        # log_cols: çok çarpık, pozitif özniteliklerin indeksleri (log1p ile sıkıştırılır).
        # Örn. acilis_tepe 1 ile 270 arasında; ham hâliyle bulutu tek bir uç değer bozar.
        self.log_cols = log_cols or []

    def _tf(self, X):
        X = np.array(X, dtype=float, copy=True)
        if self.log_cols:
            X[:, self.log_cols] = np.log1p(np.clip(X[:, self.log_cols], 0, None))
        return X

    def fit(self, X, y):
        Z = self._tf(X)
        self.scaler = StandardScaler().fit(Z)
        Z = self.scaler.transform(Z)
        self.classes_ = np.unique(y)
        self.mu_, self.prec_ = [], []
        for c in self.classes_:
            lw = LedoitWolf().fit(Z[y == c])
            self.mu_.append(lw.location_)
            self.prec_.append(lw.precision_)
        return self

    def distances(self, X) -> np.ndarray:
        """(n, sınıf sayısı) Mahalanobis² matrisi."""
        Z = self.scaler.transform(self._tf(X))
        out = np.empty((len(Z), len(self.classes_)))
        for k, (mu, P) in enumerate(zip(self.mu_, self.prec_)):
            D = Z - mu
            out[:, k] = np.einsum("ij,jk,ik->i", D, P, D)
        return out

    def score(self, X) -> np.ndarray:
        return self.distances(X).min(axis=1)


def decide(proba: np.ndarray, classes: list[str], d2: np.ndarray | None = None,
           d2_max: float | None = None, p_min: float = 0.0, heater_p: float = 0.0) -> list[str]:
    """
    Son karar (demo ekranı için). Sıra önemli:
      1. Mesafe kapısı: d2 > d2_max  → "tanımadım"
      2. Olasılık kapısı: p_top < p_min → "tanımadım"
      3. Tahmin kettle ya da saç kurutmaysa ve p_top < heater_p
         → "rezistif ısıtıcı (muhtemelen <sınıf>, %p)"
      4. Aksi hâlde sınıf adı.
    """
    out = []
    top = proba.argmax(axis=1)
    for n, k in enumerate(top):
        p = proba[n, k]
        c = classes[k]
        if d2 is not None and d2_max is not None and d2[n] > d2_max:
            out.append(UNKNOWN)
        elif p < p_min:
            out.append(UNKNOWN)
        elif c in HEATERS and p < heater_p:
            out.append(f"rezistif ısıtıcı (muhtemelen {c}, %{100 * p:.0f})")
        else:
            out.append(c)
    return out


class OpenSetClassifier:
    """
    Demo için hazır paket: RF + Gauss kapısı + birleşik "yabancılık" skoru + eşikler.

    fit() içinde cihaz bazlı iç çapraz doğrulama yapılıyor. Modelin hiç görmediği bilinen
    cihazların skorlarından (1) iki skorun normalizasyonu ve (2) eşik belirleniyor: bilinen
    cihazlarda doğruluk en fazla `max_loss` kadar düşecek şekilde en sıkı eşik.
    **Bilinmeyen cihaz verisi eşik seçiminde kullanılmıyor**; sahada da elimizde olmayacak.
    Sonra modeller bütün veriyle yeniden eğitiliyor.

    Kullanım:
        clf = OpenSetClassifier(classes, log_idx).fit(X, y_names, groups)
        clf.predict(X_yeni)        → ["laptop", "tanımadım", "rezistif ısıtıcı (muhtemelen …)", …]
    """

    def __init__(self, classes, log_idx=None, max_loss=0.05, heater_p=0.67, seed=0, n_splits=5):
        self.classes = list(classes)
        self.log_idx = log_idx or []
        self.max_loss = max_loss
        self.heater_p = heater_p
        self.seed = seed
        self.n_splits = n_splits

    def _rf(self):
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                      random_state=self.seed, n_jobs=2)

    def _z(self, pmax, d2):
        m1, s1, m2, s2 = self.norm_
        return (-pmax - m1) / s1 + (np.log(d2) - m2) / s2

    def fit(self, X, y_names, groups):
        from sklearn.model_selection import StratifiedGroupKFold
        X = np.asarray(X, float)
        y = np.array([self.classes.index(c) for c in y_names])
        oof_p = np.zeros((len(y), len(self.classes)))
        oof_d = np.zeros(len(y))
        cv = StratifiedGroupKFold(self.n_splits, shuffle=True, random_state=self.seed)
        for tr, te in cv.split(X, y, groups):
            oof_p[te] = self._rf().fit(X[tr], y[tr]).predict_proba(X[te])
            oof_d[te] = GaussianGate(self.log_idx).fit(X[tr], y[tr]).score(X[te])
        k1, k2 = -oof_p.max(1), np.log(oof_d)
        self.norm_ = (k1.mean(), k1.std(), k2.mean(), k2.std())
        K = self._z(oof_p.max(1), oof_d)
        correct = oof_p.argmax(1) == y
        target = correct.mean() - self.max_loss
        for t in np.sort(K):                         # en sıkı (en küçük) uygun eşik
            if np.mean(correct & (K <= t)) >= target:
                self.threshold_ = float(t)
                break
        self.oof_accuracy_ = float(correct.mean())
        self.rf_ = self._rf().fit(X, y)
        self.gate_ = GaussianGate(self.log_idx).fit(X, y)
        return self

    def unknown_score(self, X):
        X = np.asarray(X, float)
        return self._z(self.rf_.predict_proba(X).max(1), self.gate_.score(X))

    def predict(self, X) -> list[str]:
        X = np.asarray(X, float)
        proba = self.rf_.predict_proba(X)
        z = self._z(proba.max(1), self.gate_.score(X))
        labels = decide(proba, self.classes, heater_p=self.heater_p)
        return [UNKNOWN if zi > self.threshold_ else lab for zi, lab in zip(z, labels)]
