"""
Alıştırma 8: Değerlendirme tuzağı — model gerçekten öğrendi mi, ezberledi mi?
==============================================================================

teori.md: Bölüm 10.3 (neden ev/cihaz bazlı ayrım), D-07, D-09

Fikir:
  Sahte bir veri seti üretiyoruz: 3 cihaz tipi (sınıf), her tipten
  N_CIHAZ farklı cihaz (marka/model), her cihazdan N_KAYIT kayıt.
  Her kaydın 5 sayısal özniteliği var.

    kayıt = sınıf ortalaması + cihaza özgü sapma + ölçüm gürültüsü
                               └ ARA_STD ┘        └ IC_STD ┘

  ARA_STD: aynı tipteki farklı cihazlar birbirinden ne kadar farklı
           (örn. iki farklı marka saç kurutma makinesi)
  IC_STD : aynı cihazın kayıtları birbirinden ne kadar farklı
           (aynı saç kurutmayı 20 kez açıp kapatmak)

  Aynı Random Forest modelini iki şekilde test ediyoruz:
    rastgele    : kayıtlar karıştırılıp 5 parçaya bölünür. Aynı cihazın
                  kayıtları hem eğitimde hem testte olabilir.
    cihaz bazlı : bir cihazın TÜM kayıtları testte, diğer cihazlar eğitimde
                  (leave-one-device-out). Model test cihazını hiç görmemiş.

  Gerçek kullanımda kullanıcının evindeki cihaz modelin hiç görmediği bir
  cihaz olacak. Hangi test bunu ölçüyor?

Çalıştırma:
  python exercises/ex08_degerlendirme_tuzagi.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. Varsayılan ayarlarda iki testin doğruluğunu tahmin et. Hangisi
      yüksek çıkar? Neden?
  S2. IC_STD = 0.02 yap (aynı cihazın kayıtları neredeyse aynı, COOLL gibi).
      Rastgele bölme ne olur? Cihaz bazlı bölme değişir mi?
  S3. N_CIHAZ = 20 yap (her tipten çok farklı cihaz). Cihaz bazlı doğruluk
      nasıl değişir? Bu sana veri toplama stratejisi hakkında ne söylüyor:
      aynı cihazdan çok kayıt mı, çok farklı cihazdan az kayıt mı?
  S4. ARA_STD = 0.2 yap. İki test birbirine yaklaşır mı? Neden?
  S5. COOLL'da sonuç: rastgele %99.9, cihaz bazlı %59. Bu alıştırmadaki
      hangi ayar COOLL'a benziyor? (IC_STD mi küçük, ARA_STD mi büyük?)
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import LeaveOneGroupOut, StratifiedKFold

# ---------------------------------------------------------------------------
# PARAMETRELER
# ---------------------------------------------------------------------------
N_SINIF = 3
N_CIHAZ = 4          # her sınıftan kaç farklı cihaz
N_KAYIT = 20         # her cihazdan kaç kayıt
N_OZ = 5             # öznitelik sayısı
SINIF_ARALIGI = 1.0  # sınıf ortalamaları arasındaki tipik uzaklık
ARA_STD = 0.8        # aynı sınıftaki cihazlar arası yayılım
IC_STD = 0.15        # aynı cihazın kayıtları arası yayılım
SEED = 0

N_TEKRAR = 10        # deney kaç farklı rastgele veri setiyle tekrarlansın


# ---------------------------------------------------------------------------
# 1. Veri
# ---------------------------------------------------------------------------
def make_data(rng):
    class_means = rng.normal(0, SINIF_ARALIGI, size=(N_SINIF, N_OZ))
    X, y, g = [], [], []
    for c in range(N_SINIF):
        for d in range(N_CIHAZ):
            center = class_means[c] + rng.normal(0, ARA_STD, N_OZ)
            for _ in range(N_KAYIT):
                X.append(center + rng.normal(0, IC_STD, N_OZ))
                y.append(c)
                g.append(f"{c}_{d}")
    return np.array(X), np.array(y), np.array(g)


# ---------------------------------------------------------------------------
# 2. İki test
# ---------------------------------------------------------------------------
def evaluate(X, y, splitter, groups=None):
    pred = np.empty_like(y)
    for tr, te in splitter.split(X, y, groups):
        m = RandomForestClassifier(n_estimators=100, random_state=SEED, n_jobs=-1)
        pred[te] = m.fit(X[tr], y[tr]).predict(X[te])
    return accuracy_score(y, pred)


# Tek bir veri seti şansa bağlı iyi ya da kötü çıkabilir (cihaz sayısı az).
# Bu yüzden deney N_TEKRAR farklı veri setiyle tekrarlanıp ortalaması alınıyor.
rng = np.random.default_rng(SEED)
rand, dev = [], []
for _ in range(N_TEKRAR):
    X, y, g = make_data(rng)
    rand.append(evaluate(X, y, StratifiedKFold(5, shuffle=True, random_state=SEED)))
    dev.append(evaluate(X, y, LeaveOneGroupOut(), g))
rand, dev = np.array(rand), np.array(dev)

print(f"{N_SINIF} sınıf × {N_CIHAZ} cihaz × {N_KAYIT} kayıt = {len(y)} kayıt, {N_TEKRAR} tekrar")
print(f"cihazlar arası yayılım ARA_STD = {ARA_STD}, cihaz içi yayılım IC_STD = {IC_STD}\n")
print(f"  rastgele bölme    doğruluk: {rand.mean():.3f} ± {rand.std():.3f}")
print(f"  cihaz bazlı bölme doğruluk: {dev.mean():.3f} ± {dev.std():.3f}  "
      f"(en kötü {dev.min():.2f}, en iyi {dev.max():.2f})")
print(f"  fark                      : {rand.mean() - dev.mean():+.3f}")
print(f"\n(şans seviyesi: {1 / N_SINIF:.3f})")
