"""
Alıştırma 9: Kaç harmonik yeterli? (gerçek veriyle)
====================================================

teori.md: Bölüm 4; kavrama ve özümseme.md Bölüm 5 ("Neden 15. harmonik?")
veri   : results/03_oznitelikler.csv (03 deneyinin önbelleği; ham veri gerekmez)

Fikir:
  config.N_HARMONICS = 15 bir tasarım tercihi. Bu alıştırma onu kanıta
  çevirmeye çalışıyor: modele yalnızca ilk N harmoniğin oranlarını
  (h2_oran … hN_oran) verip N'yi 3'ten 15'e çıkarıyoruz ve başarının nasıl
  değiştiğine bakıyoruz.

  İki senaryo (03 deneyindeki gibi, aynı ev/cihaz hem eğitimde hem testte olmaz):
    PLAID içi  : GroupKFold(5), grup = ev
    WHITED içi : leave-one-device-out

  İki öznitelik kümesi:
    sadece_harmonik : h2_oran … hN_oran
    harmonik+temel  : yukarıdakiler + pf, cos_phi1, crest, form
                      (THD bilerek dışarıda: 15 harmoniğin hepsinden
                      hesaplandığı için "gizli" yüksek harmonik bilgisi taşır)

  Ölçüt: makro F1 (3 sınıfın F1'inin ortalaması; 1.0 kusursuz)

Çalıştırma:
  python exercises/ex09_harmonik_sayisi.py

---------------------------------------------------------------------------
ÖNCE TAHMİN ET, SONRA ÇALIŞTIR (cevaplar: exercises/CEVAPLAR.md)
---------------------------------------------------------------------------
  S1. N = 3'te (sadece 2. ve 3. harmonik) başarı ne kadar olur? Laptop'u
      diğerlerinden ayırmak için 3. harmonik yeter mi?
  S2. N büyüdükçe başarı sürekli artar mı, bir yerde düzleşir mi?
      Düzleşiyorsa nerede?
  S3. Rezistif (kettle) ile saç kurutmayı ayırmak harmoniklerle mümkün mü?
      Sınıf başına F1'e bak. (D-07)
  S4. Bu sonuca göre N_HARMONICS = 15 seçimi için raporuna ne yazardın?
  Ek: 15'in üstünü denemek istersen config.N_HARMONICS = 25 yapıp 03
      deneyini yeniden çalıştırman gerekir (önbelleği oyun alanında sil).
      Ham veriye ihtiyaç duyar ve uzun sürer.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# PARAMETRELER
# ---------------------------------------------------------------------------
N_LIST = [3, 5, 7, 9, 11, 13, 15]
BASE = ["pf", "cos_phi1", "crest", "form"]
SEED = 0
CLASSES = ["rezistif", "sac_kurutma", "laptop"]

df = pd.read_csv(ROOT / "results" / "03_oznitelikler.csv")
P = df[df.dataset == "PLAID"].reset_index(drop=True)
W = df[df.dataset == "WHITED"].reset_index(drop=True)
print(f"PLAID: {len(P)} kayıt, {P.group.nunique()} ev | WHITED: {len(W)} kayıt, {W.group.nunique()} cihaz\n")


def cv_predict(d, cols, splitter):
    X, y = d[cols].to_numpy(), d.label.to_numpy()
    pred = np.empty(len(d), dtype=object)
    for tr, te in splitter.split(X, y, d.group):
        m = RandomForestClassifier(n_estimators=200, class_weight="balanced",
                                   random_state=SEED, n_jobs=-1)
        pred[te] = m.fit(X[tr], y[tr]).predict(X[te])
    return y, pred


rows = []
for kume in ("sadece_harmonik", "harmonik+temel"):
    for N in N_LIST:
        cols = [f"h{h}_oran" for h in range(2, N + 1)] + (BASE if kume == "harmonik+temel" else [])
        for scn, d, sp in (("PLAID içi", P, GroupKFold(5)), ("WHITED içi", W, LeaveOneGroupOut())):
            y, pred = cv_predict(d, cols, sp)
            per = f1_score(y, pred, labels=CLASSES, average=None, zero_division=0)
            rows.append({"küme": kume, "N": N, "senaryo": scn,
                         "makro_F1": per.mean(), **{f"F1_{c}": v for c, v in zip(CLASSES, per)}})

res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
for kume in res["küme"].unique():
    print(f"=== {kume}: makro F1 ===")
    print(res[res["küme"] == kume].pivot(index="N", columns="senaryo", values="makro_F1").round(3), "\n")
print("=== sınıf başına F1 (WHITED içi, harmonik+temel) ===")
print(res[(res["küme"] == "harmonik+temel") & (res.senaryo == "WHITED içi")]
      .set_index("N")[[f"F1_{c}" for c in CLASSES]].round(3))
